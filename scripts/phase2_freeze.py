"""Congelación privada de la prueba visual y contraste con corpus ya consultados."""

import hashlib
import json
from collections import defaultdict
from pathlib import Path

from pokemonailab.storage import LocalStorage
from pokemonailab.visual_corpus import _signature, read_corpus, unique_json_keys
from pokemonailab.visual_sequence import read_context_snapshot
from phase2_replay import ReplayEvidence, uniform_rgb


ROOT = Path(__file__).resolve().parents[1]
_CONTEXT_NOT_LOADED = object()
_REPLAYS_NOT_LOADED = object()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def optional_digest(path):
    try:
        return digest(path)
    except FileNotFoundError:
        return None


def snapshot(
    root, rows, context, *, manifest_data=None, context_data=_CONTEXT_NOT_LOADED, replay_digest=_REPLAYS_NOT_LOADED
):
    if context_data is _CONTEXT_NOT_LOADED:
        context_digest = optional_digest(root / "context" / "manifest.jsonl")
    else:
        context_digest = None if context_data is None else hashlib.sha256(context_data).hexdigest()
    if replay_digest is _REPLAYS_NOT_LOADED:
        replay_digest = optional_digest(root / "replays.json")
    return {
        "manifest": digest(root / "manifest.jsonl") if manifest_data is None else hashlib.sha256(manifest_data).hexdigest(),
        "context_manifest": context_digest,
        "replay_manifest": replay_digest,
        "frames": [row.frame.sha256 for row in rows],
        "context_frames": [frame.sha256 for key in sorted(context)
                           for _, frame in sorted(context[key].items())],
    }


def build_freeze(
    root, config, rows, context, previous, *, config_data=None, manifest_data=None, context_data=_CONTEXT_NOT_LOADED
):
    root = LocalStorage(root).root
    config = Path(config).resolve()
    LocalStorage(config.parent)
    if not previous:
        raise ValueError("Declara los corpus consultados durante el desarrollo.")
    test = [row for row in rows if row.split == "prueba"]
    if not test:
        raise ValueError("No hay fotogramas de prueba que congelar.")
    test_sessions = {row.session for row in test}
    test_locations = {row.location for row in test}
    test_sequences = {row.sequence for row in test if row.sequence is not None}
    test_checkpoints = {row.checkpoint_sha256 for row in test if row.checkpoint_sha256 is not None}
    scored_signatures = {_signature(row.frame) for row in test}
    scored_hashes = {row.frame.sha256 for row in test}
    contextual = defaultdict(list)
    test_evidence = ReplayEvidence(root, rows)
    for key, sequence in context.items():
        for frame in sequence.values():
            contextual[_signature(frame)].append((key, frame))

    def overlaps(key, frame, evidence):
        signature = _signature(frame)
        if frame.sha256 in scored_hashes or any((signature ^ other).bit_count() <= 6 for other in scored_signatures):
            return True
        for other, candidates in contextual.items():
            if (signature ^ other).bit_count() > 6:
                continue
            for test_key, candidate in candidates:
                if (frame.sha256 != candidate.sha256 or not uniform_rgb(candidate)
                        or not test_evidence.covers(test_key, candidate) or not evidence.covers(key, frame)):
                    return True
                if test_evidence.initial_state(test_key) == evidence.initial_state(key):
                    return True
        return False

    if any(overlaps((row.session, row.sequence), row.frame, test_evidence)
           for row in rows if row.split != "prueba"):
        raise ValueError("El contexto de prueba comparte fotogramas exactos o similares con desarrollo.")
    history = {}
    for location in previous:
        prior = LocalStorage(location).root
        older_manifest = (prior / "manifest.jsonl").read_bytes()
        older = read_corpus(prior, manifest_data=older_manifest)
        older_context, older_context_data = read_context_snapshot(prior, [row for row in older if row.split == "prueba"])
        if any(row.session in test_sessions or row.location in test_locations
               or row.sequence in test_sequences or row.checkpoint_sha256 in test_checkpoints for row in older):
            raise ValueError("La prueba comparte sesión, ubicación, secuencia o checkpoint con el historial declarado.")
        older_evidence = ReplayEvidence(prior, older)
        older_frames = [((row.session, row.sequence), row.frame) for row in older]
        older_frames.extend((key, frame) for key, sequence in older_context.items() for frame in sequence.values())
        if any(overlaps(key, frame, older_evidence) for key, frame in older_frames):
            raise ValueError("La prueba comparte fotogramas exactos o similares con el historial declarado.")
        history[str(prior)] = {
            **snapshot(
                prior, older, older_context, manifest_data=older_manifest, context_data=older_context_data,
                replay_digest=older_evidence.manifest_sha256,
            ),
            "replays": older_evidence.fingerprints,
        }
    sources = [*sorted((ROOT / "src/pokemonailab").rglob("*.py")),
               ROOT / "scripts/validate_phase2.py", ROOT / "scripts/benchmark_vision.py",
               ROOT / "scripts/record_vision.py", ROOT / "scripts/lab_visibility.py",
               ROOT / "scripts/propose_lab_annotations.py", ROOT / "scripts/phase2_replay.py", Path(__file__)]
    return {
        "version": 2,
        "config_sha256": hashlib.sha256(config_data if config_data is not None else config.read_bytes()).hexdigest(),
        "sources_sha256": {path.relative_to(ROOT).as_posix(): digest(path) for path in sources},
        "corpus": snapshot(
            root, rows, context, manifest_data=manifest_data, context_data=context_data,
            replay_digest=test_evidence.manifest_sha256,
        ),
        "replays": test_evidence.fingerprints,
        "previous": history,
    }


def verify_freeze(
    path, root, config, rows, context, *, config_data=None, manifest_data=None, context_data=_CONTEXT_NOT_LOADED
):
    path = Path(path).resolve()
    LocalStorage(path.parent)
    data = path.read_bytes()
    frozen = json.loads(data.decode("utf-8"), object_pairs_hook=unique_json_keys)
    current = build_freeze(
        root, config, rows, context, frozen["previous"],
        config_data=config_data, manifest_data=manifest_data, context_data=context_data,
    )
    if current != frozen:
        raise ValueError("Cambió el corpus, la configuración, el historial o el código congelado.")
    return hashlib.sha256(data).hexdigest()

"""Congelación privada de la prueba visual y contraste con corpus ya consultados."""

import hashlib
import json
from pathlib import Path

from pokemonailab.storage import LocalStorage
from pokemonailab.visual_corpus import _signature, read_corpus
from pokemonailab.visual_sequence import read_context


ROOT = Path(__file__).resolve().parents[1]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def snapshot(root, rows, context):
    context_manifest = root / "context" / "manifest.jsonl"
    return {
        "manifest": digest(root / "manifest.jsonl"),
        "context_manifest": digest(context_manifest) if context_manifest.exists() else None,
        "frames": [row.frame.sha256 for row in rows],
        "context_frames": [frame.sha256 for key in sorted(context)
                           for _, frame in sorted(context[key].items())],
    }


def build_freeze(root, config, rows, context, previous):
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
    test_frames = [row.frame for row in test]
    test_frames.extend(frame for sequence in context.values() for frame in sequence.values())
    signatures = {_signature(frame) for frame in test_frames}
    hashes = {frame.sha256 for frame in test_frames}

    def overlaps(frame):
        signature = _signature(frame)
        return frame.sha256 in hashes or any((signature ^ other).bit_count() <= 6 for other in signatures)

    if any(overlaps(row.frame) for row in rows if row.split != "prueba"):
        raise ValueError("El contexto de prueba comparte fotogramas exactos o similares con desarrollo.")
    history = {}
    for location in previous:
        prior = LocalStorage(location).root
        older = read_corpus(prior)
        older_context = read_context(prior, [row for row in older if row.split == "prueba"])
        if any(row.session in test_sessions or row.location in test_locations
               or row.sequence in test_sequences or row.checkpoint_sha256 in test_checkpoints for row in older):
            raise ValueError("La prueba comparte sesión, ubicación, secuencia o checkpoint con el historial declarado.")
        older_frames = [row.frame for row in older]
        older_frames.extend(frame for sequence in older_context.values() for frame in sequence.values())
        if any(overlaps(frame) for frame in older_frames):
            raise ValueError("La prueba comparte fotogramas exactos o similares con el historial declarado.")
        history[str(prior)] = snapshot(prior, older, older_context)
    sources = [*sorted((ROOT / "src/pokemonailab").rglob("*.py")),
               ROOT / "scripts/validate_phase2.py", ROOT / "scripts/benchmark_vision.py",
               ROOT / "scripts/record_vision.py", ROOT / "scripts/lab_visibility.py",
               ROOT / "scripts/propose_lab_annotations.py", Path(__file__)]
    return {
        "version": 1,
        "config_sha256": digest(config),
        "sources_sha256": {path.relative_to(ROOT).as_posix(): digest(path) for path in sources},
        "corpus": snapshot(root, rows, context),
        "previous": history,
    }


def verify_freeze(path, root, config, rows, context):
    path = Path(path).resolve()
    LocalStorage(path.parent)
    frozen = json.loads(path.read_text(encoding="utf-8"))
    if build_freeze(root, config, rows, context, frozen["previous"]) != frozen:
        raise ValueError("Cambió el corpus, la configuración, el historial o el código congelado.")
    return digest(path)

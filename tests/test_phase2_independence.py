import hashlib
import json
import random
from pathlib import Path

import pytest

from pokemonailab.emulators import ScreenFrame
from pokemonailab.visual_corpus import read_corpus
from pokemonailab.visual_sequence import read_context


def make_corpus(path, pixels, *, checkpoint=None):
    path.mkdir()
    (path / "frame.rgb").write_bytes(pixels)
    sample = dict(archivo="frame.rgb", fotograma=2, escena="mapa", split="prueba",
                  sesion=path.name, secuencia=path.name, ubicacion=path.name,
                  checkpoint_sha256=checkpoint)
    (path / "manifest.jsonl").write_text(json.dumps(sample) + "\n", encoding="utf-8")
    return read_corpus(path)


def graphics(seed):
    pixels = bytearray(random.Random(seed).randbytes(160 * 144 * 3))
    # Las dos escenas comparten exactamente un bloque que representa una interfaz.
    pixels[-160 * 3 * 24:] = b"\xcc" * (160 * 3 * 24)
    return bytes(pixels)


def test_corpus_rejects_two_images_at_same_time_in_one_sequence(tmp_path):
    rows = [
        dict(archivo=f"{index}.rgb", fotograma=50, escena="mapa", split="prueba",
             sesion="sesion", secuencia=f"rama-{index}", ubicacion="zona")
        for index in range(2)
    ]
    for index, row in enumerate(rows):
        (tmp_path / row["archivo"]).write_bytes(graphics(index))
    manifest = tmp_path / "manifest.jsonl"

    def save():
        manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    save()
    assert len(read_corpus(tmp_path)) == 2
    rows[1]["secuencia"] = " RAMA-0 "
    rows[1]["sesion"] = " SESION "
    save()
    with pytest.raises(ValueError, match="línea 2.*fotograma.*duplicado"):
        read_corpus(tmp_path)


@pytest.mark.parametrize("manifest_kind", ["corpus", "contexto"])
def test_visual_manifests_reject_duplicate_keys(tmp_path, manifest_kind):
    root = tmp_path / "reserved"
    rows = make_corpus(root, graphics(1))
    frame = rows[0].frame
    corpus_manifest = root / "manifest.jsonl"
    if manifest_kind == "corpus":
        line = corpus_manifest.read_text(encoding="utf-8")
        corpus_manifest.write_text('{"fotograma": 1, ' + line[1:], encoding="utf-8")
        with pytest.raises(ValueError, match="Manifiesto.*línea 1.*Clave duplicada.*fotograma"):
            read_corpus(root)
    else:
        folder = root / "context"
        folder.mkdir()
        (folder / "frame.rgb").write_bytes(frame.rgb)
        entry = dict(sesion=rows[0].session, secuencia=rows[0].sequence,
                     fotograma=frame.frame_number, sha256=frame.sha256, archivo="frame.rgb")
        line = '{"fotograma": 1, ' + json.dumps(entry)[1:]
        (folder / "manifest.jsonl").write_text(line + "\n", encoding="utf-8")
        with pytest.raises(ValueError, match="contexto.*línea 1.*Clave duplicada.*fotograma"):
            read_context(root, rows)


def test_context_rejects_repeated_entry_for_scored_frame(tmp_path):
    root = tmp_path / "reserved"
    rows = make_corpus(root, graphics(1))
    frame = rows[0].frame
    directory = root / "context"
    directory.mkdir()
    (directory / "first.rgb").write_bytes(frame.rgb)
    (directory / "second.rgb").write_bytes(frame.rgb)
    entry = dict(sesion=rows[0].session, secuencia=rows[0].sequence,
                 fotograma=frame.frame_number, sha256=frame.sha256, archivo="first.rgb")
    manifest = directory / "manifest.jsonl"
    line = json.dumps(entry) + "\n"
    manifest.write_text(line, encoding="utf-8")
    assert read_context(root, rows) == {}
    manifest.write_text(line + json.dumps(dict(entry, archivo="second.rgb")) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="contexto duplicado.*línea 2"):
        read_context(root, rows)


@pytest.mark.parametrize(("stage", "relative"), [
    ("replay", "replays.json"),
    ("snapshot", "replays.json"),
    ("snapshot", "context/manifest.jsonl"),
])
def test_optional_freeze_manifests_propagate_access_errors(tmp_path, monkeypatch, stage, relative):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from phase2_freeze import snapshot
    from phase2_replay import ReplayEvidence

    root = tmp_path / "reserved"
    rows = make_corpus(root, graphics(1))
    denied = root / relative

    def deny_access(method):
        def guarded(path, *args, **kwargs):
            if path == denied:
                raise PermissionError("Acceso denegado al manifiesto")
            return method(path, *args, **kwargs)

        return guarded

    monkeypatch.setattr(Path, "stat", deny_access(Path.stat))
    monkeypatch.setattr(Path, "lstat", deny_access(Path.lstat))
    monkeypatch.setattr(Path, "read_bytes", deny_access(Path.read_bytes))
    with pytest.raises(PermissionError, match="Acceso denegado al manifiesto"):
        if stage == "replay":
            ReplayEvidence(root, rows)
        else:
            snapshot(root, rows, {})


@pytest.mark.parametrize(("entries", "error"), [
    ({}, "debe ser una lista"),
    ([{}], "entrada 1.*sesión y secuencia"),
    ([{"sesion": "reserved", "secuencia": []}], "entrada 1.*sesión y secuencia"),
    ([{"sesion": "reserved", "secuencia": "desconocida"}], "entrada 1.*sin muestras"),
])
def test_replay_manifest_rejects_invalid_sequence_references(tmp_path, monkeypatch, entries, error):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from phase2_replay import ReplayEvidence

    root = tmp_path / "reserved"
    rows = make_corpus(root, graphics(1))
    (root / "replays.json").write_text(json.dumps(entries), encoding="utf-8")
    with pytest.raises(ValueError, match=error):
        ReplayEvidence(root, rows)


@pytest.mark.parametrize("replaced_input", ["config", "manifest", "context", "absent_context"])
def test_frozen_evaluation_checks_the_inputs_it_actually_loaded(tmp_path, monkeypatch, capsys, replaced_input):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import validate_phase2 as validator

    reserved, history = tmp_path / "reserved", tmp_path / "history"
    rows = make_corpus(reserved, graphics(1))
    make_corpus(history, graphics(2))
    config = tmp_path / "config.json"
    original = b'{"definitive": true}'
    config.write_bytes(original)
    context_manifest = reserved / "context" / "manifest.jsonl"
    original_context = None
    if replaced_input in ("context", "absent_context"):
        context_manifest.parent.mkdir()
        frame = ScreenFrame(1, 160, 144, graphics(3))
        (context_manifest.parent / "1.rgb").write_bytes(frame.rgb)
        original_context = json.dumps(dict(
            sesion="reserved", secuencia="reserved", fotograma=1, archivo="1.rgb", sha256=frame.sha256,
        )).encode("utf-8")
        if replaced_input == "absent_context":
            original_context = b""
        context_manifest.write_bytes(original_context)
    freeze = tmp_path / "freeze.json"
    freeze.write_text(json.dumps(
        validator.build_freeze(reserved, config, rows, read_context(reserved, rows), [history])
    ), encoding="utf-8")
    manifest = reserved / "manifest.jsonl"
    original_manifest = manifest.read_bytes()
    if replaced_input == "config":
        config.write_bytes(b'{"definitive": false}')
    elif replaced_input == "manifest":
        manifest.write_bytes(original_manifest.replace(b'"mapa"', b'"dialogo"'))
    elif replaced_input == "context":
        context_manifest.write_bytes(original_context.replace(b'"fotograma": 1', b'"fotograma": 0'))
    else:
        context_manifest.unlink()

    def replace_after_loading(loaded_config, loaded_rows):
        if replaced_input == "config":
            assert loaded_config["definitive"] is False
            config.write_bytes(original)
        elif replaced_input == "manifest":
            assert loaded_rows[0].scene.value == "dialogo"
            manifest.write_bytes(original_manifest)

    coverage = validator.coverage_matrix

    def restore_context_after_loading(*args):
        if original_context is not None:
            context_manifest.write_bytes(original_context)
        return coverage(*args)

    def unexpected(*args, **kwargs):
        pytest.fail("Los datos cargados no coinciden con la congelación.")

    monkeypatch.setenv("POKEMONAILAB_HOME", str(tmp_path))
    monkeypatch.setattr(validator.sys, "argv", ["validate_phase2.py", str(reserved), str(config), "--frozen", str(freeze)])
    monkeypatch.setattr(validator, "check_training_references", replace_after_loading)
    monkeypatch.setattr(validator, "coverage_matrix", restore_context_after_loading)
    monkeypatch.setattr(validator, "evaluate", unexpected)
    monkeypatch.setattr(validator, "human_isolation", unexpected)
    monkeypatch.setattr(validator.subprocess, "run", unexpected)

    assert validator.main() == 1
    report = json.loads(Path(capsys.readouterr().out.strip()).read_text(encoding="utf-8"))
    assert "Cambió el corpus, la configuración" in report["evaluation_error"]
    assert "freeze_sha256" not in report


@pytest.mark.parametrize("owner", ["reserved", "history"])
def test_freeze_checks_the_replay_manifest_it_loaded(tmp_path, monkeypatch, owner):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from phase2_freeze import build_freeze, verify_freeze
    from phase2_replay import ReplayEvidence

    reserved, history = tmp_path / "reserved", tmp_path / "history"
    rows = make_corpus(reserved, graphics(1))
    make_corpus(history, graphics(2))
    manifest = tmp_path / owner / "replays.json"
    manifest.write_bytes(b"[]")
    config = tmp_path / "config.json"
    config.write_text("{}", encoding="utf-8")
    freeze = tmp_path / "freeze.json"
    freeze.write_text(json.dumps(build_freeze(reserved, config, rows, {}, [history])), encoding="utf-8")
    manifest.write_bytes(b"[ ]")
    original_init = ReplayEvidence.__init__

    def restore_after_loading(evidence, root, samples):
        original_init(evidence, root, samples)
        if root == manifest.parent:
            manifest.write_bytes(b"[]")

    monkeypatch.setattr(ReplayEvidence, "__init__", restore_after_loading)
    with pytest.raises(ValueError, match="Cambió el corpus"):
        verify_freeze(freeze, reserved, config, rows, {})


def test_common_interface_does_not_override_or_duplicate_provenance(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from phase2_freeze import build_freeze

    config = tmp_path / "config.json"
    config.write_text("{}", encoding="utf-8")
    reserved = tmp_path / "reserved"
    history = tmp_path / "history"
    alternate = tmp_path / "alternate"
    copied = tmp_path / "copied"
    rows = make_corpus(reserved, graphics(1), checkpoint="a" * 64)
    make_corpus(history, graphics(2), checkpoint="b" * 64)
    make_corpus(alternate, graphics(3), checkpoint="a" * 64)
    make_corpus(copied, graphics(1), checkpoint="c" * 64)
    assert build_freeze(reserved, config, rows, {}, [history])["previous"]
    with pytest.raises(ValueError, match="checkpoint"):
        build_freeze(reserved, config, rows, {}, [alternate])
    with pytest.raises(ValueError, match="exactos o similares"):
        build_freeze(reserved, config, rows, {}, [copied])


def test_causal_black_frame_can_conflict_with_other_corpus(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from phase2_freeze import build_freeze

    config = tmp_path / "config.json"
    config.write_text("{}", encoding="utf-8")
    reserved = tmp_path / "reserved"
    history = tmp_path / "history"
    rows = make_corpus(reserved, graphics(4))
    black = ScreenFrame(1, 160, 144, bytes(160 * 144 * 3))
    make_corpus(history, black.rgb)
    folder = reserved / "context"
    folder.mkdir()
    (folder / "black.rgb").write_bytes(black.rgb)
    item = dict(sesion="reserved", secuencia="reserved", fotograma=1, archivo="black.rgb",
                sha256=black.sha256)
    manifest = folder / "manifest.jsonl"
    manifest.write_text(json.dumps(item) + "\n", encoding="utf-8")
    context = read_context(reserved, rows)
    assert context[("reserved", "reserved")][1] == black
    with pytest.raises(ValueError, match="exactos o similares"):
        build_freeze(reserved, config, rows, context, [history])
    item["fotograma"] = 3
    manifest.write_text(json.dumps(item) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="posterior"):
        read_context(reserved, rows)


@pytest.mark.parametrize("case", ["uniforme", "imagen", "puntuada", "estado_compartido", "sin_reproduccion"])
def test_exception_requires_independent_reproduction_and_unscored_context(tmp_path, monkeypatch, case):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from phase2_freeze import build_freeze
    from phase2_replay import ReplayEvidence

    config = tmp_path / "config.json"
    config.write_text("{}", encoding="utf-8")
    reserved, history = tmp_path / "reserved", tmp_path / "history"
    pixels = graphics(5) if case == "imagen" else bytes(160 * 144 * 3)
    sample = ScreenFrame(1, 160, 144, pixels)
    rows = make_corpus(reserved, pixels if case == "puntuada" else graphics(4), checkpoint="a" * 64)
    older = make_corpus(history, pixels, checkpoint="b" * 64)
    context = {("reserved", "reserved"): {1: sample}}
    for path in (reserved, history):
        if path == history and case == "sin_reproduccion":
            continue
        entry = {"sesion": path.name, "secuencia": path.name}
        (path / "replays.json").write_text(json.dumps([entry]), encoding="utf-8")

    def replay(self, key):
        self.fingerprints[json.dumps(key, ensure_ascii=False)] = {
            "estado": "shared" if case == "estado_compartido" else key[0],
        }
        return ({1: sample.sha256} if self.root == reserved else {2: older[0].frame.sha256})

    monkeypatch.setattr(ReplayEvidence, "replay", replay)
    if case == "uniforme":
        assert build_freeze(reserved, config, rows, context, [history])["replays"]
    else:
        with pytest.raises(ValueError, match="exactos o similares"):
            build_freeze(reserved, config, rows, context, [history])


def test_replay_checks_real_emulator_hash_and_button_timing(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from pokemonailab.emulators import Button, PyBoyEmulator
    from pokemonailab.perception import Scene
    from pokemonailab.visual_corpus import VisualSample
    from synthetic_rom import write_synthetic_rom

    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import phase2_replay

    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    checkpoint_path = tmp_path / "seed.palstate"
    with PyBoyEmulator(rom) as emulator:
        emulator.step(480)
        checkpoint = emulator.save_checkpoint()
        checkpoint_path.write_bytes(checkpoint.to_bytes())
        emulator.press(Button.A, 2)
        context = emulator.step(3)
        scored = emulator.step(4)
    sha256 = hashlib.sha256(checkpoint_path.read_bytes()).hexdigest()
    monkeypatch.setattr(phase2_replay, "locate_red", lambda storage, digest: SimpleNamespace(path=rom, sha256=digest))
    (tmp_path / "session.json").write_text(json.dumps({
        "checkpoint_sha256": sha256, "rom_sha256": checkpoint.rom_sha256, "planned_frames": 10,
        "steps": [{"boton": "a", "pulsacion": 2, "espera": 7}],
    }), encoding="utf-8")
    (tmp_path / "replays.json").write_text(json.dumps([{
        "sesion": "s", "secuencia": "q", "directorio": str(tmp_path), "checkpoint": str(checkpoint_path),
    }]), encoding="utf-8")
    path = tmp_path / "captures.jsonl"
    row = VisualSample(Scene.MAP, "prueba", "s", "0", scored, "q", True, sha256)
    steps = [{"fotograma": frame.frame_number, "sha256": frame.sha256} for frame in (context, scored)]
    path.write_text("\n".join(map(json.dumps, steps)), encoding="utf-8")
    evidence = phase2_replay.ReplayEvidence(tmp_path, [row])
    assert evidence.covers(("s", "q"), context)
    steps[0]["sha256"] = "0" * 64
    path.write_text("\n".join(map(json.dumps, steps)), encoding="utf-8")
    with pytest.raises(ValueError, match="diverge"):
        phase2_replay.ReplayEvidence(tmp_path, [row]).covers(("s", "q"), context)
    ambiguous = '{"sha256": null, ' + json.dumps(steps[0])[1:]
    path.write_text("\n".join([ambiguous, json.dumps(steps[1])]), encoding="utf-8")
    with pytest.raises(ValueError, match="Clave duplicada.*sha256"):
        phase2_replay.ReplayEvidence(tmp_path, [row]).covers(("s", "q"), context)

    path.write_text("\n".join(map(json.dumps, [dict(steps[0], sha256=context.sha256), steps[1]])), encoding="utf-8")
    plan = tmp_path / "session.json"
    metadata = json.loads(plan.read_text(encoding="utf-8"))

    def forbidden(*args, **kwargs):
        pytest.fail("Los metadatos incoherentes deben rechazarse antes de abrir la ROM.")

    monkeypatch.setattr(phase2_replay, "locate_red", forbidden)
    for invalid in (dict(metadata, mode="humano"), dict(metadata, context_step=None)):
        plan.write_text(json.dumps(invalid), encoding="utf-8")
        with pytest.raises(ValueError, match="sesión de laboratorio"):
            phase2_replay.ReplayEvidence(tmp_path, [row]).covers(("s", "q"), context)
    for wrong_duration in (9, 11):
        plan.write_text(json.dumps(dict(metadata, planned_frames=wrong_duration)), encoding="utf-8")
        with pytest.raises(ValueError, match="duración declarada"):
            phase2_replay.ReplayEvidence(tmp_path, [row]).covers(("s", "q"), context)
    plan.write_text(json.dumps(metadata), encoding="utf-8")
    valid_entries = [dict(steps[0], sha256=context.sha256), steps[1]]
    for bad_capture, message in (
        (dict(fotograma=481, sha256=context.sha256), "espera causal"),
        (dict(fotograma=483, sha256=context.sha256), "espera causal"),
        (dict(fotograma=scored.frame_number + 1, sha256=context.sha256, context_only=True), "fuera de la duración"),
        (dict(fotograma=context.frame_number + 1, sha256=context.sha256, checkpoint_sha256="0" * 64),
         "captura.*checkpoint"),
    ):
        path.write_text("\n".join(map(json.dumps, [*valid_entries, bad_capture])), encoding="utf-8")
        with pytest.raises(ValueError, match=message):
            phase2_replay.ReplayEvidence(tmp_path, [row]).covers(("s", "q"), context)

    context_file = tmp_path / f"{context.frame_number}.rgb"
    context_entry = dict(valid_entries[0], context_only=True, archivo=context_file.name, checkpoint_sha256=sha256)
    path.write_text("\n".join(map(json.dumps, [context_entry, valid_entries[1]])), encoding="utf-8")
    context_file.write_bytes(context.rgb[:-1])
    with pytest.raises(ValueError, match="imagen de la captura de contexto"):
        phase2_replay.ReplayEvidence(tmp_path, [row]).covers(("s", "q"), context)

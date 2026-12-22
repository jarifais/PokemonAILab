import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

import pytest

from pokemonailab.emulators import Button, EmulatorMode, PyBoyEmulator, ScreenFrame
from pokemonailab.visual_entities import Box
from pokemonailab.visual_windows import WindowGeometry
from synthetic_rom import write_synthetic_rom


@pytest.fixture
def recorder(monkeypatch, tmp_path):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    import record_vision

    def run(steps, *options):
        plan = tmp_path / "plan.json"
        plan.write_text(json.dumps(steps), encoding="utf-8")
        argv = ["record_vision.py", "test", str(plan), "--data-dir", str(tmp_path), *options]
        monkeypatch.setattr(sys, "argv", argv)
        record_vision.main()

    monkeypatch.setattr(record_vision, "locate_red", lambda storage, digest: None)
    return record_vision, run


@pytest.mark.integration
def test_checks_complete_boot_session_without_opening_rom(recorder, tmp_path, monkeypatch, capsys):
    module, run = recorder
    import phase2_replay

    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    steps = [{"espera": 4, "captura": True},
             {"boton": "up", "pulsacion": 2, "espera": 2, "captura": True}]
    with PyBoyEmulator(rom, mode=EmulatorMode.HUMAN) as emulator:
        digest = emulator.rom_sha256
        first = emulator.step(4)
        emulator.press(Button.UP, 2)
        last = emulator.step(2)
    monkeypatch.setattr(module, "locate_red", lambda *_: SimpleNamespace(path=rom, sha256=digest))
    run(steps, "--context-step", "2")
    session = Path(capsys.readouterr().out.strip())
    reference = [dict(step, sha256=frame.sha256) for step, frame in zip(steps, (first, last), strict=True)]
    plan = tmp_path / "reference.json"
    plan.write_text(json.dumps(reference), encoding="utf-8")

    def forbidden(*args, **kwargs):
        pytest.fail("El cotejo documental no debe acceder a la ROM.")

    monkeypatch.setattr(phase2_replay, "locate_red", forbidden)
    monkeypatch.setattr(phase2_replay, "PyBoyEmulator", forbidden)
    monkeypatch.setattr(sys, "argv", ["phase2_replay.py", str(session), "--check-boot-captures",
                                     str(plan), "--rom-sha256", digest])
    phase2_replay.main()
    assert json.loads(capsys.readouterr().out) == {"capturas_cotejadas": 2, "indices_de_paso": [0, 1]}
    with pytest.raises(ValueError, match="origen"):
        phase2_replay.check_boot_captures(session, reference, rom_sha256="0" * 64)
    with pytest.raises(ValueError, match="plan original"):
        phase2_replay.check_boot_captures(session, [dict(reference[0], espera=3), reference[1]], rom_sha256=digest)
    with pytest.raises(ValueError, match="paso 1.*objeto JSON"):
        phase2_replay.check_boot_captures(session, [reference[0], None], rom_sha256=digest)
    with pytest.raises(ValueError, match="captura del paso 1.*booleana"):
        phase2_replay.check_boot_captures(session, [reference[0], dict(reference[1], captura=1)], rom_sha256=digest)
    with pytest.raises(ValueError, match="huella SHA-256 del paso 1"):
        phase2_replay.check_boot_captures(session, [reference[0], dict(reference[1], sha256="z" * 64)], rom_sha256=digest)

    session_file = session / "session.json"
    original_session = session_file.read_text(encoding="utf-8")
    session_file.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="plan de arranque debe ser un objeto"):
        phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    session_file.write_text('{"rom_sha256": null, ' + original_session.lstrip()[1:], encoding="utf-8")
    with pytest.raises(ValueError, match="Clave duplicada.*rom_sha256"):
        phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    metadata = json.loads(original_session)
    assert metadata["context_step"] == 2
    for bad_session in (dict(metadata, mode=EmulatorMode.LABORATORY.value),
                        {key: value for key, value in metadata.items() if key != "mode"}):
        session_file.write_text(json.dumps(bad_session), encoding="utf-8")
        with pytest.raises(ValueError, match="modo humano"):
            phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    for bad_interval in (True, 0, 33):
        session_file.write_text(json.dumps(dict(metadata, context_step=bad_interval)), encoding="utf-8")
        with pytest.raises(ValueError, match="Intervalo de contexto de la sesión inválido"):
            phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    for offset in (-1, 1):
        mismatched = dict(metadata, planned_frames=metadata["planned_frames"] + offset)
        session_file.write_text(json.dumps(mismatched), encoding="utf-8")
        with pytest.raises(ValueError, match="duración declarada"):
            phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    session_file.write_text(original_session, encoding="utf-8")

    manifest = session / "captures.jsonl"
    records = manifest.read_text(encoding="utf-8").splitlines()
    manifest.write_text("\n".join([records[0], "null", *records[2:]]), encoding="utf-8")
    with pytest.raises(ValueError, match="línea 2.*objeto JSON"):
        phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    context = json.loads(records[0])
    assert context["context_only"] is True
    for altered_records in (records[1:], [json.dumps(dict(context, fotograma=3)), *records[1:]]):
        manifest.write_text("\n".join(altered_records), encoding="utf-8")
        with pytest.raises(ValueError, match="no coinciden con el intervalo de arranque"):
            phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    legacy = {key: value for key, value in metadata.items() if key != "context_step"}
    session_file.write_text(json.dumps(legacy), encoding="utf-8")
    manifest.write_text("\n".join(records), encoding="utf-8")
    assert phase2_replay.check_boot_captures(session, reference, rom_sha256=digest) == [0, 1]
    session_file.write_text(original_session, encoding="utf-8")
    for invalid, message in (
        (dict(context, archivo=json.loads(records[1])["archivo"]), "archivo de la captura de contexto"),
        (dict(context, checkpoint_sha256="0" * 64), "no puede proceder de un checkpoint"),
    ):
        manifest.write_text("\n".join([json.dumps(invalid), *records[1:]]), encoding="utf-8")
        with pytest.raises(ValueError, match=message):
            phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    manifest.write_text("\n".join(records), encoding="utf-8")
    context_path = session / context["archivo"]
    rgb = context_path.read_bytes()
    for corrupted in (rgb[:-1], bytes([rgb[0] ^ 1]) + rgb[1:]):
        context_path.write_bytes(corrupted)
        with pytest.raises(ValueError, match="imagen de la captura de contexto"):
            phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    context_path.write_bytes(rgb)
    late_context = dict(json.loads(records[0]), fotograma=metadata["planned_frames"] + 1)
    manifest.write_text("\n".join([*records, json.dumps(late_context)]), encoding="utf-8")
    with pytest.raises(ValueError, match="fuera de la duración del plan"):
        phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    for frame_number in (5, 7):
        early_context = dict(json.loads(records[0]), fotograma=frame_number)
        manifest.write_text("\n".join([*records[:-1], json.dumps(early_context), records[-1]]), encoding="utf-8")
        with pytest.raises(ValueError, match="espera causal.*paso 1"):
            phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    ambiguous = '{"fotograma": 0, ' + records[-1][1:]
    manifest.write_text("\n".join([*records[:-1], ambiguous]), encoding="utf-8")
    with pytest.raises(ValueError, match="Clave duplicada.*fotograma"):
        phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    manifest.write_text("\n".join(records[:-1]), encoding="utf-8")
    with pytest.raises(ValueError, match="todas las capturas finales"):
        phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)
    manifest.write_text("\n".join([*records[:-2], records[-1], records[-2]]), encoding="utf-8")
    with pytest.raises(ValueError, match="fuera de orden"):
        phase2_replay.check_boot_captures(session, reference, rom_sha256=digest)


def test_match_plan_captures_keeps_repeated_pixels_at_distinct_steps(recorder):
    from phase2_replay import capture_schedule, match_plan_captures

    frame = ScreenFrame(53, 160, 144, bytes(160 * 144 * 3))
    steps = [
        {"espera": 3, "captura": True, "sha256": frame.sha256},
        {"boton": "up", "pulsacion": 2, "espera": 4},
        {"boton": "a", "control_a": True, "captura": True, "sha256": frame.sha256},
        {"captura": True, "sha256": frame.sha256},
    ]
    assert capture_schedule(steps, start_frame=50) == {0: 53, 2: 70, 3: 71}
    last = replace(frame, frame_number=71)
    assert match_plan_captures(steps, [frame, last], start_frame=50) == [0, 3]
    for frames in ([], [last, frame], [frame, frame], [replace(frame, frame_number=60)],
                   [replace(frame, frame_number=69)], [replace(frame, frame_number=True)]):
        with pytest.raises(ValueError):
            match_plan_captures(steps, frames, start_frame=50)


def test_match_plan_captures_requires_hash_dimensions_and_valid_times(recorder):
    from phase2_replay import match_plan_captures

    frame = ScreenFrame(1, 160, 144, bytes(160 * 144 * 3))
    step = {"captura": True, "sha256": frame.sha256}
    for invalid in ({"captura": True}, dict(step, sha256="0" * 64), dict(step, captura=1),
                    dict(step, espera=True), dict(step, pulsacion=0)):
        with pytest.raises(ValueError):
            match_plan_captures([invalid], [frame])
    with pytest.raises(ValueError):
        match_plan_captures([step], [replace(frame, width=144, height=160)])
    with pytest.raises(ValueError):
        match_plan_captures([step], [frame], start_frame=-1)


@pytest.mark.parametrize("button,capture,control,laboratory", [
    ("a", True, True, False), ("b", True, True, True),
    ("a", False, True, True), ("a", True, 1, True),
])
def test_control_requires_lab_and_captured_a(recorder, button, capture, control, laboratory, capsys):
    _, run = recorder
    options = ["--checkpoint", "unused"] if laboratory else []
    with pytest.raises(SystemExit):
        run([{"boton": button, "captura": capture, "control_a": control}], *options)
    assert "control_a requiere" in capsys.readouterr().err


def test_recording_rejects_duplicate_plan_keys_before_rom_lookup(recorder, tmp_path, monkeypatch, capsys):
    module, _ = recorder
    plan = tmp_path / "duplicate-plan.json"
    plan.write_text('[{"boton":"a","control_a":true,"control_a":false,"captura":true}]', encoding="utf-8")
    monkeypatch.setattr(sys, "argv", ["record_vision.py", "test", str(plan), "--data-dir", str(tmp_path)])

    def forbidden(*args):
        pytest.fail("El plan duplicado debe rechazarse antes de buscar la ROM.")

    monkeypatch.setattr(module, "locate_red", forbidden)
    with pytest.raises(SystemExit) as error:
        module.main()
    assert error.value.code == 2
    assert "Clave duplicada: 'control_a'" in capsys.readouterr().err


@pytest.mark.parametrize(("invalid", "message"), [
    (None, "paso 1 del plan debe ser un objeto JSON"),
    ({"captura": 1}, "captura del paso 1 debe ser booleana"),
    ({"sha256": "a" * 63}, "huella SHA-256 del paso 1"),
    ({"sha256": 7}, "huella SHA-256 del paso 1"),
])
def test_recording_rejects_malformed_steps_before_rom_lookup(recorder, monkeypatch, capsys, invalid, message):
    module, run = recorder

    def forbidden(*args):
        pytest.fail("Un paso inválido debe rechazarse antes de buscar la ROM.")

    monkeypatch.setattr(module, "locate_red", forbidden)
    with pytest.raises(SystemExit) as exc:
        run([{}, invalid])
    assert exc.value.code == 2
    assert message in capsys.readouterr().err


def test_control_regions_use_exact_rgb_and_validate_plan(recorder):
    module, _ = recorder
    screen = SimpleNamespace(width=3, height=2, rgb=bytes(range(18)))
    box = Box(1, 0, 2, 2)
    digest = hashlib.sha256(screen.rgb[3:9] + screen.rgb[12:18]).hexdigest()
    assert module.region_sha256(screen, box) == digest
    region = {"caja": [1, 0, 2, 2], "sha256": digest}
    assert module.control_regions({"control_a": True, "regiones_antes": [region]}) == [(box, digest)]
    assert module.control_regions({}) == []
    with pytest.raises(ValueError, match="control_a"):
        module.control_regions({"regiones_antes": [region]})
    for bad in (None, [], [None], [dict(region, caja=[False, 0, 2, 2])], [dict(region, sha256="x" * 64)]):
        with pytest.raises(ValueError, match="regiones_antes"):
            module.control_regions({"control_a": True, "regiones_antes": bad})
    for coordinates in ([-1, 0, 2, 2], [0, 0, 0, 2], [159, 0, 2, 2], [0, 143, 2, 2]):
        with pytest.raises(ValueError, match="fuera de pantalla o vacía"):
            module.control_regions({"control_a": True, "regiones_antes": [dict(region, caja=coordinates)]})
    edge = dict(region, caja=[159, 143, 1, 1])
    assert module.control_regions({"control_a": True, "regiones_antes": [edge]}) == [
        (Box(159, 143, 1, 1), digest),
    ]
    with pytest.raises(ValueError, match="fuera"):
        module.region_sha256(screen, Box(2, 0, 2, 2))


def test_control_reference_moves_only_the_expected_box(recorder):
    module, _ = recorder
    screen = SimpleNamespace(width=4, height=3, rgb=bytes(range(36)))
    source = Box(0, 1, 2, 2)
    target = Box(2, 0, 2, 2)
    ref = module.control_reference(screen, source, shift=(2, -1))
    digest = module.region_sha256(screen, source)
    assert digest != module.region_sha256(screen, target)
    assert module.control_regions({"control_a": True, "regiones_antes": [ref]}) == [(target, digest)]
    for shift in ((3, 0), (0, -2), (-1, 0), (0, 1), (False, 0), (0, 0.5)):
        with pytest.raises(ValueError):
            module.control_reference(screen, source, shift=shift)
    with pytest.raises(ValueError, match="fuera"):
        module.control_reference(screen, Box(-1, 1, 2, 2), shift=(1, 0))


class DirectionScreen:
    """Un marco aparece durante la espera, con o sin movimientos."""

    mode = EmulatorMode.LABORATORY

    def __init__(self, flashes=()):
        self.flashes = flashes
        self.buttons = []

    def restore_checkpoint(self, checkpoint):
        self.number = checkpoint.frame_number

    def capture_screen(self):
        pixels = bytearray(160 * 144 * 3)
        if self.number in self.flashes:
            for x in (2, 154):
                for y in (98, 138):
                    pixels[(160 * y + x) * 3:(160 * y + x) * 3 + 3] = bytes([255]) * 3
        return ScreenFrame(self.number, 160, 144, bytes(pixels))

    def step(self, frames=1):
        self.number += frames
        return self.capture_screen()

    def press(self, button, frames):
        self.buttons.append((self.number, button, frames))
        held = self.step(frames)
        self.step()
        return held


@pytest.fixture
def direction_control(recorder):
    from phase2_replay import compare_direction_control

    checkpoint = SimpleNamespace(frame_number=50)
    sample = DirectionScreen([51])
    sample.restore_checkpoint(checkpoint)
    start = sample.capture_screen()
    dialogue = Box(0, 96, 160, 48)
    options = dict(initial_sha256=start.sha256, windows=WindowGeometry(sample.step(), dialogue),
                   max_frames=128, regions=[Box(0, 0, 160, 96), dialogue])
    steps = [dict(boton=b, pulsacion=9, espera=22, sha256=start.sha256) for b in ("left", "up")]
    return compare_direction_control, checkpoint, steps, options


def test_directions_keep_one_idle_branch_and_observe_transient_dialogue(direction_control):
    compare, checkpoint, steps, options = direction_control
    active = DirectionScreen([60, 91, 103])
    idle = DirectionScreen([60, 104])
    report = compare(active, idle, checkpoint, steps, **options)
    assert active.buttons == [(50, Button.LEFT, 9), (82, Button.UP, 9)]
    assert not idle.buttons and active.number == idle.number == 114
    assert report["fotogramas_por_rama"] == 64
    samples = report["muestras"]
    assert [s["transcurridos"] for s in samples] == [*range(9, 33), *range(41, 65)]
    assert [s["transcurridos"] for s in samples if s["dialogo_movimiento"]] == [10, 41, 53]
    assert [s["transcurridos"] for s in samples if s["dialogo_espera"]] == [10, 54]
    assert samples[1]["entre_ramas"] == [0, 0]
    assert samples[1]["espera_desde_inicio"] == samples[1]["movimiento_desde_inicio"] == [0, 4]
    assert samples[24]["entre_ramas"] == [0, 4]
    assert samples[-1]["movimiento_sha256"] == samples[-1]["espera_sha256"]


def test_directions_check_both_origins_plan_and_budget_before_input(direction_control):
    compare, checkpoint, steps, options = direction_control
    active, idle = DirectionScreen(), DirectionScreen()
    for bad in (dict(boton="a"), dict(control_a=True), dict(espera=False), dict(pulsacion=0)):
        with pytest.raises(ValueError):
            compare(active, idle, checkpoint, [steps[0], steps[1] | bad], **options)
    with pytest.raises(ValueError, match="128 fotogramas"):
        compare(active, idle, checkpoint, steps, **(options | {"max_frames": 127}))
    with pytest.raises(ValueError, match="independientes"):
        compare(active, active, checkpoint, steps, **options)
    with pytest.raises(ValueError, match="inicial"):
        compare(active, DirectionScreen([50]), checkpoint, steps, **options)
    window = DirectionScreen([50])
    window.restore_checkpoint(checkpoint)
    with pytest.raises(ValueError, match="ya está abierto"):
        compare(window, DirectionScreen([50]), checkpoint, steps,
                **(options | {"initial_sha256": window.capture_screen().sha256}))
    assert not window.buttons
    idle.mode = EmulatorMode.HUMAN
    with pytest.raises(ValueError, match="laboratorio"):
        compare(active, idle, checkpoint, steps, **options)
    assert active.buttons == idle.buttons == []


def test_directions_reject_divergence_at_first_endpoint(direction_control):
    compare, checkpoint, steps, options = direction_control
    active = DirectionScreen([82])
    with pytest.raises(ValueError, match="huella"):
        compare(active, DirectionScreen(), checkpoint, steps, **options)
    assert active.buttons == [(50, Button.LEFT, 9)]


@pytest.mark.integration
def test_direction_control_reproduces_animated_cartridge_without_action_buttons(direction_control, tmp_path):
    compare, _, steps, options = direction_control
    rom = write_synthetic_rom(tmp_path / "animated.gb", responds=False)
    with PyBoyEmulator(rom) as active, PyBoyEmulator(rom) as idle:
        start = active.step(150)
        checkpoint = active.save_checkpoint()
        options["initial_sha256"] = start.sha256
        for step in steps:
            active.press(Button(step["boton"]), step["pulsacion"])
            step["sha256"] = active.step(step["espera"]).sha256
        report = compare(active, idle, checkpoint, steps, **options)
        assert report == compare(active, idle, checkpoint, steps, **options)
        assert active.frame_number == idle.frame_number == 214
        assert all(s["movimiento_sha256"] == s["espera_sha256"] for s in report["muestras"])
        assert any(any(s["espera_desde_inicio"]) for s in report["muestras"])


def test_offline_control_review_can_isolate_context_changes(recorder):
    module, _ = recorder
    before = SimpleNamespace(width=2, height=2, rgb=bytes(12))
    boxes = [Box(0, 0, 1, 1), Box(1, 0, 1, 1), Box(0, 1, 2, 1), Box(1, 1, 1, 1)]
    refs = [module.control_reference(before, box) for box in boxes]
    regions = module.control_regions({"control_a": True, "regiones_antes": refs})
    dialogue = SimpleNamespace(width=2, height=2, rgb=bytes(11) + b"\x01")
    assert module.control_mismatches(before, regions) == []
    assert module.control_mismatches(dialogue, regions[:2]) == []
    assert module.control_mismatches(dialogue, regions) == [3, 4]


@pytest.mark.integration
def test_consecutive_controls_require_their_own_dialogue(recorder, tmp_path, monkeypatch, capsys):
    module, run = recorder
    import phase2_replay

    class DialogueScreen(PyBoyEmulator):
        def capture_screen(self):
            frame = super().capture_screen()
            if frame.frame_number <= 150:
                return frame
            pixels = bytearray(frame.rgb)
            pixels[96 * frame.width * 3] ^= 1
            return replace(frame, rgb=bytes(pixels))

    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    checkpoint = tmp_path / "start.palstate"
    with DialogueScreen(rom) as emulator:
        before = emulator.step(150)
        checkpoint.write_bytes(emulator.save_checkpoint().to_bytes())
        emulator.press(Button.A, 2)
        after = emulator.step(4)
        imported = SimpleNamespace(path=rom, sha256=emulator.rom_sha256)
    for target in (module, phase2_replay):
        monkeypatch.setattr(target, "locate_red", lambda *_: imported)
        monkeypatch.setattr(target, "PyBoyEmulator", DialogueScreen)
    areas = [Box(48, 64, 16, 16), Box(64, 60, 16, 16), Box(0, 96, 160, 48)]
    plan = [{"boton": "a", "pulsacion": 2, "espera": 4, "captura": True, "control_a": True,
             "regiones_antes": [module.control_reference(frame, box) for box in areas]}
            for frame in (before, after)]
    assert plan[0]["regiones_antes"][:2] == plan[1]["regiones_antes"][:2]
    run(plan, "--checkpoint", str(checkpoint))
    output = Path(capsys.readouterr().out.strip())
    assert phase2_replay.ReplayEvidence.replay_session(output, checkpoint)[2]["controles"] == 2
    with pytest.raises(ValueError, match="región 3"):
        run([plan[0], plan[0]], "--checkpoint", str(checkpoint))
    metadata = output / "session.json"
    session = json.loads(metadata.read_bytes())
    session["steps"][1] = plan[0]
    metadata.write_text(json.dumps(session), encoding="utf-8")
    with pytest.raises(ValueError, match="región 3"):
        phase2_replay.ReplayEvidence.replay_session(output, checkpoint)


@pytest.mark.integration
def test_control_requires_both_visual_regions_before_input_and_on_replay(recorder, tmp_path, monkeypatch, capsys):
    module, run = recorder
    import phase2_replay

    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    checkpoint = tmp_path / "start.palstate"
    with PyBoyEmulator(rom) as emulator:
        start = emulator.step(150)
        checkpoint.write_bytes(emulator.save_checkpoint().to_bytes())
        imported = SimpleNamespace(path=rom, sha256=emulator.rom_sha256)
    for target in (module, phase2_replay):
        monkeypatch.setattr(target, "locate_red", lambda *_: imported)
    regions = [{"caja": b, "sha256": module.region_sha256(start, Box(*b))}
               for b in ([64, 48, 16, 12], [67, 62, 10, 12])]
    step = {"boton": "a", "captura": True, "control_a": True, "regiones_antes": regions}
    run([step], "--checkpoint", str(checkpoint))
    output = Path(capsys.readouterr().out.strip())
    assert phase2_replay.ReplayEvidence.replay_session(output, checkpoint)[2]["controles"] == 1

    def forbidden(*args, **kwargs):
        pytest.fail("No debe iniciarse ninguna rama si la pose no coincide.")

    monkeypatch.setattr(PyBoyEmulator, "press", forbidden)
    regions[1]["sha256"] = "0" * 64
    with pytest.raises(ValueError, match="región 2"):
        run([step], "--checkpoint", str(checkpoint))
    plan = output / "session.json"
    metadata = json.loads(plan.read_bytes())
    metadata["steps"] = [step]
    plan.write_text(json.dumps(metadata), encoding="utf-8")
    with pytest.raises(ValueError, match="región 2"):
        phase2_replay.ReplayEvidence.replay_session(output, checkpoint)


@pytest.mark.integration
@pytest.mark.parametrize("responds", [True, False])
def test_a_control_matches_elapsed_time_and_preserves_replay(recorder, tmp_path, monkeypatch, capsys, responds):
    module, run = recorder
    rom = write_synthetic_rom(tmp_path / "synthetic.gb", responds=responds)
    checkpoint = tmp_path / "seed.palstate"
    with PyBoyEmulator(rom) as emulator:
        before = emulator.step(150)
        checkpoint.write_bytes(emulator.save_checkpoint().to_bytes())
        held = emulator.press(Button.A, 8)
        context = emulator.step(4)
        after = emulator.step(3)
        following_context = emulator.step(4)
        following = emulator.step(2)
    with PyBoyEmulator(rom) as emulator:
        emulator.step(150)
        idle_held = emulator.step(8)
        emulator.step(1)
        emulator.step(4)
        idle_after = emulator.step(3)

    digest = hashlib.sha256(rom.read_bytes()).hexdigest()
    monkeypatch.setattr(module, "locate_red", lambda *_: SimpleNamespace(path=rom, sha256=digest))
    plan = [{"boton": "a", "pulsacion": 8, "espera": 7, "captura": True,
             "control_a": True, "sha256": after.sha256},
            {"espera": 6, "captura": True, "sha256": following.sha256}]
    args = ["--checkpoint", str(checkpoint), "--context-step", "4", "--max-frames"]
    with pytest.raises(SystemExit):
        run(plan, *args, "37")
    assert "38 fotogramas" in capsys.readouterr().err
    assert not (tmp_path / "vision").exists()
    run(plan, *args, "38")
    output = Path(capsys.readouterr().out.strip())
    session = json.loads((output / "session.json").read_bytes())
    assert session["planned_frames"] == 22 and session["control_frames"] == 16
    rows = list(map(json.loads, (output / "captures.jsonl").read_bytes().splitlines()))
    assert [r["sha256"] for r in rows] == [context.sha256, after.sha256, following_context.sha256, following.sha256]
    assert rows[0]["context_only"] and "control_a" not in rows[0] and "control_a" not in rows[2]
    control = rows[1]["control_a"]
    assert control["requiere_revision"]
    assert control["difiere_durante"] is responds
    assert not control["difiere_despues"]
    for label, frame in (("antes", before), ("durante", held), ("sin_boton_durante", idle_held),
                         ("sin_boton_despues", idle_after)):
        record = control[label]
        path = output / record["archivo"]
        assert path.parent == output / "controles_a"
        assert record["fotograma"] == frame.frame_number
        assert record["sha256"] == frame.sha256
        assert path.read_bytes() == frame.rgb
    import phase2_replay

    monkeypatch.setattr(phase2_replay, "locate_red", module.locate_red)
    wanted, _, report = phase2_replay.ReplayEvidence.replay_session(output, checkpoint)
    assert wanted == {frame.frame_number: frame.sha256 for frame in (context, after, following_context, following)}
    assert session["control_context_step"] == 4
    assert report == {"controles": 1, "difieren_durante": int(responds), "difieren_despues": 0,
                      "contexto": [{"fotograma_final": 166, "muestras": 1,
                                    "cambios_superiores": [], "cambios_inferiores": []}]}
    regions = [Box(0, 0, 160, 144)]
    _, _, detail = phase2_replay.ReplayEvidence.replay_session(output, checkpoint, regions=regions)
    counts = detail["contexto"][0]["pixeles_distintos"]
    assert (counts["durante"][0] > 0) is responds
    assert counts["despues"] == [0]
    del session["control_context_step"]
    (output / "session.json").write_text(json.dumps(session), encoding="utf-8")
    assert phase2_replay.ReplayEvidence.replay_session(output, checkpoint)[2] == report

    manifest = output / "captures.jsonl"

    def unexpected_rom_read(*args):
        pytest.fail("La captura inválida debe rechazarse antes de abrir la ROM.")

    monkeypatch.setattr(phase2_replay, "locate_red", unexpected_rom_read)
    session_file = output / "session.json"
    session_file.write_text("[]", encoding="utf-8")
    with pytest.raises(ValueError, match="plan de reproducción debe ser un objeto"):
        phase2_replay.ReplayEvidence.replay_session(output, checkpoint)
    for invalid_steps, message in (
        (None, "lista de pasos"),
        ([session["steps"][0], None], "paso 1.*objeto JSON"),
        ([session["steps"][0], dict(session["steps"][1], captura=1)], "captura del paso 1.*booleana"),
        ([session["steps"][0], dict(session["steps"][1], sha256="a" * 65)], "huella SHA-256 del paso 1"),
    ):
        session_file.write_text(json.dumps(dict(session, steps=invalid_steps)), encoding="utf-8")
        with pytest.raises(ValueError, match=message):
            phase2_replay.ReplayEvidence.replay_session(output, checkpoint)
    session_file.write_text(json.dumps(session), encoding="utf-8")
    manifest.write_text("\n".join([json.dumps(rows[0]), "null", *map(json.dumps, rows[2:])]), encoding="utf-8")
    with pytest.raises(ValueError, match="línea 2.*objeto JSON"):
        phase2_replay.ReplayEvidence.replay_session(output, checkpoint)
    for field in ("emulator", "version"):
        incomplete = {key: value for key, value in session.items() if key != field}
        for invalid in (incomplete, dict(session, **{field: "incompatible"})):
            session_file.write_text(json.dumps(invalid), encoding="utf-8")
            with pytest.raises(ValueError, match="emulador o la versión.*checkpoint"):
                phase2_replay.ReplayEvidence.replay_session(output, checkpoint)
    session_file.write_text(json.dumps(session), encoding="utf-8")
    for index in (2, 3):
        record = rows[index]
        for invalid in (dict(record, sesion="otra-sesion"),
                        {key: value for key, value in record.items() if key != "sesion"}):
            modified = [*rows[:index], invalid, *rows[index + 1:]]
            manifest.write_text("".join(json.dumps(row) + "\n" for row in modified), encoding="utf-8")
            with pytest.raises(ValueError, match=f"fotograma {record['fotograma']}.*sesión de origen"):
                phase2_replay.ReplayEvidence.replay_session(output, checkpoint)
    for field, message in (
        ("checkpoint_sha256", "captura no corresponde al checkpoint"),
        ("context_only", "Falta la marca de contexto"),
    ):
        final_record = {key: value for key, value in rows[-1].items() if key != field}
        manifest.write_text("".join(json.dumps(row) + "\n" for row in [*rows[:-1], final_record]), encoding="utf-8")
        with pytest.raises(ValueError, match=message):
            phase2_replay.ReplayEvidence.replay_session(output, checkpoint)
    delayed = following_context.frame_number + 1
    for modified in (
        [*rows[:2], rows[-1]],
        [*rows[:2], dict(rows[2], fotograma=delayed, archivo=f"{delayed}.rgb"), rows[-1]],
    ):
        manifest.write_text("".join(json.dumps(row) + "\n" for row in modified), encoding="utf-8")
        with pytest.raises(ValueError, match="contexto no coinciden con el intervalo de la sesión"):
            phase2_replay.ReplayEvidence.replay_session(output, checkpoint)
    manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    final_file = output / rows[-1]["archivo"]
    pixels = final_file.read_bytes()
    for data in (bytes([pixels[0] ^ 1]) + pixels[1:], pixels[:-1]):
        final_file.write_bytes(data)
        with pytest.raises(ValueError, match="imagen de la captura final"):
            phase2_replay.ReplayEvidence.replay_session(output, checkpoint)
    final_file.unlink()
    with pytest.raises(ValueError, match="archivo de la captura final"):
        phase2_replay.ReplayEvidence.replay_session(output, checkpoint)
    final_file.write_bytes(pixels)

    wrong_file = [*rows[:-1], dict(rows[-1], archivo=rows[1]["archivo"])]
    manifest.write_text("".join(json.dumps(row) + "\n" for row in wrong_file), encoding="utf-8")
    with pytest.raises(ValueError, match="archivo de la captura final"):
        phase2_replay.ReplayEvidence.replay_session(output, checkpoint)

    early = following.frame_number - 1
    for modified in (
        rows[:-1],
        [*rows[:-1], dict(rows[-1], context_only=True)],
        [*rows[:-1], dict(rows[-1], fotograma=early, archivo=f"{early}.rgb")],
    ):
        manifest.write_text("".join(json.dumps(row) + "\n" for row in modified), encoding="utf-8")
        with pytest.raises(ValueError, match="capturas finales"):
            phase2_replay.ReplayEvidence.replay_session(output, checkpoint)


@pytest.mark.integration
def test_replay_finds_transient_changes_and_rejects_incomplete_context(recorder, tmp_path, monkeypatch, capsys):
    module, run = recorder
    import phase2_replay

    class TransientScreen(PyBoyEmulator):
        release = None

        def press(self, button, frames=1):
            self.release = self.frame_number + frames + 1
            return super().press(button, frames)

        def capture_screen(self):
            frame = super().capture_screen()
            if self.release is None:
                return frame
            # Cambios sintéticos a ambos lados de la separación entre las filas 95 y 96.
            offset = frame.frame_number - self.release
            if offset in (4, 8, 96):
                pixels = bytearray(frame.rgb)
                pixels[(95 if offset == 8 else 96) * frame.width * 3] ^= 1
                return replace(frame, rgb=bytes(pixels))
            return frame

    rom = write_synthetic_rom(tmp_path / "synthetic.gb", responds=False)
    checkpoint = tmp_path / "seed.palstate"
    with PyBoyEmulator(rom) as emulator:
        emulator.step(150)
        checkpoint.write_bytes(emulator.save_checkpoint().to_bytes())
        imported = SimpleNamespace(path=rom, sha256=emulator.rom_sha256)
    for script in (module, phase2_replay):
        monkeypatch.setattr(script, "locate_red", lambda *_: imported)
        monkeypatch.setattr(script, "PyBoyEmulator", TransientScreen)
    action = {"boton": "a", "pulsacion": 2, "espera": 100, "captura": True, "control_a": True}
    run([action], "--checkpoint", str(checkpoint), "--context-step", "4", "--max-frames", "206")
    output = Path(capsys.readouterr().out.strip())

    def replay():
        return phase2_replay.ReplayEvidence.replay_session(output, checkpoint)[2]

    assert replay() == {"controles": 1, "difieren_durante": 0, "difieren_despues": 0,
                        "contexto": [{"fotograma_final": 253, "muestras": 24,
                                      "cambios_superiores": [8], "cambios_inferiores": [4, 96]}]}
    regions = [Box(0, 95, 1, 1), Box(0, 96, 1, 1), Box(1, 95, 1, 2)]
    _, _, detail = phase2_replay.ReplayEvidence.replay_session(output, checkpoint, regions=regions)
    assert detail["regiones"] == [[0, 95, 1, 1], [0, 96, 1, 1], [1, 95, 1, 2]]
    counts = detail["contexto"][0]["pixeles_distintos"]
    assert counts["durante"] == counts["despues"] == [0, 0, 0]
    assert counts["contexto"] == [
        {"tras_liberacion": n, "recuentos": [int(n == 8), int(n in (4, 96)), 0]}
        for n in range(4, 100, 4)
    ]
    manifest = output / "captures.jsonl"
    records = manifest.read_bytes()
    rows = list(map(json.loads, records.splitlines()))
    mislabeled = [dict(rows[0], context_only=False), *rows[1:]]
    extra = dict(rows[0], fotograma=155, archivo="155.rgb")
    def forbidden(*args):
        pytest.fail("La cadencia incoherente debe rechazarse antes de buscar la ROM.")

    with monkeypatch.context() as preflight:
        preflight.setattr(phase2_replay, "locate_red", forbidden)
        for subset, error in (
            (mislabeled, "capturas finales"),
            ([extra, *rows], "contexto"),
            (rows[1::2] + rows[-1:], "contexto"),
            (rows[-1:], "contexto"),
        ):
            manifest.write_text("".join(json.dumps(row) + "\n" for row in subset), encoding="utf-8")
            with pytest.raises(ValueError, match=error):
                replay()
        wrong_name = [dict(rows[0], archivo=rows[1]["archivo"]), *rows[1:]]
        manifest.write_text("".join(json.dumps(row) + "\n" for row in wrong_name), encoding="utf-8")
        with pytest.raises(ValueError, match="contexto"):
            replay()
        manifest.write_bytes(records)
        path = output / rows[0]["archivo"]
        original = path.read_bytes()
        for damaged in (bytes([original[0] ^ 1]) + original[1:], original[:-1]):
            path.write_bytes(damaged)
            with pytest.raises(ValueError, match="contexto"):
                replay()
        path.write_bytes(original)
        anchor = SimpleNamespace(
            checkpoint_sha256=rows[0]["checkpoint_sha256"], location="0",
            frame=ScreenFrame(rows[0]["fotograma"], 160, 144, original),
        )
        with pytest.raises(ValueError, match="muestra puntuada.*captura final"):
            phase2_replay.ReplayEvidence.replay_session(output, checkpoint, [anchor])


def test_region_changes_count_pixels_and_reject_invalid_bounds(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from phase2_replay import region_changes

    frame = SimpleNamespace(width=2, height=1, rgb=bytes(6))
    # El segundo cambio conserva la luminancia redondeada.
    rgb = bytes([255, 255, 255, 0, 0, 1])
    assert region_changes(frame, rgb, [Box(0, 0, 2, 1), Box(1, 0, 1, 1)]) == [2, 1]
    with pytest.raises(ValueError, match="fuera"):
        region_changes(frame, rgb, [Box(1, 0, 2, 1)])


@pytest.mark.integration
def test_replay_checks_each_control_against_its_own_step(recorder, tmp_path, monkeypatch, capsys):
    module, run = recorder
    import phase2_replay

    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    checkpoint = tmp_path / "seed.palstate"
    with PyBoyEmulator(rom) as emulator:
        emulator.step(150)
        checkpoint.write_bytes(emulator.save_checkpoint().to_bytes())
        imported = SimpleNamespace(path=rom, sha256=emulator.rom_sha256)
    for script in (module, phase2_replay):
        monkeypatch.setattr(script, "locate_red", lambda *_: imported)
    action = {"boton": "a", "captura": True, "control_a": True, "espera": 7}
    run([action, {"espera": 2, "captura": True}, dict(action, espera=9)], "--checkpoint", str(checkpoint))
    output = Path(capsys.readouterr().out.strip())
    manifest = output / "captures.jsonl"
    records = manifest.read_bytes()
    session = output / "session.json"
    plan = session.read_bytes()

    def replay():
        return phase2_replay.ReplayEvidence.replay_session(output, checkpoint)[2]

    assert replay() == {"controles": 2, "difieren_durante": 2, "difieren_despues": 0,
                        "contexto": [{"fotograma_final": n, "muestras": 0,
                                      "cambios_superiores": [], "cambios_inferiores": []}
                                     for n in (166, 186)]}
    for field, value in (("requiere_revision", False), ("antes", {}), ("sin_boton_durante", None)):
        rows = list(map(json.loads, records.splitlines()))
        rows[-1]["control_a"][field] = value
        manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        with pytest.raises(ValueError, match="control A"):
            replay()
    def forbidden(*args):
        pytest.fail("Los controles incoherentes deben rechazarse antes de abrir la ROM.")

    with monkeypatch.context() as preflight:
        preflight.setattr(module, "locate_red", forbidden)
        preflight.setattr(phase2_replay, "locate_red", forbidden)
        for field in ("difiere_durante", "difiere_despues"):
            rows = list(map(json.loads, records.splitlines()))
            control = rows[-1]["control_a"]
            control[field] = not control[field]
            manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            with pytest.raises(ValueError, match="capturas archivadas"):
                replay()
        manifest.write_bytes(records)
        regions = [{"caja": [159, 143, 2, 1], "sha256": "0" * 64}]
        with pytest.raises(SystemExit) as error:
            run([dict(action, regiones_antes=regions)], "--checkpoint", str(checkpoint))
        assert error.value.code == 2
        assert "Caja fuera de pantalla" in capsys.readouterr().err
        metadata = json.loads(plan)
        metadata["steps"][0]["regiones_antes"] = regions
        session.write_text(json.dumps(metadata), encoding="utf-8")
        manifest.write_bytes(records)
        with pytest.raises(ValueError, match="Caja fuera de pantalla"):
            replay()
        metadata["steps"][0]["regiones_antes"] = [{"caja": [0, 0, 1, 1], "sha256": "0" * 64}]
        session.write_text(json.dumps(metadata), encoding="utf-8")
        with pytest.raises(ValueError, match="La región 1 previa al control A no coincide con la captura archivada"):
            replay()
        session.write_bytes(plan)
        rows = list(map(json.loads, records.splitlines()))
        del rows[0]["control_a"]
        manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        with pytest.raises(ValueError, match="control A"):
            replay()
        manifest.write_bytes(records)
        rows = list(map(json.loads, records.splitlines()))
        rows[-1]["control_a"]["sin_boton_durante"]["fotograma"] += 1
        manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        with pytest.raises(ValueError, match="Fotograma inválido de sin_boton_durante"):
            replay()
        manifest.write_bytes(records)
        rows = list(map(json.loads, records.splitlines()))
        before = rows[-1]["control_a"]["antes"]
        path = output / before["archivo"]
        original = path.read_bytes()
        different = bytes([original[0] ^ 1]) + original[1:]
        path.write_bytes(different)
        before["sha256"] = hashlib.sha256(different).hexdigest()
        manifest.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        with pytest.raises(ValueError, match="captura previa al control A no coincide con la secuencia principal"):
            replay()
        path.write_bytes(original)
        manifest.write_bytes(records)
        for offset in (-1, 1):
            metadata = json.loads(plan)
            metadata["control_frames"] += offset
            session.write_text(json.dumps(metadata), encoding="utf-8")
            with pytest.raises(ValueError, match="duración"):
                replay()
        metadata = json.loads(plan)
        metadata["steps"][0]["sha256"] = "0" * 64
        session.write_text(json.dumps(metadata), encoding="utf-8")
        with pytest.raises(ValueError, match="captura final del paso 0.*huella del plan"):
            replay()
    metadata = json.loads(plan)
    metadata["steps"][1]["sha256"] = "0" * 64
    session.write_text(json.dumps(metadata), encoding="utf-8")
    with pytest.raises(ValueError, match="huella del plan"):
        replay()
    session.write_bytes(plan)
    last = json.loads(records.splitlines()[-1])
    with monkeypatch.context() as preflight:
        preflight.setattr(phase2_replay, "locate_red", forbidden)
        for record in [last, *(last["control_a"][k] for k in ("antes", "durante", "sin_boton_durante",
                                                              "sin_boton_despues"))]:
            path = output / record["archivo"]
            original = path.read_bytes()
            for damaged in (bytes([original[0] ^ 1]) + original[1:], original[:-1]):
                path.write_bytes(damaged)
                with pytest.raises(ValueError, match="imagen"):
                    replay()
            path.write_bytes(original)

import json
import random
from pathlib import Path

import pytest

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Scene
from pokemonailab.visual_corpus import VisualSample


@pytest.fixture
def audit(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from validate_phase2 import coverage_matrix

    return coverage_matrix


@pytest.mark.parametrize("failure", [
    None, "manifest", "config", "config_duplicate", "config_root", "context", "context_denied",
    "glyph_from_test", "glyph_missing",
    "glyph_outside", "glyph_size", "glyph_label",
    "window_width", "window_height", "window_uniform", "window_bands", "window_texture", "battle_intro",
])
def test_coverage_only_never_starts_emulator_or_regressions(audit, tmp_path, monkeypatch, capsys, failure):
    import validate_phase2 as validator

    def unexpected(*args, **kwargs):
        pytest.fail("El recuento debe limitarse a la comprobación de archivos y etiquetas.")

    frame = ScreenFrame(1, 1, 1, bytes(3))
    training = ScreenFrame(1, 160, 144, b"\xff" * (160 * 144 * 3))
    if failure == "window_bands":
        training = ScreenFrame(1, 160, 144, bytes(160 * 120 * 3) + b"\xff" * (160 * 24 * 3))
    if failure == "window_texture":
        training = ScreenFrame(1, 160, 144, (b"\xff" * 3 + bytes(3)) * (80 * 144))

    def read(_, *, manifest_data):
        if failure == "manifest":
            raise PermissionError("Acceso denegado al manifiesto")
        return [
            VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True),
            VisualSample(Scene.MENU, "entrenamiento", "b", "ruta", training, "s2", True),
        ]

    config = tmp_path / "config.json"
    glyph_sha = {"glyph_from_test": frame.sha256, "glyph_missing": "0" * 64}.get(failure, training.sha256)
    box = {"glyph_outside": [156, 0, 8, 8], "glyph_size": [0, 0, 7, 8]}.get(failure, [152, 136, 8, 8])
    spec = {"glyphs": [{"character": "77" if failure == "glyph_label" else "7", "sha256": glyph_sha, "box": box}]}
    if failure in ("window_width", "window_height"):
        size = [15, 16] if failure == "window_width" else [16, 15]
        spec["window"] = {"sha256": training.sha256, "box": [0, 0, *size]}
    if failure in ("window_uniform", "window_bands", "window_texture"):
        spec["window"] = {"sha256": training.sha256, "box": [0, 96, 160, 48]}
    if failure == "battle_intro":
        spec["battle_intro"] = {"sha256": training.sha256, "box": [0, 0, 16, 16]}
    invalid_configs = {
        "config": "{",
        "config_duplicate": '{"annotations": {"sample": {}, "sample": {"exhaustive_entities": true}}}',
        "config_root": "[]",
    }
    config.write_text(invalid_configs.get(failure, json.dumps(spec)), encoding="utf-8")
    if failure == "context":
        directory = tmp_path / "context"
        directory.mkdir()
        frame = ScreenFrame(0, 160, 144, bytes(160 * 144 * 3))
        (directory / "0.rgb").write_bytes(frame.rgb)
        line = json.dumps(dict(sesion="a", secuencia="s1", fotograma=0, archivo="0.rgb", sha256=frame.sha256))
        (directory / "manifest.jsonl").write_text((line + "\n") * 2, encoding="utf-8")
    if failure == "context_denied":
        context_manifest = tmp_path / "context" / "manifest.jsonl"
        original_stat = Path.stat

        def stat(path, *args, **kwargs):
            if path == context_manifest:
                raise PermissionError("Acceso denegado al manifiesto de contexto")
            return original_stat(path, *args, **kwargs)

        monkeypatch.setattr(Path, "stat", stat)
    monkeypatch.setenv("POKEMONAILAB_HOME", str(tmp_path))
    (tmp_path / "manifest.jsonl").touch()
    monkeypatch.setattr(validator.sys, "argv", ["validate_phase2.py", str(tmp_path), str(config), "--coverage-only"])
    monkeypatch.setattr(validator, "read_corpus", read)
    monkeypatch.setattr(validator, "human_isolation", unexpected)
    monkeypatch.setattr(validator, "evaluate", unexpected)
    monkeypatch.setattr(validator.subprocess, "run", unexpected)
    assert validator.main() == int(failure is not None)
    report = json.loads(Path(capsys.readouterr().out.strip()).read_text(encoding="utf-8"))
    assert report["passed"] is False
    assert ("coverage" in report) == (failure is None)
    assert ("evaluation_error" in report) == (failure is not None)
    if failure == "context":
        assert "contexto duplicado" in report["evaluation_error"]
    if failure == "context_denied":
        assert "Acceso denegado al manifiesto de contexto" in report["evaluation_error"]
    if failure == "config_duplicate":
        assert "Clave duplicada" in report["evaluation_error"] and "sample" in report["evaluation_error"]
    if failure == "config_root":
        assert "La configuración debe ser un objeto JSON" in report["evaluation_error"]
    if failure in ("glyph_from_test", "glyph_missing"):
        assert "glyphs[0]" in report["evaluation_error"] and "entrenamiento" in report["evaluation_error"]
    if failure in ("glyph_outside", "glyph_size", "glyph_label"):
        assert "glyphs[0]" in report["evaluation_error"]
    if failure in ("window_width", "window_height"):
        assert "window" in report["evaluation_error"] and "16 × 16" in report["evaluation_error"]
    if failure in ("window_uniform", "window_bands"):
        assert "window" in report["evaluation_error"] and "contraste" in report["evaluation_error"]
    if failure == "window_texture":
        assert "window" in report["evaluation_error"] and "textura" in report["evaluation_error"]
    if failure == "battle_intro":
        assert "battle_intro" in report["evaluation_error"] and "figura y fondo" in report["evaluation_error"]
    assert "human_isolation" not in report and "regression" not in report


@pytest.mark.parametrize(("flag", "error"), [
    ("--freeze", "Declara los corpus consultados"),
    ("--frozen", "freeze.json"),
])
def test_failed_freeze_stops_before_emulation_and_regressions(audit, tmp_path, monkeypatch, capsys, flag, error):
    import validate_phase2 as validator

    def unexpected(*args, **kwargs):
        pytest.fail("La congelación debe completarse antes de iniciar la evaluación.")

    config = tmp_path / "config.json"
    config.write_text('{"definitive": true}', encoding="utf-8")
    freeze = tmp_path / "freeze.json"
    frame = ScreenFrame(1, 1, 1, bytes(3))
    rows = [VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True)]
    monkeypatch.setenv("POKEMONAILAB_HOME", str(tmp_path))
    monkeypatch.setattr(validator.sys, "argv", ["validate_phase2.py", str(tmp_path), str(config), flag, str(freeze)])
    (tmp_path / "manifest.jsonl").touch()
    monkeypatch.setattr(validator, "read_corpus", lambda _, **kwargs: rows)
    monkeypatch.setattr(validator, "evaluate", unexpected)
    monkeypatch.setattr(validator, "human_isolation", unexpected)
    monkeypatch.setattr(validator.subprocess, "run", unexpected)

    assert validator.main() == 1
    report = json.loads(Path(capsys.readouterr().out.strip()).read_text(encoding="utf-8"))
    assert report["passed"] is False
    assert error in report["evaluation_error"]
    assert "human_isolation" not in report and "regression" not in report
    assert not freeze.exists()


@pytest.mark.parametrize(("fault", "diagnostic"), [
    (None, None), ("vram", "VRAM"), ("oam", "OAM"),
    ("button", "pulsación de B"), ("screen", "pantalla inicial"),
    ("restore", "restaurar un checkpoint"),
])
def test_human_isolation_checks_allowed_and_forbidden_operations(audit, tmp_path, monkeypatch, fault, diagnostic):
    import hashlib
    from types import SimpleNamespace

    import validate_phase2 as validator
    from synthetic_rom import write_synthetic_rom

    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    reference = SimpleNamespace(path=rom, sha256=hashlib.sha256(rom.read_bytes()).hexdigest())
    monkeypatch.setattr(validator, "locate_red", lambda *_: reference)
    if fault in ("vram", "oam"):
        permitted_address = {"vram": 0x8000, "oam": 0xFE00}[fault]
        original_read = validator.PyBoyEmulator.read_memory

        def read(emulator, start, length):
            if start == permitted_address:
                return bytes(length)
            return original_read(emulator, start, length)

        monkeypatch.setattr(validator.PyBoyEmulator, "read_memory", read)
    if fault == "button":
        monkeypatch.setattr(validator.PyBoyEmulator, "press", lambda emulator, *_: emulator.capture_screen())
    if fault == "screen":
        monkeypatch.setattr(validator.PyBoyEmulator, "step", lambda *_: ScreenFrame(1, 1, 1, bytes(3)))
    if fault == "restore":
        def validate_before_mode_check(*_):
            raise ValueError("Checkpoint vacío")

        monkeypatch.setattr(validator.PyBoyEmulator, "restore_checkpoint", validate_before_mode_check)
    if diagnostic is None:
        assert validator.human_isolation(tmp_path) is True
    else:
        with pytest.raises(ValueError, match=diagnostic):
            validator.human_isolation(tmp_path)


@pytest.mark.parametrize("scope", ["npc", 1, None, {"npc": True}, ["npc", "desconocida"]])
def test_coverage_rejects_malformed_entity_review_scope(audit, scope):
    frame = ScreenFrame(7, 1, 1, bytes(3))
    row = VisualSample(Scene.MAP, "prueba", "a", "ciudad", frame, "s1", True)
    config = {"annotations": {frame.sha256: {"exhaustive_entities": scope}}}
    with pytest.raises(ValueError, match="exhaustive_entities.*fotograma 7"):
        audit([row], config)


def test_coverage_counts_only_reviewed_and_exhaustive_labels(audit):
    frame = ScreenFrame(1, 1, 1, b"\0\0\0")
    other = ScreenFrame(1, 1, 1, b"\xff\xff\xff")
    corpus = [
        VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True),
        VisualSample(Scene.MENU, "prueba", "b", "ruta", other, "s2", False),
    ]
    config = {"annotations": {
        frame.sha256: {
            "exhaustive_entities": ["opcion_menu", "barra_salud"],
            "entities": [{"entity": "opcion_menu", "box": [0, 0, 1, 1]}],
            "numeric": [{"field": "dinero", "min": 0, "max": 999999, "expected": 5, "box": [0, 0, 1, 1]}],
        },
        other.sha256: {"exhaustive_entities": True},
    }}
    coverage = audit(corpus, config)
    assert coverage["scenes"][Scene.MENU]["reviewed"] == 1
    assert coverage["entities"]["opcion_menu"]["missing_positives"] == 19
    assert coverage["entities"]["barra_salud"]["negative"] == 1
    assert coverage["entities"]["npc"]["negative"] == 0
    assert not coverage["ocr"]["dinero"]["missing"]
    assert coverage["ocr"]["cantidad"]["missing"]
    assert coverage["gaps"]["unreviewed_frames"] == 1
    assert len(coverage["gaps"]["missing_scenes"]) == 4
    assert len(coverage["gaps"]["insufficient_entities"]) == 14
    assert len(coverage["gaps"]["missing_fields"]) == 13


def test_entity_review_separates_scene_review_from_exhaustive_counts(audit):
    from pokemonailab.visual_entities import Entity

    frames = [ScreenFrame(i, 1, 1, bytes([i] * 3)) for i in range(6)]
    rows = [VisualSample(Scene.MAP, "prueba", "a", "ruta", f, "s", i != 4)
            for i, f in enumerate(frames[:5])]
    rows.append(VisualSample(Scene.MAP, "entrenamiento", "b", "casa", frames[5], "t", True))
    scopes = [True, list(Entity), ["npc", "npc"], [], True, True]
    config = {"annotations": {f.sha256: {"exhaustive_entities": scope}
                              for f, scope in zip(frames, scopes, strict=True)}}
    report = audit(rows, config)
    review = report["entity_review"][Scene.MAP]
    assert (review["complete"], review["partial"], review["none"]) == (2, 1, 1)
    assert report["gaps"]["unreviewed_frames"] == 1
    assert review["exhaustive_frames"] == {label: 3 if label == Entity.NPC else 2 for label in Entity}
    assert not any(report["entity_review"][Scene.BATTLE]["exhaustive_frames"].values())
    assert report["entities"][Entity.NPC]["pending_review_frames"] == 2
    assert report["entities"][Entity.NPC]["pending_by_scene_location"] == {Scene.MAP: {"ruta": 2}}
    assert report["entities"][Entity.DOOR]["pending_review_frames"] == 3


def test_positive_and_negative_minimums_cannot_hide_partial_review(audit, monkeypatch):
    from types import SimpleNamespace
    import validate_phase2 as validator
    from pokemonailab.visual_entities import Box, Detection, Entity

    frames = [ScreenFrame(i, 16, 1, bytes([i] * 48)) for i in range(22)]
    rows = [VisualSample(Scene.MAP, "prueba", "a", "ciudad" if i < 21 else "sin-localizar",
                         frame, f"s{i // 10}", True) for i, frame in enumerate(frames)]
    hits = [Detection(label, Box(x, 0, 1, 1), 1.0) for x, label in enumerate(Entity)]
    annotations = {
        frame.sha256: {
            "exhaustive_entities": True,
            "entities": [{"entity": label, "box": [x, 0, 1, 1]} for x, label in enumerate(Entity)]
                        if i < 20 else [],
        }
        for i, frame in enumerate(frames)
    }
    config = {"annotations": annotations}
    reader = SimpleNamespace(
        model=SimpleNamespace(reset=lambda: None, max_gap=32),
        observe=lambda frame: SimpleNamespace(entities=hits if frame.frame_number < 20 else [],
                                              scene=SimpleNamespace(scene=Scene.MAP)),
    )
    monkeypatch.setattr(validator, "build_reader", lambda *_: reader)
    complete = validator.evaluate(rows, config)
    assert all(m["passed"] for m in complete["entities"].values())
    for omitted in Entity:
        annotations[frames[-1].sha256]["exhaustive_entities"] = [s for s in Entity if s != omitted]
        coverage = audit(rows, config)
        result = validator.evaluate(rows, config)
        metric = result["entities"][omitted]
        assert metric["tp"] == 20 and metric["negative_frames"] == 1 and metric["positive_sequences"] == 2
        assert metric["precision"] == metric["recall"] == 1
        assert result["unscored_entities"][omitted]["detections"] == 0
        assert [s for s, m in result["entities"].items() if not m["passed"]] == [omitted]
        assert coverage["gaps"]["insufficient_entities"] == []
        assert coverage["gaps"]["incomplete_entity_review"] == [omitted]
        assert metric["pending_review_frames"] == coverage["entities"][omitted]["pending_review_frames"] == 1
        assert coverage["entities"][omitted]["pending_by_scene_location"] == {Scene.MAP: {"sin-localizar": 1}}


def test_ocr_failures_identify_frame_and_region(audit, monkeypatch):
    from types import SimpleNamespace
    import validate_phase2 as validator
    from pokemonailab.visual_entities import Box

    frame = ScreenFrame(7, 24, 16, bytes(24 * 16 * 3))
    row = VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True)
    labels = [dict(field="pp", expected=8, min=0, max=99, box=[x, 0, 8, 8]) for x in (0, 8, 16)]
    texts = [dict(field="dialogo", expected="A", box=[x, 8, 8, 8]) for x in (0, 8, 16)]
    state = SimpleNamespace(entities=[], scene=SimpleNamespace(scene=Scene.MENU),
                            located_text=[SimpleNamespace(name="dialogo", box=Box(0, 8, 8, 8), value="A"),
                                          SimpleNamespace(name="dialogo", box=Box(16, 8, 8, 8), value="B")],
                            numeric=[SimpleNamespace(name="pp", box=Box(0, 0, 8, 8), value=8),
                                     SimpleNamespace(name="pp", box=Box(16, 0, 8, 8), value=9)])
    reader = SimpleNamespace(model=SimpleNamespace(reset=lambda: None, max_gap=32), observe=lambda _: state)
    monkeypatch.setattr(validator, "build_reader", lambda *_: reader)
    report = validator.evaluate([row], {"annotations": {frame.sha256: {"numeric": labels, "text": texts}}})["ocr"]
    assert report["numeric_accuracy"] == 1 / 3
    assert report["numeric_abstentions"] == report["numeric_incorrect"] == 1
    assert report["numeric_failures"] == [
        {"session": "a", "sequence": "s1", "frame": 7, "field": "pp", "box": [8, 0, 8, 8],
         "reason": "abstention", "localization": "low_overlap"},
        {"session": "a", "sequence": "s1", "frame": 7, "field": "pp", "box": [16, 0, 8, 8],
         "reason": "incorrect", "localization": "matched"},
    ]
    assert report["character_error_rate"] == report["word_error_rate"] == 2 / 3
    assert report["text_failures"] == [
        {"session": "a", "sequence": "s1", "frame": 7, "field": "dialogo", "box": [8, 8, 8, 8],
         "reason": "abstention", "localization": "low_overlap"},
        {"session": "a", "sequence": "s1", "frame": 7, "field": "dialogo", "box": [16, 8, 8, 8],
         "reason": "incorrect", "localization": "matched"},
    ]


def test_ocr_evaluation_does_not_reuse_one_reading_for_two_boxes(audit, monkeypatch):
    from types import SimpleNamespace
    import validate_phase2 as validator
    from pokemonailab.visual_entities import Box

    frame = ScreenFrame(1, 16, 8, bytes(16 * 8 * 3))
    row = VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True)
    state = SimpleNamespace(entities=[], scene=SimpleNamespace(scene=Scene.MENU),
                            numeric=[SimpleNamespace(name="pp", box=Box(0, 0, 16, 8), value=8)])
    reader = SimpleNamespace(model=SimpleNamespace(reset=lambda: None, max_gap=32), observe=lambda _: state)
    monkeypatch.setattr(validator, "build_reader", lambda *_: reader)
    labels = [dict(field="pp", expected=8, min=0, max=99, box=[0, 0, width, 8]) for width in (8, 16)]
    for ordering in (labels, labels[::-1]):
        ocr = validator.evaluate([row], {"annotations": {frame.sha256: {"numeric": ordering}}})["ocr"]
        assert ocr["numeric_accuracy"] == .5
        assert ocr["numeric_failures"] == [
            {"session": "a", "sequence": "s1", "frame": 1, "field": "pp", "box": [0, 0, 8, 8],
             "reason": "abstention", "localization": "contested_reading"},
        ]
    labels[1]["box"] = [8, 0, 8, 8]
    ocr = validator.evaluate([row], {"annotations": {frame.sha256: {"numeric": labels}}})["ocr"]
    assert ocr["numeric_accuracy"] == 0
    assert [failure["localization"] for failure in ocr["numeric_failures"]] == ["contested_reading"] * 2


def test_repeated_ocr_annotation_keeps_its_box_in_matching(audit, monkeypatch):
    from types import SimpleNamespace
    import validate_phase2 as validator
    from pokemonailab.visual_entities import Box

    frames = [ScreenFrame(i, 16, 8, bytes([i]) * (16 * 8 * 3)) for i in (0, 1)]
    rows = [VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True) for frame in frames]
    reading = SimpleNamespace(name="pp", box=Box(0, 0, 16, 8), value=8)
    state = SimpleNamespace(entities=[], scene=SimpleNamespace(scene=Scene.MENU), numeric=[reading])
    reader = SimpleNamespace(model=SimpleNamespace(reset=lambda: None, max_gap=32), observe=lambda _: state)
    monkeypatch.setattr(validator, "build_reader", lambda *_: reader)
    repeated = dict(field="pp", expected=8, min=0, max=99, box=[0, 0, 16, 8])
    new = dict(repeated, box=[0, 0, 8, 8])
    for ordering in ([repeated, new], [new, repeated], [repeated, repeated, new]):
        config = {"annotations": {
            frames[0].sha256: {"numeric": [repeated]},
            frames[1].sha256: {"numeric": ordering},
        }}
        ocr = validator.evaluate(rows, config)["ocr"]
        assert ocr["numeric_fields"] == 2
        assert ocr["numeric_accuracy"] == .5
        assert [failure["localization"] for failure in ocr["numeric_failures"]] == ["contested_reading"]


def test_ocr_localization_distinguishes_absence_tie_and_empty_reading(audit):
    from types import SimpleNamespace
    from pokemonailab.visual_entities import Box
    from validate_phase2 import localized_reading

    item = {"field": "pp", "box": [0, 0, 8, 8]}
    left = SimpleNamespace(name="pp", box=Box(0, 0, 4, 8), value=None)
    right = SimpleNamespace(name="pp", box=Box(4, 0, 4, 8), value=5)
    assert localized_reading([], item, None) == (None, "no_field")
    assert localized_reading([left, right], item, None) == (None, "tied_overlap")
    assert localized_reading([left], item, None) == (None, "matched")


def test_unscored_predictions_are_not_false_positives(audit, monkeypatch):
    from types import SimpleNamespace
    import validate_phase2 as validator
    from pokemonailab.visual_entities import Box, Detection, Entity

    frames = [ScreenFrame(i, 2, 1, bytes([i] * 6)) for i in range(4)]
    rows = [VisualSample(scene, "prueba", "a", "ruta", frames[i], "s", i != 3)
            for i, scene in enumerate((Scene.MAP, Scene.DIALOGUE, Scene.MAP, Scene.MENU))]
    config = {"annotations": {frames[0].sha256: {"exhaustive_entities": ["npc"]},
                              frames[1].sha256: {"exhaustive_entities": ["objeto"]},
                              frames[3].sha256: {"exhaustive_entities": True}}}
    hits = [Detection(Entity.NPC, Box(x, 0, 1, 1), 1.0) for x in range(2)]
    state = SimpleNamespace(entities=hits, scene=SimpleNamespace(scene=Scene.MAP))
    reader = SimpleNamespace(model=SimpleNamespace(reset=lambda: None, max_gap=32), observe=lambda _: state)
    monkeypatch.setattr(validator, "build_reader", lambda *_: reader)
    result = validator.evaluate(rows, config)
    assert result["entities"]["npc"]["fp"] == 2
    assert result["entities"]["npc"]["negative_frames"] == 1
    outside = result["unscored_entities"]["npc"]
    assert (outside["detections"], outside["frames"]) == (6, 3)
    assert outside["frames_by_scene"] == {scene: int(scene in (Scene.MAP, Scene.DIALOGUE, Scene.MENU))
                                          for scene in Scene}
    assert result["unscored_entities"]["objeto"]["detections"] == 0


def test_scene_diversity_checks_locations_across_scenes_in_the_same_session(audit):
    rows = [
        VisualSample(scene, split, session, location, ScreenFrame(i, 1, 1, bytes([i] * 3)), sequence)
        for i, (scene, split, session, location, sequence) in enumerate([
            (Scene.MAP, "prueba", "a", "ruta", "s"),
            (Scene.MAP, "prueba", "a", "ruta", "s"),
            (Scene.MAP, "prueba", "b", "ruta", "s"),
            (Scene.MAP, "prueba", "b", "ruta", None),
            (Scene.DIALOGUE, "prueba", "a", "sin-localizar", "s"),
            (Scene.MAP, "entrenamiento", "c", "casa", "otra"),
        ])
    ]
    report = audit(rows, {})
    assert report["scenes"][Scene.MAP]["frames"] == 4
    diversity = report["scene_diversity"]
    assert diversity[Scene.MAP] == {
        "sequences": 2, "max_frames_per_sequence": 2,
        "fully_located_sequences": 1, "frames_in_fully_located_sequences": 1,
    }
    assert diversity[Scene.DIALOGUE]["fully_located_sequences"] == 0
    assert not any(diversity[Scene.MENU].values())


def test_unknown_location_contributes_examples_without_inflating_diversity(audit):
    rows = [
        VisualSample(Scene.MAP, "prueba", f"s{i}", location, ScreenFrame(i, 1, 1, bytes([i] * 3)), "a", True)
        for i, location in enumerate(("bosque", "sin-localizar"))
    ]
    annotations = {
        row.frame.sha256: {
            "exhaustive_entities": ["camino"],
            "entities": [{"entity": "camino", "box": [0, 0, 1, 1]}],
        }
        for row in rows
    }
    report = audit(rows, {"annotations": annotations})
    assert report["scenes"][Scene.MAP] == {
        "locations": ["bosque"], "frames": 2, "reviewed": 2, "frames_without_location": 1,
    }
    assert report["gaps"]["scenes_only_without_location"] == []
    assert report["gaps"]["frames_without_location"] == 1
    assert report["gaps"]["missing_corpus_frames"] == 498
    assert report["gaps"]["missing_test_locations"] == 1
    assert report["entities"]["camino"]["sequences"] == 2
    assert report["entity_diversity"]["camino"]["positive_frames"] == 2
    assert report["entity_diversity"]["camino"]["positive_locations"] == 1
    training = VisualSample(Scene.MAP, "entrenamiento", "s2", "pueblo", ScreenFrame(2, 1, 1, bytes(3)))
    gaps = audit([*rows, training], {})["gaps"]
    assert gaps["missing_corpus_frames"] == 497
    assert gaps["missing_test_locations"] == 1
    test = VisualSample(Scene.DIALOGUE, "prueba", "s3", "cueva", ScreenFrame(3, 1, 1, bytes(3)))
    transition = VisualSample(Scene.TRANSITION, "prueba", "s4", "sin-localizar", ScreenFrame(4, 1, 1, bytes(3)))
    gaps = audit([*rows, training, test, transition], {})["gaps"]
    assert gaps["missing_test_locations"] == 0
    assert gaps["scenes_only_without_location"] == [Scene.TRANSITION]


def test_entity_diversity_counts_reviewed_crops_and_groups_by_session_and_sequence(audit):
    frames = [ScreenFrame(i, 3, 1, bytes([10] * 6 + [i] * 3)) for i in range(7)]
    rows = [
        VisualSample(Scene.MAP, "prueba", "a", "ruta", frames[0], "s", True),
        VisualSample(Scene.MAP, "prueba", "a", "ruta", frames[1], "s", True),
        VisualSample(Scene.MAP, "prueba", "b", "ruta", frames[2], "s", True),
        VisualSample(Scene.MAP, "prueba", "b", "pueblo", frames[3], None, True),
        VisualSample(Scene.MAP, "prueba", "a", "bosque", frames[4], "s", False),
        VisualSample(Scene.MAP, "prueba", "a", "bosque", frames[5], "s", True),
        VisualSample(Scene.MAP, "entrenamiento", "a", "bosque", frames[6], "s", True),
    ]
    # Las dos primeras posiciones tienen la misma luminancia en todos los fotogramas.
    positions = [[0, 1], [1], [1], [2], [2], [2], [2]]
    annotations = {
        f.sha256: {
            "exhaustive_entities": ["npc"] if i == 5 else ["objeto"],
            "entities": [{"entity": "objeto", "box": [x, 0, 1, 1]} for x in positions[i]],
        }
        for i, f in enumerate(frames)
    }
    report = audit(rows, {"annotations": annotations})
    assert report["entities"]["objeto"]["positive"] == 5
    diversity = report["entity_diversity"]
    assert len(diversity) == 14
    assert diversity["objeto"] == {
        "positive_frames": 4, "positive_locations": 2,
        "max_positives_per_sequence": 3, "distinct_crops": 2,
        "distinct_positions": 3, "max_positives_per_position": 3,
        "distinct_layouts": 3, "max_frames_per_layout": 2,
    }
    assert not any(diversity["npc"].values())


def test_terrain_layouts_ignore_box_order_and_pixels_but_include_size(audit):
    rows = []
    annotations = {}
    left, right = [0, 0, 1, 1], [1, 0, 1, 1]
    for i, boxes in enumerate([[left, right], [right, left], [left, [1, 0, 2, 1]], []]):
        frame = ScreenFrame(i, 3, 1, bytes([i] * 9))
        rows.append(VisualSample(Scene.MAP, "prueba", "a", "ruta", frame, "s", True))
        annotations[frame.sha256] = {
            "exhaustive_entities": ["camino"],
            "entities": [{"entity": "camino", "box": box} for box in boxes],
        }
    report = audit(rows, {"annotations": annotations})
    paths = report["entity_diversity"]["camino"]
    assert paths["distinct_layouts"] == 2
    assert paths["max_frames_per_layout"] == 2
    assert paths["positive_frames"] == 3
    assert report["entities"]["camino"]["negative"] == 1


def test_player_position_counts_vertical_motion_independently_of_crop_size(audit):
    rows = []
    annotations = {}
    for i, (y, width) in enumerate([(2, 1), (2, 2), (1, 1), (0, 1)]):
        frame = ScreenFrame(i, 2, 3, bytes([i] * 18))
        rows.append(VisualSample(Scene.MAP, "prueba", "a", "ruta", frame, "s", i != 3))
        annotations[frame.sha256] = {
            "exhaustive_entities": ["personaje"],
            "entities": [{"entity": "personaje", "box": [0, y, width, 1]}],
        }
    report = audit(rows, {"annotations": annotations})
    player = report["entity_diversity"]["personaje"]
    assert player["distinct_crops"] == 3
    assert player["distinct_positions"] == 2
    assert player["max_positives_per_position"] == 2


def test_coverage_requires_two_positive_sequences_and_a_reviewed_negative_per_entity(audit):
    from pokemonailab.visual_entities import Entity

    frames = [ScreenFrame(i, 16, 16, bytes([i]) * (16 * 16 * 3)) for i in range(21)]
    corpus = [
        VisualSample(Scene.MAP, "prueba", "a", "ciudad", frame, f"s{i // 10}", True)
        for i, frame in enumerate(frames)
    ]
    annotations = {
        frame.sha256: {
            "exhaustive_entities": True,
            "entities": [{"entity": label, "box": [x, 0, 1, 1]} for x, label in enumerate(Entity)]
                        if i < 20 else [],
        }
        for i, frame in enumerate(frames)
    }
    config = {"annotations": annotations}
    complete = audit(corpus, config)
    assert len(complete["entities"]) == 14
    assert complete["gaps"]["insufficient_entities"] == []
    assert len(audit(corpus[:-1], config)["gaps"]["insufficient_entities"]) == 14
    assert len(audit(corpus[1:], config)["gaps"]["insufficient_entities"]) == 14
    annotations[frames[-1].sha256]["exhaustive_entities"] = [s for s in Entity if s != Entity.DOOR]
    assert audit(corpus, config)["gaps"]["insufficient_entities"] == [Entity.DOOR]
    same = [VisualSample(r.scene, r.split, r.session, r.location, r.frame, "s1", True) for r in corpus]
    assert len(audit(same, config)["gaps"]["insufficient_entities"]) == 14


def test_duplicate_box_cannot_supply_twentieth_positive(audit):
    from pokemonailab.visual_entities import Entity

    frames = [ScreenFrame(i, 10, 1, bytes([i]) * 30) for i in range(3)]
    rows = [VisualSample(Scene.MAP, "prueba", "a", "ruta", f, f"s{i}", True)
            for i, f in enumerate(frames)]
    for label in Entity:
        annotations = {
            frame.sha256: {
                "exhaustive_entities": True,
                "entities": [{"entity": label, "box": [x, 0, 1, 1]} for x in range(count)],
            }
            for frame, count in zip(frames, (10, 9, 0))
        }
        config = {"annotations": annotations}
        counts = audit(rows, config)["entities"][label]
        assert counts["missing_positives"] == 1 and counts["sequences"] == 2 and counts["negative"] == 1
        boxes = annotations[frames[1].sha256]["entities"]
        boxes.append(dict(boxes[0]))
        with pytest.raises(ValueError, match=f"duplicada de {label} en {frames[1].sha256}, índice 9"):
            audit(rows, config)


@pytest.mark.parametrize("box", [
    None, [0, 0, 1], [0, 0, True, 1], [0, 0.5, 1, 1], [-1, 0, 1, 1], [0, -1, 1, 1],
    [0, 0, 0, 1], [0, 0, 1, -1], [1, 0, 2, 1], [0, 1, 1, 2],
])
def test_invalid_entity_box_does_not_count_as_evidence(audit, box):
    frame = ScreenFrame(0, 2, 2, bytes(12))
    rows = [VisualSample(Scene.MAP, "prueba", "a", "ruta", frame, "s1", True)]
    spec = {"exhaustive_entities": ["npc"], "entities": [{"entity": "npc", "box": box}]}
    with pytest.raises(ValueError, match="Caja .* de npc"):
        audit(rows, {"annotations": {frame.sha256: spec}})


def test_coverage_and_evaluation_share_exhaustive_boxes(audit):
    from validate_phase2 import evaluate

    reference = ScreenFrame(0, 160, 144, bytes(160 * 144 * 3))
    frame = ScreenFrame(1, 160, 144, bytes([255]) * (160 * 144 * 3))
    rows = [VisualSample(Scene.MAP, "entrenamiento", "a", "ruta", reference),
            VisualSample(Scene.MAP, "prueba", "b", "casa", frame, "s1", True)]
    box = [144, 128, 16, 16]
    spec = {
        "exhaustive_entities": ["objeto", "elemento_interactivo"],
        "entities": [{"entity": label, "box": box} for label in ("objeto", "elemento_interactivo", "npc", "npc")],
    }
    config = {"window": {"sha256": reference.sha256, "box": [0, 96, 160, 48]},
              "annotations": {frame.sha256: spec}}
    counts = audit(rows, config)["entities"]
    metrics = evaluate(rows, config)["entities"]
    for label, total in (("objeto", 1), ("elemento_interactivo", 1), ("npc", 0)):
        assert counts[label]["positive"] == metrics[label]["tp"] + metrics[label]["fn"] == total
    spec["entities"].append(dict(spec["entities"][0]))
    for check in (audit, evaluate):
        with pytest.raises(ValueError, match="duplicada de objeto"):
            check(rows, config)


def test_item_mask_coverage_distinguishes_background_and_unseen_patterns(audit):
    def frame(number, pixels):
        return ScreenFrame(number, 3, 1, bytes(value for value in pixels for _ in range(3)))

    reference = frame(0, [10, 20, 0])
    rows = [VisualSample(Scene.MAP, "entrenamiento", "a", "bosque", reference)]
    template = {"entity": "objeto", "sha256": reference.sha256, "box": [0, 0, 2, 1]}
    config = {"templates": [dict(template, mask=m) for m in ("0100", "ff00", "0001")],
              "annotations": {}}
    for i, pixels in enumerate(([10, 20, 1], [10, 20, 2], [10, 30, 3], [40, 20, 4],
                                [50, 60, 5], [70, 80, 6], [90, 90, 7], [99, 99, 8]), 1):
        sample = frame(i, pixels)
        rows.append(VisualSample(Scene.MAP, "prueba", "b", "casa", sample, "s1", i != 7))
        config["annotations"][sample.sha256] = {
            "exhaustive_entities": ["objeto"] if i != 8 else ["npc"],
            "entities": [{"entity": "objeto", "box": [0, 0, 1 if i == 6 else 2, 1]}],
        }
    item = audit(rows, config)["entities"]["objeto"]
    assert item["positive"] == 6 and item["passed"] is None
    result = item["mask_coverage"]
    assert result["represented_boxes"] == 4
    assert result["unrepresented_boxes"] == 1
    assert result["incompatible_boxes"] == 1
    assert [m["template_indices"] for m in result["masks"]] == [[0, 1], [2]]
    for mask in result["masks"]:
        assert mask["pixels"] == 1 and mask["training_patterns"] == 1
        assert mask["distinct_crops"] == 4 and mask["distinct_patterns"] == 3
        assert mask["unseen_patterns"] == 2
    json.dumps(result)

    # Una segunda apariencia calibrada con la misma máscara cubre el caso pendiente.
    variant = frame(9, [50, 90, 0])
    rows.append(VisualSample(Scene.MAP, "entrenamiento", "a", "bosque", variant))
    config["templates"].append(dict(template, mask="0100", sha256=variant.sha256))
    updated = audit(rows, config)["entities"]["objeto"]["mask_coverage"]
    assert updated["represented_boxes"] == 5 and not updated["unrepresented_boxes"]
    assert updated["masks"][0]["training_patterns"] == 2


def test_item_mask_coverage_requires_training_and_a_valid_mask(audit):
    frame = ScreenFrame(0, 1, 1, bytes(3))
    template = {"entity": "objeto", "sha256": frame.sha256, "box": [0, 0, 1, 1], "mask": "01"}
    config = {"templates": [template]}
    with pytest.raises(ValueError, match="entrenamiento"):
        audit([VisualSample(Scene.MAP, "prueba", "a", "casa", frame)], config)
    rows = [VisualSample(Scene.MAP, "entrenamiento", "a", "casa", frame)]
    for mask in ("00", "0101"):
        template["mask"] = mask
        with pytest.raises(ValueError, match="Máscara de objeto"):
            audit(rows, config)
    del template["mask"]
    assert audit(rows, config)["entities"]["objeto"]["mask_coverage"] is None


@pytest.mark.parametrize("coordinate", range(4))
def test_window_reference_must_recover_its_training_box(audit, coordinate):
    from validate_phase2 import check_training_references
    from pokemonailab.visual_entities import Box
    from pokemonailab.visual_windows import WindowGeometry

    pixels = bytearray(b"\xff" * (160 * 144 * 3))
    for i, (x, y) in enumerate(((8, 8), (32, 8), (8, 24), (32, 24))):
        offset = ((y + 3) * 160 + x + 2) * 3
        pixels[offset:offset + 3 * (i + 1)] = bytes(3 * (i + 1))
    frame = ScreenFrame(1, 160, 144, bytes(pixels))
    rows = [VisualSample(Scene.MENU, "entrenamiento", "a", "casa", frame)]
    coords = [8, 8, 32, 24]
    config = {"window": {"sha256": frame.sha256, "box": coords}}
    check_training_references(config, rows)
    coords[coordinate] += 1
    box = Box(*coords)
    geometry = WindowGeometry(frame, box)
    assert geometry.usable and box not in geometry.locate(frame)
    with pytest.raises(ValueError, match="window.*localizar"):
        check_training_references(config, rows)


@pytest.mark.parametrize("config", [{}, {"window": None}])
def test_missing_window_reference_is_reported_in_coverage_and_evaluation(audit, config):
    from validate_phase2 import build_reader

    frame = ScreenFrame(0, 1, 1, bytes(3))
    rows = [VisualSample(Scene.MAP, "prueba", "a", "casa", frame)]
    assert audit(rows, config)["gaps"]["missing_window_reference"] is True
    with pytest.raises(ValueError, match="referencia `window`.*entrenamiento"):
        build_reader(config, {})


def test_item_variant_at_odd_position_needs_its_own_reference(audit):
    from validate_phase2 import build_reader
    from pokemonailab.visual_entities import Box

    def example(number, x, y, background, center):
        pixels = bytearray([background] * (160 * 144))
        for dx, dy in ((1, 0), (0, 1), (2, 1), (1, 2)):
            pixels[(y+dy)*160 + x+dx] = 0
        pixels[(y+1)*160 + x+1] = center
        return ScreenFrame(number, 160, 144, bytes(value for value in pixels for _ in range(3)))

    first = example(1, 8, 8, 255, 85)
    second = example(2, 8, 8, 255, 153)
    samples = [example(3, 31, 45, 205, 85), example(4, 31, 45, 225, 153)]
    rows = [VisualSample(Scene.MAP, "entrenamiento", "a", "bosque", f) for f in (first, second)]
    rows += [VisualSample(Scene.MAP, "prueba", "b", "casa", f, "s1", True) for f in samples]
    template = {"entity": "objeto", "box": [8, 8, 3, 3], "mask": "000100010101000100"}
    config = {
        "window": {"sha256": first.sha256, "box": [0, 96, 160, 48]},
        "templates": [],
        "annotations": {f.sha256: {
            "exhaustive_entities": ["objeto"],
            "entities": [{"entity": "objeto", "box": [31, 45, 3, 3]}],
        } for f in samples},
    }
    for expected, reference in enumerate((first, second), 1):
        config["templates"].append(dict(template, sha256=reference.sha256))
        item = audit(rows, config)["entities"]["objeto"]
        counts = item["mask_coverage"]
        assert counts["represented_boxes"] == expected
        assert counts["masks"][0]["unseen_patterns"] == 2 - expected
        reader = build_reader(config, {f.sha256: f for f in (first, second)})
        hits = [[hit.box for hit in reader.entities.observe(f)] for f in samples]
        assert hits == [[Box(31, 45, 3, 3)]] * expected + [[]] * (2 - expected)
        assert item["missing_positives"] == 18 and item["missing_sequences"] == 1
        assert item["needs_negative"] and item["passed"] is None


def test_coverage_rejects_text_passed_off_as_numeric_field(audit):
    frame = ScreenFrame(1, 1, 1, b"\0\0\0")
    row = VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True)
    config = {"annotations": {frame.sha256: {"text": [{"field": "dinero", "expected": "7"}]}}}
    with pytest.raises(ValueError, match="Campo OCR"):
        audit([row], config)


def test_ocr_repeated_field_does_not_inflate_coverage(audit):
    a = ScreenFrame(1, 8, 8, bytes(8 * 8 * 3))
    b = ScreenFrame(2, 8, 8, b"\xff" * (8 * 8 * 3))
    frames = [VisualSample(Scene.MENU, "prueba", "a", "ciudad", f, "s1", True) for f in (a, b)]
    field = {"field": "nivel", "min": 1, "max": 100, "expected": 6, "box": [0, 0, 8, 8]}
    config = {"annotations": {f.sha256: {"numeric": [field]} for f in (a, b)}}
    assert audit(frames, config)["ocr"]["nivel"]["samples"] == 1


@pytest.mark.parametrize("change", [{"expected": True}, {"min": 2}])
def test_ocr_checks_invalid_annotations_before_deduplicating(audit, change):
    a = ScreenFrame(1, 8, 8, bytes(8 * 8 * 3))
    b = ScreenFrame(2, 8, 8, b"\xff" * (8 * 8 * 3))
    rows = [VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True) for frame in (a, b)]
    field = {"field": "nivel", "min": 1, "max": 100, "expected": 1, "box": [0, 0, 8, 8]}
    config = {"annotations": {
        a.sha256: {"numeric": [field]},
        b.sha256: {"numeric": [field | change]},
    }}
    for ordering in (rows, rows[::-1]):
        with pytest.raises(ValueError, match="Valor de referencia inválido"):
            audit(ordering, config)


@pytest.mark.parametrize(("change", "error"), [
    ({"expected": 8, "instance": "alternativa"}, "Valores OCR contradictorios"),
    ({"instance": "alternativa"}, "Instancias OCR contradictorias"),
])
def test_ocr_rejects_conflicting_annotations_for_one_field_and_box(audit, change, error):
    a = ScreenFrame(1, 16, 8, bytes(16 * 8 * 3))
    b = ScreenFrame(2, 16, 8, b"\xff" * (16 * 8 * 3))
    rows = [VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True) for frame in (a, b)]
    field = {"field": "nivel", "min": 1, "max": 100, "expected": 7, "box": [0, 0, 8, 8]}
    other = field | {"expected": 8}
    annotations = {a.sha256: {"numeric": [field, field]}, b.sha256: {"numeric": [other]}}
    assert audit(rows, {"annotations": annotations})["ocr"]["nivel"]["samples"] == 2
    annotations[a.sha256]["numeric"][1] = field | change
    with pytest.raises(ValueError, match=f"{error}.*nivel.*fotograma 1"):
        audit(rows, {"annotations": annotations})


@pytest.mark.parametrize("box", [[True, 0, 8, 8], [0, 0, 0, 8], [9, 0, 8, 8], [0, 0, 8]])
def test_ocr_coverage_rejects_malformed_or_outside_boxes(audit, box):
    frame = ScreenFrame(1, 16, 8, bytes(16 * 8 * 3))
    row = VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True)
    spec = {"field": "nivel", "min": 1, "max": 100, "expected": 7, "box": box}
    config = {"annotations": {frame.sha256: {"numeric": [spec]}}}
    with pytest.raises(ValueError, match="Caja OCR.*nivel.*fotograma 1"):
        audit([row], config)


@pytest.mark.parametrize(("kind", "spec"), [
    ("numeric", {"field": "nivel", "min": 1, "max": 100, "expected": 7}),
    ("text", {"field": "dialogo", "expected": "7"}),
])
def test_ocr_coverage_rejects_missing_boxes(audit, kind, spec):
    frame = ScreenFrame(1, 16, 8, bytes(16 * 8 * 3))
    row = VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True)
    config = {"annotations": {frame.sha256: {kind: [spec]}}}
    with pytest.raises(ValueError, match=f"Caja OCR.*{spec['field']}.*fotograma 1"):
        audit([row], config)


@pytest.mark.parametrize(("minimum", "maximum"), [(True, 100), (0, 7.5), (8, 6), (0, "100"), (None, 100)])
def test_ocr_coverage_rejects_invalid_numeric_ranges(audit, minimum, maximum):
    frame = ScreenFrame(1, 16, 8, bytes(16 * 8 * 3))
    row = VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True)
    spec = {"field": "nivel", "max": maximum, "expected": 7, "box": [0, 0, 8, 8]}
    if minimum is not None:
        spec["min"] = minimum
    with pytest.raises(ValueError, match="Intervalo OCR.*nivel.*fotograma 1"):
        audit([row], {"annotations": {frame.sha256: {"numeric": [spec]}}})


def test_ocr_instance_can_move_between_frames_but_has_one_box_per_frame(audit):
    a = ScreenFrame(1, 16, 8, bytes(16 * 8 * 3))
    b = ScreenFrame(2, 16, 8, b"\xff" * (16 * 8 * 3))
    rows = [VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True) for frame in (a, b)]
    first = {"field": "pp", "min": 0, "max": 99, "expected": 7, "box": [0, 0, 8, 8], "instance": "actual"}
    moved = first | {"box": [8, 0, 8, 8]}
    annotations = {a.sha256: {"numeric": [first]}, b.sha256: {"numeric": [moved]}}
    assert audit(rows, {"annotations": annotations})["ocr"]["pp"]["samples"] == 1
    annotations[a.sha256]["numeric"].append(moved)
    with pytest.raises(ValueError, match="Instancia OCR.*varias cajas.*pp.*fotograma 1"):
        audit(rows, {"annotations": annotations})


def test_equal_current_and_maximum_pp_are_separate_but_repeated_frames_are_not(audit):
    from validate_phase2 import localized_value
    from pokemonailab.visual_entities import Box
    from pokemonailab.visual_state import NumericObservation

    frames = [ScreenFrame(i, 160, 144, bytes([i]) * (160 * 144 * 3)) for i in range(2)]
    rows = [VisualSample(Scene.BATTLE, "prueba", "a", "ruta", f, "s1", True) for f in frames]
    fields = [{"field": "pp", "box": [x, 88, 16, 8], "expected": 35, "min": 0, "max": 99}
              for x in (40, 64)]
    config = {"annotations": {f.sha256: {"numeric": fields} for f in frames}}
    assert audit(rows, config)["ocr"]["pp"]["samples"] == 2
    readings = [NumericObservation("pp", Box(64, 88, 16, 8), 35)]
    assert [localized_value(readings, field, None) for field in fields] == [None, 35]


def glyph_sample(characters, patterns):
    pixels = bytearray(b"\xff" * (8 * 8 * len(patterns) * 3))
    for cell, pattern in enumerate(patterns):
        if pattern is not None:
            x = (cell * 8 + pattern) * 3
            pixels[x:x + 3] = bytes(3)
    frame = ScreenFrame(0, 8 * len(patterns), 8, bytes(pixels))
    row = VisualSample(Scene.MENU, "entrenamiento", "calibracion", "casa", frame, "g1", True)
    specs = [{"character": c, "sha256": frame.sha256, "box": [i * 8, 0, 8, 8]}
             for i, c in enumerate(characters)]
    return row, specs


def test_coverage_reports_missing_glyphs_without_counting_duplicates_or_unreviewed_frames(audit):
    frames = [ScreenFrame(i, 32, 24, bytes([i]) * (32 * 24 * 3)) for i in range(3)]
    rows = [VisualSample(Scene.MENU, "prueba", "a", "ciudad", f, "s1", i < 2)
            for i, f in enumerate(frames)]
    glyph_row, glyphs = glyph_sample("Ao1Áó2", range(6))
    rows.append(glyph_row)
    config = {
        "glyphs": glyphs[:3],
        "annotations": {
            f.sha256: {
                "text": [{"field": "dialogo", "box": [0, 0, 24, 16],
                          "expected": "A Á\nóó" if i < 2 else "ñ"}],
                "numeric": [{"field": "nivel", "box": [0, 16, 16, 8], "expected": 12, "min": 1, "max": 100}],
            }
            for i, f in enumerate(frames)
        },
    }
    report = audit(rows, config)
    assert report["gaps"]["fields_missing_glyphs"] == ["dialogo", "nivel"]
    assert report["ocr"]["dialogo"]["missing_glyphs"] == ["Á", "ó"]
    assert report["ocr"]["dialogo"]["samples_missing_glyphs"] == 1
    assert report["ocr"]["nivel"]["missing_glyphs"] == ["2"]
    assert report["ocr"]["nivel"]["samples_missing_glyphs"] == 1
    assert report["ocr"]["nivel"]["glyph_support"] == {
        digit: {"occurrences": 1, "samples": 1, "sequences": 1} for digit in "12"
    }
    assert set(report["ocr"]["dialogo"]["glyph_support"]) == {"A", "Á", "ó"}
    assert report["ocr"]["dinero"]["missing_glyphs"] == []
    assert report["ocr"]["dinero"]["glyph_support"] == {}
    assert report["ocr"]["dinero"]["missing"]
    config["glyphs"].extend(glyphs[3:])
    complete = audit(rows, config)
    assert not complete["gaps"]["fields_missing_glyphs"]
    assert complete["ocr"]["dialogo"]["samples"] == 1
    assert complete["ocr"]["dialogo"]["samples_missing_glyphs"] == 0
    assert complete["ocr"]["dialogo"]["glyph_support"] == report["ocr"]["dialogo"]["glyph_support"]
    json.dumps(complete)


def test_ocr_coverage_counts_only_unambiguous_exact_references(audit):
    glyph_row, glyphs = glyph_sample("A1718", [None, 0, 0, 1, 2])
    frame = ScreenFrame(1, 32, 24, bytes(32 * 24 * 3))
    test = VisualSample(Scene.MENU, "prueba", "prueba", "ciudad", frame, "s1", True)
    config = {"glyphs": glyphs, "annotations": {frame.sha256: {
        "text": [{"field": "dialogo", "box": [0, 0, 32, 8], "expected": "A"}],
        "numeric": [{"field": "nivel", "box": [0, 8, 24, 8], "expected": 178, "min": 0, "max": 999}],
    }}}
    report = audit([glyph_row, test], config)
    assert report["ocr"]["dialogo"]["missing_glyphs"] == ["A"]
    assert report["ocr"]["nivel"]["missing_glyphs"] == ["7"]
    assert report["ocr_calibration"] == {
        "unusable_references": [
            {"index": 0, "character": "A"},
            {"index": 1, "character": "1"},
            {"index": 2, "character": "7"},
        ],
        "characters_without_exact_reference": ["7", "A"],
    }


def test_glyph_support_distinguishes_occurrences_samples_and_sequences(audit):
    examples = [
        ("a", "s1", "ÉÉ E"),
        ("a", "s1", "ÉÉ E"),  # Misma lectura en otro fotograma.
        ("a", "s1", "Éé"),
        ("b", "s1", "ÉÉ E"),
        ("b", None, "é"),
    ]
    rows = []
    annotations = {}
    for i, (session, sequence, expected) in enumerate(examples):
        frame = ScreenFrame(i, 32, 24, bytes([i]) * (32 * 24 * 3))
        rows.append(VisualSample(Scene.MENU, "prueba", session, "ciudad", frame, sequence, True))
        annotations[frame.sha256] = {"text": [
            {"field": "dialogo", "box": [0, 0, 32, 8], "expected": expected}
        ]}
    field = audit(rows, {"annotations": annotations})["ocr"]["dialogo"]
    assert field["samples"] == 4
    assert field["glyph_support"] == {
        "É": {"occurrences": 5, "samples": 3, "sequences": 2},
        "E": {"occurrences": 2, "samples": 2, "sequences": 2},
        "é": {"occurrences": 2, "samples": 2, "sequences": 1},
    }


def test_ocr_requires_location_and_field(audit):
    from validate_phase2 import localized_value
    from pokemonailab.visual_entities import Box
    from pokemonailab.visual_state import NumericObservation

    readings = [NumericObservation("nivel", Box(32, 8, 16, 8), 4)]
    assert localized_value(readings, {"field": "nivel", "box": [32, 8, 8, 8]}, None) == 4
    assert localized_value(readings, {"field": "pp", "box": [32, 8, 8, 8]}, None) is None
    assert localized_value(readings, {"field": "nivel", "box": [32, 24, 8, 8]}, None) is None


def test_freeze_requires_distinct_history_and_detects_changes(audit, tmp_path, monkeypatch):
    import hashlib

    import phase2_freeze
    from phase2_freeze import build_freeze, verify_freeze
    from pokemonailab.visual_corpus import read_corpus

    def corpus(name, seed, location):
        root = tmp_path / name
        root.mkdir()
        (root / "frame.rgb").write_bytes(random.Random(seed).randbytes(160 * 144 * 3))
        (root / "manifest.jsonl").write_text(json.dumps({
            "archivo": "frame.rgb", "fotograma": 1, "escena": "mapa", "split": "prueba",
            "sesion": name, "secuencia": name, "ubicacion": location,
        }) + "\n", encoding="utf-8")
        return root

    root = corpus("reserved", 1, "ruta")
    previous = corpus("seen", 2, "pueblo")
    similar = corpus("copied", 1, "cueva")
    config = tmp_path / "config.json"
    config.write_text('{"definitive": true}', encoding="utf-8")
    rows = read_corpus(root)
    with pytest.raises(ValueError, match="desarrollo"):
        build_freeze(root, config, rows, {}, [])
    with pytest.raises(ValueError, match="sesión"):
        build_freeze(root, config, rows, {}, [root])
    with pytest.raises(ValueError, match="exactos o similares"):
        build_freeze(root, config, rows, {}, [similar])
    freeze = tmp_path / "freeze.json"
    valid = json.dumps(build_freeze(root, config, rows, {}, [previous])).encode("utf-8")
    freeze.write_bytes(valid)
    assert verify_freeze(freeze, root, config, rows, {}) == hashlib.sha256(valid).hexdigest()
    freeze.write_bytes(b'{"version": 1, ' + valid[1:])
    with pytest.raises(ValueError, match="Clave duplicada.*version"):
        verify_freeze(freeze, root, config, rows, {})
    freeze.write_bytes(valid)
    config.write_text('{"definitive": false}', encoding="utf-8")
    with pytest.raises(ValueError, match="Cambió"):
        verify_freeze(freeze, root, config, rows, {})
    config.write_text('{"definitive": true}', encoding="utf-8")

    def replace_during_verification(*args, **kwargs):
        freeze.write_bytes(b"{}")
        return build_freeze(*args, **kwargs)

    monkeypatch.setattr(phase2_freeze, "build_freeze", replace_during_verification)
    assert verify_freeze(freeze, root, config, rows, {}) == hashlib.sha256(valid).hexdigest()


def test_locates_pc_quantity_inside_the_visible_spinner():
    from pokemonailab.visual_entities import Box
    from pokemonailab.visual_fields import locate_fields

    class Glyphs:
        def read(self, frame, box):
            return {Box(128, 80, 8, 8): "x"}.get(box, "")

    spinner = Box(120, 72, 40, 24)
    frame = ScreenFrame(1, 160, 144, bytes(160 * 144 * 3))
    options = dict(dialogue=False, moves=False)
    regions, _ = locate_fields(frame, Scene.MENU, Glyphs(), windows=[spinner], **options)
    assert regions == [("cantidad", Box(136, 80, 16, 8), 99)]
    assert locate_fields(frame, Scene.MENU, Glyphs(), windows=[], **options) == ([], [])


def test_locates_purchase_quantity_with_shop_labels_and_spinner():
    from pokemonailab.visual_entities import Box
    from pokemonailab.visual_fields import locate_fields

    class Glyphs:
        def read(self, frame, box):
            return {Box(104, 0, 32, 8): "DIN.", Box(16, 8, 56, 8): "COMPRAR",
                    Box(64, 80, 8, 8): "x"}.get(box, "")

    frame = ScreenFrame(1, 160, 144, bytes(160 * 144 * 3))
    options = dict(dialogue=False, moves=False)
    spinner = Box(56, 72, 104, 24)
    regions, _ = locate_fields(frame, Scene.MENU, Glyphs(), windows=[spinner], **options)
    assert regions == [("dinero", Box(96, 8, 48, 8), 999999), ("cantidad", Box(72, 80, 16, 8), 99)]
    regions, _ = locate_fields(frame, Scene.MENU, Glyphs(), windows=[], **options)
    assert regions == [("dinero", Box(96, 8, 48, 8), 999999)]


def test_battle_opponent_uses_only_pixels_inside_the_rival_area():
    from pokemonailab.visual_entities import Box
    from pokemonailab.visual_windows import battle_opponent

    rgb = bytearray(b"\xff" * (160 * 144 * 3))
    for y in range(8, 32):
        x = (y * 160 + 108) * 3
        rgb[x:x + 24 * 3] = bytes(24 * 3)
    frame = ScreenFrame(1, 160, 144, bytes(rgb))
    hp = [Box(31, 18, 50, 4), Box(95, 74, 50, 4)]
    assert battle_opponent(frame, hp) == Box(108, 8, 24, 24)
    assert battle_opponent(frame, hp[:1]) is None


def test_npc_reference_rejects_changes_outside_the_sprite(audit):
    from record_vision import npc_interaction_box

    before = ScreenFrame(1, 160, 144, bytes(160 * 144 * 3))
    changed = bytearray(before.rgb)
    for y, x, width in ((44, 64, 8), (112, 8, 8)):
        offset = (y * 160 + x) * 3
        changed[offset:offset + 3 * width] = b"\xff" * (3 * width)
    tiles = [{"slot": i, "box": [x, y, 8, 8], "opaque_mask": "01" * 64}
             for i, (x, y) in enumerate(((64, 44), (72, 44), (64, 52), (72, 52)), 4)]
    assert npc_interaction_box(before, tiles, ScreenFrame(2, 160, 144, bytes(changed)), tiles) == (
        64, 44, 16, 16,
    )
    changed[0] = 255
    assert npc_interaction_box(before, tiles, ScreenFrame(2, 160, 144, bytes(changed)), tiles) is None

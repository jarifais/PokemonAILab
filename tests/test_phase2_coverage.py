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
            "numeric": [{"field": "dinero", "min": 0, "max": 999999, "expected": 5}],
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


def test_coverage_rejects_text_passed_off_as_numeric_field(audit):
    frame = ScreenFrame(1, 1, 1, b"\0\0\0")
    row = VisualSample(Scene.MENU, "prueba", "a", "ciudad", frame, "s1", True)
    config = {"annotations": {frame.sha256: {"text": [{"field": "dinero", "expected": "7"}]}}}
    with pytest.raises(ValueError, match="Campo OCR"):
        audit([row], config)


def test_ocr_repeated_field_does_not_inflate_coverage(audit):
    a = ScreenFrame(1, 1, 1, b"\0\0\0")
    b = ScreenFrame(2, 1, 1, b"\xff\xff\xff")
    frames = [VisualSample(Scene.MENU, "prueba", "a", "ciudad", f, "s1", True) for f in (a, b)]
    field = {"field": "nivel", "min": 1, "max": 100, "expected": 6, "box": [0, 0, 8, 8]}
    config = {"annotations": {f.sha256: {"numeric": [field]} for f in (a, b)}}
    assert audit(frames, config)["ocr"]["nivel"]["samples"] == 1


def test_ocr_requires_location_and_field(audit):
    from validate_phase2 import localized_value
    from pokemonailab.visual_entities import Box
    from pokemonailab.visual_state import NumericObservation

    readings = [NumericObservation("nivel", Box(32, 8, 16, 8), 4)]
    assert localized_value(readings, {"field": "nivel", "box": [32, 8, 8, 8]}, None) == 4
    assert localized_value(readings, {"field": "pp", "box": [32, 8, 8, 8]}, None) is None
    assert localized_value(readings, {"field": "nivel", "box": [32, 24, 8, 8]}, None) is None


def test_freeze_requires_distinct_history_and_detects_changes(audit, tmp_path):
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
    freeze.write_text(json.dumps(build_freeze(root, config, rows, {}, [previous])), encoding="utf-8")
    assert len(verify_freeze(freeze, root, config, rows, {})) == 64
    config.write_text('{"definitive": false}', encoding="utf-8")
    with pytest.raises(ValueError, match="Cambió"):
        verify_freeze(freeze, root, config, rows, {})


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
    tiles = [{"slot": i, "box": [x, y, 8, 8]}
             for i, (x, y) in enumerate(((64, 44), (72, 44), (64, 52), (72, 52)), 4)]
    assert npc_interaction_box(before, tiles, ScreenFrame(2, 160, 144, bytes(changed)), tiles) == (
        64, 44, 16, 16,
    )
    changed[0] = 255
    assert npc_interaction_box(before, tiles, ScreenFrame(2, 160, 144, bytes(changed)), tiles) is None

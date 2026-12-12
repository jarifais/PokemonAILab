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

from types import SimpleNamespace

from pokemonailab.perception import Scene
from scripts.benchmark_vision import measure, scene_acceptance


def assess(counts):
    """Construye resultados sintéticos con aciertos y abstenciones por escena."""
    samples = [
        SimpleNamespace(scene=scene, frame=scene if i < correct else Scene.UNKNOWN)
        for scene, (correct, total) in counts.items() for i in range(total)
    ]
    return scene_acceptance(500, {"trial": measure(lambda prediction: prediction, samples)})["methods"]["trial"]


def test_scene_acceptance_reports_missing_and_below_threshold_separately():
    assert not scene_acceptance(499, {})["corpus_size_met"]
    assert scene_acceptance(500, {})["corpus_size_met"]
    result = assess({Scene.MAP: (89, 100), Scene.DIALOGUE: (9, 10),
                     Scene.MENU: (9, 10), Scene.TRANSITION: (140, 140)})
    assert result["accuracy_met"]
    assert result["missing_scenes"] == [Scene.BATTLE]
    assert result["below_recall"] == [Scene.MAP]
    assert not result["passed"]


def test_scene_recall_must_strictly_beat_majority_even_when_absolute_thresholds_pass():
    counts = {Scene.MAP: (360, 360), Scene.DIALOGUE: (9, 10), Scene.MENU: (10, 10),
              Scene.BATTLE: (10, 10), Scene.TRANSITION: (10, 10)}
    result = assess(counts)
    assert result["accuracy_met"] and not result["below_recall"]
    assert result["majority_accuracy"] == 0.9
    assert result["majority_scenes"] == [Scene.MAP]
    assert result["not_above_majority"] == [Scene.DIALOGUE]
    assert not result["passed"]
    counts[Scene.MAP] = (361, 361)
    assert not assess(counts)["passed"]
    counts[Scene.MAP] = (359, 359)
    assert assess(counts)["passed"]


def test_scene_majority_distinguishes_abstentions_from_unknown_references():
    counts = {scene: (20, 20) for scene in Scene if scene != Scene.UNKNOWN}
    counts[Scene.MAP] = (18, 20)
    result = assess(counts)
    assert result["majority_accuracy"] == 0.2
    assert len(result["majority_scenes"]) == 5
    assert result["passed"]
    counts[Scene.UNKNOWN] = (1, 1)
    assert not assess(counts)["passed"]
    assert assess({Scene.UNKNOWN: (1, 1)})["majority_accuracy"] is None

from pokemonailab.perception import Scene
from scripts.benchmark_vision import scene_acceptance


def test_scene_acceptance_reports_missing_and_below_threshold_separately():
    recall = dict.fromkeys(Scene, 0.90)
    recall[Scene.BATTLE] = None
    recall[Scene.MAP] = 0.89
    result = scene_acceptance(499, {"trial": {"accuracy": 0.95, "recall": recall}})
    assert not result["corpus_size_met"]
    assert result["methods"]["trial"] == {
        "accuracy_met": True,
        "missing_scenes": [Scene.BATTLE],
        "below_recall": [Scene.MAP],
    }

import pytest

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Scene, SceneRecognizer


SCENES = (Scene.MAP, Scene.DIALOGUE, Scene.MENU, Scene.BATTLE)


def _pattern(quadrant, shade=220):
    rgb = bytes(
        shade if (int(x >= 10) + 2 * int(y >= 10)) == quadrant else 20
        for y in range(20) for x in range(20) for _ in range(3)
    )
    return ScreenFrame(9, 20, 20, rgb)


def test_classifies_four_held_out_patterns_from_pixels_only():
    recognizer = SceneRecognizer((scene, _pattern(index)) for index, scene in enumerate(SCENES))
    for index, scene in enumerate(SCENES):
        frame = _pattern(index, shade=195)
        result = recognizer.observe(frame)
        assert result.scene is scene
        assert 0 < result.confidence <= 1
        assert result.frame_number == 9
        assert result.frame_sha256 == frame.sha256
    assert recognizer.observe(_pattern(-1, shade=0)).scene is Scene.UNKNOWN


def test_ambiguous_evidence_is_unknown():
    recognizer = SceneRecognizer([(Scene.MAP, _pattern(0)), (Scene.MENU, _pattern(0))])
    assert recognizer.observe(_pattern(0)).confidence == 0


def test_rejects_insufficient_calibration():
    with pytest.raises(ValueError, match="dos escenas"):
        SceneRecognizer([(Scene.MAP, _pattern(0))])

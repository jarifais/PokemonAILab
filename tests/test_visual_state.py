import numpy as np

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Observation, Scene
from pokemonailab.visual_entities import Box, SpanishGlyphReader, text_metrics
from pokemonailab.visual_windows import TemporalSceneRecognizer


def frame(image, number=0):
    height, width = image.shape
    rgb = np.repeat(image[:, :, None], 3, axis=2).tobytes()
    return ScreenFrame(number, width, height, rgb)


def test_numeric_read_rejects_ambiguous_altered_and_out_of_range_glyphs():
    pixels = np.full((8, 8), 255, dtype=np.uint8)
    pixels[:, 3:5] = 0
    box = Box(0, 0, 8, 8)
    reader = SpanishGlyphReader([("1", frame(pixels), box)])
    assert reader.read_integer(frame(pixels), box, minimum=1, maximum=9) == 1
    assert reader.read_integer(frame(pixels), box, minimum=2, maximum=9) is None
    damaged = pixels.copy()
    damaged[0, 0] = 0
    assert reader.read(frame(damaged), box) == "1"
    assert reader.read_integer(frame(damaged), box, minimum=1, maximum=9) is None
    ambiguous = SpanishGlyphReader([("1", frame(pixels), box), ("7", frame(pixels), box)])
    assert ambiguous.read_integer(frame(pixels), box, minimum=1, maximum=9) is None


def test_ocr_metrics_count_missing_numeric_fields_as_errors():
    result = text_metrics([("HOLA ROJO", "HOLA ROJA")], [(5, 5), (None, 19)])
    assert result["character_error_rate"] == 1 / 9
    assert result["word_error_rate"] == 0.5
    assert result["numeric_accuracy"] == 0.5
    assert result["numeric_abstentions"] == 1


def test_battle_context_is_causal_and_does_not_cross_reset_or_gap():
    class Model:
        def observe(self, frame):
            scene = Scene.BATTLE if frame.frame_number == 10 else Scene.DIALOGUE
            return Observation(scene, 0.9, frame.frame_number, frame.sha256)

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    pixels[:25, :48] = 0
    tracker = TemporalSceneRecognizer(Model())
    assert tracker.observe(frame(pixels, 6)).scene is Scene.DIALOGUE
    assert tracker.observe(frame(pixels, 10)).scene is Scene.BATTLE
    assert tracker.observe(frame(pixels, 14)).scene is Scene.BATTLE
    tracker.reset()
    assert tracker.observe(frame(pixels, 14)).scene is Scene.DIALOGUE
    tracker.observe(frame(pixels, 10))
    assert tracker.observe(frame(pixels, 80)).scene is Scene.DIALOGUE

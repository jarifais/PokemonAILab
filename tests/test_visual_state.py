import numpy as np
import pytest

from pokemonailab.emulators import Button, ScreenFrame
from pokemonailab.perception import Observation, Scene
from pokemonailab.visual_entities import Box, Entity, EntityRecognizer, SpanishGlyphReader, text_metrics
from pokemonailab.visual_windows import TemporalSceneRecognizer
from pokemonailab.visual_state import Overlay, VisualStateReader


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


def test_pp_panel_identifies_move_selection_with_shared_or_missing_corners():
    class Model:
        def observe(self, frame):
            return Observation(Scene.BATTLE, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            return [Box(0, 64, 88, 40)]

    reader = VisualStateReader(Model(), Windows())
    state = reader.observe(frame(np.full((144, 160), 255, dtype=np.uint8)))
    assert state.scene.scene is Scene.BATTLE
    assert state.overlays[0].kind is Overlay.MOVE_SELECTION
    assert Button.A in state.actions
    assert any(entity.entity is Entity.BATTLE_ELEMENT for entity in state.entities)


def test_masked_sprite_can_match_an_odd_position_on_another_background():
    template = np.full((3, 3), 255, dtype=np.uint8)
    template[1, 1:3] = [20, 50]
    target = np.full((12, 12), 160, dtype=np.uint8)
    target[6, 8:10] = [20, 50]
    mask = bytes((0, 0, 0, 0, 1, 1, 0, 0, 0))
    reader = EntityRecognizer([], masked=[(Entity.NPC, frame(template), Box(0, 0, 3, 3), mask)])
    result = reader.observe(frame(target), threshold=1)
    assert [(item.entity, item.box) for item in result] == [(Entity.NPC, Box(7, 5, 3, 3))]


@pytest.mark.parametrize("code", ["DOR", "ENV", "QUE", "CON", "PAR", "ABC"])
def test_status_indicator_requires_the_players_visible_battle_hud(code):
    class Model:
        def observe(self, frame):
            return Observation(Scene.BATTLE, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            return []

    class Glyphs:
        def read(self, frame, box, *, max_errors=2):
            return code if box == Box(120, 64, 24, 8) and max_errors == 0 else ""

    reader = VisualStateReader(Model(), Windows(), ocr=Glyphs())
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    assert not reader.observe(frame(pixels)).entities
    x, y = 95, 74
    pixels[y, x+1:x+49] = pixels[y+3, x+1:x+49] = 0
    pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0
    assert any(entity.entity is Entity.STATUS_CONDITION for entity in reader.observe(frame(pixels)).entities) == (
        code != "ABC"
    )

import numpy as np

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Scene
from pokemonailab.visual_entities import Box
from pokemonailab.visual_windows import (
    BattleIntroPattern, StructuralSceneRecognizer, TemporalSceneRecognizer, WindowGeometry,
    battle_health_bars,
)


def frame(image):
    height, width = image.shape
    rgb = np.repeat(image[:, :, None], 3, axis=2).tobytes()
    return ScreenFrame(0, width, height, rgb)


def window(image, box):
    x, y = box.x, box.y
    w, h = box.width, box.height
    for index, (dx, dy) in enumerate(((0, 0), (w-8, 0), (0, h-8), (w-8, h-8))):
        image[y+dy:y+dy+8, x+dx:x+dx+8] = 255
        image[y+dy+2:y+dy+4, x+dx+1:x+dx+3+index] = 0


def test_window_geometry_distinguishes_dialogue_from_menu():
    dialogue = Box(0, 96, 160, 48)
    menu = Box(80, 0, 80, 112)
    pixels = np.full((144, 160), 220, dtype=np.uint8)
    window(pixels, dialogue)
    geometry = WindowGeometry(frame(pixels), dialogue)
    recognizer = StructuralSceneRecognizer(geometry)
    assert geometry.locate(frame(pixels)) == [dialogue]
    assert recognizer.observe(frame(pixels)).scene is Scene.DIALOGUE
    window(pixels, menu)
    assert recognizer.observe(frame(pixels)).scene is Scene.MENU
    assert recognizer.observe(frame(np.full((20, 20), 128, dtype=np.uint8))).scene is Scene.UNKNOWN


def test_health_bar_shape_is_independent_of_fill():
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    for x, y in ((31, 18), (95, 74)):
        pixels[y, x+1:x+49] = 0
        pixels[y+3, x+1:x+49] = 0
        pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0
    assert battle_health_bars(frame(pixels)) == [Box(31, 18, 50, 4), Box(95, 74, 50, 4)]
    pixels[21, 40] = 255
    assert battle_health_bars(frame(pixels)) == [Box(31, 18, 50, 4), Box(95, 74, 50, 4)]
    shifted = np.roll(pixels, 8, axis=0)
    assert battle_health_bars(frame(shifted)) == [Box(31, 26, 50, 4), Box(95, 82, 50, 4)]
    assert battle_health_bars(frame(np.zeros((144, 160), dtype=np.uint8))) == []


def test_extended_hud_search_requires_two_exact_bars_with_common_offset():
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    for x, y in ((31, 25), (95, 81)):
        pixels[y, x+1:x+49] = pixels[y+3, x+1:x+49] = 0
        pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0
    expected = [Box(31, 25, 50, 4), Box(95, 81, 50, 4)]
    assert battle_health_bars(frame(pixels), scan_shift=True) == expected
    assert battle_health_bars(frame(pixels)) == []
    pixels[81:85] = 255
    assert battle_health_bars(frame(pixels), scan_shift=True) == []


def test_temporal_fade_requires_a_contiguous_sequence():
    pixels = np.full((144, 160), 220, dtype=np.uint8)
    window(pixels, Box(0, 96, 160, 48))
    structural = StructuralSceneRecognizer(WindowGeometry(frame(pixels), Box(0, 96, 160, 48)))
    temporal = TemporalSceneRecognizer(structural)
    gradient = np.tile(np.linspace(80, 255, 160, dtype=np.uint8), (144, 1))
    first = frame(gradient)
    darker = frame(gradient - 50)
    second = ScreenFrame(2, 160, 144, darker.rgb)
    assert temporal.observe(first).scene is Scene.MAP
    assert temporal.observe(second).scene is Scene.TRANSITION
    temporal.reset()
    assert temporal.observe(second).scene is Scene.MAP


def test_battle_intro_matches_horizontal_motion_without_matching_white_background():
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    pixels[44:49, 16:21] = 0
    pattern = BattleIntroPattern(frame(pixels), Box(12, 40, 16, 16))
    blank = np.full_like(pixels, 255)
    assert not pattern.matches(blank)
    blank[44:49, 40:45] = 0
    assert pattern.matches(blank)

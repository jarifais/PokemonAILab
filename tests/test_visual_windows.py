import numpy as np
import pytest

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Scene
from pokemonailab.visual_entities import Box, Detection, Entity, EntityRecognizer, SpanishGlyphReader
from pokemonailab.visual_state import Overlay, VisualStateReader
from pokemonailab.visual_windows import (
    BattleIntroPattern, StructuralSceneRecognizer, TemporalSceneRecognizer, WindowGeometry,
    battle_back_sprite, battle_health_bars, battle_opponent, stats_health_bar,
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


@pytest.mark.parametrize("background", [0, 255])
def test_uniform_corners_do_not_turn_a_blank_screen_into_windows(background):
    pixels = np.full((144, 160), background, dtype=np.uint8)
    blank = frame(pixels)
    dialogue = Box(0, 96, 160, 48)
    pixels[112:120, 32:80] = 255 - background
    geometry = WindowGeometry(frame(pixels), dialogue)
    assert geometry.locate(blank) == []
    assert geometry.shifted_dialogue(blank, 1, 0) is None
    window(pixels, dialogue)
    calibrated = WindowGeometry(frame(pixels), dialogue)
    assert calibrated.locate(frame(pixels)) == [dialogue]


@pytest.mark.parametrize("axis", [0, 1])
def test_solid_bands_are_not_window_corners(axis):
    pixels = np.zeros((144, 160), dtype=np.uint8)
    if axis == 0:
        pixels[72:] = 255
    else:
        pixels[:, 80:] = 255
    bands = frame(pixels)
    geometry = WindowGeometry(bands, Box(0, 0, 160, 144))
    assert not geometry.has_corner_contrast
    assert geometry.locate(bands) == []


def test_repeated_texture_is_not_a_window_but_identical_corners_can_be():
    tile = np.eye(8, dtype=np.uint8) * 255
    texture = frame(np.tile(tile, (18, 20)))
    dialogue = Box(0, 96, 160, 48)
    geometry = WindowGeometry(texture, dialogue)
    assert geometry.has_corner_contrast
    assert geometry.locate(texture) == []
    assert geometry.shifted_dialogue(texture, 8, 0) is None

    pixels = np.zeros((144, 160), dtype=np.uint8)
    for y in (96, 136):
        for x in (0, 152):
            pixels[y:y+8, x:x+8] = tile
    panel = frame(pixels)
    calibrated = WindowGeometry(panel, dialogue)
    assert calibrated.locate(panel) == [dialogue]
    assert calibrated.locate(texture) == []


def test_item_list_can_cover_top_right_corner_of_dialogue():
    dialogue = Box(0, 96, 160, 48)
    listing = Box(32, 16, 128, 88)
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    window(pixels, dialogue)
    pixels[98:102, 8:152] = 0
    pixels[138:142, 8:152] = 0
    pixels[104:136, 2:6] = 0
    pixels[104:136, 154:158] = 0
    geometry = WindowGeometry(frame(pixels), dialogue)
    pixels[96:104, 32:] = 255
    window(pixels, listing)

    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry)
    state = reader.observe(frame(pixels))
    assert state.scene.scene is Scene.MENU
    assert {(w.kind, w.box) for w in state.overlays} == {
        (Overlay.WINDOW, listing), (Overlay.DIALOGUE, dialogue),
    }
    assert [(d.entity, d.box) for d in state.entities] == [(Entity.DIALOGUE_BOX, dialogue)]

    shop_selector = pixels.copy()
    window(shop_selector, Box(56, 72, 104, 24))
    assert dialogue not in geometry.locate(frame(shop_selector))
    for y, x in ((98, 9), (114, 3), (122, 155), (139, 90)):
        damaged = pixels.copy()
        damaged[y, x] = 255
        assert geometry.locate(frame(damaged)) == [listing]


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


@pytest.mark.parametrize("mirror", [False, True])
def test_diagonal_wipe_keeps_visible_terrain_without_previous_frame(mirror):
    from pokemonailab.visual_terrain import Terrain, TileTerrainRecognizer

    template = np.full((144, 160), 255, dtype=np.uint8)
    dialogue = Box(0, 96, 160, 48)
    window(template, dialogue)
    geometry = WindowGeometry(frame(template), dialogue)
    model = StructuralSceneRecognizer(geometry)
    image = np.random.default_rng(42).choice([85, 153, 255], (144, 160)).astype(np.uint8)
    block = Box(128 if mirror else 16, 16, 16, 16)
    terrain = TileTerrainRecognizer([(Terrain.PATH, frame(image), block)])
    reader = VisualStateReader(model, geometry, terrain=terrain)
    assert reader.observe(frame(image)).scene.scene is Scene.MAP

    view = image[:, ::-1] if mirror else image
    for row in range(9):
        length = 8 * (15 - row)
        view[8*row:8*row+8, -length:] = 0
    assert reader.observe(frame(image)).scene.scene is Scene.MAP
    for row in range(9):
        view[136-8*row:144-8*row, :8*(15-row)] = 0
    state = reader.observe(frame(image))
    assert state.scene.scene is Scene.TRANSITION
    assert [(hit.entity, hit.box) for hit in state.entities] == [(Entity.PATH, block)]
    assert not state.actions
    image[:] = 0
    assert not reader.observe(frame(image)).terrain


@pytest.mark.parametrize("mirror", [False, True])
def test_wipe_excludes_covered_matches_and_cut_tiles_but_keeps_isolated_black(mirror):
    from pokemonailab.visual_terrain import Terrain, TileTerrainRecognizer

    template = np.full((144, 160), 255, dtype=np.uint8)
    dialogue = Box(0, 96, 160, 48)
    window(template, dialogue)
    geometry = WindowGeometry(frame(template), dialogue)
    image = np.random.default_rng(16).choice([85, 153, 255], (144, 160)).astype(np.uint8)
    view = image[:, ::-1] if mirror else image
    for row in range(9):
        length = 8 * (15 - row)
        view[8*row:8*row+8, -length:] = 0
        view[136-8*row:144-8*row, :length] = 0
    view[16:24, 8:16] = 0
    sample = frame(image)
    isolated = Box(144 if mirror else 8, 16, 8, 8)
    covered = Box(0 if mirror else 144, 0, 16, 16)
    cut = Box(112 if mirror else 32, 0, 16, 16)
    terrain = TileTerrainRecognizer([(Terrain.INTERACTIVE, sample, cut)])
    assert [t.box for t in terrain.observe(sample)] == [cut]

    class Candidates:
        def observe(self, frame):
            return [Detection(Entity.ITEM, b, 1.0) for b in (isolated, covered)]

    class Sprites:
        def observe(self, frame, *, occluded, actors):
            assert actors == [isolated]
            assert not any(b.iou(isolated) for b in occluded)
            assert sum(b.width * b.height for b in occluded) == 198 * 64
            return []

    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry,
                               entities=Candidates(), terrain=terrain, sprites=Sprites())
    state = reader.observe(sample)
    assert state.scene.scene is Scene.TRANSITION
    assert not state.overlays and not state.terrain
    assert [d.box for d in state.entities] == [isolated]


def test_static_black_margins_do_not_trigger_a_diagonal_wipe():
    template = np.full((144, 160), 255, dtype=np.uint8)
    dialogue = Box(0, 96, 160, 48)
    window(template, dialogue)
    model = StructuralSceneRecognizer(WindowGeometry(frame(template), dialogue))
    pixels = np.random.default_rng(31).choice([85, 153, 255], (144, 160)).astype(np.uint8)
    pixels[:72, 64:] = 0
    pixels[72:, :96] = 0
    assert model.observe(frame(pixels)).scene is Scene.MAP


def test_shop_corners_do_not_hide_map_between_separate_panels():
    dialogue = Box(0, 96, 160, 48)
    shop = Box(0, 0, 88, 56)
    money = Box(88, 0, 72, 24)
    full = Box(0, 0, 160, 144)
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    window(pixels, dialogue)
    pixels[104:136, 2:4] = 0
    pixels[104:136, 155:157] = 0
    geometry = WindowGeometry(frame(pixels), dialogue)
    window(pixels, shop)
    window(pixels, money)
    assert geometry.locate(frame(pixels)) == [shop, money, dialogue]
    for x in (0, 152):
        intact = pixels.copy()
        intact[56:96, x:x+8] = np.tile(pixels[104:112, x:x+8], (5, 1))
        assert full in geometry.locate(frame(intact))

    pattern = np.random.default_rng(128).integers(0, 256, (16, 16), dtype=np.uint8)
    detector = EntityRecognizer([], masked=[
        (Entity.NPC, frame(pattern), Box(0, 0, 16, 16), bytes([1]) * 256),
    ])
    pixels[60:76, 32:48] = pattern
    pixels[8:24, 32:48] = pattern
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry, entities=detector)
    state = reader.observe(frame(pixels))
    assert state.scene.scene == Scene.MENU
    assert [d.box for d in state.entities if d.entity == Entity.NPC] == [Box(32, 60, 16, 16)]


def test_battle_portrait_cannot_be_a_map_npc_even_with_exact_template():
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    dialogue = Box(0, 96, 160, 48)
    window(pixels, dialogue)
    geometry = WindowGeometry(frame(pixels), dialogue)
    pattern = np.random.default_rng(25).integers(0, 256, (16, 16), dtype=np.uint8)
    pixels[24:40, 112:128] = pattern
    detector = EntityRecognizer([], masked=[
        (Entity.NPC, frame(pattern), Box(0, 0, 16, 16), bytes([1]) * 256),
    ])
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry, entities=detector)
    assert any(d.entity == Entity.NPC for d in reader.observe(frame(pixels)).entities)
    for x, y in ((31, 18), (95, 74)):
        pixels[y, x+1:x+49] = pixels[y+3, x+1:x+49] = 0
        pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0
    state = reader.observe(frame(pixels))
    assert state.scene.scene == Scene.BATTLE
    assert not any(d.entity == Entity.NPC for d in state.entities)


@pytest.mark.parametrize("missing", [96, 136])
def test_partial_commands_require_battle_and_complete_divider(missing):
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    dialogue = Box(0, 96, 160, 48)
    panel = Box(64, 96, 96, 48)
    window(pixels, dialogue)
    pixels[104:136, 3:5] = 0
    geometry = WindowGeometry(frame(pixels), dialogue)
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry)
    window(pixels, panel)
    pixels[104:136, 67:69] = 0
    pixels[missing:missing+8, 64:72] = 255
    # Sin las barras, una coincidencia en la misma zona no ofrece órdenes.
    assert not reader.observe(frame(pixels)).actions
    for x, y in ((31, 18), (95, 74)):
        pixels[y, x+1:x+49] = pixels[y+3, x+1:x+49] = 0
        pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0
    assert geometry.locate(frame(pixels)) == [dialogue]
    for ocr in (None, SpanishGlyphReader([])):
        reader.ocr = ocr
        state = reader.observe(frame(pixels))
        assert state.scene.scene == Scene.BATTLE
        assert [d.box for d in state.entities if d.entity == Entity.BATTLE_ELEMENT] == [panel]
        assert not any(d.entity == Entity.DIALOGUE_BOX for d in state.entities)
        assert not state.text and state.dialogue_continuation is None
        assert not any(t.name == "dialogo" for t in state.located_text)
        assert [w.box for w in state.overlays if w.kind == Overlay.BATTLE_COMMANDS] == [panel]

    for x, y in ((67, 117), (66, missing+2), (154, 98), (154, 138)):
        damaged = pixels.copy()
        damaged[y, x] ^= 255
        assert not reader.observe(frame(damaged)).actions
    pixels[96:104, 64:72] = pixels[136:144, 64:72] = 255
    assert not reader.observe(frame(pixels)).actions


def test_move_list_requires_visible_corners_and_edge_under_pp_panel():
    dialogue = Box(0, 96, 160, 48)
    info = Box(0, 64, 88, 40)
    moves = Box(32, 96, 128, 48)
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    window(pixels, dialogue)
    pixels[99, 8:152] = 0
    geometry = WindowGeometry(frame(pixels), dialogue)
    pixels[:] = 255
    window(pixels, moves)
    pixels[99, 40:152] = 0
    window(pixels, info)
    pixels[96:104, 32:40] = 255
    assert geometry.locate(frame(pixels)) == [info, moves]
    for x, y in ((89, 99), (154, 98), (34, 138), (154, 138), (2, 66)):
        damaged = pixels.copy()
        damaged[y, x] ^= 255
        assert moves not in geometry.locate(frame(damaged))

    for x, y in ((31, 18), (95, 74)):
        pixels[y, x+1:x+49] = pixels[y+3, x+1:x+49] = 0
        pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry)
    state = reader.observe(frame(pixels))
    assert [w.box for w in state.overlays if w.kind == Overlay.MOVE_SELECTION] == [info, moves]
    assert [d.box for d in state.entities if d.entity == Entity.BATTLE_ELEMENT] == [info, moves]
    assert not any(d.entity == Entity.DIALOGUE_BOX for d in state.entities)


def stats_pixels(fill):
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    pixels[[26, 29], 104:152] = 0
    pixels[27:29, [103, 152]] = 0
    pixels[27:29, 104:104+fill] = 85
    return pixels


@pytest.mark.parametrize("fill", [0, 1, 20, 47, 48])
def test_stats_bar_is_visible_only_in_menu_without_ocr(fill):
    pixels = stats_pixels(fill)
    ref = pixels.copy()
    menu = Box(0, 0, 80, 112)
    window(ref, menu)
    geometry = WindowGeometry(frame(ref), menu)
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry)
    assert not any(d.entity == Entity.HEALTH_BAR for d in reader.observe(frame(pixels)).entities)
    state = reader.observe(frame(ref))
    assert state.scene.scene == Scene.MENU
    assert [d.box for d in state.entities if d.entity == Entity.HEALTH_BAR] == [Box(103, 26, 50, 4)]
    assert not battle_health_bars(frame(ref), scan_shift=True)


def test_stats_bar_rejects_occlusion_broken_fill_and_window_edges():
    pixels = stats_pixels(20)
    assert stats_health_bar(frame(pixels[:, :150])) is None
    for x, y in ((103, 26), (104, 26), (152, 28), (132, 29), (117, 27), (109, 25), (123, 30)):
        damaged = pixels.copy()
        damaged[y, x] ^= 255
        assert stats_health_bar(frame(damaged)) is None
    for shade in (0, 255):
        covered = pixels.copy()
        covered[27:29, 111:115] = shade
        assert stats_health_bar(frame(covered)) is None
    pixels[[26, 29], :] = 0
    assert stats_health_bar(frame(pixels)) is None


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


@pytest.mark.parametrize("dx,dy", [(0, 0), (1, 0), (-3, 0), (0, 5), (0, -7), (8, 0), (-8, 0)])
def test_battle_figures_follow_both_bars_and_ignore_effects(dx, dy):
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    window(pixels, Box(0, 96, 160, 48))
    geometry = WindowGeometry(frame(pixels), Box(0, 96, 160, 48))
    for x, y in ((31, 18), (95, 74)):
        pixels[y, x+1:x+49] = pixels[y+3, x+1:x+49] = 0
        pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0
    pixels[20:52, 112:136] = 0
    pixels[12:53, 105] = 85
    pixels[64:96, 16:48] = 85
    pixels[72:82, 20:40] = 0
    pixels[48:88, 12] = 0
    padded = np.pad(pixels, 8, constant_values=255)
    shifted = frame(padded[8-dy:152-dy, 8-dx:168-dx])
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry)
    state = reader.observe(shifted)
    figures = [d.box for d in state.entities if d.entity == Entity.BATTLE_POKEMON]
    assert sorted(figures, key=lambda b: b.x) == [
        Box(16 + dx, 64 + dy, 32, 32), Box(112 + dx, 20 + dy, 24, 32),
    ]


def test_single_bar_requires_the_corresponding_visible_figure():
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    rival = [Box(31, 18, 50, 4)]
    player = [Box(95, 74, 50, 4)]
    pixels[16:48, 112:136] = 0
    pixels[2:6, 12:52] = 0
    assert battle_opponent(frame(pixels), rival) is None
    pixels[10:14, 32:48] = 0
    assert battle_opponent(frame(pixels), rival) == Box(112, 16, 24, 32)
    assert battle_back_sprite(frame(pixels), rival) is None
    # Tras el debilitamiento, el entrenador puede ocupar el lugar del rival.
    assert battle_opponent(frame(pixels), player) is None
    pixels[60:96:2, 8:52:2] = 0
    assert battle_back_sprite(frame(pixels), player) is None
    pixels[60:96, 8:52] = 85
    assert battle_back_sprite(frame(pixels), player) == Box(8, 60, 44, 36)
    assert battle_back_sprite(frame(pixels), rival) is None


def test_move_panel_hides_back_sprite_and_templates_do_not_duplicate_figures():
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    window(pixels, Box(0, 96, 160, 48))
    geometry = WindowGeometry(frame(pixels), Box(0, 96, 160, 48))
    for x, y in ((31, 18), (95, 74)):
        pixels[y, x+1:x+49] = pixels[y+3, x+1:x+49] = 0
        pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0
    back = Box(16, 68, 32, 28)
    rival = Box(112, 16, 24, 32)
    rng = np.random.default_rng(42)
    pixels[68:96, 16:48] = np.kron(rng.integers(0, 2, (14, 16)) * 85, np.ones((2, 2)))
    pixels[16:48, 112:136] = rng.integers(0, 2, (32, 24)) * 85
    templates = EntityRecognizer([(Entity.BATTLE_POKEMON, frame(pixels), box) for box in (back, rival)])
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry, entities=templates)

    def figures():
        return [d.box for d in reader.observe(frame(pixels)).entities if d.entity == Entity.BATTLE_POKEMON]

    assert sorted(figures(), key=lambda b: b.x) == [back, rival]
    window(pixels, Box(0, 64, 88, 40))
    assert figures() == [rival]


def test_continuation_follows_visible_dialogue_without_ocr():
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    dialogue = Box(0, 96, 160, 48)
    window(pixels, dialogue)
    geometry = WindowGeometry(frame(pixels), dialogue)
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry)
    plain = frame(pixels)
    for y, width in enumerate((7, 7, 5, 3, 1), start=129):
        pixels[y, 147-width//2:148+width//2] = 0
    marked = frame(pixels)
    pixels[96:104] = pixels[136:] = 255
    states = [reader.observe(f) for f in (plain, marked, plain, frame(pixels))]
    assert [s.dialogue_continuation for s in states] == [None, Box(144, 128, 8, 8), None, None]
    assert all(not s.text and not s.located_text and not s.actions for s in states)


def test_dialogue_omits_only_the_continuation_marker_in_the_last_cell():
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    dialogue = Box(0, 96, 160, 48)
    window(pixels, dialogue)
    geometry = WindowGeometry(frame(pixels), dialogue)
    pixels[128:136, 10:12] = 0
    glyph = Box(8, 128, 8, 8)
    reads = []

    class CountingReader(SpanishGlyphReader):
        def read(self, frame, box, **kwargs):
            if box.y in (112, 128):
                reads.append(box)
            return super().read(frame, box, **kwargs)

    ocr = CountingReader([("X", frame(pixels), glyph)])
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry, ocr=ocr)
    last = pixels[128:136, 144:152]
    for y, width in enumerate((7, 7, 5, 3, 1), start=1):
        last[y, 3-width//2:4+width//2] = 0
    pixels[112:120, 144:152] = last
    state = reader.observe(frame(pixels))
    assert state.dialogue_continuation == Box(144, 128, 8, 8)
    assert reads == [Box(8, 112, 144, 8), Box(8, 128, 136, 8)]
    assert state.text == (" " * 17 + "�", "X")
    assert [(t.box, t.value) for t in state.located_text] == [
        (Box(8, 112, 144, 8), "�"), (Box(8, 128, 136, 8), "X"),
    ]
    # La misma cantidad de píxeles oscuros con otra forma sigue siendo texto desconocido.
    last[5, 3], last[5, 4] = 255, 0
    unknown = reader.observe(frame(pixels))
    assert unknown.dialogue_continuation is None
    assert unknown.text[1].endswith("�")
    assert unknown.located_text[1].box.width == 144
    last[:] = pixels[128:136, 8:16]
    full = reader.observe(frame(pixels))
    assert full.dialogue_continuation is None
    assert full.text[1] == full.located_text[1].value == "X" + " " * 16 + "X"


@pytest.fixture
def enye_dialogue():
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    window(pixels, Box(0, 96, 160, 48))
    alphabet = {}
    for i, char in enumerate("naA!1ñ"):
        tile = np.full((8, 8), 255, dtype=np.uint8)
        tile[2:7, i] = 0
        alphabet[char] = tile
    alphabet["Ñ"] = alphabet["n"].copy()
    alphabet["Ñ"][0, 3:6] = 0
    alphabet["Ñ"][1, 1:4] = 0
    alphabet[" "] = np.full((8, 8), 255, dtype=np.uint8)
    alphabet["�"] = np.zeros((8, 8), dtype=np.uint8)

    def observe(first, second="", *, labels="naA!1Ñ", damage=False):
        examples = [(c, frame(alphabet[c]), Box(0, 0, 8, 8)) for c in labels]
        ocr = SpanishGlyphReader(examples)
        image = pixels.copy()
        for y, line in ((112, first), (128, second)):
            for x, char in enumerate(line, start=1):
                image[y:y+8, x*8:x*8+8] = alphabet[char]
        if damage:
            image[112, 8 + first.index("Ñ") * 8] = 0
        geometry = WindowGeometry(frame(pixels), Box(0, 96, 160, 48))
        return VisualStateReader(StructuralSceneRecognizer(geometry), geometry, ocr=ocr).observe(frame(image))

    return observe


def test_shared_enye_uses_word_case_in_located_dialogue_only(enye_dialogue):
    state = enye_dialogue("  aÑa! AÑA", "AÑa aÑa aÑA")
    assert state.text == ("  aÑa! AÑA", "AÑa aÑa aÑA")
    assert [(t.name, t.value) for t in state.located_text] == [
        ("dialogo", "aña! AÑA"), ("dialogo", "AÑa aña aÑA"),
    ]


def test_shared_enye_requires_clear_neighbours_and_an_exact_shared_shape(enye_dialogue):
    state = enye_dialogue("Ñ Ña aÑ aÑaÑa", "1aÑa aÑa� aÑaA")
    assert state.text == ("Ñ Ña aÑ aÑaÑa", "1aÑa aÑa� aÑaA")
    assert tuple(t.value for t in state.located_text) == state.text
    for options in ({"labels": "naAÑñ"}, {"labels": "aAÑ"}, {"damage": True}):
        state = enye_dialogue("aÑa", **options)
        assert state.text[0] == state.located_text[0].value == "aÑa"


def test_shared_enye_rejects_different_stem_or_incomplete_tilde():
    cell = Box(0, 0, 8, 8)
    stem = np.full((8, 8), 255, dtype=np.uint8)
    stem[2:7, 2:4] = 0
    for row in (0, 1, 5):
        marked = stem.copy()
        marked[:2, 4] = 0
        marked[row, 4] = 255 if row < 2 else 0
        ocr = SpanishGlyphReader([("n", frame(stem), cell), ("Ñ", frame(marked), cell)])
        assert not ocr.is_shared_enye(frame(marked), cell)


@pytest.mark.parametrize("dx,dy", [(4, 0), (-3, 0), (0, 7), (0, -5),
                                    (8, 0), (-8, 0), (0, 8), (0, -8)])
def test_shifted_dialogue_requires_visible_corners_and_unbroken_top_edge(dx, dy):
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    dialogue = Box(0, 96, 160, 48)
    window(pixels, dialogue)
    pixels[99, 8:152] = 0
    geometry = WindowGeometry(frame(pixels), dialogue)
    for x, y in ((31, 18), (95, 74)):
        pixels[y, x+1:x+49] = pixels[y+3, x+1:x+49] = 0
        pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0
    pixels[112:120, 10:12] = 0
    pixels[128:136, 12:14] = 0
    ocr = SpanishGlyphReader([(ch, frame(pixels), Box(8, y, 8, 8)) for ch, y in (("A", 112), ("B", 128))])
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry, ocr=ocr)

    def observe():
        padded = np.pad(pixels, 8, constant_values=255)
        return reader.observe(frame(padded[8-dy:152-dy, 8-dx:168-dx]))

    state = observe()
    expected = Box(max(dx, 0), 96 + dy, 160 - abs(dx), 48 - max(dy, 0))
    assert state.scene.scene is Scene.BATTLE
    assert [(w.kind, w.box) for w in state.overlays] == [(Overlay.DIALOGUE, expected)]
    assert [d.box for d in state.entities if d.entity is Entity.DIALOGUE_BOX] == [expected]
    assert state.text == ("A", "B")
    assert [(t.value, t.box) for t in state.located_text if t.name == "dialogo"] == [
        ("A", Box(8 + dx, 112 + dy, 144, 8)), ("B", Box(8 + dx, 128 + dy, 144, 8)),
    ]
    assert not state.actions
    for y, width in enumerate((7, 7, 5, 3, 1), start=129):
        pixels[y, 147-width//2:148+width//2] = 0
    continued = observe()
    assert continued.dialogue_continuation == Box(144 + dx, 128 + dy, 8, 8)
    assert continued.text == ("A", "B")
    assert continued.located_text[1].box == Box(8 + dx, 128 + dy, 136, 8)
    # Una esquina visible dañada o el divisor de un menú invalidan el diálogo.
    corner_x = 153 if dx < 0 else 1
    pixels[98, corner_x] = 255
    damaged = observe()
    assert not damaged.text and damaged.dialogue_continuation is None
    pixels[98, corner_x] = 0
    window(pixels, Box(64, 96, 96, 48))
    menu = observe()
    assert not menu.text and menu.dialogue_continuation is None


@pytest.mark.parametrize("elapsed, expected", [(120, Scene.BATTLE), (121, Scene.DIALOGUE)])
def test_static_frames_do_not_extend_battle_entry_after_wipe(elapsed, expected):
    dialogue = np.full((144, 160), 255, dtype=np.uint8)
    box = Box(0, 96, 160, 48)
    window(dialogue, box)
    dialogue[16:32, 16:32] = 0
    structural = StructuralSceneRecognizer(WindowGeometry(frame(dialogue), box))
    assert structural.observe(frame(dialogue)).scene is Scene.DIALOGUE
    reader = TemporalSceneRecognizer(structural, max_gap=32)

    def observe(number, image):
        return reader.observe(ScreenFrame(number, 160, 144, frame(image).rgb)).scene

    wipe = np.full_like(dialogue, 255)
    for number, rows in enumerate((64, 80, 96)):
        wipe[:rows] = 0
        scene = observe(number, wipe)
    assert scene is Scene.TRANSITION
    for number in (34, 66, 98):
        observe(number, wipe)
    assert observe(2 + elapsed, dialogue) is expected


@pytest.mark.parametrize("gap", [12, 32])
def test_static_map_expires_wipe_motion_without_joining_distant_steps(gap):
    template = np.full((144, 160), 255, dtype=np.uint8)
    box = Box(0, 96, 160, 48)
    window(template, box)
    structural = StructuralSceneRecognizer(WindowGeometry(frame(template), box))
    reader = TemporalSceneRecognizer(structural, max_gap=gap)

    def observe(number, rows):
        image = np.full_like(template, 255)
        image[:rows] = 0
        current = ScreenFrame(number, 160, 144, frame(image).rgb)
        assert structural.observe(current).scene is Scene.MAP
        return reader.observe(current).scene

    assert observe(0, 64) is Scene.MAP
    assert observe(1, 80) is Scene.MAP
    assert observe(gap, 80) is Scene.MAP
    assert observe(gap + 1, 96) is Scene.TRANSITION
    assert observe(2 * gap + 1, 96) is Scene.TRANSITION
    assert observe(2 * gap + 2, 96) is Scene.MAP

    reader.reset()
    observe(0, 64)
    observe(1, 80)
    observe(gap + 1, 80)
    assert observe(gap + 2, 96) is Scene.MAP
    assert observe(gap + 3, 104) is Scene.TRANSITION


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


@pytest.mark.parametrize("panel, expected", [
    (Box(80, 0, 80, 112), Scene.MENU),
    (Box(0, 96, 160, 48), Scene.DIALOGUE),
    (None, Scene.TRANSITION),
])
def test_fade_cannot_resume_after_a_recognized_panel(panel, expected):
    bright = np.tile(np.linspace(80, 255, 160, dtype=np.uint8), (144, 1))
    dark = bright - 50
    template = dark.copy()
    dialogue = Box(0, 96, 160, 48)
    window(template, dialogue)
    reader = TemporalSceneRecognizer(StructuralSceneRecognizer(WindowGeometry(frame(template), dialogue)))

    def observe(number, image):
        return reader.observe(ScreenFrame(number, 160, 144, frame(image).rgb)).scene

    assert observe(0, bright) is Scene.MAP
    assert observe(1, dark) is Scene.TRANSITION
    overlay = dark.copy()
    if panel is not None:
        window(overlay, panel)
    assert observe(2, overlay) is expected
    assert observe(13, dark) is (Scene.MAP if panel is not None else Scene.TRANSITION)
    assert observe(14, dark) is Scene.MAP
    assert observe(15, bright) is Scene.TRANSITION


@pytest.mark.parametrize("changed, brighter, expected", [
    (0, 0, Scene.MAP),
    (64, 0, Scene.MAP),
    (4927, 0, Scene.MAP),
    (4928, 0, Scene.TRANSITION),
    (5000, 401, Scene.MAP),
    (5000, 400, Scene.TRANSITION),
    (14080, 0, Scene.TRANSITION),
])
def test_large_menu_closure_requires_fade_evidence_outside_panel(changed, brighter, expected):
    # Quedan 14.080 píxeles expuestos. El 35 % son 4.928.
    check_panel_closure(Box(80, 0, 80, 112), Scene.MENU, changed, brighter, expected)


@pytest.mark.parametrize("changed, brighter, expected", [
    (512, 0, Scene.MAP),
    (5375, 0, Scene.MAP),
    (5376, 0, Scene.TRANSITION),
    (6000, 481, Scene.MAP),
    (6000, 480, Scene.TRANSITION),
    (15360, 0, Scene.TRANSITION),
])
def test_dialogue_closure_requires_fade_evidence_outside_panel(changed, brighter, expected):
    # El diálogo deja visibles 15.360 píxeles. El 35 % son 5.376.
    check_panel_closure(Box(0, 96, 160, 48), Scene.DIALOGUE, changed, brighter, expected)


def check_panel_closure(panel, scene, changed, brighter, expected):
    terrain = np.tile(np.linspace(80, 200, 160, dtype=np.uint8), (144, 1))
    overlay = terrain.copy()
    panel.crop(overlay).fill(255)
    window(overlay, panel)
    structural = StructuralSceneRecognizer(WindowGeometry(frame(overlay), panel))
    reader = TemporalSceneRecognizer(structural)
    assert reader.observe(frame(overlay)).scene is scene
    exposed = np.ones_like(terrain, dtype=bool)
    panel.crop(exposed).fill(False)
    indices = np.flatnonzero(exposed)
    terrain.flat[indices[:brighter]] += 40
    terrain.flat[indices[brighter:changed]] -= 40
    restored = frame(terrain)
    assert structural.observe(restored).scene is Scene.MAP
    for number in (1, 2):
        assert reader.observe(ScreenFrame(number, 160, 144, restored.rgb)).scene is expected


def test_battle_intro_matches_horizontal_motion_without_matching_white_background():
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    pixels[44:49, 16:21] = 0
    pattern = BattleIntroPattern(frame(pixels), Box(12, 40, 16, 16))
    blank = np.full_like(pixels, 255)
    assert not pattern.matches(blank)
    blank[44:49, 40:45] = 0
    assert pattern.matches(blank)

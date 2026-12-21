import numpy as np
import pytest

from pokemonailab.emulators import Button, ScreenFrame
from pokemonailab.perception import Observation, Scene
from pokemonailab.visual_entities import (
    Box, Entity, EntityRecognizer, SpanishGlyphReader, _masked_matches, text_metrics,
)
from pokemonailab.visual_windows import StructuralSceneRecognizer, TemporalSceneRecognizer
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


def test_trainer_card_checks_calibrated_currency_before_accepting_balance():
    from pokemonailab.visual_fields import locate_fields

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    rng = np.random.default_rng(92)
    tiles = {c: rng.integers(0, 2, (8, 8), dtype=np.uint8) * 255
             for c in sorted(set("DIN./MEDALLAS123₽"))}
    examples = [(c, frame(tile), Box(0, 0, 8, 8)) for c, tile in tiles.items()]
    reader = SpanishGlyphReader(examples)
    legacy = SpanishGlyphReader(example for example in examples if example[0] != "₽")

    def put(x, y, text):
        pixels[y:y+8, x:x+8*len(text)] = np.hstack([tiles[c] for c in text])

    def balances(ocr):
        screen = frame(pixels)
        fields, _ = locate_fields(screen, Scene.MENU, ocr, dialogue=False, moves=False, windows=[])
        return [(name, ocr.read_integer(screen, box, minimum=0, maximum=maximum))
                for name, box, maximum in fields]

    put(16, 32, "DIN./")
    put(56, 72, "MEDALLAS")
    put(64, 32, "123₽")
    assert balances(reader) == balances(legacy) == [("dinero", 123)]
    ambiguous = SpanishGlyphReader([*examples, ("P", frame(tiles["₽"]), Box(0, 0, 8, 8))])
    assert balances(ambiguous) == []
    # Una última cifra incompleta sin símbolo no debe convertir 123 en 12.
    pixels[32:40, 88:96] = 255
    pixels[32:35, 80] ^= 255
    assert balances(reader) == []
    put(64, 32, "123₽")
    pixels[32, 88] ^= 255
    assert reader.read(frame(pixels), Box(88, 32, 8, 8)) == "₽"
    assert balances(reader) == []
    put(64, 32, "123A")
    assert balances(reader) == []
    put(64, 32, "123123₽")
    assert balances(reader) == [("dinero", 123123)]


@pytest.mark.parametrize(("panel", "marker", "labels"), [
    (Box(56, 72, 104, 24), (64, 80), [(104, 0, "DIN."), (16, 8, "COMPRAR")]),
    (Box(32, 16, 128, 88), (112, 56), [(8, 128, "RETIRAR?")]),
    (Box(120, 72, 40, 24), (128, 80), []),
])
def test_quantity_marker_differs_from_keyboard_letters(panel, marker, labels):
    from pokemonailab.visual_fields import locate_fields

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    rng = np.random.default_rng(38)
    alphabet = "xX07" + "".join(word for _, _, word in labels)
    tiles = {c: rng.integers(0, 2, (8, 8), dtype=np.uint8) * 255 for c in sorted(set(alphabet))}
    tiles["×"] = tiles["x"].copy()
    tiles["×"][0, :2] ^= 255
    examples = [(c, frame(tile), Box(0, 0, 8, 8)) for c, tile in tiles.items()]
    reader = SpanishGlyphReader(examples)
    legacy = SpanishGlyphReader(e for e in examples if e[0] != "×")
    for left, top, word in labels:
        pixels[top:top+8, left:left+8*len(word)] = np.hstack([tiles[c] for c in word])
    x, y = marker
    pixels[y:y+8, x+8:x+24] = np.hstack([tiles["0"], tiles["7"]])

    def quantities(tile, ocr=reader, windows=(panel,)):
        pixels[y:y+8, x:x+8] = tile
        screen = frame(pixels)
        fields, _ = locate_fields(screen, Scene.MENU, ocr, dialogue=False, moves=False, windows=windows)
        return [(box, ocr.read_integer(screen, box, minimum=0, maximum=maximum))
                for name, box, maximum in fields if name == "cantidad"]

    expected = [(Box(x+8, y, 16, 8), 7)]
    assert quantities(tiles["×"], legacy) == expected
    assert quantities(tiles["×"]) == expected
    assert not quantities(tiles["×"], windows=())
    assert not quantities(tiles["x"])
    assert not quantities(tiles["X"])
    ambiguous = SpanishGlyphReader([*examples, ("x", frame(tiles["×"]), Box(0, 0, 8, 8))])
    assert not quantities(tiles["×"], ambiguous)
    damaged = tiles["×"].copy()
    damaged[1, 0] ^= 255
    assert reader.read(frame(damaged), Box(0, 0, 8, 8)) == "×"
    assert not quantities(damaged)


def test_pc_spinner_takes_priority_over_list_even_with_unreadable_marker():
    from pokemonailab.visual_fields import locate_fields

    listing, spinner = Box(32, 16, 128, 88), Box(120, 72, 40, 24)
    labels = {
        Box(8, 128, 64, 8): "RETIRAR?", Box(48, 32, 64, 8): "ARTÍCULO",
        Box(112, 40, 8, 8): "×", Box(128, 80, 8, 8): "×",
    }

    class Glyphs:
        def read(self, frame, box):
            return labels.get(box, "")

    screen = frame(np.full((144, 160), 255, dtype=np.uint8))

    def fields(*boxes):
        return locate_fields(screen, Scene.MENU, Glyphs(), dialogue=False, moves=False, windows=boxes)

    assert fields(listing) == (
        [("cantidad", Box(120, 40, 16, 8), 99)],
        [("nombre", Box(48, 32, 64, 8), "ARTÍCULO")],
    )
    assert fields(listing, spinner) == ([("cantidad", Box(136, 80, 16, 8), 99)], [])
    labels.pop(Box(128, 80, 8, 8))
    assert fields(spinner, listing) == ([], [])


def test_ocr_metrics_count_missing_numeric_fields_as_errors():
    result = text_metrics([("HOLA ROJO", "HOLA ROJA")], [(5, 5), (None, 19), (7, 9)])
    assert result["character_error_rate"] == 1 / 9
    assert result["word_error_rate"] == 0.5
    assert result["numeric_accuracy"] == 1 / 3
    assert result["numeric_abstentions"] == 1
    assert result["numeric_incorrect"] == 1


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


def test_shop_includes_exit_once_and_hides_options_behind_item_list():
    class Model:
        def observe(self, frame):
            return Observation(Scene.MENU, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            boxes = [Box(0, 0, 88, 56)]
            if frame.frame_number == 1:
                boxes.append(Box(32, 16, 128, 88))
            if frame.frame_number == 2:
                boxes.append(Box(56, 72, 104, 24))
            return boxes

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    options = [("COMPRAR", 8), ("VENDER", 24), ("¡ADIÓS!", 40)]
    rng = np.random.default_rng(42)
    alphabet = {c: rng.integers(0, 2, (8, 8), dtype=np.uint8) * 255
                for c in sorted(set("".join(word for word, _ in options)))}
    for word, y in options:
        pixels[y:y+8, 16:16+len(word)*8] = np.hstack([alphabet[c] for c in word])
    ocr = SpanishGlyphReader((c, frame(tile), Box(0, 0, 8, 8)) for c, tile in alphabet.items())
    reader = VisualStateReader(Model(), Windows(), ocr=ocr)

    def buttons(number=0):
        state = reader.observe(frame(pixels, number))
        return [d.box for d in state.entities if d.entity == Entity.MENU_OPTION]

    expected = [Box(16, 8, 56, 8), Box(16, 24, 48, 8), Box(16, 40, 56, 8)]
    assert buttons() == expected
    assert buttons(1) == []
    reader.entities = EntityRecognizer([(Entity.MENU_OPTION, frame(pixels), expected[-1])])
    assert sorted(buttons(), key=lambda box: box.y) == expected
    assert buttons(1) == []
    assert buttons(2) == []
    pixels[40:48, 16:72] = 255
    assert buttons() == expected[:2]


@pytest.mark.parametrize("quantity", [Box(56, 72, 104, 24), Box(120, 72, 40, 24)], ids=["shop", "pc"])
def test_quantity_hides_parent_item_and_repeated_name_without_ocr(quantity):
    class Model:
        def observe(self, frame):
            return Observation(Scene.MENU, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            listing = Box(32, 16, 128, 88)
            # El diálogo puede cubrir las esquinas inferiores de la lista.
            receipt = [quantity, Box(0, 96, 160, 48)]
            return ([listing], [listing, quantity], receipt, [*receipt, Box(112, 32, 48, 40)])[frame.frame_number]

    pixels = np.random.default_rng(72).integers(0, 2, (144, 160), dtype=np.uint8) * 255
    parent, product = Box(16, 8, 56, 8), Box(48, 32, 72, 8)
    leave = Box(48, 48, 40, 8)
    templates = EntityRecognizer([(Entity.MENU_OPTION, frame(pixels), b) for b in (parent, product, leave)])
    reader = VisualStateReader(Model(), Windows(), entities=templates)

    def options(number):
        state = reader.observe(frame(pixels, number))
        return [d.box for d in state.entities if d.entity == Entity.MENU_OPTION]

    assert sorted(options(0), key=lambda box: box.y) == [product, leave]
    assert options(1) == []
    pixels[112:120, 16:88] = product.crop(pixels)
    assert options(2) == []
    answer = Box(128, 40, 16, 8)
    reader.entities = EntityRecognizer([(Entity.MENU_OPTION, frame(pixels), b) for b in (parent, product, answer)])
    assert options(3) == [answer]


def test_team_option_requires_both_cells_and_all_three_command_labels():
    panel = Box(64, 96, 96, 48)
    team = Box(128, 112, 16, 8)

    class Model:
        def observe(self, frame):
            return Observation(Scene.BATTLE, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            return [panel] if not frame.frame_number else []

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    rng = np.random.default_rng(16)
    glyphs = {c: rng.integers(0, 2, (8, 8), dtype=np.uint8) * 255 for c in "LUCHAOBJ.ES"}
    ocr = SpanishGlyphReader((c, frame(tile), Box(0, 0, 8, 8)) for c, tile in glyphs.items())
    for x, y, label in [(80, 112, "LUCHA"), (80, 128, "OBJ."), (128, 128, "ESC")]:
        pixels[y:y+8, x:x+len(label)*8] = np.hstack([glyphs[c] for c in label])
    reader = VisualStateReader(Model(), Windows(), ocr=ocr)

    def options():
        return [d.box for d in reader.observe(frame(pixels)).entities if d.entity == Entity.MENU_OPTION]

    assert len(options()) == 3
    pixels[112:120, 128:136] = 255 - np.eye(8, dtype=np.uint8) * 255
    assert team not in options()
    pixels[112:120, 136:144] = pixels[112:120, 128:136]
    assert team not in options()
    pixels[112:120, 136:144] = np.fliplr(pixels[112:120, 128:136])
    assert len(options()) == 4 and team in options()
    assert {Button.LEFT, Button.RIGHT} <= set(reader.observe(frame(pixels)).actions)
    assert not reader.observe(frame(pixels, 1)).entities
    pixels[128:136, 128:152] = 255
    assert team not in options()
    pixels[128:136, 128:152] = np.hstack([glyphs[c] for c in "ESC"])
    reader.entities = EntityRecognizer([(Entity.MENU_OPTION, frame(pixels), team)])
    assert options().count(team) == 1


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
    assert Button.LEFT not in state.actions and Button.RIGHT not in state.actions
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


@pytest.mark.parametrize("count", [1, 24, 25, 120, 192])
def test_masked_search_matches_exhaustive_scores_and_order(count):
    rng = np.random.default_rng(42)
    template = rng.integers(0, 256, (12, 16)).astype(np.float32)
    pixels = rng.integers(0, 256, (42, 51)).astype(np.float32)
    mask = np.zeros_like(template, dtype=bool)
    mask.flat[rng.choice(template.size, count, replace=False)] = True
    pixels[5:17, 7:23] = template
    pixels[-12:, -16:] = template
    y, x = np.argwhere(mask)[0]
    pixels[-12+y, -16+x] += 1 if template[y, x] < 255 else -1
    windows = np.lib.stride_tricks.sliding_window_view(pixels, template.shape)
    full = 1 - np.abs(windows[:, :, mask] - template[mask]).mean(axis=-1) / 255
    for threshold in (1, .97, .5, float(full[-1, -1])):
        expected = [(y, x, full[y, x]) for y, x in np.argwhere(full >= threshold)]
        assert list(_masked_matches(pixels, template, mask, threshold)) == expected


def test_unsampled_pixels_can_reject_a_masked_candidate():
    template = np.zeros((12, 16), dtype=np.uint8)
    reader = EntityRecognizer([], masked=[
        (Entity.NPC, frame(template), Box(0, 0, 16, 12), bytes([1]) * template.size),
    ])
    # Un error en cualquier posición debe impedir la coincidencia exacta.
    for index in range(template.size):
        image = template.copy()
        image.flat[index] = 255
        assert not reader.observe(frame(image), threshold=1)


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
            if box == Box(80, 56, 80, 8):
                return "LUNA"
            return code if box == Box(120, 64, 24, 8) and max_errors == 0 else ""

    reader = VisualStateReader(Model(), Windows(), ocr=Glyphs())
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    hidden = reader.observe(frame(pixels))
    assert not hidden.entities and not hidden.located_text
    x, y = 95, 74
    pixels[y, x+1:x+49] = pixels[y+3, x+1:x+49] = 0
    pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0
    visible = reader.observe(frame(pixels))
    assert any(entity.entity is Entity.STATUS_CONDITION for entity in visible.entities) == (code != "ABC")
    assert [t.value for t in visible.located_text if t.name == "nombre"] == (["LUNA"] if code != "ABC" else [])
    assert not visible.numeric


@pytest.mark.parametrize("scene,dx,dy", [
    (Scene.BATTLE, 0, 0), (Scene.BATTLE, 5, 0), (Scene.BATTLE, 0, -7), (Scene.MENU, 0, 0),
])
def test_health_points_keep_hundreds_and_reject_damaged_digits(scene, dx, dy):
    class Model:
        def observe(self, frame):
            return Observation(scene, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            return []

    rng = np.random.default_rng(42)
    glyphs = {c: rng.integers(0, 2, (8, 8), dtype=np.uint8) * 255 for c in "0123456789/ESTADOUQ"}
    glyphs[" "] = np.full((8, 8), 255, dtype=np.uint8)
    ocr = SpanishGlyphReader((c, frame(tile), Box(0, 0, 8, 8)) for c, tile in glyphs.items())
    reader = VisualStateReader(Model(), Windows(), ocr=ocr)
    pixels = np.full((144, 160), 255, dtype=np.uint8)

    def write(x, y, text):
        pixels[y:y+8, x:x+8*len(text)] = np.hstack([glyphs[c] for c in text])

    def health():
        return {n.name: (n.box, n.value) for n in reader.observe(frame(pixels)).numeric
                if n.name in ("ps_actual", "ps_maximo")}

    if scene is Scene.MENU:
        write(72, 48, "ESTADO")
        write(8, 72, "ATAQUE")
        x, y = 96, 32
    else:
        for left, top in ((31 + dx, 18 + dy), (95 + dx, 74 + dy)):
            pixels[top, left+1:left+49] = pixels[top+3, left+1:left+49] = 0
            pixels[top+1:top+3, left] = pixels[top+1:top+3, left+49] = 0
        x, y = 88 + dx, 80 + dy

    write(x, y, "123/240")
    assert health() == {"ps_actual": (Box(x, y, 24, 8), 123), "ps_maximo": (Box(x+32, y, 24, 8), 240)}
    pixels[y, x] ^= 255
    assert health() == {"ps_actual": (Box(x, y, 24, 8), None), "ps_maximo": (Box(x+32, y, 24, 8), 240)}
    write(x, y, "  7/100")
    assert health() == {"ps_actual": (Box(x+8, y, 16, 8), 7), "ps_maximo": (Box(x+32, y, 24, 8), 100)}
    pixels[y, x+32] ^= 255
    assert health()["ps_maximo"][1] is None
    write(x, y, "123 240")
    assert not health()


@pytest.mark.parametrize("offset", [-7, -2, 1, 6, 7])
def test_shifted_name_needs_exact_glyphs_and_does_not_move_level(offset):
    class Model:
        def observe(self, frame):
            return Observation(Scene.BATTLE, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            return []

    rng = np.random.default_rng(23)
    tiles = {c: rng.integers(0, 2, (8, 8), dtype=np.uint8) * 255 for c in "AB:6"}
    ocr = SpanishGlyphReader((c, frame(tile), Box(0, 0, 8, 8)) for c, tile in tiles.items())
    reader = VisualStateReader(Model(), Windows(), ocr=ocr)
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    start = 8 + offset
    pixels[:8, start:start+16] = np.hstack([tiles["A"], tiles["B"]])
    pixels[8:16, 32:48] = np.hstack([tiles[":"], tiles["6"]])

    def fields():
        state = reader.observe(frame(pixels))
        names = [(t.box, t.value) for t in state.located_text if t.name == "nombre"]
        levels = [d.box for d in state.entities if d.entity is Entity.LEVEL_INDICATOR]
        return names, levels

    # La barra del jugador no sirve de referencia para el rival.
    pixels[74, 96:144] = pixels[77, 96:144] = 0
    pixels[75:77, 95] = pixels[75:77, 144] = 0
    assert fields() == ([], [])
    pixels[18, 32:80] = pixels[21, 32:80] = 0
    pixels[19:21, 31] = pixels[19:21, 80] = 0
    level = Box(32, 8, 16, 8)
    assert fields() == ([(Box(start, 0, 80, 8), "AB")], [level])
    pixels[0, start] ^= 255
    assert fields() == ([], [level])
    pixels[8, 40] ^= 255
    assert fields() == ([], [])


def test_shifted_name_rejects_two_exact_alignments():
    from pokemonailab.visual_fields import _shifted_battle_name

    pixels = np.full((8, 160), 255, dtype=np.uint8)
    pixels[1:7, 14] = 0
    screen = frame(pixels)
    ocr = SpanishGlyphReader([("A", screen, Box(10, 0, 8, 8)), ("B", screen, Box(11, 0, 8, 8))])
    assert _shifted_battle_name(screen, ocr, 8, 0) is None


@pytest.mark.parametrize("dx,cut", [(1, 2), (-1, 5), (2, 4), (-2, 3)])
def test_split_level_needs_two_shifted_bars_an_exact_name_and_exact_digits(dx, cut):
    class Windows:
        def locate(self, frame):
            return []

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    rng = np.random.default_rng(42)
    tiles = {c: np.pad(rng.integers(0, 2, (8, 4), dtype=np.uint8) * 255,
                       ((0, 0), (2, 2)), constant_values=255) for c in "A:72"}
    ocr = SpanishGlyphReader((c, frame(tile), Box(0, 0, 8, 8)) for c, tile in tiles.items())
    windows = Windows()
    reader = VisualStateReader(StructuralSceneRecognizer(windows), windows, ocr=ocr)
    pixels[:8, 8:16] = tiles["A"]
    row = np.hstack([tiles[c] for c in ":72"])
    pixels[8:8+cut, 32:56] = row[:cut]
    pixels[8+cut:16, 32+dx:56+dx] = row[cut:]
    for x, y in ((31 + dx, 18), (95 + dx, 74)):
        pixels[y, x+1:x+49] = pixels[y+3, x+1:x+49] = 0
        pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0

    def levels(image):
        state = reader.observe(frame(image))
        return [n.value for n in state.numeric if n.name == "nivel" and n.value is not None]

    assert levels(pixels) == [72]
    indicators = [d.box for d in reader.observe(frame(pixels)).entities if d.entity == Entity.LEVEL_INDICATOR]
    assert indicators == [Box(32 + min(dx, 0), 8, 24 + abs(dx), 8)]
    for x, y in ((10, 4), (43, 8), (51+dx, 15)):
        damaged = pixels.copy()
        damaged[y, x] ^= 255
        assert not levels(damaged)
    pixels[74:78] = 255
    assert not levels(pixels)


def test_split_level_rejects_competing_exact_values():
    from pokemonailab.visual_fields import split_opponent_level

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    pixels[:8, 10:12] = 0
    pixels[8:16, 44] = 0
    first = pixels[8:16, 40:48].copy()
    first[2:] = pixels[10:16, 41:49]
    second = first.copy()
    second[2] = pixels[10, 40:48]
    tiles = {"A": pixels[:8, 8:16], "2": first, "3": second}
    entries = [(c, frame(tile), Box(0, 0, 8, 8)) for c, tile in tiles.items()]
    assert split_opponent_level(frame(pixels), SpanishGlyphReader(entries[:2]), 1) == 2
    ocr = SpanishGlyphReader(entries)
    assert split_opponent_level(frame(pixels), ocr, 1) is None


def test_menu_status_and_next_level_are_separate_from_current_level():
    class Menu:
        def observe(self, frame):
            return Observation(Scene.MENU, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            return []

    rng = np.random.default_rng(34)
    tiles = {c: rng.integers(0, 2, (8, 8), dtype=np.uint8) * 255 for c in "ESTADONVPUI.GXL:9"}
    tiles[" "] = np.full((8, 8), 255, dtype=np.uint8)
    ocr = SpanishGlyphReader((c, frame(tile), Box(0, 0, 8, 8)) for c, tile in tiles.items())
    reader = VisualStateReader(Menu(), Windows(), ocr=ocr)
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    pixels[48:56, 72:152] = np.hstack([tiles[c] for c in "ESTADO ENV"])

    def boxes(label):
        return [d.box for d in reader.observe(frame(pixels)).entities if d.entity == label]

    assert not boxes(Entity.STATUS_CONDITION)
    pixels[[26, 29], 104:152] = 0
    pixels[27:29, [103, 152]] = 0
    assert boxes(Entity.STATUS_CONDITION) == [Box(128, 48, 24, 8)]
    pixels[49, 130] ^= 255
    assert not boxes(Entity.STATUS_CONDITION)
    pixels[:] = 255
    pixels[24:32, 72:152] = np.hstack([tiles[c] for c in "PUNTOS EXP"])
    pixels[48:56, 120:144] = np.hstack([tiles[c] for c in "A:9"])
    assert not boxes(Entity.LEVEL_INDICATOR)
    pixels[40:48, 72:144] = np.hstack([tiles[c] for c in "SIG.NIVEL"])
    assert boxes(Entity.LEVEL_INDICATOR) == [Box(128, 48, 16, 8)]
    assert not any(n.name == "nivel" for n in reader.observe(frame(pixels)).numeric)
    pixels[48, 137] ^= 255
    assert not boxes(Entity.LEVEL_INDICATOR)


@pytest.mark.parametrize("dx,dy", [(0, 0), (4, 0), (-4, 0), (0, 7), (0, -7),
                                    (8, 0), (-8, 0), (0, 8), (0, -8)])
def test_battle_fields_follow_two_complete_bars_and_omit_clipped_names(dx, dy):
    class Windows:
        def locate(self, frame):
            return []

    pixels = np.full((144, 160), 255, dtype=np.uint8)
    for x, y in ((31, 18), (95, 74)):
        pixels[y, x+1:x+49] = pixels[y+3, x+1:x+49] = 0
        pixels[y+1:y+3, x] = pixels[y+1:y+3, x+49] = 0

    glyphs = {}
    for i, character in enumerate("A:5/ENV"):
        glyph = np.full((8, 8), 255, dtype=np.uint8)
        glyph[i, :] = 0
        glyphs[character] = glyph
    ocr = SpanishGlyphReader((char, frame(glyph), Box(0, 0, 8, 8)) for char, glyph in glyphs.items())
    windows = Windows()
    reader = VisualStateReader(StructuralSceneRecognizer(windows), windows, ocr=ocr)

    def observe():
        # Rellena los bordes sin traer píxeles desde el extremo opuesto.
        padded = np.pad(pixels, 8, constant_values=255)
        return reader.observe(frame(padded[8-dy:152-dy, 8-dx:168-dx]))

    for x, y, label in ((8, 0, "A"), (80, 56, "A"), (32, 8, ":5"), (112, 64, ":5"),
                        (96, 80, "55/ 55")):
        for i, char in enumerate(label):
            if char != " ":
                pixels[y:y+8, x+i*8:x+i*8+8] = glyphs[char]

    state = observe()
    assert state.scene.scene is Scene.BATTLE
    assert [(n.name, n.box, n.value) for n in state.numeric] == [
        ("nivel", Box(40 + dx, 8 + dy, 16, 8), 5),
        ("nivel", Box(120 + dx, 64 + dy, 16, 8), 5),
        ("ps_actual", Box(96 + dx, 80 + dy, 16, 8), 55),
        ("ps_maximo", Box(128 + dx, 80 + dy, 16, 8), 55),
    ]
    assert [t.box for t in state.located_text if t.name == "nombre"] == [
        Box(x + dx, y + dy, 80, 8) for x, y in ((8, 0), (80, 56)) if y + dy >= 0 and x + dx + 80 <= 160
    ]
    assert [d.box for d in state.entities if d.entity is Entity.LEVEL_INDICATOR] == [
        Box(32 + dx, 8 + dy, 16, 8), Box(112 + dx, 64 + dy, 16, 8)
    ]
    pixels[64:72, 112:120] = 255
    pixels[64:72, 120:144] = np.hstack([glyphs[c] for c in "ENV"])
    altered = observe()
    assert [d.box for d in altered.entities if d.entity is Entity.STATUS_CONDITION] == [
        Box(120 + dx, 64 + dy, 24, 8)
    ]
    assert altered.located_text == state.located_text
    assert [n.box for n in altered.numeric if n.name == "nivel"] == [Box(40 + dx, 8 + dy, 16, 8)]
    pixels[18:22] = 255
    assert observe().scene.scene is not Scene.BATTLE

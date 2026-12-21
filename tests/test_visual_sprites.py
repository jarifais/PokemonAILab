import numpy as np
import pytest

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Observation, Scene
from pokemonailab.visual_entities import Box, Detection, Entity, EntityRecognizer
from pokemonailab.visual_sprites import VisualSpriteSegmenter, _silhouettes
from pokemonailab.visual_state import VisualStateReader
from pokemonailab.visual_terrain import Terrain, TerrainObservation, TileTerrainRecognizer
from pokemonailab.visual_windows import StructuralSceneRecognizer, WindowGeometry


def frame(image):
    height, width = image.shape
    rgb = np.repeat(image[:, :, None], 3, axis=2)
    return ScreenFrame(0, width, height, rgb.tobytes())


def tiled_scene():
    rng = np.random.default_rng(42)
    floor = rng.choice([85, 153, 255], (8, 8)).astype(np.uint8)
    detector = VisualSpriteSegmenter([(frame(floor), Box(0, 0, 8, 8))])
    return detector, np.tile(floor, (18, 20))


def player_scene():
    rng = np.random.default_rng(117)
    pose = rng.choice([0, 85, 153], (16, 16)).astype(np.uint8)
    mask = np.ones_like(pose)
    mask[:, :2] = mask[:, -2:] = 0
    player = (Entity.PLAYER, frame(pose), Box(0, 0, 16, 16), mask.tobytes())
    image = np.full((144, 160), 255, dtype=np.uint8)
    image[60:76, 64:80] = pose
    grass = rng.choice([0, 85, 153, 255], (4, 16))
    image[68:72, 64:80] = image[36:40, 16:32] = grass
    return image, EntityRecognizer([], masked=[player])


def test_player_requires_head_grass_and_visible_feet():
    image, detector = player_scene()
    assert not detector.observe(frame(image))
    assert detector.player_in_grass(frame(image)).box == Box(64, 60, 16, 16)
    assert EntityRecognizer([]).player_in_grass(frame(image)) is None
    assert detector.player_in_grass(frame(image[:80])) is None
    image[60, 64] ^= 255  # Fondo fuera de la máscara.
    assert detector.player_in_grass(frame(image))
    image[60, 66] ^= 255
    assert detector.player_in_grass(frame(image)) is None
    image[60, 66] ^= 255
    # Una segunda franja igual explica los pies como parte del terreno.
    image[100:108, 96:112] = image[68:76, 64:80]
    assert detector.player_in_grass(frame(image)) is None
    image[100:108, 96:112] = 255
    image[36:40, 16:32] = 255
    assert detector.player_in_grass(frame(image)) is None
    image[68:72, 64:80] = 255
    assert detector.player_in_grass(frame(image)) is None


def test_wipe_can_hide_feet_but_not_the_head_or_the_grass_reference():
    image, detector = player_scene()
    for row in range(9):
        length = (18 - row) * 8
        # El frente superior se interrumpe junto a la cabeza.
        upper = 80 if row == 7 else length
        image[8*row:8*row+8, -upper:] = 0
        image[136-8*row:144-8*row, :length] = 0
    calibration = np.random.default_rng(42).integers(0, 256, (144, 160), dtype=np.uint8)
    geometry = WindowGeometry(frame(calibration), Box(0, 96, 160, 48))
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry, entities=detector)
    state = reader.observe(frame(image))
    assert state.scene.scene == Scene.TRANSITION
    assert [hit.entity for hit in state.entities] == [Entity.PLAYER]
    image[60, 66] ^= 255
    assert not reader.observe(frame(image)).entities
    image[60, 66] ^= 255
    image[36:40, 16:32] = 255
    assert not reader.observe(frame(image)).entities


def test_player_in_grass_respects_windows_and_adjacent_npc():
    image, detector = player_scene()

    class Model:
        scene = Scene.MAP

        def observe(self, frame):
            return Observation(self.scene, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        boxes = []

        def locate(self, frame):
            return self.boxes

    class Sprites:
        def observe(self, frame, *, occluded, actors):
            assert actors == [Box(64, 60, 16, 16)]
            return [Detection(Entity.NPC, Box(48, 60, 16, 16), 0.9)]

    model, windows = Model(), Windows()
    reader = VisualStateReader(model, windows, entities=detector, sprites=Sprites())
    state = reader.observe(frame(image))
    assert [d.entity for d in state.entities] == [Entity.PLAYER, Entity.NPC]
    reader.sprites = None
    model.scene = Scene.DIALOGUE
    windows.boxes = [Box(0, 96, 160, 48)]
    assert any(d.entity == Entity.PLAYER for d in reader.observe(frame(image)).entities)
    windows.boxes.append(Box(72, 56, 88, 40))
    assert not any(d.entity == Entity.PLAYER for d in reader.observe(frame(image)).entities)
    windows.boxes = []
    model.scene = Scene.BATTLE
    assert not any(d.entity == Entity.PLAYER for d in reader.observe(frame(image)).entities)


def test_segmenter_proposes_novel_actor_and_respects_visual_exclusions():
    detector, image = tiled_scene()
    assert not detector.observe(frame(image))
    # Una silueta que nunca se ha registrado como patrón de NPC.
    y, x = np.indices((12, 12))
    sprite = abs(x - 5) + abs(y - 5) <= 8
    image[35:47, 105:117][sprite] = 0
    box = Box(103, 33, 16, 16)
    hits = detector.observe(frame(image))
    assert len(hits) == 1 and hits[0].box.iou(box) >= .5
    assert not detector.observe(frame(image), actors=(box,))
    assert not detector.observe(frame(image), occluded=(Box(96, 24, 32, 32),))
    image[:35] = 0
    assert not detector.observe(frame(image))


@pytest.mark.parametrize("left, wall", [(97, 80), (99, 112)])
@pytest.mark.parametrize("dx, dy", [(0, 0), (3, 5)])
def test_sprite_padding_does_not_cover_adjacent_terrain(left, wall, dx, dy):
    detector, image = tiled_scene()
    y, x = np.indices((12, 12))
    image[35:47, left:left+12][abs(x - 5.5) + abs(y - 5.5) <= 7] = 0
    sample = frame(np.roll(image, (dy, dx), axis=(0, 1)))
    block = Box(wall + dx, 32 + dy, 16, 16)
    centered, = detector.observe(sample)
    assert centered.box.iou(block) > 0
    fitted, = detector.observe(sample, occluded=(block,))
    assert fitted.box == Box(96 + dx, centered.box.y, 16, 16)
    assert not detector.observe(sample, occluded=(fitted.box,))


def test_segmenter_keeps_visible_part_at_top_and_checks_black_border():
    detector, image = tiled_scene()
    y, x = np.indices((12, 12))
    shape = abs(x - 5.5) + abs(y - 5.5) <= 7
    for row, expected in ((0, Box(103, 0, 16, 12)), (4, Box(103, 2, 16, 16))):
        sample = image.copy()
        sample[row:row+12, 105:117][shape] = 0
        assert [hit.box for hit in detector.observe(frame(sample))] == [expected]
        assert not detector.observe(frame(sample), occluded=(Box(96, 0, 32, 16),))
        if row:
            sample[:row] = 0
            assert not detector.observe(frame(sample))


def test_sparse_top_fragment_needs_visible_plain_floor_and_connected_ink():
    residual = np.zeros((24, 32), dtype=bool)
    residual[:12, 10:12] = True
    residual[6, 12:22] = True
    excluded = np.zeros_like(residual)
    pixels = np.full(residual.shape, 3, np.uint8)
    pixels[residual] = 0
    assert not list(_silhouettes(residual, excluded, pixels))
    pixels[:12, 12:15] = 0
    assert list(_silhouettes(residual, excluded, pixels)) == [(10, 0, 12, 12)]
    assert not list(_silhouettes(residual, excluded, pixels, at_top=False))
    excluded[12, 16] = True
    assert not list(_silhouettes(residual, excluded, pixels))
    excluded[:] = False
    pixels[4, 8] = 0
    assert not list(_silhouettes(residual, excluded, pixels))


def test_segmenter_rejects_aligned_strip_and_framed_facade():
    detector, image = tiled_scene()
    for row, height in ((8, 8), (33, 11)):
        y, x = np.indices((height, 16))
        sample = image.copy()
        shape = (y == 0) | (y == height - 1) | (x % 3 == 0)
        if height == 8:
            shape = (x + y) % 2 == 0
        sample[row:row+height, 112:128][shape] = 0
        assert not detector.observe(frame(sample))


def test_segmenter_joins_fragments_only_across_visible_background():
    detector, image = tiled_scene()
    image[35:40, 106:118] = 0
    assert not detector.observe(frame(image))
    background = image[41].copy()
    image[41:46, 106:118] = 0
    hits = detector.observe(frame(image))
    assert [(hit.entity, hit.box) for hit in hits] == [(Entity.NPC, Box(104, 32, 16, 16))]

    # La fila intermedia puede pertenecer a una ventana o a otra figura.
    strip = Box(106, 40, 12, 1)
    assert not detector.observe(frame(image), occluded=(strip,))
    assert not detector.observe(frame(image), actors=(strip,))
    image[41] = background
    assert not detector.observe(frame(image))


def test_segmenter_rejects_repeated_shelf_edges_and_oversized_groups():
    detector, image = tiled_scene()
    for y, h in ((35, 4), (40, 2), (43, 4)):
        image[y:y+h, 107:117] = 0
    assert not detector.observe(frame(image))
    detector, image = tiled_scene()
    for y in (35, 41, 47):
        image[y:y+5, 107:117] = 0
    assert not detector.observe(frame(image))


def test_fragments_at_repeated_shelf_seam_do_not_form_an_npc():
    pixels = np.random.default_rng(16).integers(0, 4, (24, 64), dtype=np.uint8)
    pixels[:, 32:] = pixels[:, :32]
    excluded = np.zeros_like(pixels, dtype=bool)
    residual = np.zeros_like(excluded)
    # Dos fragmentos separados por una columna del fondo.
    residual[6:15, 26:30] = True
    residual[10:16, 31:37] = True
    assert not list(_silhouettes(residual, excluded, pixels))
    excluded[0, 0] = True
    assert list(_silhouettes(residual, excluded, pixels)) == [(26, 6, 11, 10)]
    excluded[0, 0] = False
    pixels[0, 0] ^= 1
    assert list(_silhouettes(residual, excluded, pixels)) == [(26, 6, 11, 10)]


def test_diagonal_terrain_fragments_stay_within_separate_tiles():
    detector, image = tiled_scene()
    # Mismo tamaño conjunto que una figura, sin trazos entre celdas.
    image[35:40, 98:104] = 0
    image[41:46, 104:110] = 0
    assert not detector.observe(frame(image))


def test_sparse_lower_fragment_requires_a_visible_repeated_strip():
    detector, image = tiled_scene()
    image[34:39, 106:118] = 0
    image[43, 106:118] = 0
    image[41:46, 110:114:3] = 0
    hits = detector.observe(frame(image))
    assert [(hit.entity, hit.box) for hit in hits] == [(Entity.NPC, Box(104, 32, 16, 16))]
    assert not detector.observe(frame(image), occluded=(Box(106, 39, 12, 2),))
    # Una banda distinta en ambos bloques vecinos invalida la unión.
    for x in (90, 122):
        image[39:41, x:x+12] = 255
    assert not detector.observe(frame(image))


def test_full_terrain_block_precedes_residual_but_one_tile_does_not():
    detector, image = tiled_scene()
    y, x = np.indices((12, 12))
    image[35:47, 105:117][abs(x - 5) + abs(y - 5) <= 8] = 0
    sample = frame(image)
    block = Box(103, 33, 16, 16)
    assert len(detector.observe(sample)) == 1
    calibration = np.random.default_rng(7).integers(0, 256, (144, 160), dtype=np.uint8)
    geometry = WindowGeometry(frame(calibration), Box(0, 96, 160, 48))

    def observe(appearance, region):
        terrain = TileTerrainRecognizer([(appearance, sample, region)])
        reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry,
                                   terrain=terrain, sprites=detector)
        return reader.observe(sample)

    tree = observe(Terrain.TREE, block)
    assert tree.terrain == (TerrainObservation(Terrain.TREE, block),)
    assert not tree.entities
    item = observe(Terrain.ITEM, block)
    assert [hit.entity for hit in item.entities] == [Entity.ITEM]
    partial = observe(Terrain.PATH, Box(104, 32, 8, 8))
    assert not partial.terrain
    assert [hit.entity for hit in partial.entities] == [Entity.NPC]


def test_near_match_to_masked_item_does_not_hide_an_actor():
    detector, image = tiled_scene()
    y, x = np.indices((12, 12))
    image[35:47, 105:117][abs(x - 5) + abs(y - 5) <= 8] = 0
    box = Box(103, 33, 16, 16)
    sample = frame(image)
    mask = np.zeros((16, 16), dtype=np.uint8)
    mask[2:14:2, 2:14:2] = 1
    template = (sample, box, mask.tobytes())
    items = EntityRecognizer([], masked=[(Entity.ITEM, *template)])
    calibration = np.random.default_rng(7).integers(0, 256, (144, 160), dtype=np.uint8)
    geometry = WindowGeometry(frame(calibration), Box(0, 96, 160, 48))
    reader = VisualStateReader(StructuralSceneRecognizer(geometry), geometry,
                               entities=items, sprites=detector)
    image[box.y, box.x] = 0  # Fuera de la máscara.
    assert [d.entity for d in reader.observe(frame(image)).entities] == [Entity.ITEM]
    image[box.y+8, box.x+8] = 85
    changed = frame(image)
    assert [d.entity for d in reader.observe(changed).entities] == [Entity.NPC]
    # Las demás categorías conservan la tolerancia configurada.
    actors = EntityRecognizer([], masked=[(Entity.NPC, *template)])
    assert any(hit.box == box and .97 < hit.confidence < 1 for hit in actors.observe(changed))


@pytest.mark.parametrize("entity", [
    Entity.ITEM, Entity.NPC, Entity.DOOR, Entity.PATH, Entity.OBSTACLE, Entity.INTERACTIVE,
])
def test_map_template_requires_visible_map_even_with_an_exact_match(entity):
    dialogue = Box(0, 96, 160, 48)
    prompt = Box(112, 56, 48, 40)
    masked = entity in (Entity.ITEM, Entity.NPC)
    outside = Box(97, 17, 16, 16) if masked else Box(98, 18, 16, 16)
    inside = Box(120, 64, 16, 16)
    pixels = np.full((144, 160), 255, dtype=np.uint8)
    pattern = np.random.default_rng(59).integers(0, 160, (16, 16), dtype=np.uint8)
    for box in (outside, inside):
        box.crop(pixels)[:] = pattern
    sample = frame(pixels)
    example = (entity, sample, outside)
    if masked:
        mask = np.eye(16, dtype=np.uint8).tobytes()
        templates = EntityRecognizer([], masked=[(*example, mask)])
    else:
        templates = EntityRecognizer([example])

    class Model:
        def observe(self, frame):
            return Observation(self.scene, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            return self.boxes

    model, windows = Model(), Windows()
    reader = VisualStateReader(model, windows, entities=templates)

    def found(scene, *boxes):
        model.scene, windows.boxes = scene, list(boxes)
        return {hit.box for hit in reader.observe(sample).entities if hit.entity == entity}

    assert found(Scene.MAP) == {outside, inside}
    assert found(Scene.DIALOGUE, dialogue) == {outside, inside}
    assert not found(Scene.BATTLE, dialogue)
    assert not found(Scene.BATTLE, Box(64, 96, 96, 48))
    assert found(Scene.MENU, dialogue, prompt) == {outside}
    assert not found(Scene.MENU, Box(0, 0, 160, 144), dialogue)


@pytest.mark.parametrize("entity", [Entity.INTERACTIVE, Entity.NPC, Entity.ITEM, Entity.PLAYER])
def test_shop_panels_hide_only_covered_template_pixels(entity):
    class Model:
        def observe(self, frame):
            return Observation(Scene.MENU, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            return [Box(0, 0, 88, 56), Box(88, 0, 72, 24), Box(0, 96, 160, 48)]

    sample = frame(np.random.default_rng(59).integers(0, 256, (144, 160), dtype=np.uint8))
    seam = Box(80, 8, 16, 16)
    partial = Box(80, 16, 16, 16)
    exposed = Box(48, 64, 16, 16)
    mask = np.ones((16, 16), dtype=np.uint8)
    mask[8:, 8:] = 0

    def found(templates):
        state = VisualStateReader(Model(), Windows(), entities=templates).observe(sample)
        return {hit.box for hit in state.entities if hit.entity == entity}

    assert not found(EntityRecognizer([(entity, sample, seam)]))
    assert not found(EntityRecognizer([], masked=[(entity, sample, partial, mask.tobytes())]))
    mask[8:, 8:] = 1
    assert found(EntityRecognizer([], masked=[(entity, sample, partial, mask.tobytes())])) == {partial}
    assert found(EntityRecognizer([(entity, sample, exposed)])) == {exposed}


def test_hidden_match_cannot_suppress_an_overlapping_visible_template():
    class Model:
        def observe(self, frame):
            return Observation(Scene.DIALOGUE, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            return [Box(0, 96, 160, 48)]

    sample = frame(np.random.default_rng(77).integers(0, 256, (144, 160), dtype=np.uint8))
    hidden = Box(32, 96, 16, 16)
    visible = Box(32, 90, 16, 16)
    templates = EntityRecognizer([(Entity.INTERACTIVE, sample, b) for b in (hidden, visible)])
    assert [hit.box for hit in templates.observe(sample)] == [hidden]
    state = VisualStateReader(Model(), Windows(), entities=templates).observe(sample)
    assert [hit.box for hit in state.entities if hit.entity == Entity.INTERACTIVE] == [visible]


def test_response_menu_keeps_only_actors_outside_its_windows():
    detector, image = tiled_scene()
    y, x = np.indices((12, 12))
    # Distintos desplazamientos para que no formen tres tiles idénticos de fondo.
    for top, left in ((35, 105), (67, 121), (114, 26)):
        image[top:top+12, left:left+12][abs(x - 5) + abs(y - 5) <= 8] = 0
    sample = frame(image)
    assert len(detector.observe(sample)) == 3
    dialogue = Box(0, 96, 160, 48)
    prompt = Box(112, 56, 48, 40)

    class Model:
        def observe(self, frame):
            return Observation(Scene.MENU, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        boxes = [dialogue, prompt]

        def locate(self, frame):
            return self.boxes

    windows = Windows()
    reader = VisualStateReader(Model(), windows, sprites=detector)
    state = reader.observe(sample)
    assert state.scene.scene is Scene.MENU and not state.actions
    hits = [d for d in state.entities if d.entity is Entity.NPC]
    assert len(hits) == 1 and hits[0].box.iou(Box(103, 33, 16, 16)) >= .5
    for boxes in ([prompt], [dialogue, prompt, Box(0, 0, 160, 144)]):
        windows.boxes = boxes
        assert not any(d.entity is Entity.NPC for d in reader.observe(sample).entities)


def test_door_behind_player_is_recovered_in_map_state():
    image, detector = player_scene()
    door = np.random.default_rng(47).choice([0, 85, 153, 255], (16, 16)).astype(np.uint8)
    terrain = TileTerrainRecognizer([(Terrain.DOOR, frame(door), Box(0, 0, 16, 16))])
    image[48:60, 64:80] = door[:12]

    class Model:
        def observe(self, frame):
            return Observation(Scene.MAP, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            return []

    reader = VisualStateReader(Model(), Windows(), terrain=terrain)
    assert not reader.observe(frame(image)).terrain
    reader.entities = detector
    state = reader.observe(frame(image))
    assert state.terrain == (TerrainObservation(Terrain.DOOR, Box(64, 48, 16, 16)),)
    assert [d.entity for d in state.entities] == [Entity.PLAYER, Entity.DOOR]


def test_door_found_by_terrain_and_template_appears_once():
    door = Detection(Entity.DOOR, Box(32, 48, 16, 16), 0.95)

    class Model:
        def observe(self, frame):
            return Observation(Scene.MAP, 0.9, frame.frame_number, frame.sha256)

    class Windows:
        def locate(self, frame):
            return []

    class Catalog:
        def observe(self, frame, *, occluded=()):
            return [door]

        def entities(self, observations):
            return observations

    catalog = Catalog()
    reader = VisualStateReader(Model(), Windows(), entities=catalog, terrain=catalog)
    state = reader.observe(frame(np.full((144, 160), 255, dtype=np.uint8)))
    assert state.entities == (door,)

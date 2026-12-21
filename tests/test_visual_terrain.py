import json
from pathlib import Path

import numpy as np

from pokemonailab.emulators import Button, ScreenFrame
from pokemonailab.visual_entities import Box, Detection, Entity
from pokemonailab.visual_terrain import (
    CameraScroll, Terrain, TerrainObservation, TileTerrainRecognizer, estimate_scroll, visible_scroll,
)


def frame(image):
    height, width = image.shape
    rgb = np.repeat(image[:, :, None], 3, axis=2).tobytes()
    return ScreenFrame(0, width, height, rgb)


def test_terrain_tracks_grid_displacement_and_animated_variants():
    rng = np.random.default_rng(42)
    colors = np.array([0, 85, 153, 255], dtype=np.uint8)
    first, second = colors[rng.integers(0, 4, size=(2, 8, 8))]
    wall = np.tile(first, (2, 2))
    recognizer = TileTerrainRecognizer([
        (Terrain.TREE, frame(first), Box(0, 0, 8, 8)),
        (Terrain.TREE, frame(second), Box(0, 0, 8, 8)),
        (Terrain.WALL, frame(wall), Box(0, 0, 16, 16)),
    ])
    for dx, dy, tile in [(3, 5, first), (1, 7, second)]:
        image = np.full((48, 48), 255, dtype=np.uint8)
        image[dy:dy+16, dx:dx+16] = wall
        image[dy:dy+8, dx+24:dx+32] = tile
        result = recognizer.observe(frame(image))
        assert result == (TerrainObservation(Terrain.TREE, Box(dx+24, dy, 8, 8)),
                          TerrainObservation(Terrain.WALL, Box(dx, dy, 16, 16)))
        assert not recognizer.entities(result)


def test_repeated_path_uses_block_grid_even_when_camera_is_offset():
    rng = np.random.default_rng(82)
    cell = rng.choice([85, 153, 255], (8, 8)).astype(np.uint8)
    barrier = rng.choice([0, 85, 153, 255], (16, 16)).astype(np.uint8)
    block = Box(0, 0, 16, 16)
    recognizer = TileTerrainRecognizer([
        (Terrain.PATH, frame(np.tile(cell, (2, 2))), block),
        (Terrain.OBSTACLE, frame(barrier), block),
    ])
    for dx, dy in [(0, 0), (11, 5)]:
        image = np.full((64, 80), 255, dtype=np.uint8)
        image[dy:dy+32, dx:dx+32] = np.tile(cell, (4, 4))
        image[dy:dy+16, dx+32:dx+48] = barrier
        expected = {TerrainObservation(Terrain.PATH, Box(dx+x, dy+y, 16, 16))
                    for x in (0, 16) for y in (0, 16)}
        wall = Box(dx+32, dy, 16, 16)
        expected.add(TerrainObservation(Terrain.OBSTACLE, wall))
        assert set(recognizer.observe(frame(image))) == expected
        # La única referencia que deshace el empate queda tapada.
        assert not recognizer.observe(frame(image), occluded=[wall])


def test_ambiguous_blocks_preserve_independent_eight_pixel_cells():
    rng = np.random.default_rng(83)
    floor, grass = rng.choice([0, 85, 255], (2, 8, 8)).astype(np.uint8)
    image = np.tile(floor, (4, 4))
    image[:8, :8] = grass
    cell = Box(0, 0, 8, 8)
    recognizer = TileTerrainRecognizer([
        (Terrain.PATH, frame(image), Box(16, 16, 16, 16)),
        (Terrain.GRASS, frame(image), cell),
    ])
    assert recognizer.observe(frame(image)) == (TerrainObservation(Terrain.GRASS, cell),)


def test_terrain_excludes_windows_uniform_cells_and_conflicting_references():
    image = np.random.default_rng(10).choice(np.array([0, 85, 153, 255], dtype=np.uint8), size=(8, 8))
    reference = frame(image)
    box = Box(0, 0, 8, 8)
    conflict = TileTerrainRecognizer([(Terrain.PATH, reference, box), (Terrain.WATER, reference, box)])
    assert not conflict.observe(reference)
    path = TileTerrainRecognizer([(Terrain.PATH, reference, box)])
    assert {item.entity for item in path.entities(path.observe(reference))} == {Entity.PATH}
    assert not path.observe(reference, occluded=(Box(1, 1, 1, 1),))
    assert not path.observe(frame(np.full((16, 16), 255, dtype=np.uint8)))


def test_white_paths_require_local_support_and_do_not_propagate():
    image = np.full((21, 83), 255, dtype=np.uint8)
    a, b, near, far = [Box(3 + 16 * i, 5, 16, 16) for i in range(4)]
    rng = np.random.default_rng(42)
    for box in (a, b):
        box.crop(image)[:] = rng.choice([85, 153, 255], (16, 16))
    sample = frame(image)
    examples = [(Terrain.PATH, sample, box) for box in (a, b, near)]
    reader = TileTerrainRecognizer(examples)
    assert [t.box for t in reader.observe(sample)] == [a, b, near]
    assert [t.box for t in reader.observe(sample, occluded=iter([near]))] == [a, b]
    assert [t.box for t in reader.observe(sample, occluded=[a])] == [b]
    assert [t.box for t in TileTerrainRecognizer(examples[:2]).observe(sample)] == [a, b]
    conflict = TileTerrainRecognizer([*examples, (Terrain.OBSTACLE, sample, far)])
    assert [t.box for t in conflict.observe(sample)] == [a, b]
    # Una segunda copia del mismo motivo no aporta otra textura.
    b.crop(image)[:] = a.crop(image)
    assert [t.box for t in reader.observe(frame(image))] == [a, b]
    image[:] = 255
    assert not reader.observe(frame(image))


def test_white_paths_do_not_combine_unrelated_calibration_views():
    image = np.full((16, 48), 255, dtype=np.uint8)
    left, middle, right = [Box(x, 0, 16, 16) for x in (0, 16, 32)]
    rng = np.random.default_rng(30)
    left.crop(image)[:] = rng.choice([0, 85, 255], (16, 16))
    first = frame(image)
    right.crop(image)[:] = rng.choice([0, 153, 255], (16, 16))
    target = frame(image)
    left.crop(image)[:] = 255
    second = frame(image)
    reader = TileTerrainRecognizer([
        (Terrain.PATH, first, left), (Terrain.PATH, first, middle),
        (Terrain.PATH, second, right), (Terrain.PATH, second, middle),
    ])
    assert [t.box for t in reader.observe(target)] == [left, right]


def test_scroll_requires_an_observed_change_in_the_expected_direction():
    before = np.random.default_rng(42).integers(0, 256, (144, 160), dtype=np.uint8)
    after = np.roll(before, 16, axis=0)
    assert visible_scroll(frame(before), frame(after), Button.UP) == 16
    assert visible_scroll(frame(before), frame(after), Button.DOWN) == 0
    assert visible_scroll(frame(before), frame(before), Button.UP) == 0


def test_camera_direction_is_independent_of_button_and_player_animation():
    before = np.random.default_rng(38).integers(0, 256, (144, 160), dtype=np.uint8)
    for button, axis, sign in ((Button.UP, 0, 1), (Button.DOWN, 0, -1),
                               (Button.LEFT, 1, 1), (Button.RIGHT, 1, -1)):
        for pixels in (8, 16):
            after = np.roll(before, sign * pixels, axis=axis)
            after[60:76, 64:80] = 0
            assert estimate_scroll(frame(before), frame(after)) == CameraScroll(button, pixels)
            assert visible_scroll(frame(before), frame(after), Button.A) == 0


def test_scroll_distinguishes_stationary_camera_from_ambiguous_evidence():
    rng = np.random.default_rng(39)
    image = rng.integers(0, 256, (144, 160), dtype=np.uint8)
    sample = frame(image)
    image[60:76, 64:80] = 0
    assert estimate_scroll(sample, frame(image)) == CameraScroll(None, 0)
    assert estimate_scroll(sample, frame(image[:-1])) is None
    small = frame(image[:32])
    assert estimate_scroll(small, small) is None
    uniform = frame(np.zeros_like(image))
    assert estimate_scroll(uniform, uniform) is None
    assert estimate_scroll(sample, frame(255 - image)) is None


def test_repeated_background_does_not_confirm_opposite_directions():
    pattern = np.random.default_rng(40).integers(0, 256, (32, 160), dtype=np.uint8)
    scene = np.tile(pattern, (5, 1))
    before, after = frame(scene[:144]), frame(scene[16:])
    assert estimate_scroll(before, after) is None
    for button in (Button.UP, Button.DOWN):
        assert visible_scroll(before, after, button) == 0
    # Una franja pequeña rompe el empate, pero no aporta margen suficiente.
    scene[60:64] ^= 255
    assert estimate_scroll(frame(scene[:144]), frame(scene[16:])) is None


def test_exploration_logs_motion_separately_from_button_agreement(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / "scripts"))
    from direct_vision import explore

    image = np.random.default_rng(41).integers(0, 256, (144, 160), dtype=np.uint8)

    class Emulator:
        def capture_screen(self):
            return frame(image)

        def save_checkpoint(self):
            return b""

        def restore_checkpoint(self, checkpoint):
            pass

        def press(self, button, duration):
            self.button = button

        def step(self, duration):
            if self.button == Button.UP:
                return frame(np.roll(image, 16, axis=1))
            if self.button == Button.RIGHT:
                return frame(image)
            return frame(np.zeros_like(image))

        def read_memory(self, address, count):
            return bytes(count)

    explore(Emulator(), tmp_path, 3)
    lines = (tmp_path / "captures.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines]
    assert [r["desplazamiento_camara_px"] for r in rows] == [0, 0, 0]
    assert [r["camara"] for r in rows] == [
        {"direccion": "left", "pixeles": 16}, {"direccion": None, "pixeles": 0}, None,
    ]


def test_door_requires_an_actor_and_an_unambiguous_visible_top():
    door = np.random.default_rng(23).choice([0, 85, 153, 255], (16, 16)).astype(np.uint8)
    region = Box(0, 0, 16, 16)
    example = (Terrain.DOOR, frame(door), region)
    recognizer = TileTerrainRecognizer([example])
    image = np.full((48, 48), 255, dtype=np.uint8)
    image[5:17, 3:19] = door[:12]
    sample = frame(image)
    actor = Detection(Entity.NPC, Box(3, 17, 16, 16), 0.9)
    expected = TerrainObservation(Terrain.DOOR, Box(3, 5, 16, 16))
    assert not recognizer.observe(sample)
    assert not recognizer.recover_doors(sample, (), [])
    assert recognizer.recover_doors(sample, (), [actor, actor]) == (expected,)
    assert not recognizer.recover_doors(sample, (), [Detection(Entity.ITEM, actor.box, 1)])
    assert not recognizer.recover_doors(sample, (), [actor], occluded=[Box(3, 5, 1, 1)])
    assert not recognizer.recover_doors(sample, (), [actor, Detection(Entity.PLAYER, region, 1)])
    # Una ventana con el mismo dibujo superior invalida la coincidencia parcial.
    window = door.copy()
    window[12:] ^= 255
    conflict = TileTerrainRecognizer([example, (Terrain.BUILDING, frame(window), region)])
    assert not conflict.recover_doors(sample, (), [actor])
    assert conflict.observe(frame(door)) == (TerrainObservation(Terrain.DOOR, region),)
    image[16, 18] ^= 255
    assert not recognizer.recover_doors(frame(image), (), [actor])


def test_door_respects_grid_and_replaces_only_overlapping_cells():
    pixels = np.random.default_rng(29).choice([0, 255], (48, 48)).astype(np.uint8)
    region = Box(0, 0, 16, 16)
    recognizer = TileTerrainRecognizer([(Terrain.DOOR, frame(pixels), region)])
    pixels[12:16, :16] ^= 255
    actor = Detection(Entity.PLAYER, Box(0, 12, 16, 16), 0.9)
    cell = TerrainObservation(Terrain.PATH, Box(0, 0, 8, 8))
    other = TerrainObservation(Terrain.PATH, Box(16, 0, 8, 8))
    result = recognizer.recover_doors(frame(pixels), (cell, other), [actor])
    assert result == (other, TerrainObservation(Terrain.DOOR, region))
    for existing in (TerrainObservation(Terrain.BUILDING, region),
                     TerrainObservation(Terrain.OBSTACLE, Box(24, 0, 16, 16)),
                     TerrainObservation(Terrain.PATH, Box(17, 0, 8, 8))):
        assert recognizer.recover_doors(frame(pixels), (existing,), [actor]) == (existing,)

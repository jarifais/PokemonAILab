import numpy as np

from pokemonailab.emulators import Button, ScreenFrame
from pokemonailab.visual_entities import Box, Entity
from pokemonailab.visual_terrain import Terrain, TerrainObservation, TileTerrainRecognizer, visible_scroll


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


def test_scroll_requires_an_observed_change_in_the_expected_direction():
    before = np.random.default_rng(42).integers(0, 256, (144, 160), dtype=np.uint8)
    after = np.roll(before, 16, axis=0)
    assert visible_scroll(frame(before), frame(after), Button.UP) == 16
    assert visible_scroll(frame(before), frame(after), Button.DOWN) == 0
    assert visible_scroll(frame(before), frame(before), Button.UP) == 0

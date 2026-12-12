import numpy as np

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Observation, Scene
from pokemonailab.visual_entities import Box, Detection, Entity
from pokemonailab.visual_sprites import VisualSpriteSegmenter
from pokemonailab.visual_state import VisualStateReader


def frame(image):
    height, width = image.shape
    rgb = np.repeat(image[:, :, None], 3, axis=2)
    return ScreenFrame(0, width, height, rgb.tobytes())


def test_segmenter_proposes_novel_actor_and_respects_visual_exclusions():
    rng = np.random.default_rng(42)
    floor = rng.choice([85, 153, 255], (8, 8)).astype(np.uint8)
    detector = VisualSpriteSegmenter([(frame(floor), Box(0, 0, 8, 8))])
    image = np.tile(floor, (18, 20))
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

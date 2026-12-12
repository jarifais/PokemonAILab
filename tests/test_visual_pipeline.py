import json

import numpy as np
import pytest

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Observation, Scene, SceneTracker
from pokemonailab.visual_corpus import read_corpus
from pokemonailab.visual_entities import Box, Detection, Entity, EntityRecognizer, SpanishGlyphReader, entity_metrics
from pokemonailab.visual_layout import has_dense_terrain


def frame(image):
    height, width = image.shape
    return ScreenFrame(0, width, height, np.repeat(image[:, :, None], 3, axis=2).tobytes())


def test_tracker_requires_consecutive_frames_and_resets_after_rewind():
    tracker = SceneTracker()

    def observe(scene, number):
        return tracker.update(Observation(scene, 0.9, number, "hash")).scene

    assert observe(Scene.MAP, 4) == Scene.UNKNOWN
    assert observe(Scene.MAP, 5) == Scene.MAP
    assert observe(Scene.MENU, 6) == Scene.UNKNOWN
    assert observe(Scene.MENU, 7) == Scene.MENU
    assert observe(Scene.MENU, 2) == Scene.UNKNOWN
    assert observe(Scene.UNKNOWN, 3) == Scene.UNKNOWN
    assert observe(Scene.MENU, 4) == Scene.UNKNOWN


@pytest.mark.parametrize("collision", ["sesion", "ubicacion", "checkpoint", "similar", "ninguna"])
def test_corpus_blocks_cross_split_leakage(tmp_path, collision):
    image = np.random.default_rng(42).integers(15, 235, (144, 160), dtype=np.uint8)
    other = image + 10 if collision == "similar" else np.flip(image, axis=1)
    (tmp_path / "first.rgb").write_bytes(frame(image).rgb)
    (tmp_path / "second.rgb").write_bytes(frame(other).rgb)
    first = dict(split="entrenamiento", sesion="A", ubicacion="Casa", escena="mapa", fotograma=0,
                 archivo="first.rgb")
    second = dict(split="prueba", sesion="B", ubicacion="Pueblo", escena="mapa", fotograma=1,
                  archivo="second.rgb")
    if collision in ("sesion", "ubicacion"):
        second[collision] = first[collision].lower()
    if collision == "checkpoint":
        first["checkpoint_sha256"] = second["checkpoint_sha256"] = "a" * 64
    (tmp_path / "manifest.jsonl").write_text(
        "\n".join(map(json.dumps, (first, second))), encoding="utf-8"
    )
    if collision == "ninguna":
        assert len(read_corpus(tmp_path)) == 2
    else:
        with pytest.raises(ValueError, match="compartida|compartido|similar"):
            read_corpus(tmp_path)


def test_recognizes_visible_entity_at_a_new_position():
    marker = np.arange(16, dtype=np.uint8).reshape(4, 4) * 16
    pixels = np.full((16, 20), 255, dtype=np.uint8)
    pixels[5:9, 7:11] = marker
    recognizer = EntityRecognizer([(Entity.DOOR, frame(marker), Box(0, 0, 4, 4))])
    detections = recognizer.observe(frame(pixels), stride=1, threshold=1)
    assert [(d.entity, d.box) for d in detections] == [(Entity.DOOR, Box(7, 5, 4, 4))]


def test_spanish_glyphs_and_unknown_cells():
    enye = np.full((8, 8), 255, dtype=np.uint8)
    enye[:, 1:3] = 0
    accented = np.flip(enye, axis=1)
    unknown = np.zeros((8, 8), dtype=np.uint8)
    cell = Box(0, 0, 8, 8)
    reader = SpanishGlyphReader([("ñ", frame(enye), cell), ("ó", frame(accented), cell)])
    screenshot = frame(np.hstack((enye, np.full_like(enye, 255), accented, unknown)))
    assert reader.read(screenshot, Box(0, 0, 32, 8)) == "ñ ó�"


def test_entity_metrics_match_only_once_and_report_missing_support():
    box = Box(5, 5, 8, 8)
    duplicates = [Detection(Entity.DOOR, box, 0.9), Detection(Entity.DOOR, box, 0.8)]
    result = entity_metrics([(duplicates, [(Entity.DOOR, box), (Entity.NPC, box)])])
    assert result[Entity.DOOR] == {"tp": 1, "fp": 1, "fn": 0, "precision": 0.5, "recall": 1}
    assert result[Entity.NPC]["recall"] == 0
    assert result[Entity.PATH]["recall"] is None


def test_terrain_requires_spatially_distributed_texture():
    pixels = (np.indices((144, 160)).sum(axis=0) % 2 * 255).astype(np.uint8)
    assert has_dense_terrain(frame(pixels))
    pixels[0:80, 80:] = 255
    assert not has_dense_terrain(frame(pixels))

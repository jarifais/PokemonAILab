"""Comprueba la aceptación de percepción y genera un informe privado JSON."""

import argparse
import hashlib
import json
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np

from pokemonailab.emulators import Button, Checkpoint, EmulatorMode, ModeError, PyBoyEmulator
from pokemonailab.perception import Scene
from pokemonailab.roms import locate_red
from pokemonailab.storage import LocalStorage
from pokemonailab.visual_corpus import SPLITS, read_corpus, unique_json_keys
from pokemonailab.visual_entities import (
    Box, Entity, EntityRecognizer, SpanishGlyphReader, entity_metrics, luma, text_metrics,
)
from pokemonailab.visual_sprites import VisualSpriteSegmenter
from pokemonailab.visual_state import VisualStateReader
from pokemonailab.visual_terrain import ENTITY_BY_TERRAIN, Terrain, TileTerrainRecognizer
from pokemonailab.visual_sequence import ordered_events, read_context_snapshot
from pokemonailab.visual_windows import BattleIntroPattern, StructuralSceneRecognizer, TemporalSceneRecognizer, WindowGeometry

from benchmark_vision import MIN_CORPUS_SIZE, REQUIRED_SCENES, majority_baseline, scene_acceptance
from explore_vision import SPANISH_RED
from phase2_freeze import build_freeze, verify_freeze


NUMERIC_FIELDS = set("ps_actual ps_maximo nivel ataque defensa velocidad especial experiencia pp dinero cantidad".split())
TEXT_FIELDS = {"nombre", "movimiento", "dialogo"}
MIN_POSITIVES = 20
MIN_POSITIVE_SEQUENCES = 2
MIN_TEST_LOCATIONS = 2
UNKNOWN_LOCATION = "sin-localizar"


def entity_annotations(frame, spec):
    """Valida las cajas que cuentan en las métricas de este fotograma."""
    coverage = spec.get("exhaustive_entities", False)
    if coverage is True:
        scope = set(Entity)
    elif coverage is False:
        return set(), []
    elif isinstance(coverage, list):
        try:
            scope = {Entity(label) for label in coverage}
        except ValueError as error:
            raise ValueError(f"exhaustive_entities contiene una categoría inválida en el fotograma {frame.frame_number}.") from error
    else:
        raise ValueError(f"exhaustive_entities debe ser un booleano o una lista en el fotograma {frame.frame_number}.")

    items = spec.get("entities", [])
    if not isinstance(items, list):
        raise ValueError(f"Se esperaba una lista de entidades en {frame.sha256}.")
    expected = []
    seen = set()
    for index, item in enumerate(items):
        label = Entity(item["entity"])
        if label not in scope:
            continue
        coords = item.get("box")
        if (not isinstance(coords, (list, tuple)) or len(coords) != 4
                or any(type(n) is not int for n in coords)):
            raise ValueError(f"Caja inválida de {label} en {frame.sha256}, índice {index}.")
        box = Box(*coords)
        if (box.x < 0 or box.y < 0 or box.width <= 0 or box.height <= 0
                or box.x + box.width > frame.width or box.y + box.height > frame.height):
            raise ValueError(f"Caja fuera de pantalla o vacía de {label} en {frame.sha256}, índice {index}.")
        if (label, box) in seen:
            raise ValueError(f"Caja duplicada de {label} en {frame.sha256}, índice {index}.")
        seen.add((label, box))
        expected.append((label, box))
    return scope, expected


def ocr_annotations(row, spec, kind):
    """Valida las referencias y emite una entrada por lectura del fotograma."""
    allowed = NUMERIC_FIELDS if kind == "numeric" else TEXT_FIELDS
    annotations_by_box = {}
    boxes_by_instance = {}
    current = set()
    for item in spec.get(kind, []):
        field, value = item["field"], item["expected"]
        if field not in allowed:
            raise ValueError(f"Campo OCR incompatible con {kind}: {field}.")
        if kind == "numeric":
            minimum, maximum = item.get("min"), item.get("max")
            if type(minimum) is not int or type(maximum) is not int or minimum > maximum:
                raise ValueError(f"Intervalo OCR inválido para {field} en el fotograma {row.frame.frame_number}.")
            if type(value) is not int or not minimum <= value <= maximum:
                raise ValueError(f"Valor de referencia inválido: {field}.")
        elif not isinstance(value, str) or not value.strip():
            raise ValueError(f"Texto de referencia vacío o inválido: {field}.")
        coords = item.get("box")
        error = f"Caja OCR inválida para {field} en el fotograma {row.frame.frame_number}."
        if not isinstance(coords, (list, tuple)) or len(coords) != 4 or any(type(n) is not int for n in coords):
            raise ValueError(error)
        x, y, width, height = coords
        if (x < 0 or y < 0 or width <= 0 or height <= 0
                or x + width > row.frame.width or y + height > row.frame.height):
            raise ValueError(error)
        box = tuple(coords)
        instance = item.get("instance", box)
        previous_value, previous_instance = annotations_by_box.setdefault((field, box), (value, instance))
        if previous_value != value:
            raise ValueError(f"Valores OCR contradictorios para {field} en el fotograma {row.frame.frame_number}.")
        if previous_instance != instance:
            raise ValueError(f"Instancias OCR contradictorias para {field} en el fotograma {row.frame.frame_number}.")
        if boxes_by_instance.setdefault((field, instance), box) != box:
            raise ValueError(f"Instancia OCR con varias cajas para {field} en el fotograma {row.frame.frame_number}.")
        key = (row.session, row.sequence, kind, field, instance, value)
        if key not in current:
            current.add(key)
            yield item, key


def unseen_ocr(row, spec, kind, seen):
    """Cuenta una lectura por valor y campo en cada secuencia."""
    for item, key in ocr_annotations(row, spec, kind):
        if key not in seen:
            seen.add(key)
            yield item


def item_mask_coverage(corpus, config):
    """Compara recortes anotados en su posición exacta, sin buscar detecciones."""
    training = {row.frame.sha256: row.frame for row in corpus if row.split == "entrenamiento"}
    references = defaultdict(dict)
    for index, spec in enumerate(config.get("templates", [])):
        if spec["entity"] != Entity.ITEM or "mask" not in spec:
            continue
        if spec["sha256"] not in training:
            raise ValueError("La plantilla de objeto debe proceder del entrenamiento.")
        crop = luma(training[spec["sha256"]], region=Box(*spec["box"]))
        mask = np.frombuffer(bytes.fromhex(spec["mask"]), dtype=np.uint8) != 0
        if mask.size != crop.size or not mask.any():
            raise ValueError("Máscara de objeto vacía o con dimensiones incompatibles.")
        # Los bytes no nulos seleccionan los mismos píxeles, sea cual sea su valor.
        references[crop.shape, mask.tobytes()][index] = crop.ravel()[mask].tobytes()
    if not references:
        return None

    crops = defaultdict(Counter)
    for row in corpus:
        if row.split != "prueba" or not row.reviewed:
            continue
        spec = config.get("annotations", {}).get(row.frame.sha256, {})
        _, expected = entity_annotations(row.frame, spec)
        for label, box in expected:
            if label == Entity.ITEM:
                crop = luma(row.frame, region=box)
                crops[crop.shape][crop.tobytes()] += 1

    masks = []
    represented = set()
    sizes = set()
    for (shape, raw), templates in references.items():
        sizes.add(shape)
        patterns = set(templates.values())
        mask = np.frombuffer(raw, dtype=np.bool_)
        observed = set()
        for crop in crops[shape]:
            signature = np.frombuffer(crop, dtype=np.uint8)[mask].tobytes()
            observed.add(signature)
            if signature in patterns:
                represented.add((shape, crop))
        masks.append({
            "template_indices": list(templates),
            "width": shape[1], "height": shape[0], "pixels": int(mask.sum()),
            "training_patterns": len(patterns), "distinct_crops": len(crops[shape]),
            "distinct_patterns": len(observed), "unseen_patterns": len(observed - patterns),
        })
    # Una caja puede coincidir con varias máscaras. Contarla una sola vez.
    return {
        "masks": masks,
        "represented_boxes": sum(crops[shape][crop] for shape, crop in represented),
        "unrepresented_boxes": sum(count for shape in sizes for crop, count in crops[shape].items()
                                   if (shape, crop) not in represented),
        "incompatible_boxes": sum(counts.total() for shape, counts in crops.items() if shape not in sizes),
    }


def coverage_matrix(corpus, config):
    test = [row for row in corpus if row.split == "prueba"]
    scenes = {
        scene: {"frames": 0, "reviewed": 0, "locations": set(), "frames_without_location": 0}
        for scene in Scene
    }
    review = {
        scene: {"complete": 0, "partial": 0, "none": 0, "exhaustive_frames": dict.fromkeys(Entity, 0)}
        for scene in Scene
    }
    entities = {
        entity: {"positive": 0, "negative": 0, "sequences": set(), "pending_by_scene_location": {}}
        for entity in Entity
    }
    positive_frames = Counter()
    positive_locations = defaultdict(set)
    positives_by_sequence = defaultdict(Counter)
    positives_by_position = defaultdict(Counter)
    frames_by_layout = defaultdict(Counter)
    distinct_crops = defaultdict(set)
    structural = {
        Entity.DIALOGUE_BOX, Entity.MENU_OPTION, Entity.BATTLE_ELEMENT, Entity.BATTLE_POKEMON,
        Entity.HEALTH_BAR, Entity.LEVEL_INDICATOR, Entity.STATUS_CONDITION,
    }
    for label in structural:
        entities[label]["detectors"] = ["estructura"]
    for spec in config.get("templates", []):
        types = entities[Entity(spec["entity"])].setdefault("detectors", [])
        method = "mascara" if "mask" in spec else "plantilla"
        if method not in types:
            types.append(method)
    for spec in config.get("terrain", []):
        label = ENTITY_BY_TERRAIN.get(Terrain(spec["appearance"]))
        if label is not None:
            types = entities[label].setdefault("detectors", [])
            if "tiles" not in types:
                types.append("tiles")
    if config.get("sprite_background"):
        entities[Entity.NPC].setdefault("detectors", []).append("segmentacion")
    entities[Entity.ITEM]["mask_coverage"] = item_mask_coverage(corpus, config)
    # El lector incluye el espacio en blanco y separa las líneas sin consultar el catálogo.
    training = {row.frame.sha256: row.frame for row in corpus if row.split == "entrenamiento"}
    reader = build_ocr(config, training)
    exact_characters = reader.exact_characters()
    alphabet = {" ", "\n"} | exact_characters
    ocr = {
        field: {"samples": 0, "sequences": set(), "missing_glyphs": set(),
                "samples_missing_glyphs": 0, "glyph_support": {}}
        for field in sorted(NUMERIC_FIELDS | TEXT_FIELDS)
    }
    seen_ocr = set()
    scene_sequences = {scene: Counter() for scene in Scene}
    incomplete_locations = set()
    for row in test:
        key = (row.session, row.sequence) if row.sequence else None
        if key:
            scene_sequences[row.scene][key] += 1
            if row.location == UNKNOWN_LOCATION:
                incomplete_locations.add(key)
        scene = scenes[row.scene]
        scene["frames"] += 1
        scene["reviewed"] += int(row.reviewed)
        if row.location != UNKNOWN_LOCATION:
            scene["locations"].add(row.location)
        else:
            scene["frames_without_location"] += 1
        spec = config.get("annotations", {}).get(row.frame.sha256, {}) if row.reviewed else {}
        scope, expected = entity_annotations(row.frame, spec)
        for label in Entity:
            if label not in scope:
                pending = entities[label]["pending_by_scene_location"]
                pending.setdefault(row.scene, Counter())[row.location] += 1
        if not row.reviewed:
            continue
        # La revisión de la escena no implica que se hayan enumerado sus entidades.
        status = "complete" if len(scope) == len(Entity) else "partial" if scope else "none"
        review[row.scene][status] += 1
        boxes = defaultdict(list)
        if expected:
            pixels = luma(row.frame)
            for label, box in expected:
                boxes[label].append(box)
                positives_by_position[label][box.x, box.y] += 1
                crop = box.crop(pixels)
                distinct_crops[label].add((crop.shape, hashlib.sha256(crop.tobytes()).digest()))
        for label in scope:
            review[row.scene]["exhaustive_frames"][label] += 1
            entity = entities[label]
            count = len(boxes[label])
            entity["positive"] += count
            entity["negative"] += int(count == 0)
            if count:
                frames_by_layout[label][frozenset(boxes[label])] += 1
                positive_frames[label] += 1
                if row.location != UNKNOWN_LOCATION:
                    positive_locations[label].add(row.location)
                if key:
                    entity["sequences"].add(key)
                    positives_by_sequence[label][key] += count
        for kind in ("numeric", "text"):
            for item in unseen_ocr(row, spec, kind, seen_ocr):
                field = item["field"]
                ocr[field]["samples"] += 1
                characters = Counter(str(item["expected"]))
                # Distinguir repeticiones dentro de una lectura de ejemplos en otras secuencias.
                for character, count in characters.items():
                    if character in (" ", "\n"):
                        continue
                    glyph = ocr[field]["glyph_support"].setdefault(
                        character, {"occurrences": 0, "samples": 0, "sequences": set()}
                    )
                    glyph["occurrences"] += count
                    glyph["samples"] += 1
                    if key:
                        glyph["sequences"].add(key)
                missing = characters.keys() - alphabet
                if missing:
                    ocr[field]["missing_glyphs"].update(missing)
                    ocr[field]["samples_missing_glyphs"] += 1
                if key:
                    ocr[field]["sequences"].add(key)
    for scene in scenes.values():
        scene["locations"] = sorted(scene["locations"])
    for entity in entities.values():
        entity.setdefault("detectors", [])
        entity.update(precision=None, recall=None, passed=None)
        entity["sequences"] = len(entity["sequences"])
        entity["missing_positives"] = max(0, MIN_POSITIVES - entity["positive"])
        entity["missing_sequences"] = max(0, MIN_POSITIVE_SEQUENCES - entity["sequences"])
        entity["needs_negative"] = entity["negative"] == 0
        entity["pending_review_frames"] = sum(
            counts.total() for counts in entity["pending_by_scene_location"].values()
        )
    for field in ocr.values():
        field["sequences"] = len(field["sequences"])
        for glyph in field["glyph_support"].values():
            glyph["sequences"] = len(glyph["sequences"])
        field["missing_glyphs"] = sorted(field["missing_glyphs"])
        field["missing"] = field["samples"] == 0
    support = {scene: counts["frames"] for scene, counts in scenes.items()}
    report = {
        "scenes": scenes, "entities": entities, "ocr": ocr, "entity_review": review,
        "scene_diversity": {
            scene: {
                "sequences": len(counts),
                "max_frames_per_sequence": max(counts.values(), default=0),
                "fully_located_sequences": len(counts.keys() - incomplete_locations),
                "frames_in_fully_located_sequences": sum(
                    n for key, n in counts.items() if key not in incomplete_locations
                ),
            }
            for scene, counts in scene_sequences.items()
        },
        "entity_diversity": {
            label: {
                "positive_frames": positive_frames[label],
                "positive_locations": len(positive_locations[label]),
                "max_positives_per_sequence": max(positives_by_sequence[label].values(), default=0),
                "distinct_positions": len(positives_by_position[label]),
                "max_positives_per_position": max(positives_by_position[label].values(), default=0),
                "distinct_layouts": len(frames_by_layout[label]),
                "max_frames_per_layout": max(frames_by_layout[label].values(), default=0),
                "distinct_crops": len(distinct_crops[label]),
            }
            for label in Entity
        },
        "baseline": majority_baseline(support),
        "gaps": {
            "missing_window_reference": config.get("window") is None,
            "missing_corpus_frames": max(0, MIN_CORPUS_SIZE - len(corpus)),
            "missing_test_locations": max(
                0, MIN_TEST_LOCATIONS - len({location for scene in scenes.values() for location in scene["locations"]})
            ),
            "missing_scenes": [scene for scene in REQUIRED_SCENES if not support[scene]],
            "scenes_only_without_location": [
                scene for scene in REQUIRED_SCENES if support[scene] and not scenes[scene]["locations"]
            ],
            "unreviewed_frames": sum(not row.reviewed for row in test),
            "frames_without_sequence": sum(row.sequence is None for row in test),
            "frames_without_location": sum(scene["frames_without_location"] for scene in scenes.values()),
            "insufficient_entities": [
                label for label, counts in entities.items()
                if counts["missing_positives"] or counts["missing_sequences"] or counts["needs_negative"]
            ],
            "incomplete_entity_review": [
                label for label, counts in entities.items() if counts["pending_review_frames"]
            ],
            "missing_fields": [field for field, counts in ocr.items() if counts["missing"]],
            "fields_missing_glyphs": [field for field, counts in ocr.items() if counts["missing_glyphs"]],
        },
    }
    if glyphs := config.get("glyphs"):
        unusable = []
        for index, spec in enumerate(glyphs):
            character = spec["character"]
            reading = reader.read(training[spec["sha256"]], Box(*spec["box"]), max_errors=0)
            if reading != character.rstrip():
                unusable.append({"index": index, "character": character})
        report["ocr_calibration"] = {
            "unusable_references": unusable,
            "characters_without_exact_reference": sorted({row["character"] for row in glyphs} - exact_characters),
        }
    return report


def check_training_references(config, corpus):
    """Comprueba la procedencia y las cajas sin construir el lector."""
    training = {row.frame.sha256: row.frame for row in corpus if row.split == "entrenamiento"}

    def check(label, spec, *, glyph=False):
        if not isinstance(spec, dict) or not isinstance(spec.get("sha256"), str) or spec["sha256"] not in training:
            raise ValueError(f"{label} debe referirse a un fotograma de entrenamiento del corpus.")
        coords = spec.get("box")
        if not isinstance(coords, (list, tuple)) or len(coords) != 4 or any(type(n) is not int for n in coords):
            raise ValueError(f"{label} requiere una caja de cuatro coordenadas enteras.")
        x, y, width, height = coords
        frame = training[spec["sha256"]]
        if x < 0 or y < 0 or width <= 0 or height <= 0 or x + width > frame.width or y + height > frame.height:
            raise ValueError(f"{label} tiene una caja vacía o fuera del fotograma de entrenamiento.")
        if glyph:
            character = spec.get("character")
            if not isinstance(character, str) or len(character) != 1 or (width, height) != (8, 8):
                raise ValueError(f"{label} requiere un solo carácter y una caja de 8 × 8.")

    for label, model in (("window", WindowGeometry), ("battle_intro", BattleIntroPattern)):
        spec = config.get(label)
        if spec is not None:
            check(label, spec)
            try:
                example = training[spec["sha256"]]
                box = Box(*spec["box"])
                reference = model(example, box)
                if label == "window" and not reference.has_corner_contrast:
                    raise ValueError("Ninguna esquina tiene contraste interno.")
                if label == "window" and reference.repeated_texture:
                    raise ValueError("Todas las celdas repiten la misma textura de esquina.")
                if label == "window" and box not in reference.locate(example):
                    raise ValueError(
                        f"El detector no puede localizar la caja {spec['box']} en su propia captura. "
                        "Comprueba el marco completo y su alineación con la cuadrícula de 8 × 8."
                    )
            except ValueError as error:
                raise ValueError(f"Referencia de entrenamiento inválida en {label}. {error}") from error
    for label in ("templates", "glyphs", "terrain", "sprite_background"):
        for index, spec in enumerate(config.get(label, [])):
            check(f"{label}[{index}]", spec, glyph=label == "glyphs")


def build_ocr(config, training):
    return SpanishGlyphReader(
        (row["character"], training[row["sha256"]], Box(*row["box"]))
        for row in config.get("glyphs", [])
    )


def build_reader(config, training):
    def frame(row):
        return training[row["sha256"]]

    def box(row):
        return Box(*row["box"])

    window = config.get("window")
    if window is None:
        raise ValueError("La evaluación requiere una referencia `window` de un fotograma de entrenamiento.")
    geometry = WindowGeometry(frame(window), box(window))
    intro = config.get("battle_intro")
    intro_model = BattleIntroPattern(frame(intro), box(intro)) if intro else None
    model = TemporalSceneRecognizer(StructuralSceneRecognizer(geometry, intro_model), max_gap=32)
    templates = config.get("templates", [])
    labels = EntityRecognizer(
        ((Entity(row["entity"]), frame(row), box(row)) for row in templates if "mask" not in row),
        masked=((Entity(row["entity"]), frame(row), box(row), bytes.fromhex(row["mask"]))
                for row in templates if "mask" in row),
    )
    ocr = build_ocr(config, training)
    terrain = config.get("terrain", [])
    tiles = TileTerrainRecognizer((row["appearance"], frame(row), box(row)) for row in terrain) if terrain else None
    background = config.get("sprite_background", [])
    sprites = VisualSpriteSegmenter((frame(row), box(row)) for row in background) if background else None
    return VisualStateReader(model, geometry, entities=labels, ocr=ocr, temporal=True, terrain=tiles, sprites=sprites)


def reading_match(readings, item):
    target = Box(*item["box"])
    overlaps = [(candidate.box.iou(target), index) for index, candidate in enumerate(readings)
                if candidate.name == item["field"]]
    best = max(overlaps, key=lambda match: match[0], default=None)
    if best is None:
        return None, "no_field"
    if best[0] < .5:
        return None, "low_overlap"
    if sum(score == best[0] for score, _ in overlaps) != 1:
        return None, "tied_overlap"
    return best, "matched"


def localized_reading(readings, item, default):
    match, status = reading_match(readings, item)
    return (default if match is None else readings[match[1]].value), status


def unique_ocr_readings(readings, items, default):
    """Asigna una lectura al candidato con mayor solapamiento si es único."""
    matches = [reading_match(readings, item) for item in items]
    contenders = defaultdict(list)
    for match, _ in matches:
        if match is not None:
            score, index = match
            contenders[index].append(score)
    for item, (match, status) in zip(items, matches, strict=True):
        if match is None:
            yield item, default, status
        else:
            score, index = match
            scores = contenders[index]
            if score == max(scores) and scores.count(score) == 1:
                yield item, readings[index].value, status
            else:
                yield item, default, "contested_reading"


def scored_ocr_readings(readings, annotations, default, seen):
    items = [item for item, _ in annotations]
    matches = unique_ocr_readings(readings, items, default)
    for (_, key), match in zip(annotations, matches, strict=True):
        if key not in seen:
            seen.add(key)
            yield match


def localized_value(readings, item, default):
    return localized_reading(readings, item, default)[0]


def ocr_failure(row, item, *, abstained, localization):
    return {
        "session": row.session, "sequence": row.sequence, "frame": row.frame.frame_number,
        "field": item["field"], "box": item["box"],
        "reason": "abstention" if abstained else "incorrect",
        "localization": localization,
    }


def evaluate(corpus, config, context=None):
    training = {row.frame.sha256: row.frame for row in corpus if row.split == "entrenamiento"}
    reader = build_reader(config, training)
    test = [row for row in corpus if row.split == "prueba"]
    if not test:
        raise ValueError("Partición de prueba vacía.")
    annotations = config.get("annotations", {})
    matrix = {scene: dict.fromkeys(Scene, 0) for scene in Scene}
    entity_examples = []
    unscored = {label: {"detections": 0, "frames": 0, "frames_by_scene": dict.fromkeys(Scene, 0)}
                for label in Entity}
    positives = defaultdict(set)
    negatives = Counter()
    exhaustive_frames = Counter()
    numeric = []
    numeric_failures = []
    text_failures = []
    text = []
    numeric_by_field = defaultdict(list)
    text_by_field = defaultdict(list)
    fields = Counter()
    latency = []
    context_frames = 0
    seen_ocr = set()
    previous = None
    gaps = defaultdict(Counter)
    for frame, row, reset in ordered_events(test, context or {}):
        if reset:
            reader.model.reset()
            previous = None
        gap = None if previous is None else frame.frame_number - previous
        previous = frame.frame_number
        if row is None:
            reader.model.observe(frame)
            context_frames += 1
            continue
        key = (row.session, row.sequence)
        gaps[row.scene]["context_available" if gap is not None and 1 <= gap <= reader.model.max_gap
                        else "without_context"] += 1
        spec = annotations.get(row.frame.sha256, {}) if row.reviewed else {}
        scope, expected = entity_annotations(row.frame, spec)
        numeric_specs = tuple(ocr_annotations(row, spec, "numeric"))
        start = time.perf_counter_ns()
        state = reader.observe(row.frame)
        latency.append((time.perf_counter_ns() - start) / 1e6)
        matrix[row.scene][state.scene.scene] += 1
        # Contar por separado las predicciones sin referencia exhaustiva.
        outside = Counter(hit.entity for hit in state.entities if hit.entity not in scope)
        for label, count in outside.items():
            unscored[label]["detections"] += count
            unscored[label]["frames"] += 1
            unscored[label]["frames_by_scene"][row.scene] += 1
        if scope:
            exhaustive_frames.update(scope)
            entity_examples.append(([detection for detection in state.entities if detection.entity in scope], expected))
            present = {label for label, _ in expected}
            for label in scope:
                if label in present:
                    if row.sequence is not None:
                        positives[label].add(key)
                else:
                    negatives[label] += 1
        if numeric_specs:
            numeric_matches = scored_ocr_readings(state.numeric, numeric_specs, None, seen_ocr)
        else:
            numeric_matches = ()
        for item, actual, localization in numeric_matches:
            pair = (actual, item["expected"])
            if actual != item["expected"]:
                numeric_failures.append(ocr_failure(row, item, abstained=actual is None, localization=localization))
            numeric.append(pair)
            numeric_by_field[item["field"]].append(pair)
            fields[item["field"]] += 1
        text_specs = tuple(ocr_annotations(row, spec, "text"))
        if text_specs:
            text_matches = scored_ocr_readings(state.located_text, text_specs, "", seen_ocr)
        else:
            text_matches = ()
        for item, actual, localization in text_matches:
            pair = (actual, item["expected"])
            if actual != item["expected"]:
                text_failures.append(ocr_failure(row, item, abstained=actual == "", localization=localization))
            text.append(pair)
            text_by_field[item["field"]].append(pair)
            fields[item["field"]] += 1
    recall = {label: row[label]/sum(row.values()) if sum(row.values()) else None for label, row in matrix.items()}
    accuracy = sum(row[label] for label, row in matrix.items()) / len(test)
    measurement = {"accuracy": accuracy, "recall": recall, "confusion_matrix": matrix}
    thresholds = scene_acceptance(len(corpus), {"candidate": measurement})
    scenes = thresholds["methods"]["candidate"]
    entities = entity_metrics(entity_examples)
    for label, metric in entities.items():
        metric.update(positive_sequences=len(positives[label]), negative_frames=negatives[label],
                      pending_review_frames=len(test) - exhaustive_frames[label])
        metric["passed"] = (
            metric["pending_review_frames"] == 0
            and metric["tp"] + metric["fn"] >= MIN_POSITIVES
            and len(positives[label]) >= MIN_POSITIVE_SEQUENCES and negatives[label] > 0
            and metric["precision"] is not None and metric["precision"] >= 0.9
            and metric["recall"] is not None and metric["recall"] >= 0.9
        )
    ocr = text_metrics(text, numeric)
    ocr["numeric_failures"] = numeric_failures
    ocr["text_failures"] = text_failures
    ocr["field_support"] = dict(fields)
    ocr["by_field"] = {
        field: text_metrics(text_by_field[field], numeric_by_field[field])
        for field in sorted(NUMERIC_FIELDS | TEXT_FIELDS)
    }
    ocr["missing_fields"] = sorted((NUMERIC_FIELDS | TEXT_FIELDS) - fields.keys())
    ocr["passed"] = (
        not ocr["missing_fields"]
        and ocr["character_error_rate"] is not None and ocr["character_error_rate"] <= .02
        and ocr["word_error_rate"] is not None and ocr["word_error_rate"] <= .05
        and ocr["numeric_accuracy"] is not None and ocr["numeric_accuracy"] >= .99
    )
    return {
        "scene": {**measurement, **scenes},
        "entities": entities, "ocr": ocr, "unscored_entities": unscored,
        "latency": {"median_ms": statistics.median(latency), "max_ms": max(latency), "frames": len(latency)},
        "corpus_size_met": thresholds["corpus_size_met"],
        "test_reviewed": all(row.reviewed and row.sequence is not None for row in test),
        "test_locations": len({row.location for row in test if row.location != UNKNOWN_LOCATION}),
        "temporal": {"context_frames": context_frames, "per_scene": gaps},
    }


def human_isolation(storage):
    rom = locate_red(storage, SPANISH_RED)
    with PyBoyEmulator(rom.path, mode=EmulatorMode.HUMAN, expected_rom_sha256=rom.sha256) as emulator:
        initial = emulator.step(1)
        if (initial.width, initial.height, initial.frame_number) != (160, 144, 1):
            raise ValueError("La pantalla inicial del modo humano devolvió dimensiones o numeración incorrectas.")
        pressed = emulator.press(Button.B, 1)
        if (pressed.width, pressed.height, pressed.frame_number) != (160, 144, 2):
            raise ValueError("La pulsación de B en modo humano devolvió dimensiones o numeración incorrectas.")
        empty_checkpoint = Checkpoint(emulator.backend, emulator.backend_version, rom.sha256, 0, b"")
        for name, operation in (
            ("leer RAM", lambda: emulator.read_memory(0xD363, 1)),
            ("leer VRAM", lambda: emulator.read_memory(0x8000, 1)),
            ("leer OAM", lambda: emulator.read_memory(0xFE00, 1)),
            ("guardar un checkpoint", emulator.save_checkpoint),
            ("restaurar un checkpoint", lambda: emulator.restore_checkpoint(empty_checkpoint)),
        ):
            try:
                operation()
            except ModeError:
                continue
            except (ValueError, RuntimeError) as error:
                raise ValueError(f"El modo humano falló al intentar {name} sin devolver ModeError.") from error
            raise ValueError(f"El modo humano permitió {name}.")
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("config", type=Path)
    parser.add_argument("--coverage-only", action="store_true",
                        help="Comprueba los archivos y cuenta evidencias revisadas sin inferencia.")
    freeze = parser.add_mutually_exclusive_group()
    freeze.add_argument("--freeze", type=Path, help="Crea una huella privada sin ejecutar la evaluación.")
    freeze.add_argument("--frozen", type=Path, help="Verifica la huella y el historial antes de evaluar.")
    parser.add_argument("--previous", action="append", type=Path, default=[],
                        help="Corpus ya consultado. Repetir al congelar para declarar todo el historial.")
    args = parser.parse_args()
    if args.previous and not args.freeze:
        parser.error("--previous requiere --freeze.")
    if args.coverage_only and (args.freeze or args.frozen):
        parser.error("--coverage-only no admite congelación.")
    storage = LocalStorage()
    output = Path(tempfile.mkdtemp(prefix="phase2-", dir=storage.directory("vision"))) / "report.json"
    report = {"passed": False}

    def finish(code):
        output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(output)
        return code

    try:
        root = LocalStorage(args.corpus).root
        manifest_data = (root / "manifest.jsonl").read_bytes()
        corpus = read_corpus(root, manifest_data=manifest_data)
        report["corpus"] = {split: sum(row.split == split for row in corpus) for split in SPLITS}
        report["integrity"] = all(report["corpus"].values())
        try:
            config_data = args.config.read_bytes()
            config = json.loads(config_data.decode("utf-8-sig"), object_pairs_hook=unique_json_keys)
        except ValueError as error:
            raise ValueError(f"Configuración visual inválida. {error}") from error
        if not isinstance(config, dict):
            raise ValueError("La configuración debe ser un objeto JSON.")
        report["definitive"] = config.get("definitive") is True
        check_training_references(config, corpus)
        context, context_data = read_context_snapshot(root, [row for row in corpus if row.split == "prueba"])
        report["coverage"] = coverage_matrix(corpus, config)
        if args.coverage_only:
            return finish(0)
        if args.freeze:
            destination = args.freeze.resolve()
            LocalStorage(destination.parent)
            frozen = build_freeze(
                root, args.config, corpus, context, args.previous,
                config_data=config_data, manifest_data=manifest_data, context_data=context_data,
            )
            with destination.open("x", encoding="utf-8") as file:
                json.dump(frozen, file, ensure_ascii=False, indent=2)
            print(destination)
            return 0
        if args.frozen:
            report["freeze_sha256"] = verify_freeze(
                args.frozen, root, args.config, corpus, context,
                config_data=config_data, manifest_data=manifest_data, context_data=context_data,
            )
        report.update(evaluate(corpus, config, context))
        for label, metrics in report["entities"].items():
            report["coverage"]["entities"][label].update(
                precision=metrics["precision"], recall=metrics["recall"], passed=metrics["passed"],
            )
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as error:
        report["evaluation_error"] = str(error)
        if args.coverage_only or args.freeze or (args.frozen and "freeze_sha256" not in report):
            return finish(1)
    try:
        report["human_isolation"] = human_isolation(storage)
    except (ValueError, OSError, RuntimeError) as error:
        report["human_isolation"] = False
        report["isolation_error"] = str(error)
    regressions = subprocess.run([sys.executable, "-m", "pytest", "-q"],
                                 cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True)
    report["regression"] = {"passed": regressions.returncode == 0,
                            "stdout": regressions.stdout, "stderr": regressions.stderr}
    scene = report.get("scene", {})
    report["passed"] = bool(
        report.get("integrity") and report.get("corpus_size_met") and report.get("test_reviewed")
        and report.get("definitive") and report.get("freeze_sha256")
        and report.get("test_locations", 0) >= MIN_TEST_LOCATIONS
        and scene.get("passed")
        and all(report["entities"][label]["passed"] for label in Entity)
        and report["ocr"]["passed"] and report["human_isolation"] and report["regression"]["passed"]
    )
    return finish(0 if report["passed"] else 1)


if __name__ == "__main__":
    raise SystemExit(main())

"""Comprueba la aceptación de percepción y genera un informe privado JSON."""

import argparse
import json
import statistics
import subprocess
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path

from pokemonailab.emulators import EmulatorMode, ModeError, PyBoyEmulator
from pokemonailab.perception import Scene
from pokemonailab.roms import locate_red
from pokemonailab.storage import LocalStorage
from pokemonailab.visual_corpus import SPLITS, read_corpus
from pokemonailab.visual_entities import Box, Entity, EntityRecognizer, SpanishGlyphReader, entity_metrics, text_metrics
from pokemonailab.visual_sprites import VisualSpriteSegmenter
from pokemonailab.visual_state import VisualStateReader
from pokemonailab.visual_terrain import ENTITY_BY_TERRAIN, Terrain, TileTerrainRecognizer
from pokemonailab.visual_sequence import ordered_events, read_context
from pokemonailab.visual_windows import BattleIntroPattern, StructuralSceneRecognizer, TemporalSceneRecognizer, WindowGeometry

from benchmark_vision import scene_acceptance
from explore_vision import SPANISH_RED
from phase2_freeze import build_freeze, verify_freeze


NUMERIC_FIELDS = set("ps_actual ps_maximo nivel ataque defensa velocidad especial experiencia pp dinero cantidad".split())
TEXT_FIELDS = {"nombre", "movimiento", "dialogo"}


def entity_scope(spec):
    coverage = spec.get("exhaustive_entities", False)
    if coverage is True:
        return set(Entity)
    if isinstance(coverage, list):
        return {Entity(label) for label in coverage}
    return set()


def unseen_ocr(row, spec, kind, seen):
    """Cuenta una lectura por valor y campo dentro de la misma secuencia."""
    for item in spec.get(kind, []):
        instance = item.get("instance", tuple(item.get("box", ())))
        key = (row.session, row.sequence, kind, item["field"], instance, item["expected"])
        if key not in seen:
            seen.add(key)
            yield item


def coverage_matrix(corpus, config):
    test = [row for row in corpus if row.split == "prueba"]
    scenes = {scene: {"frames": 0, "reviewed": 0, "locations": set()} for scene in Scene}
    entities = {entity: {"positive": 0, "negative": 0, "sequences": set()} for entity in Entity}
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
    ocr = {field: {"samples": 0, "sequences": set()} for field in sorted(NUMERIC_FIELDS | TEXT_FIELDS)}
    seen_ocr = set()
    for row in test:
        scene = scenes[row.scene]
        scene["frames"] += 1
        scene["reviewed"] += int(row.reviewed)
        scene["locations"].add(row.location)
        if not row.reviewed:
            continue
        key = (row.session, row.sequence) if row.sequence else None
        spec = config.get("annotations", {}).get(row.frame.sha256, {})
        labels = Counter(Entity(item["entity"]) for item in spec.get("entities", []))
        for label in entity_scope(spec):
            entity = entities[label]
            entity["positive"] += labels[label]
            entity["negative"] += int(labels[label] == 0)
            if labels[label] and key:
                entity["sequences"].add(key)
        for kind, allowed in (("numeric", NUMERIC_FIELDS), ("text", TEXT_FIELDS)):
            for item in unseen_ocr(row, spec, kind, seen_ocr):
                field = item["field"]
                if field not in allowed:
                    raise ValueError(f"Campo OCR incompatible con {kind}: {field}.")
                if kind == "numeric" and (type(item["expected"]) is not int
                                          or not item["min"] <= item["expected"] <= item["max"]):
                    raise ValueError(f"Valor de referencia inválido: {field}.")
                if kind == "text" and (not isinstance(item["expected"], str) or not item["expected"].strip()):
                    raise ValueError(f"Texto de referencia vacío o inválido: {field}.")
                ocr[field]["samples"] += 1
                if key:
                    ocr[field]["sequences"].add(key)
    for scene in scenes.values():
        scene["locations"] = sorted(scene["locations"])
    for entity in entities.values():
        entity.setdefault("detectors", [])
        entity.update(precision=None, recall=None, passed=None)
        entity["sequences"] = len(entity["sequences"])
        entity["missing_positives"] = max(0, 20 - entity["positive"])
        entity["missing_sequences"] = max(0, 2 - entity["sequences"])
        entity["needs_negative"] = entity["negative"] == 0
    for field in ocr.values():
        field["sequences"] = len(field["sequences"])
        field["missing"] = field["samples"] == 0
    return {"scenes": scenes, "entities": entities, "ocr": ocr}


def build_reader(config, training):
    def frame(row):
        return training[row["sha256"]]

    def box(row):
        return Box(*row["box"])

    window = config["window"]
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
    ocr = SpanishGlyphReader(
        (row["character"], frame(row), box(row)) for row in config.get("glyphs", [])
    )
    terrain = config.get("terrain", [])
    tiles = TileTerrainRecognizer((row["appearance"], frame(row), box(row)) for row in terrain) if terrain else None
    background = config.get("sprite_background", [])
    sprites = VisualSpriteSegmenter((frame(row), box(row)) for row in background) if background else None
    return VisualStateReader(model, geometry, entities=labels, ocr=ocr, temporal=True, terrain=tiles, sprites=sprites)


def localized_value(readings, item, default):
    target = Box(*item["box"])
    overlaps = [(candidate.box.iou(target), candidate) for candidate in readings
                if candidate.name == item["field"]]
    best = max(overlaps, key=lambda match: match[0], default=None)
    if best is None or best[0] < .5 or sum(score == best[0] for score, _ in overlaps) != 1:
        return default
    return best[1].value


def evaluate(corpus, config, context=None):
    training = {row.frame.sha256: row.frame for row in corpus if row.split == "entrenamiento"}
    reader = build_reader(config, training)
    test = [row for row in corpus if row.split == "prueba"]
    if not test:
        raise ValueError("Partición de prueba vacía.")
    annotations = config.get("annotations", {})
    matrix = {scene: dict.fromkeys(Scene, 0) for scene in Scene}
    entity_examples = []
    positives = defaultdict(set)
    negatives = Counter()
    numeric = []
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
        numeric_specs = tuple(unseen_ocr(row, spec, "numeric", seen_ocr))
        start = time.perf_counter_ns()
        state = reader.observe(row.frame)
        latency.append((time.perf_counter_ns() - start) / 1e6)
        matrix[row.scene][state.scene.scene] += 1
        scope = entity_scope(spec)
        if scope:
            expected = [(Entity(item["entity"]), Box(*item["box"]))
                        for item in spec.get("entities", []) if Entity(item["entity"]) in scope]
            entity_examples.append(([detection for detection in state.entities if detection.entity in scope], expected))
            present = {label for label, _ in expected}
            for label in scope:
                if label in present:
                    if row.sequence is not None:
                        positives[label].add(key)
                else:
                    negatives[label] += 1
        for item in numeric_specs:
            pair = (localized_value(state.numeric, item, None), item["expected"])
            numeric.append(pair)
            numeric_by_field[item["field"]].append(pair)
            fields[item["field"]] += 1
        for item in unseen_ocr(row, spec, "text", seen_ocr):
            actual = localized_value(state.located_text, item, "")
            pair = (actual, item["expected"])
            text.append(pair)
            text_by_field[item["field"]].append(pair)
            fields[item["field"]] += 1
    recall = {label: row[label]/sum(row.values()) if sum(row.values()) else None for label, row in matrix.items()}
    accuracy = sum(row[label] for label, row in matrix.items()) / len(test)
    thresholds = scene_acceptance(len(corpus), {"candidate": {"accuracy": accuracy, "recall": recall}})
    scenes = thresholds["methods"]["candidate"]
    entities = entity_metrics(entity_examples)
    for label, metric in entities.items():
        metric.update(positive_sequences=len(positives[label]), negative_frames=negatives[label])
        metric["passed"] = (
            metric["tp"] + metric["fn"] >= 20 and len(positives[label]) >= 2 and negatives[label] > 0
            and metric["precision"] is not None and metric["precision"] >= 0.9
            and metric["recall"] is not None and metric["recall"] >= 0.9
        )
    ocr = text_metrics(text, numeric)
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
        "scene": {"accuracy": accuracy, "recall": recall, "confusion_matrix": matrix, **scenes},
        "entities": entities, "ocr": ocr,
        "latency": {"median_ms": statistics.median(latency), "max_ms": max(latency), "frames": len(latency)},
        "corpus_size_met": thresholds["corpus_size_met"],
        "test_reviewed": all(row.reviewed and row.sequence is not None for row in test),
        "test_locations": len({row.location for row in test}),
        "temporal": {"context_frames": context_frames, "per_scene": gaps},
    }


def human_isolation(storage):
    rom = locate_red(storage, SPANISH_RED)
    with PyBoyEmulator(rom.path, mode=EmulatorMode.HUMAN, expected_rom_sha256=rom.sha256) as emulator:
        emulator.step(1)
        for operation in (lambda: emulator.read_memory(0xD363, 1),
                          emulator.save_checkpoint, lambda: emulator.restore_checkpoint(None)):
            try:
                operation()
            except ModeError:
                continue
            return False
    return True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", type=Path)
    parser.add_argument("config", type=Path)
    parser.add_argument("--coverage-only", action="store_true", help="Cuenta evidencias revisadas sin inferencia.")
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
    try:
        corpus = read_corpus(args.corpus)
        report["corpus"] = {split: sum(row.split == split for row in corpus) for split in SPLITS}
        report["integrity"] = all(report["corpus"].values())
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
        report["definitive"] = config.get("definitive") is True
        report["coverage"] = coverage_matrix(corpus, config)
        if args.coverage_only:
            output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            print(output)
            return 0
        context = read_context(args.corpus.resolve(), [row for row in corpus if row.split == "prueba"])
        if args.freeze:
            destination = args.freeze.resolve()
            LocalStorage(destination.parent)
            frozen = build_freeze(args.corpus, args.config, corpus, context, args.previous)
            with destination.open("x", encoding="utf-8") as file:
                json.dump(frozen, file, ensure_ascii=False, indent=2)
            print(destination)
            return 0
        if args.frozen:
            report["freeze_sha256"] = verify_freeze(args.frozen, args.corpus, args.config, corpus, context)
        report.update(evaluate(corpus, config, context))
        for label, metrics in report["entities"].items():
            report["coverage"]["entities"][label].update(
                precision=metrics["precision"], recall=metrics["recall"], passed=metrics["passed"],
            )
    except (ValueError, KeyError, TypeError, OSError, RuntimeError) as error:
        report["evaluation_error"] = str(error)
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
        and report.get("definitive") and report.get("freeze_sha256") and report.get("test_locations", 0) >= 2
        and scene.get("accuracy_met") and not scene["missing_scenes"] and not scene["below_recall"]
        and all(metric["passed"] for metric in report["entities"].values())
        and report["ocr"]["passed"] and report["human_isolation"] and report["regression"]["passed"]
    )
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(output)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

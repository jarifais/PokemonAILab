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
from pokemonailab.visual_state import NumericRegion, VisualStateReader
from pokemonailab.visual_windows import BattleIntroPattern, StructuralSceneRecognizer, TemporalSceneRecognizer, WindowGeometry

from benchmark_vision import scene_acceptance
from explore_vision import SPANISH_RED


NUMERIC_FIELDS = set("ps_actual ps_maximo nivel ataque defensa velocidad especial experiencia pp dinero cantidad".split())
TEXT_FIELDS = {"nombre", "movimiento", "dialogo"}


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
    return VisualStateReader(model, geometry, entities=labels, ocr=ocr, temporal=True)


def evaluate(corpus, config):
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
    fields = Counter()
    latency = []
    sequence = None
    for row in sorted(test, key=lambda row: (row.session, row.sequence or "", row.frame.frame_number)):
        key = (row.session, row.sequence)
        if key != sequence or row.sequence is None:
            reader.model.reset()
        sequence = key
        spec = annotations.get(row.frame.sha256, {})
        regions = tuple(
            NumericRegion(item["field"], Box(*item["box"]), item["min"], item["max"])
            for item in spec.get("numeric", [])
        )
        start = time.perf_counter_ns()
        state = reader.observe(row.frame, numeric=regions)
        matrix[row.scene][state.scene.scene] += 1
        if spec.get("exhaustive_entities") is True:
            expected = [(Entity(item["entity"]), Box(*item["box"])) for item in spec["entities"]]
            entity_examples.append((state.entities, expected))
            present = {label for label, _ in expected}
            for label in Entity:
                if label in present:
                    if row.sequence is not None:
                        positives[label].add(key)
                else:
                    negatives[label] += 1
        for item, value in zip(spec.get("numeric", []), state.numeric, strict=True):
            numeric.append((value.value, item["expected"]))
            fields[item["field"]] += 1
        for item in spec.get("text", []):
            actual = reader.ocr.read(row.frame, Box(*item["box"]))
            text.append((actual, item["expected"]))
            fields[item["field"]] += 1
        latency.append((time.perf_counter_ns() - start) / 1e6)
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
    args = parser.parse_args()
    storage = LocalStorage()
    output = Path(tempfile.mkdtemp(prefix="phase2-", dir=storage.directory("vision"))) / "report.json"
    report = {"passed": False}
    try:
        corpus = read_corpus(args.corpus)
        report["corpus"] = {split: sum(row.split == split for row in corpus) for split in SPLITS}
        report["integrity"] = all(report["corpus"].values())
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
        report["definitive"] = config.get("definitive") is True
        report.update(evaluate(corpus, config))
    except (ValueError, KeyError, TypeError, OSError) as error:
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
        and report.get("definitive") and report.get("test_locations", 0) >= 2
        and scene.get("accuracy_met") and not scene["missing_scenes"] and not scene["below_recall"]
        and all(metric["passed"] for metric in report["entities"].values())
        and report["ocr"]["passed"] and report["human_isolation"] and report["regression"]["passed"]
    )
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(output)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

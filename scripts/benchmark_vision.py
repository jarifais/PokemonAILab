"""Compara tres métodos sobre un corpus privado con particiones fijas."""

import argparse
import copy
import hashlib
import json
import statistics
import sys
import time
from pathlib import Path

import numpy as np

from pokemonailab.perception import Scene, SceneRecognizer
from pokemonailab.visual_corpus import SPLITS, read_corpus
from pokemonailab.visual_entities import Box, luma
from pokemonailab.visual_layout import has_dense_terrain
from pokemonailab.visual_windows import StructuralSceneRecognizer, WindowGeometry
from pokemonailab.storage import LocalStorage


def describe(frame):
    gray = luma(frame).reshape(36, 4, 40, 4).mean(axis=(1, 3)) / 255
    edges = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    return gray, edges


def pattern_model(training):
    examples = np.array([describe(sample.frame) for sample in training])
    labels = [sample.scene for sample in training]

    def predict(frame):
        image = np.array(describe(frame))
        distances = []
        for dy, dx in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            shifted = np.roll(image, (dy, dx), axis=(1, 2))[:, 1:-1, 1:-1]
            distances.append(np.abs(examples[:, :, 1:-1, 1:-1] - shifted).mean(axis=(1, 2, 3)))
        best = np.min(distances, axis=0)
        index = int(np.argmin(best))
        return labels[index] if best[index] <= 0.16 else Scene.UNKNOWN

    return predict


def texture_features(frame):
    pixels = luma(frame)
    tiles = pixels.reshape(18, 8, 20, 8).transpose(0, 2, 1, 3).reshape(18, 20, 64)
    features = []
    for band in np.array_split(tiles, 3):
        mean = band.mean(axis=-1)
        deviation = band.std(axis=-1)
        features.extend(np.histogram(mean, bins=(0, 32, 96, 160, 224, 256))[0] / mean.size)
        features.extend(np.histogram(deviation, bins=(0, 10, 25, 50, 80, 129))[0] / mean.size)
    return np.array(features)


def texture_model(training):
    labels = [sample.scene for sample in training]
    prototypes = np.array([texture_features(sample.frame) for sample in training])

    def predict(frame):
        distances = np.abs(prototypes - texture_features(frame)).mean(axis=1)
        closest = int(np.argmin(distances))
        return labels[closest] if distances[closest] <= 0.13 else Scene.UNKNOWN

    return predict


def _network(nn, classes):
    return nn.Sequential(
        nn.Conv2d(1, 8, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Conv2d(8, 16, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool2d((4, 5)),
        nn.Flatten(), nn.Linear(320, classes),
    )


def _encode(torch, device, frames):
    return torch.as_tensor(np.array([describe(frame)[0] for frame in frames])[:, None],
                           dtype=torch.float32, device=device)


def _cnn_predict(torch, device, model, labels):
    @torch.no_grad()
    def predict(frame):
        scores = model(_encode(torch, device, [frame])).softmax(1)[0].tolist()
        best_index = max(range(len(scores)), key=scores.__getitem__)
        return labels[best_index] if scores[best_index] >= 0.55 else Scene.UNKNOWN

    return predict


def load_cnn(torch, device, path):
    path = path.resolve(strict=True)
    LocalStorage(path.parent)
    payload = torch.load(path, map_location=device, weights_only=True)
    labels = [Scene(name) for name in payload["labels"]]
    model = _network(torch.nn, len(labels)).to(device)
    model.load_state_dict(payload["weights"])
    model.eval()
    return _cnn_predict(torch, device, model, labels)


def cnn_model(torch, device, training, validation, output, epochs, resume=None):
    nn = torch.nn
    labels = sorted({sample.scene for sample in training})
    torch.manual_seed(2026)
    if device == "cpu":
        torch.set_num_threads(2)
    model = _network(nn, len(labels)).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.003)

    def targets(samples):
        return torch.tensor([labels.index(s.scene) for s in samples], device=device)

    x = _encode(torch, device, [s.frame for s in training])
    y = targets(training)
    class_weights = torch.bincount(y, minlength=len(labels)).float().rsqrt()
    known_validation = [s for s in validation if s.scene in labels]
    if not known_validation:
        raise ValueError("La validación necesita ejemplos de categorías entrenadas.")
    vx = _encode(torch, device, [s.frame for s in known_validation])
    vy = targets(known_validation)
    digest = hashlib.sha256()
    for split in (training, validation):
        digest.update(b"|")
        for sample in split:
            digest.update(f"{sample.scene.value}:{sample.frame.sha256}\n".encode())
    fingerprint = digest.hexdigest()
    best_loss = float("inf")
    start_epoch = 0
    labels_saved = [scene.value for scene in labels]
    if resume is not None:
        checkpoint = torch.load(resume, map_location=device, weights_only=True)
        if checkpoint.get("schema") != 1 or checkpoint["fingerprint"] != fingerprint or checkpoint["labels"] != labels_saved:
            raise ValueError("El checkpoint corresponde a otro corpus o arquitectura.")
        start_epoch = checkpoint["epoch"]
        if not 0 <= start_epoch < epochs:
            raise ValueError("Las épocas solicitadas deben superar la época del checkpoint.")
        model.load_state_dict(checkpoint["current"])
        optimizer.load_state_dict(checkpoint["optimizer"])
        best, best_loss, best_epoch = checkpoint["best"], checkpoint["loss"], checkpoint["best_epoch"]
    for epoch in range(start_epoch, epochs):
        model.train()
        shuffle = torch.Generator(device="cpu").manual_seed(2026 + epoch)
        for indices in torch.randperm(len(x), generator=shuffle).split(32):
            optimizer.zero_grad()
            loss = nn.functional.cross_entropy(model(x[indices]), y[indices], weight=class_weights)
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            val_loss = nn.functional.cross_entropy(model(vx), vy).item()
        if val_loss < best_loss:
            best_loss = val_loss
            best = copy.deepcopy(model.state_dict())
            best_epoch = epoch + 1
        pending = output / "training.tmp"
        torch.save({
            "schema": 1, "fingerprint": fingerprint, "labels": labels_saved, "epoch": epoch + 1,
            "current": model.state_dict(), "optimizer": optimizer.state_dict(),
            "best": best, "loss": best_loss, "best_epoch": best_epoch,
        }, pending)
        pending.replace(output / "training.pt")
    model.load_state_dict(best)
    torch.save({"labels": [s.value for s in labels], "weights": best, "epoch": best_epoch},
               output / "cnn.pt")

    return _cnn_predict(torch, device, model, labels)


def measure(predict, samples):
    matrix = {scene: dict.fromkeys(Scene, 0) for scene in Scene}
    times = []
    cpu_start = time.process_time()
    for sample in samples:
        start = time.perf_counter_ns()
        predicted = predict(sample.frame)
        times.append((time.perf_counter_ns() - start) / 1e6)
        matrix[sample.scene][predicted] += 1
    precision = {}
    recall = {}
    f1 = {}
    for label, row in matrix.items():
        correct = row[label]
        predicted = sum(other[label] for other in matrix.values())
        support = sum(row.values())
        precision[label] = correct / predicted if predicted else None
        recall[label] = correct / support if support else None
        f1[label] = 2 * correct / (support + predicted) if support + predicted else None
    return {
        "accuracy": sum(row[label] for label, row in matrix.items()) / len(samples),
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "confusion_matrix": matrix,
        "median_ms": statistics.median(times),
        "max_ms": max(times),
        "cpu_seconds": time.process_time() - cpu_start,
    }


REQUIRED_SCENES = (Scene.MAP, Scene.DIALOGUE, Scene.MENU, Scene.BATTLE, Scene.TRANSITION)
MIN_CORPUS_SIZE = 500


def majority_baseline(support):
    """Calcula la exactitud de predecir siempre la escena más frecuente de la reserva."""
    total = sum(support[scene] for scene in REQUIRED_SCENES)
    largest = max(support[scene] for scene in REQUIRED_SCENES)
    return {
        "majority_scenes": [s for s in REQUIRED_SCENES if total and support[s] == largest],
        "majority_accuracy": largest / total if total else None,
        "unknown_references": support[Scene.UNKNOWN],
    }


def scene_acceptance(corpus_size, measurements):
    """Evalúa los umbrales de escena. La independencia y las entidades se auditan aparte."""
    methods = {}
    for name, result in measurements.items():
        matrix = result["confusion_matrix"]
        baseline = majority_baseline({scene: sum(row.values()) for scene, row in matrix.items()})
        recall = result["recall"]
        missing = [s for s in REQUIRED_SCENES if recall[s] is None]
        below = [s for s in REQUIRED_SCENES if recall[s] is not None and recall[s] < 0.90]
        ties_or_worse = [
            s for s in REQUIRED_SCENES
            if recall[s] is not None and recall[s] <= baseline["majority_accuracy"]
        ]
        accuracy_met = result["accuracy"] >= 0.95
        methods[name] = {
            **baseline,
            "accuracy_met": accuracy_met,
            "missing_scenes": missing,
            "below_recall": below,
            "not_above_majority": ties_or_worse,
            "passed": accuracy_met and not (missing or below or ties_or_worse or baseline["unknown_references"]),
        }
    return {
        "minimum_corpus_size": MIN_CORPUS_SIZE,
        "minimum_accuracy": 0.95,
        "minimum_recall_per_scene": 0.90,
        "corpus_size_met": corpus_size >= MIN_CORPUS_SIZE,
        "methods": methods,
    }


def torch_device(torch):
    result = {"torch": torch.__version__, "cuda_build": torch.version.cuda, "device": "cpu"}
    if torch.cuda.is_available():
        result.update(gpu=torch.cuda.get_device_name(), capability=list(torch.cuda.get_device_capability()),
                      architectures=torch.cuda.get_arch_list())
        try:
            layer = torch.nn.Conv2d(1, 4, 3).cuda()
            loss = layer(torch.randn(4, 1, 16, 16, device="cuda")).square().mean()
            loss.backward()
            torch.cuda.synchronize()
            if not torch.isfinite(loss).item():
                raise RuntimeError("La convolución devolvió un resultado no finito.")
            result["device"] = "cuda"
        except RuntimeError as error:
            result["cuda_error"] = str(error)
    return result


def peak_rss_bytes():
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [
                ("size", wintypes.DWORD), ("faults", wintypes.DWORD),
                ("peak_working_set", ctypes.c_size_t), ("working_set", ctypes.c_size_t),
                ("peak_paged", ctypes.c_size_t), ("paged", ctypes.c_size_t),
                ("peak_nonpaged", ctypes.c_size_t), ("nonpaged", ctypes.c_size_t),
                ("pagefile", ctypes.c_size_t), ("peak_pagefile", ctypes.c_size_t),
            ]

        counters = Counters()
        counters.size = ctypes.sizeof(counters)
        handle = ctypes.windll.kernel32.GetCurrentProcess
        handle.restype = wintypes.HANDLE
        measure = ctypes.windll.psapi.GetProcessMemoryInfo
        measure.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        if measure(handle(), ctypes.byref(counters), counters.size):
            return counters.peak_working_set
        return None

    import resource

    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return rss if sys.platform == "darwin" else rss * 1024


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("corpus", nargs="?", type=Path)
    parser.add_argument("--probe", action="store_true")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--development", action="store_true", help="Mide sólo la partición de validación.")
    parser.add_argument("--window-reference", type=Path, help="Captura RGB de diálogo del entrenamiento.")
    parser.add_argument("--method", choices=("all", "structure"), default="all")
    parser.add_argument("--resume", type=Path, help="Checkpoint privado training.pt del mismo corpus.")
    args = parser.parse_args()
    import torch

    device = torch_device(torch)
    if args.probe:
        print(json.dumps(device, indent=2))
        return
    if args.corpus is None or not 1 <= args.epochs <= 500:
        parser.error("Indica un corpus y un número de épocas entre 1 y 500.")
    corpus = read_corpus(args.corpus)
    training, validation, test = ([s for s in corpus if s.split == split] for split in SPLITS)
    training = [s for s in training if s.scene is not Scene.UNKNOWN]
    if not training or not validation or not test:
        parser.error("Se necesitan muestras en las tres particiones.")
    evaluation = validation if args.development else test
    import tempfile
    output = Path(tempfile.mkdtemp(prefix="benchmark-", dir=args.corpus.resolve()))
    baseline = SceneRecognizer((s.scene, s.frame) for s in training)
    predict_patterns = pattern_model(training)
    measurements = {}
    if args.method == "all":
        resume = None
        if args.resume is not None:
            resume = args.resume.resolve(strict=True)
            LocalStorage(resume.parent)
        predict_cnn = cnn_model(torch, device["device"], training, validation, output, args.epochs, resume)
        measurements.update({
            "baseline": measure(lambda frame: baseline.observe(frame).scene, evaluation),
            "patterns": measure(predict_patterns, evaluation),
            "layout": measure(lambda frame: Scene.MAP if has_dense_terrain(frame) else predict_patterns(frame), evaluation),
            "texture": measure(texture_model(training), evaluation),
            "cnn": measure(predict_cnn, evaluation),
        })
    if args.method == "structure" and not args.window_reference:
        parser.error("El método estructural necesita una referencia de diálogo de entrenamiento.")
    if args.window_reference:
        reference = args.window_reference.read_bytes()
        calibration = next(
            (s.frame for s in training
             if s.scene is Scene.DIALOGUE and s.frame.rgb == reference),
            None,
        )
        if calibration is None:
            parser.error("La referencia de diálogo debe pertenecer a entrenamiento.")
        structural = StructuralSceneRecognizer(WindowGeometry(calibration, Box(0, 96, 160, 48)))
        measurements["structure"] = measure(lambda frame: structural.observe(frame).scene, evaluation)
    report = {
        "hardware": device,
        "evaluation_split": "validacion" if args.development else "prueba",
        "evaluation_samples": len(evaluation),
        "split_sizes": {
            split: sum(sample.split == split for sample in corpus) for split in SPLITS
        },
        **measurements,
    }
    if not args.development:
        report["test_samples"] = len(test)
        report["scene_acceptance"] = scene_acceptance(len(corpus), measurements)
    report["process_peak_rss_bytes"] = peak_rss_bytes()
    if device["device"] == "cuda":
        report["cuda_peak_bytes"] = torch.cuda.max_memory_allocated()
    (output / "metrics.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()

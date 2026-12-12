"""Compara tres métodos sobre un corpus privado con particiones fijas."""

import argparse
import copy
import json
import statistics
import sys
import time
from pathlib import Path

import numpy as np

from pokemonailab.perception import Scene, SceneRecognizer
from pokemonailab.visual_corpus import SPLITS, read_corpus
from pokemonailab.visual_entities import luma
from pokemonailab.visual_layout import has_dense_terrain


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


def cnn_model(torch, device, training, validation, output, epochs):
    nn = torch.nn
    labels = sorted({sample.scene for sample in training})
    torch.manual_seed(2026)
    if device == "cpu":
        torch.set_num_threads(2)
    model = nn.Sequential(
        nn.Conv2d(1, 8, 3, padding=1), nn.ReLU(), nn.MaxPool2d(2),
        nn.Conv2d(8, 16, 3, padding=1), nn.ReLU(), nn.AdaptiveAvgPool2d((4, 5)),
        nn.Flatten(), nn.Linear(320, len(labels)),
    ).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=0.003)

    def encode(frames):
        return torch.as_tensor(np.array([describe(frame)[0] for frame in frames])[:, None],
                               dtype=torch.float32, device=device)

    def targets(samples):
        return torch.tensor([labels.index(s.scene) for s in samples], device=device)

    x = encode([s.frame for s in training])
    y = targets(training)
    known_validation = [s for s in validation if s.scene in labels]
    if not known_validation:
        raise ValueError("La validación necesita ejemplos de categorías entrenadas.")
    vx = encode([s.frame for s in known_validation])
    vy = targets(known_validation)
    best_loss = float("inf")
    for epoch in range(epochs):
        model.train()
        for indices in torch.randperm(len(x)).split(32):
            optimizer.zero_grad()
            loss = nn.functional.cross_entropy(model(x[indices]), y[indices])
            loss.backward()
            optimizer.step()
        model.eval()
        with torch.no_grad():
            val_loss = nn.functional.cross_entropy(model(vx), vy).item()
        if val_loss < best_loss:
            best_loss = val_loss
            best = copy.deepcopy(model.state_dict())
            best_epoch = epoch + 1
    model.load_state_dict(best)
    torch.save({"labels": [s.value for s in labels], "weights": best, "epoch": best_epoch},
               output / "cnn.pt")

    @torch.no_grad()
    def predict(frame):
        scores = model(encode([frame])).softmax(1)[0].tolist()
        best_index = max(range(len(scores)), key=scores.__getitem__)
        return labels[best_index] if scores[best_index] >= 0.55 else Scene.UNKNOWN

    return predict


def measure(predict, samples):
    matrix = {scene: dict.fromkeys(Scene, 0) for scene in Scene}
    times = []
    cpu_start = time.process_time()
    for sample in samples:
        start = time.perf_counter_ns()
        predicted = predict(sample.frame)
        times.append((time.perf_counter_ns() - start) / 1e6)
        matrix[sample.scene][predicted] += 1
    return {
        "accuracy": sum(row[label] for label, row in matrix.items()) / len(samples),
        "recall": {label: row[label] / sum(row.values()) if sum(row.values()) else None
                   for label, row in matrix.items()},
        "confusion_matrix": matrix,
        "median_ms": statistics.median(times),
        "max_ms": max(times),
        "cpu_seconds": time.process_time() - cpu_start,
    }


def scene_acceptance(corpus_size, measurements):
    """Evalúa los umbrales de escena. La independencia y las entidades se auditan aparte."""
    required = (Scene.MAP, Scene.DIALOGUE, Scene.MENU, Scene.BATTLE, Scene.TRANSITION)
    return {
        "minimum_corpus_size": 500,
        "minimum_accuracy": 0.95,
        "minimum_recall_per_scene": 0.90,
        "corpus_size_met": corpus_size >= 500,
        "methods": {
            name: {
                "accuracy_met": result["accuracy"] >= 0.95,
                "missing_scenes": [scene for scene in required if result["recall"][scene] is None],
                "below_recall": [
                    scene for scene in required
                    if result["recall"][scene] is not None and result["recall"][scene] < 0.90
                ],
            }
            for name, result in measurements.items()
        },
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
    import tempfile
    output = Path(tempfile.mkdtemp(prefix="benchmark-", dir=args.corpus.resolve()))
    baseline = SceneRecognizer((s.scene, s.frame) for s in training)
    predict_patterns = pattern_model(training)
    predict_cnn = cnn_model(torch, device["device"], training, validation, output, args.epochs)
    measurements = {
        "baseline": measure(lambda frame: baseline.observe(frame).scene, test),
        "patterns": measure(predict_patterns, test),
        "layout": measure(lambda frame: Scene.MAP if has_dense_terrain(frame) else predict_patterns(frame), test),
        "texture": measure(texture_model(training), test),
        "cnn": measure(predict_cnn, test),
    }
    report = {
        "hardware": device,
        "test_samples": len(test),
        "split_sizes": {
            split: sum(sample.split == split for sample in corpus) for split in SPLITS
        },
        **measurements,
        "scene_acceptance": scene_acceptance(len(corpus), measurements),
    }
    report["process_peak_rss_bytes"] = peak_rss_bytes()
    if device["device"] == "cuda":
        report["cuda_peak_bytes"] = torch.cuda.max_memory_allocated()
    (output / "metrics.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()

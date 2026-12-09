"""Evalúa escenas etiquetadas con datos locales y detecta fugas entre conjuntos."""

import argparse
import json
from pathlib import Path

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Scene, SceneRecognizer


def samples(root: Path):
    for scene in Scene:
        if scene is Scene.UNKNOWN:
            continue
        for path in sorted((root / scene.value).glob("*.rgb")):
            yield scene, ScreenFrame(0, 160, 144, path.read_bytes())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("references", type=Path)
    parser.add_argument("held_out", type=Path)
    args = parser.parse_args()
    references = list(samples(args.references))
    reserved = list(samples(args.held_out))
    if not reserved:
        parser.error("El conjunto reservado está vacío.")
    if {frame.sha256 for _, frame in references} & {frame.sha256 for _, frame in reserved}:
        parser.error("Hay fotogramas idénticos en referencias y conjunto reservado.")
    model = SceneRecognizer(references)
    matrix = {scene: dict.fromkeys(Scene, 0) for scene in Scene if scene is not Scene.UNKNOWN}
    for expected, frame in reserved:
        matrix[expected][model.observe(frame).scene] += 1
    counts = {scene: sum(row.values()) for scene, row in matrix.items()}
    majority = max(counts, key=counts.__getitem__)
    recall = {scene: matrix[scene][scene] / count if count else None for scene, count in counts.items()}
    print(json.dumps({
        "confusion_matrix": matrix,
        "recall": recall,
        "majority_scene": majority,
        "majority_accuracy": counts[majority] / len(reserved),
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

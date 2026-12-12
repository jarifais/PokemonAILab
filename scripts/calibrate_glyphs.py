"""Construye un catálogo OCR privado a partir de regiones etiquetadas."""

import argparse
import hashlib
import json
import tempfile
from collections import defaultdict
from pathlib import Path

from pokemonailab.emulators import ScreenFrame
from pokemonailab.storage import LocalStorage
from pokemonailab.visual_entities import Box, luma


def build(root, labels):
    variants = defaultdict(dict)
    identities = defaultdict(set)
    for row in labels:
        path = (root / row["archivo"]).resolve(strict=True)
        if not path.is_relative_to(root) or path.suffix != ".rgb":
            raise ValueError("Captura fuera de la carpeta de calibración.")
        frame = ScreenFrame(0, 160, 144, path.read_bytes())
        image = luma(frame)
        for offset, character in enumerate(row["texto"]):
            position = Box(row["x"] + offset * row.get("paso", 8), row["y"], 8, 8)
            pixels = (position.crop(image) < 128).tobytes()
            signature = hashlib.sha256(pixels).hexdigest()
            identities[signature].add(character)
            variants[character].setdefault(signature, {
                "character": character, "sha256": frame.sha256, "archivo": str(path),
                "box": [position.x, position.y, position.width, position.height],
            })
    return {
        "glyphs": [example for values in variants.values() for example in values.values()],
        "coverage": {character: len(values) for character, values in sorted(variants.items())},
        "collisions": [sorted(chars) for chars in identities.values() if len(chars) > 1],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("annotations", type=Path)
    args = parser.parse_args()
    root = LocalStorage(args.directory).root
    labels = json.loads(args.annotations.read_text(encoding="utf-8-sig"))
    report = build(root, labels)
    output = Path(tempfile.mkdtemp(prefix="glyphs-", dir=LocalStorage().directory("vision"))) / "catalog.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(output)


if __name__ == "__main__":
    main()

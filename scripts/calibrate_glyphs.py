"""Construye un catálogo OCR privado a partir de regiones etiquetadas."""

import argparse
import json
import tempfile
from collections import defaultdict
from itertools import combinations
from pathlib import Path
from string import digits

from pokemonailab.emulators import ScreenFrame
from pokemonailab.storage import LocalStorage
from pokemonailab.visual_entities import DEFAULT_GLYPH_ERRORS, Box, SpanishGlyphReader, glyph_code, luma
from pokemonailab.visual_fields import dialogue_regions


def dialogue_line_patterns(frame: ScreenFrame, offset=(0, 0)) -> dict[Box, tuple[int, ...]]:
    """Devuelve las máscaras de cada línea no vacía sin consultar el catálogo OCR."""
    patterns = {}
    for line in dialogue_regions(frame, offset):
        ink = luma(frame, region=line) < 128
        codes = tuple(glyph_code(ink[:, x:x + 8]) for x in range(0, line.width, 8))
        # Los espacios interiores distinguen textos. El relleno de los extremos
        # puede cambiar al desplazarse el diálogo o parpadear la flecha.
        occupied = [i for i, code in enumerate(codes) if code]
        if occupied:
            patterns[line] = codes[occupied[0]:occupied[-1] + 1]
    return patterns


def review_dialogue_glyphs(frame: ScreenFrame, reader: SpanishGlyphReader, offset=(0, 0)) -> dict[Box, str]:
    """Localiza celdas sin lectura exacta y unívoca en un diálogo ya identificado.

    El valor es la lectura habitual, incluido el espacio si la tolerancia
    borra un trazo. Una propuesta no equivale a una etiqueta revisada.
    """
    pending = {}
    for line in dialogue_regions(frame, offset):
        for index, character in enumerate(reader.read(frame, line, max_errors=0)):
            if character == "�":
                cell = Box(line.x + 8 * index, line.y, 8, 8)
                pending[cell] = reader.read(frame, cell) or " "
    return pending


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
            signature = glyph_code(position.crop(image) < 128)
            identities[signature].add(character)
            variants[character].setdefault(signature, {
                "character": character, "sha256": frame.sha256, "archivo": str(path),
                "box": [position.x, position.y, position.width, position.height],
            })
    # Si falta una de las dos referencias, el OCR podría devolver la otra.
    near_matches = []
    for left, right in combinations(sorted(variants), 2):
        distance = min((a ^ b).bit_count() for a in variants[left] for b in variants[right])
        if 0 < distance <= DEFAULT_GLYPH_ERRORS:
            near_matches.append({"characters": [left, right], "pixels": distance})
    # La lectura numérica exige coincidencia exacta. La firma cero ya
    # pertenece al espacio en blanco, aunque no se haya etiquetado.
    ambiguous_digits = [
        d for d in digits if d in variants
        and not any(code and len(identities[code]) == 1 for code in variants[d])
    ]
    return {
        "glyphs": [example for values in variants.values() for example in values.values()],
        "coverage": {character: len(values) for character, values in sorted(variants.items())},
        "collisions": [sorted(chars) for chars in identities.values() if len(chars) > 1],
        "near_matches": near_matches,
        "missing_digits": [d for d in digits if d not in variants],
        "ambiguous_digits": ambiguous_digits,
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

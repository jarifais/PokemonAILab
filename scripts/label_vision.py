"""Propone etiquetas de escena y entidades para capturas privadas de laboratorio."""

import argparse
import json
import tempfile
from collections import Counter
from pathlib import Path

from pokemonailab.emulators import ScreenFrame
from pokemonailab.perception import Scene
from pokemonailab.storage import LocalStorage
from pokemonailab.visual_corpus import _signature
from pokemonailab.visual_entities import Box, luma
from pokemonailab.visual_windows import WindowGeometry, battle_health_bars


def classify(frame, windows, battle):
    boxes = windows.locate(frame)
    bars = battle_health_bars(frame)
    dialogue = Box(0, 96, 160, 48)
    menu = any(box != dialogue for box in boxes)
    if battle and bars:
        return Scene.BATTLE
    if menu:
        return Scene.MENU
    if dialogue in boxes and not battle:
        return Scene.DIALOGUE
    # Una imagen sin recuadro puede ser un mapa, un fundido u otra pantalla.
    # Se conserva como propuesta para muestreo y revisión.
    pixels = luma(frame)
    if not battle and pixels.std() >= 26 and min((pixels < 224).mean(), (pixels > 24).mean()) >= 0.1:
        return Scene.MAP
    return Scene.UNKNOWN


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("reference", type=Path)
    parser.add_argument("runs", type=Path, nargs="+")
    parser.add_argument("--data-dir", type=Path)
    args = parser.parse_args()
    storage = LocalStorage(args.data_dir)
    reference = ScreenFrame(0, 160, 144, args.reference.read_bytes())
    windows = WindowGeometry(reference, Box(0, 96, 160, 48))
    output = Path(tempfile.mkdtemp(prefix="proposals-", dir=storage.directory("vision")))
    counts = Counter()
    signatures = set()
    with (output / "proposals.jsonl").open("x", encoding="utf-8") as manifest:
        for run in args.runs:
            base = LocalStorage(run).root
            with (base / "captures.jsonl").open(encoding="utf-8") as captures:
                for line in captures:
                    row = json.loads(line)
                    if "archivo" not in row:
                        continue
                    file = (base / row["archivo"]).resolve()
                    if file.parent != base or file.suffix != ".rgb":
                        raise ValueError("Captura fuera de su sesión.")
                    frame = ScreenFrame(row["fotograma"], 160, 144, file.read_bytes())
                    if frame.sha256 != row["sha256"]:
                        raise ValueError(f"Hash inválido en {file.name}.")
                    signature = _signature(frame)
                    if any((signature ^ other).bit_count() <= 6 for other in signatures):
                        continue
                    signatures.add(signature)
                    lab = row["referencia_laboratorio"]
                    scene = classify(frame, windows, lab["estado_combate"][5] in (1, 2))
                    counts[scene] += 1
                    manifest.write(json.dumps({
                        "archivo": str(file), "sha256": frame.sha256, "sesion": base.name,
                        "secuencia": f"{base.name}-{row['secuencia']}", "fotograma": frame.frame_number,
                        "ubicacion": lab["mapa"], "propuesta": scene, "revisada": False,
                    }) + "\n")
    print(json.dumps({"directorio": str(output), "propuestas": counts}))


if __name__ == "__main__":
    main()

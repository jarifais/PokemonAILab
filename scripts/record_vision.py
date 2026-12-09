"""Captura fotogramas privados en modo humano a partir de un plan de botones."""

import argparse
import json
import tempfile
from pathlib import Path

from pokemonailab.emulators import Button, EmulatorMode, PyBoyEmulator
from pokemonailab.roms import locate_red
from pokemonailab.storage import LocalStorage


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha256")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--data-dir", type=Path)
    args = parser.parse_args()
    storage = LocalStorage(args.data_dir)
    rom = locate_red(storage, args.sha256)
    rows = json.loads(args.plan.read_text(encoding="utf-8-sig"))
    if not isinstance(rows, list) or not 1 <= len(rows) <= 5000:
        parser.error("Introduce un plan con entre 1 y 5 000 pasos.")
    actions = []
    for row in rows:
        button = Button(row["boton"]) if "boton" in row else None
        advance = row.get("espera", 1)
        hold = row.get("pulsacion", 8)
        if type(advance) is not int or type(hold) is not int or not 1 <= advance <= 3600 or not 1 <= hold <= 120:
            parser.error("Paso con duración fuera de los límites.")
        actions.append((button, advance, hold, row.get("captura", False) is True))

    output = Path(tempfile.mkdtemp(prefix="session-", dir=storage.directory("vision")))
    with PyBoyEmulator(rom.path, mode=EmulatorMode.HUMAN, expected_rom_sha256=rom.sha256) as emulator:
        provenance = {
            "rom_sha256": rom.sha256, "emulator": emulator.backend,
            "version": emulator.backend_version, "mode": EmulatorMode.HUMAN.value, "steps": rows,
        }
        (output / "session.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
        with (output / "captures.jsonl").open("x", encoding="utf-8") as manifest:
            for button, advance, hold, capture in actions:
                if button is not None:
                    emulator.press(button, hold)
                frame = emulator.step(advance)
                if capture:
                    name = f"{frame.frame_number}.rgb"
                    (output / name).write_bytes(frame.rgb)
                    json.dump({"archivo": name, "fotograma": frame.frame_number, "sesion": output.name},
                              manifest)
                    manifest.write("\n")
    print(output)


if __name__ == "__main__":
    main()

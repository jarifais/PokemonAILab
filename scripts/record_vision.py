"""Captura fotogramas privados a partir de un plan reproducible de botones."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

from pokemonailab.emulators import Button, Checkpoint, EmulatorMode, PyBoyEmulator
from pokemonailab.roms import locate_red
from pokemonailab.storage import LocalStorage


def visible_oam(emulator):
    """Propuestas de cajas de tiles en laboratorio, sin identidades de entidades."""
    data = emulator.read_memory(0xFE00, 160)
    height = 16 if emulator.read_memory(0xFF40, 1)[0] & 4 else 8
    result = []
    for offset in range(0, len(data), 4):
        y, x, tile, flags = data[offset:offset+4]
        x, y = x - 8, y - 16
        if x < 160 and x + 8 > 0 and y < 144 and y + height > 0:
            left, top = max(x, 0), max(y, 0)
            right, bottom = min(x + 8, 160), min(y + height, 144)
            base = tile & 0xFE if height == 16 else tile
            pixels = emulator.read_memory(0x8000 + base * 16, height * 2)
            # Los dos planos dejan transparente el índice de color cero.
            rows = [pixels[offset] | pixels[offset + 1] for offset in range(0, len(pixels), 2)]
            if flags & 0x40:
                rows.reverse()
            mask = bytes(
                bool(rows[row-y] & (1 << (column-x if flags & 0x20 else 7-(column-x))))
                for row in range(top, bottom) for column in range(left, right)
            )
            result.append({"slot": offset // 4, "tile": tile, "box": [
                left, top, right-left, bottom-top,
            ], "opaque_mask": mask.hex()})
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha256")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--checkpoint", type=Path, help="Punto de partida privado en modo laboratorio.")
    parser.add_argument("--max-frames", type=int, help="Presupuesto total de fotogramas del plan.")
    parser.add_argument("--context-step", type=int, help="Guarda contexto sin puntuar dentro de cada espera capturada.")
    parser.add_argument("--reference-oam", action="store_true", help="Anota cajas de tiles, sólo en laboratorio.")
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
        actions.append((button, advance, hold, row.get("captura", False) is True, row.get("sha256")))
    duration = sum(advance + (hold + 1 if button is not None else 0)
                   for button, advance, hold, _, _ in actions)
    if args.max_frames is not None and not 1 <= duration <= args.max_frames:
        parser.error(f"El plan necesita {duration} fotogramas y excede el presupuesto indicado.")

    checkpoint = None
    checkpoint_hash = None
    if args.checkpoint is not None:
        path = args.checkpoint.resolve(strict=True)
        LocalStorage(path.parent)
        data = path.read_bytes()
        checkpoint = Checkpoint.from_bytes(data)
        checkpoint_hash = hashlib.sha256(data).hexdigest()
    mode = EmulatorMode.HUMAN if checkpoint is None else EmulatorMode.LABORATORY
    if args.reference_oam and mode is not EmulatorMode.LABORATORY:
        parser.error("Las referencias OAM requieren un checkpoint de laboratorio.")
    if args.context_step is not None and not 1 <= args.context_step <= 32:
        parser.error("El intervalo de contexto debe estar entre 1 y 32 fotogramas.")

    output = Path(tempfile.mkdtemp(prefix="session-", dir=storage.directory("vision")))
    with PyBoyEmulator(rom.path, mode=mode, expected_rom_sha256=rom.sha256) as emulator:
        if checkpoint is not None:
            emulator.restore_checkpoint(checkpoint)
        provenance = {
            "rom_sha256": rom.sha256, "emulator": emulator.backend,
            "version": emulator.backend_version, "mode": mode.value, "steps": rows,
            "checkpoint_sha256": checkpoint_hash,
            "planned_frames": duration,
        }
        (output / "session.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
        with (output / "captures.jsonl").open("x", encoding="utf-8") as manifest:
            def save(frame, *, context_only=False):
                name = f"{frame.frame_number}.rgb"
                (output / name).write_bytes(frame.rgb)
                metadata = {"archivo": name, "fotograma": frame.frame_number, "sesion": output.name,
                            "sha256": frame.sha256, "context_only": context_only}
                if args.reference_oam and not context_only:
                    metadata["referencia_oam"] = visible_oam(emulator)
                manifest.write(json.dumps(metadata) + "\n")

            for button, advance, hold, capture, expected in actions:
                if button is not None:
                    emulator.press(button, hold)
                if capture and args.context_step:
                    while advance > args.context_step:
                        save(emulator.step(args.context_step), context_only=True)
                        advance -= args.context_step
                frame = emulator.step(advance)
                if expected is not None and frame.sha256 != expected:
                    raise ValueError(f"El plan divergió en el fotograma {frame.frame_number}.")
                if capture:
                    save(frame)
    print(output)


if __name__ == "__main__":
    main()

"""Captura fotogramas privados a partir de un plan reproducible de botones."""

import argparse
import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np

from pokemonailab.emulators import Button, Checkpoint, EmulatorMode, PyBoyEmulator
from pokemonailab.roms import locate_red
from pokemonailab.storage import LocalStorage
from lab_visibility import verified_references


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


def npc_interaction_box(before, before_tiles, after, after_tiles):
    """Propone el sprite que cambia al abrir un diálogo en una repetición verificada."""
    first = np.frombuffer(before.rgb, dtype=np.uint8).reshape(144, 160, 3)
    last = np.frombuffer(after.rgb, dtype=np.uint8).reshape(144, 160, 3)
    changed = np.any(first != last, axis=2)
    ys, xs = np.nonzero(changed[:96])
    if len(xs) < 8 or not changed[96:].any():
        return None

    def groups(tiles):
        boxes = set()
        indexed = {tile["slot"]: tile["box"] for tile in tiles}
        for start in range(4, 40, 4):
            cluster = [indexed.get(slot) for slot in range(start, start + 4)]
            if not all(cluster) or any(row[2:] != [8, 8] for row in cluster):
                continue
            x = min(row[0] for row in cluster)
            y = min(row[1] for row in cluster)
            if {(row[0], row[1]) for row in cluster} == {
                (x, y), (x + 8, y), (x, y + 8), (x + 8, y + 8),
            }:
                boxes.add((start, x, y))
        return boxes

    candidates = [(x, y, 16, 16) for _, x, y in groups(before_tiles) & groups(after_tiles)
                  if y + 16 <= 96 and x <= xs.min() <= xs.max() < x + 16
                  and y <= ys.min() <= ys.max() < y + 16]
    return candidates[0] if len(candidates) == 1 else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sha256")
    parser.add_argument("plan", type=Path)
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--checkpoint", type=Path, help="Punto de partida privado en modo laboratorio.")
    parser.add_argument("--max-frames", type=int, help="Presupuesto total de fotogramas del plan.")
    parser.add_argument("--context-step", type=int, help="Guarda contexto sin puntuar dentro de cada espera capturada.")
    parser.add_argument("--reference-oam", action="store_true", help="Anota cajas de tiles, sólo en laboratorio.")
    parser.add_argument("--verify-visibility", action="store_true",
                        help="Contrasta OAM y tilemap con el RGB, sólo en laboratorio.")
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
        capture = row.get("captura", False) is True
        save_checkpoint = row.get("guardar_checkpoint", False)
        if type(save_checkpoint) is not bool or (save_checkpoint and (not capture or args.checkpoint is None)):
            parser.error("guardar_checkpoint requiere una captura en modo laboratorio.")
        expected = row.get("sha256")
        npc_before = row.get("npc_antes_sha256")
        if npc_before is not None and (not args.reference_oam or button is not Button.A or not capture
                                      or not expected or not isinstance(npc_before, str)):
            parser.error("npc_antes_sha256 requiere OAM, pulsación A, captura y huella posterior.")
        actions.append((button, advance, hold, capture, expected, npc_before, save_checkpoint))
    duration = sum(advance + (hold + 1 if button is not None else 0)
                   for button, advance, hold, _, _, _, _ in actions)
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
    if (args.reference_oam or args.verify_visibility) and mode is not EmulatorMode.LABORATORY:
        parser.error("Las referencias internas requieren un checkpoint de laboratorio.")
    if args.verify_visibility and not args.reference_oam:
        parser.error("--verify-visibility requiere --reference-oam.")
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
            previous_capture = None

            def save(frame, *, context_only=False, npc_before=None, save_checkpoint=False):
                nonlocal previous_capture
                name = f"{frame.frame_number}.rgb"
                (output / name).write_bytes(frame.rgb)
                metadata = {"archivo": name, "fotograma": frame.frame_number, "sesion": output.name,
                            "sha256": frame.sha256, "context_only": context_only}
                if checkpoint_hash is not None:
                    metadata["checkpoint_sha256"] = checkpoint_hash
                if args.reference_oam and not context_only:
                    tiles = visible_oam(emulator)
                    metadata["referencia_oam"] = tiles
                    if args.verify_visibility:
                        metadata["visibilidad_laboratorio"] = verified_references(emulator, frame, tiles)
                    if npc_before is not None:
                        if previous_capture is None or previous_capture[0].sha256 != npc_before:
                            raise ValueError("La captura anterior no coincide con la referencia NPC.")
                        box = npc_interaction_box(*previous_capture, frame, tiles)
                        if box is None:
                            raise ValueError("El cambio visual no se aísla en un único sprite NPC.")
                        metadata["propuesta_npc"] = {"box": box, "antes_sha256": npc_before,
                                                     "requiere_revision": True}
                    previous_capture = (frame, tiles)
                if save_checkpoint:
                    state = emulator.save_checkpoint().to_bytes()
                    state_name = f"{frame.frame_number}.palstate"
                    (output / state_name).write_bytes(state)
                    metadata["checkpoint_generado"] = {
                        "archivo": state_name, "sha256": hashlib.sha256(state).hexdigest(),
                    }
                manifest.write(json.dumps(metadata) + "\n")

            for button, advance, hold, capture, expected, npc_before, save_checkpoint in actions:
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
                    save(frame, npc_before=npc_before, save_checkpoint=save_checkpoint)
    print(output)


if __name__ == "__main__":
    main()

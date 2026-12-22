"""Captura fotogramas privados a partir de un plan reproducible de botones."""

import argparse
import hashlib
import json
import re
import tempfile
from pathlib import Path

import numpy as np

from pokemonailab.emulators import Button, Checkpoint, EmulatorMode, PyBoyEmulator
from pokemonailab.roms import locate_red
from pokemonailab.storage import LocalStorage
from pokemonailab.visual_corpus import unique_json_keys
from pokemonailab.visual_entities import Box
from lab_visibility import npc_groups, tile_mask, verified_references


def capture_step_fields(step, index):
    if not isinstance(step, dict):
        raise ValueError(f"El paso {index} del plan debe ser un objeto JSON.")
    capture = step.get("captura", False)
    if type(capture) is not bool:
        raise ValueError(f"La marca de captura del paso {index} debe ser booleana.")
    expected = step.get("sha256")
    if expected is not None and (not isinstance(expected, str) or not re.fullmatch("[0-9a-f]{64}", expected)):
        raise ValueError(f"La huella SHA-256 del paso {index} debe tener 64 dígitos hexadecimales en minúsculas.")
    return capture, expected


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


def npc_interaction_group(before, before_tiles, after, after_tiles):
    """Identifica el grupo OAM y la caja que cambian al abrir un diálogo."""
    first = np.frombuffer(before.rgb, dtype=np.uint8).reshape(144, 160, 3)
    last = np.frombuffer(after.rgb, dtype=np.uint8).reshape(144, 160, 3)
    changed = np.any(first != last, axis=2)
    ys, xs = np.nonzero(changed[:96])
    if len(xs) < 8 or not changed[96:].any():
        return None

    candidates = [(start, (x, y, 16, 16)) for start, x, y in npc_groups(before_tiles) & npc_groups(after_tiles)
                  if y + 16 <= 96 and x <= xs.min() <= xs.max() < x + 16
                  and y <= ys.min() <= ys.max() < y + 16]
    if len(candidates) != 1:
        return None
    start, (x, y, _, _) = candidates[0]
    # Al girarse, el personaje puede cubrir o descubrir píxeles del fondo.
    opaque = np.zeros((16, 16), dtype=np.uint8)
    for tiles in (before_tiles, after_tiles):
        pieces = [tile for tile in tiles if start <= tile["slot"] < start + 4]
        if len(pieces) != 4:
            return None
        for tile in pieces:
            mask = tile_mask(tile.get("opaque_mask"))
            if mask is None:
                return None
            dx, dy = tile["box"][0] - x, tile["box"][1] - y
            opaque[dy:dy+8, dx:dx+8] |= np.frombuffer(mask, dtype=np.uint8).reshape(8, 8)
    return candidates[0] if opaque[ys - y, xs - x].all() else None


def npc_interaction_box(before, before_tiles, after, after_tiles):
    group = npc_interaction_group(before, before_tiles, after, after_tiles)
    return group[1] if group is not None else None


def control_regions(step):
    """Valida las referencias visuales opcionales de un paso con control A."""
    if "regiones_antes" not in step:
        return []
    regions = step["regiones_antes"]
    if step.get("control_a") is not True or not isinstance(regions, list) or not regions:
        raise ValueError("regiones_antes requiere control_a y una lista no vacía.")
    result = []
    for region in regions:
        box = region.get("caja") if isinstance(region, dict) else None
        if not isinstance(box, list) or len(box) != 4 or any(type(n) is not int for n in box):
            raise ValueError("Caja inválida en regiones_antes.")
        x, y, width, height = box
        if x < 0 or y < 0 or width <= 0 or height <= 0 or x + width > 160 or y + height > 144:
            raise ValueError("Caja fuera de pantalla o vacía en regiones_antes.")
        digest = region.get("sha256")
        if not isinstance(digest, str) or not re.fullmatch("[0-9a-f]{64}", digest):
            raise ValueError("Huella inválida en regiones_antes.")
        result.append((Box(x, y, width, height), digest))
    return result


def region_sha256(frame, box):
    pixels = np.frombuffer(frame.rgb, dtype=np.uint8).reshape(frame.height, frame.width, 3)
    return hashlib.sha256(box.crop(pixels).tobytes()).hexdigest()


def control_reference(frame, box: Box, *, shift=(0, 0)):
    """Proyecta un recorte revisado a su posición prevista antes de pulsar A."""
    dx, dy = shift
    if any(type(n) is not int for n in (dx, dy, box.x, box.y, box.width, box.height)):
        raise ValueError("La caja y el desplazamiento requieren píxeles enteros.")
    digest = region_sha256(frame, box)
    x, y = box.x + dx, box.y + dy
    if x < 0 or y < 0 or x + box.width > frame.width or y + box.height > frame.height:
        raise ValueError("La región prevista queda fuera de la pantalla.")
    return {"caja": [x, y, box.width, box.height], "sha256": digest}


def control_mismatches(frame, expected_regions):
    """Índices desde uno de las regiones que difieren de la referencia previa a A."""
    return [index for index, (box, expected) in enumerate(expected_regions, start=1)
            if region_sha256(frame, box) != expected]


def idle_control(emulator, hold, advance, context_step, *, on_context=None, expected_regions=()):
    """Observa la misma duración sin entrada y vuelve al origen de la pulsación."""
    before = emulator.capture_screen()
    mismatches = control_mismatches(before, expected_regions)
    if mismatches:
        raise ValueError(f"La región {mismatches[0]} previa al control A no coincide con la referencia.")
    origin = emulator.save_checkpoint()
    try:
        held = emulator.step(hold)
        emulator.step(1)  # Fotograma de liberación de press().
        while context_step and advance > context_step:
            frame = emulator.step(context_step)
            if on_context is not None:
                on_context(frame)
            advance -= context_step
        after = emulator.step(advance)
    finally:
        emulator.restore_checkpoint(origin)
    if emulator.capture_screen() != before:
        raise ValueError("La restauración del control no reproduce la pantalla inicial.")
    return before, held, after


def save_control(output, control, held, after):
    """Mantiene las imágenes auxiliares fuera de la secuencia puntuable."""
    before, idle_held, idle_after = control
    if held.frame_number != idle_held.frame_number or after.frame_number != idle_after.frame_number:
        raise ValueError("La pulsación y el control no cubren los mismos fotogramas.")
    directory = LocalStorage(output).directory("controles_a")
    result = {
        "difiere_durante": held.sha256 != idle_held.sha256,
        "difiere_despues": after.sha256 != idle_after.sha256,
        "requiere_revision": True,
    }
    for label, frame in (("antes", before), ("durante", held), ("sin_boton_durante", idle_held),
                         ("sin_boton_despues", idle_after)):
        path = directory / f"{after.frame_number}-{label}.rgb"
        with path.open("xb") as file:
            file.write(frame.rgb)
        result[label] = {"archivo": path.relative_to(output).as_posix(),
                         "fotograma": frame.frame_number, "sha256": frame.sha256}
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
    parser.add_argument("--verify-visibility", action="store_true",
                        help="Contrasta OAM y tilemap con el RGB, sólo en laboratorio.")
    args = parser.parse_args()
    storage = LocalStorage(args.data_dir)
    try:
        rows = json.loads(args.plan.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_json_keys)
    except ValueError as exc:
        parser.error(str(exc))
    if not isinstance(rows, list) or not 1 <= len(rows) <= 5000:
        parser.error("Introduce un plan con entre 1 y 5 000 pasos.")
    actions = []
    control_frames = 0
    for index, row in enumerate(rows):
        try:
            capture, expected = capture_step_fields(row, index)
        except ValueError as exc:
            parser.error(str(exc))
        button = Button(row["boton"]) if "boton" in row else None
        advance = row.get("espera", 1)
        hold = row.get("pulsacion", 8)
        if type(advance) is not int or type(hold) is not int or not 1 <= advance <= 3600 or not 1 <= hold <= 120:
            parser.error("Paso con duración fuera de los límites.")
        control = row.get("control_a", False)
        if type(control) is not bool or (control and (args.checkpoint is None or button is not Button.A or not capture)):
            parser.error("control_a requiere una pulsación A con captura y checkpoint de laboratorio.")
        if control:
            control_frames += hold + 1 + advance
        save_checkpoint = row.get("guardar_checkpoint", False)
        if type(save_checkpoint) is not bool or (save_checkpoint and (not capture or args.checkpoint is None)):
            parser.error("guardar_checkpoint requiere una captura en modo laboratorio.")
        npc_before = row.get("npc_antes_sha256")
        if npc_before is not None and (not args.reference_oam or button is not Button.A or not capture
                                      or not expected or not isinstance(npc_before, str)):
            parser.error("npc_antes_sha256 requiere OAM, pulsación A, captura y huella posterior.")
        try:
            regions = control_regions(row)
        except ValueError as exc:
            parser.error(str(exc))
        actions.append((button, advance, hold, capture, expected, npc_before, save_checkpoint, regions))
    duration = sum(advance + (hold + 1 if button is not None else 0)
                   for button, advance, hold, *_ in actions)
    if args.max_frames is not None and not 1 <= duration + control_frames <= args.max_frames:
        parser.error(f"El plan necesita {duration + control_frames} fotogramas y excede el presupuesto indicado.")
    rom = locate_red(storage, args.sha256)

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
            "context_step": args.context_step,
        }
        if control_frames:
            provenance["control_frames"] = control_frames
            provenance["control_context_step"] = args.context_step
        (output / "session.json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
        with (output / "captures.jsonl").open("x", encoding="utf-8") as manifest:
            previous_capture = None

            def save(frame, *, context_only=False, npc_before=None, save_checkpoint=False, control=None):
                nonlocal previous_capture
                name = f"{frame.frame_number}.rgb"
                (output / name).write_bytes(frame.rgb)
                metadata = {"archivo": name, "fotograma": frame.frame_number, "sesion": output.name,
                            "sha256": frame.sha256, "context_only": context_only}
                if checkpoint_hash is not None:
                    metadata["checkpoint_sha256"] = checkpoint_hash
                if control is not None:
                    metadata["control_a"] = control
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

            for row, action in zip(rows, actions, strict=True):
                button, advance, hold, capture, expected, npc_before, save_checkpoint, regions = action
                control = None
                if row.get("control_a"):
                    control = idle_control(emulator, hold, advance, args.context_step, expected_regions=regions)
                held = emulator.press(button, hold) if button is not None else None
                if capture and args.context_step:
                    while advance > args.context_step:
                        save(emulator.step(args.context_step), context_only=True)
                        advance -= args.context_step
                frame = emulator.step(advance)
                if expected is not None and frame.sha256 != expected:
                    raise ValueError(f"El plan divergió en el fotograma {frame.frame_number}.")
                if capture:
                    evidence = save_control(output, control, held, frame) if control is not None else None
                    save(frame, npc_before=npc_before, save_checkpoint=save_checkpoint, control=evidence)
    print(output)


if __name__ == "__main__":
    main()

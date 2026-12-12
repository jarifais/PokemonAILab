"""Exploración visual de fronteras con puntos de restauración privados."""

import argparse
import heapq
import json
import tempfile
from pathlib import Path

import numpy as np

from pokemonailab.emulators import Button, Checkpoint, EmulatorMode, PyBoyEmulator
from pokemonailab.roms import locate_red
from pokemonailab.storage import LocalStorage
from pokemonailab.visual_corpus import _signature
from pokemonailab.visual_entities import luma

from explore_vision import SPANISH_RED


MOVES = (Button.UP, Button.RIGHT, Button.LEFT, Button.DOWN, Button.A, Button.B)
OPPOSITE = {Button.UP: Button.DOWN, Button.DOWN: Button.UP,
            Button.LEFT: Button.RIGHT, Button.RIGHT: Button.LEFT}


def visible_scroll(before, after, button):
    a, b = luma(before), luma(after)
    if button in (Button.LEFT, Button.RIGHT):
        a, b = a.T, b.T
    elif button not in (Button.UP, Button.DOWN):
        return 0
    if button in (Button.DOWN, Button.RIGHT):
        a, b = b, a
    # La cámara se desplaza en sentido contrario al fondo visible. Se exige que
    # alinear las dos imágenes explique el cambio mejor que dejarlas sin alinear.
    unchanged = (a[16:-16, 8:-8] == b[16:-16, 8:-8]).mean()
    options = [
        ((a[16:-16, 8:-8] == b[16+shift:len(b)-16+shift, 8:-8]).mean(), shift)
        for shift in (8, 16)
    ]
    agreement, shift = max(options)
    return shift if agreement >= 0.75 and agreement - unchanged >= 0.08 else 0


def explore(emulator, output, budget, direction=Button.UP):
    root = emulator.capture_screen()
    initial = _signature(root)
    states = {initial: emulator.save_checkpoint()}
    frontier = [(0, 0, initial)]
    scheduled = 1
    attempted = 0
    blocked = 0
    waypoints = 0
    # Los nodos guardan una firma del entorno visible, y la prioridad una dirección
    # preferente acumulada, no coordenadas internas ni la identidad del mapa.
    with (output / "captures.jsonl").open("x", encoding="utf-8") as file:
        while frontier and attempted < budget:
            preference, _, parent = heapq.heappop(frontier)
            checkpoint = states[parent]
            emulator.restore_checkpoint(checkpoint)
            before = emulator.capture_screen()
            for button in MOVES:
                if attempted >= budget:
                    break
                attempted += 1
                emulator.restore_checkpoint(checkpoint)
                emulator.press(button, 9)
                frame = emulator.step(20)
                signature = _signature(frame)
                displacement = visible_scroll(before, frame, button)
                row = {
                    "secuencia": 0, "paso": attempted, "fotograma": frame.frame_number,
                    "origen_visual": f"{parent:032x}", "destino_visual": f"{signature:032x}",
                    "boton": button.value, "pulsacion": 9, "espera": 20,
                    "cambio_visible": signature != parent,
                    "desplazamiento_camara_px": displacement,
                }
                if signature == parent:
                    blocked += 1
                if signature not in states:
                    state = emulator.save_checkpoint()
                    states[signature] = state
                    field = luma(frame)
                    interface_penalty = 4 if max((field > 224).mean(), (field < 8).mean()) > 0.76 else 0
                    progress = displacement // 8 if button is direction else -displacement // 8 if button is OPPOSITE[direction] else 0
                    cost = preference + 1 + interface_penalty - 2 * progress
                    heapq.heappush(frontier, (cost, scheduled, signature))
                    scheduled += 1
                    name = f"{attempted:05}.rgb"
                    (output / name).write_bytes(frame.rgb)
                    row.update(archivo=name, sha256=frame.sha256,
                               referencia_laboratorio={
                                   "mapa": emulator.read_memory(0xD363, 1)[0],
                                   "estado_combate": list(emulator.read_memory(0xD057, 8)),
                                   "posicion_yx": list(emulator.read_memory(0xD366, 2)),
                               })
                    if len(states) % 32 == 0:
                        (output / f"waypoint-{attempted:05}.palstate").write_bytes(state.to_bytes())
                        waypoints += 1
                file.write(json.dumps(row) + "\n")
    return {"acciones": attempted, "sin_cambio_visible": blocked, "estados": len(states),
            "fronteras_pendientes": len(frontier), "checkpoints": waypoints}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, nargs="?")
    parser.add_argument("--checkpoint", type=Path, help="Punto de partida privado de laboratorio.")
    parser.add_argument("--budget", type=int, default=2500)
    parser.add_argument("--direction", choices=[button.value for button in MOVES[:4]], default="up")
    args = parser.parse_args()
    if not 1 <= args.budget <= 10000:
        parser.error("Presupuesto entre 1 y 10 000 acciones.")
    storage = LocalStorage()
    rom = locate_red(storage, SPANISH_RED)
    if (args.plan is None) == (args.checkpoint is None):
        parser.error("Indica un plan inicial o un checkpoint.")
    actions = []
    starting_state = None
    if args.plan is not None:
        actions = json.loads(args.plan.read_text(encoding="utf-8-sig"))
        if not isinstance(actions, list) or not 1 <= len(actions) <= 5000:
            parser.error("Plan inicial inválido.")
    else:
        path = args.checkpoint.resolve(strict=True)
        LocalStorage(path.parent)
        starting_state = Checkpoint.from_bytes(path.read_bytes())
    output = Path(tempfile.mkdtemp(prefix="direct-", dir=storage.directory("vision")))
    with PyBoyEmulator(rom.path, mode=EmulatorMode.LABORATORY, expected_rom_sha256=rom.sha256) as emulator:
        if starting_state is not None:
            emulator.restore_checkpoint(starting_state)
        for action in actions:
            button = Button(action["boton"]) if "boton" in action else None
            hold, wait = action.get("pulsacion", 8), action.get("espera", 1)
            if not 1 <= hold <= 120 or not 1 <= wait <= 3600:
                raise ValueError("Duración inválida en el plan inicial.")
            if button is not None:
                emulator.press(button, hold)
            emulator.step(wait)
        (output / "session.json").write_text(json.dumps({
            "modo": "laboratorio", "rom_sha256": rom.sha256, "plan": actions,
            "checkpoint": str(args.checkpoint.resolve()) if args.checkpoint else None,
            "direccion": args.direction,
        }, indent=2), encoding="utf-8")
        summary = explore(emulator, output, args.budget, Button(args.direction))
    (output / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf8")
    print(json.dumps({"directorio": str(output), **summary}))


if __name__ == "__main__":
    main()

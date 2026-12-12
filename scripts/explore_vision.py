"""Explora secuencias de botones y guarda candidatos visuales en almacenamiento privado."""

import argparse
import json
import random
import tempfile
from collections import Counter
from pathlib import Path

from pokemonailab.emulators import Button, EmulatorMode, PyBoyEmulator
from pokemonailab.roms import locate_red
from pokemonailab.storage import LocalStorage
from pokemonailab.visual_corpus import _signature


SPANISH_RED = "a756cf7ad888aa46de4b9699a177a0edf1775e59eb6330014c6f5c139be9c45d"
DIRECTIONS = (Button.UP, Button.DOWN, Button.LEFT, Button.RIGHT)
BUTTONS = (*DIRECTIONS, Button.A, Button.B, Button.START)


def explore(emulator, output, *, seed, branches, steps, distance, navigation=False):
    """La selección de entradas depende de la semilla. La RAM sólo anota la captura."""
    rng = random.Random(seed)
    checkpoint = emulator.save_checkpoint()
    accepted = []
    seen = set()
    visits = Counter()
    with (output / "captures.jsonl").open("x", encoding="utf-8") as manifest:
        for branch in range(branches):
            emulator.restore_checkpoint(checkpoint)
            current = _signature(emulator.capture_screen()) if navigation else None
            for step in range(steps):
                if navigation and step % 9 != 8:
                    # Prueba acciones poco exploradas en esta vista. La política no recibe RAM.
                    candidates = (*DIRECTIONS, Button.B)
                    least = min(visits[current, option] for option in candidates)
                    choices = [option for option in candidates if visits[current, option] == least]
                    button = rng.choices(choices, weights=[3 if option is Button.UP else 1 for option in choices])[0]
                    visits[current, button] += 1
                else:
                    button = rng.choices(BUTTONS, weights=(5, 5, 5, 5, 5, 3, 1))[0]
                hold = rng.choice((8, 16, 24)) if button in DIRECTIONS else 8
                wait = rng.choice((9, 17, 33, 65))
                emulator.press(button, hold)
                frame = emulator.step(wait)
                signature = _signature(frame)
                current = signature
                keep = frame.sha256 not in seen and all(
                    (signature ^ other).bit_count() > distance for other in accepted
                )
                row = {
                    "secuencia": branch, "paso": step, "fotograma": frame.frame_number,
                    "boton": button.value, "pulsacion": hold, "espera": wait,
                }
                if keep:
                    accepted.append(signature)
                    seen.add(frame.sha256)
                    name = f"{branch:03d}-{step:04d}.rgb"
                    (output / name).write_bytes(frame.rgb)
                    row.update(
                        archivo=name, sha256=frame.sha256,
                        referencia_laboratorio={
                            "mapa": emulator.read_memory(0xD363, 1)[0],
                            "estado_combate": list(emulator.read_memory(0xD057, 8)),
                        },
                    )
                manifest.write(json.dumps(row) + "\n")
    return len(accepted)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan", type=Path, help="Plan inicial privado de botones en JSON.")
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--seed", type=int, default=2026)
    parser.add_argument("--branches", type=int, default=16)
    parser.add_argument("--steps", type=int, default=150)
    parser.add_argument("--distance", type=int, default=6)
    parser.add_argument("--navigation", action="store_true", help="Prioriza acciones nuevas para cada vista.")
    args = parser.parse_args()
    if not 1 <= args.branches <= 128 or not 1 <= args.steps <= 2000 or not 0 <= args.distance <= 128:
        parser.error("Presupuesto de exploración o distancia inválidos.")
    storage = LocalStorage(args.data_dir)
    rom = locate_red(storage, SPANISH_RED)
    plan = json.loads(args.plan.read_text(encoding="utf-8-sig"))
    if not isinstance(plan, list) or not 1 <= len(plan) <= 5000:
        parser.error("El plan inicial debe contener entre 1 y 5 000 pasos.")
    actions = []
    for row in plan:
        button = Button(row["boton"]) if "boton" in row else None
        hold, wait = row.get("pulsacion", 8), row.get("espera", 1)
        if type(hold) is not int or type(wait) is not int or not 1 <= hold <= 120 or not 1 <= wait <= 3600:
            parser.error("Paso con duración fuera de los límites.")
        actions.append((button, hold, wait))
    output = Path(tempfile.mkdtemp(prefix="explore-", dir=storage.directory("vision")))
    with PyBoyEmulator(rom.path, mode=EmulatorMode.LABORATORY, expected_rom_sha256=rom.sha256) as emulator:
        for button, hold, wait in actions:
            if button is not None:
                emulator.press(button, hold)
            emulator.step(wait)
        (output / "session.json").write_text(json.dumps({
            "modo": "laboratorio", "rom_sha256": rom.sha256, "emulador": emulator.backend_version,
            "semilla": args.seed, "plan": plan, "ram": "referencia de etiqueta sin validar",
            "distancia": args.distance, "navigation": args.navigation,
        }, indent=2), encoding="utf-8")
        count = explore(emulator, output, seed=args.seed, branches=args.branches,
                        steps=args.steps, distance=args.distance, navigation=args.navigation)
    print(json.dumps({"directorio": str(output), "candidatos": count}))


if __name__ == "__main__":
    main()

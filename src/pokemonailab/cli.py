"""Puntos de entrada para diagnóstico, importación y validación local."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from .emulators import EmulatorError
from .hardware import inspect_hardware
from .roms import import_rom, locate_red
from .storage import LocalStorage
from .validation import validate_pyboy


def _boot_frames(value: str) -> int:
    number = int(value)
    if not 1 <= number <= 36_000:
        raise argparse.ArgumentTypeError("Los fotogramas de arranque deben estar entre 1 y 36 000.")
    return number


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pokemonailab", description="Laboratorio local de emulación.")
    parser.add_argument("--data-dir", type=Path, help="Directorio privado fuera de Git.")
    commands = parser.add_subparsers(dest="command", required=True, title="comandos")
    commands.add_parser("hardware", help="Detecta CPU, GPU, RAM, espacio y aceleradores.")
    importer = commands.add_parser("import-rom", help="Copia una ROM exportada con Playback.")
    importer.add_argument("archivo", type=Path)
    validator = commands.add_parser("validate-red", help="Ejecuta la prueba local de Pokémon Rojo.")
    validator.add_argument("sha256", help="Identificador devuelto por import-rom.")
    validator.add_argument("--boot-frames", type=_boot_frames, default=480)
    return parser


def _validate(storage: LocalStorage, args: argparse.Namespace) -> tuple[dict, bool]:
    rom = locate_red(storage, args.sha256)
    run = storage.new_validation_run()
    try:
        report = validate_pyboy(
            rom.path,
            edition="Pokémon Rojo",
            screenshot_path=run / "screen.png",
            checkpoint_path=run / "checkpoint.palstate",
            boot_frames=args.boot_frames,
            expected_rom_sha256=rom.sha256,
        ).to_dict()
    except (EmulatorError, OSError, ValueError) as error:
        report = {"passed": False, "error": str(error)}
    report.update(rom_sha256=rom.sha256, rom_source="copia_local_declarada", run_directory=str(run))
    with (run / "report.json").open("x", encoding="utf-8") as file:
        json.dump(report, file, ensure_ascii=False, indent=2)
        file.write("\n")
    return report, report["passed"]


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    try:
        storage = LocalStorage(args.data_dir)
        if args.command == "hardware":
            report, passed = inspect_hardware(storage.root), True
        elif args.command == "import-rom":
            rom = import_rom(storage, args.archivo)
            report, passed = {**asdict(rom), "path": str(rom.path)}, True
        else:
            report, passed = _validate(storage, args)
    except (EmulatorError, OSError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=True, indent=2))
    return 0 if passed else 1

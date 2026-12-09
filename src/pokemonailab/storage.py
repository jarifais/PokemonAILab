"""Almacenamiento privado para material de cartuchos y ejecuciones."""

from __future__ import annotations

import os
import tempfile
from dataclasses import dataclass
from pathlib import Path


def _default_data_dir() -> Path:
    if os.name == "nt" and (base := os.environ.get("LOCALAPPDATA")):
        return Path(base) / "PokemonAILab" / "data"
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share") / "pokemonailab"


@dataclass(frozen=True)
class LocalStorage:
    root: Path

    def __init__(self, path: str | Path | None = None):
        location = path or os.environ.get("POKEMONAILAB_HOME") or _default_data_dir()
        root = Path(location).expanduser().resolve()
        for parent in (root, *root.parents):
            if parent.name.casefold() == ".git" or os.path.lexists(parent / ".git"):
                raise ValueError("El directorio de datos debe estar fuera de cualquier repositorio Git.")
        object.__setattr__(self, "root", root)

    def directory(self, name: str, *, create: bool = True) -> Path:
        if name in {"", ".", ".."} or Path(name).name != name:
            raise ValueError("El nombre del subdirectorio privado debe ser un solo componente.")
        directory = self.root / name
        if create:
            directory.mkdir(mode=0o700, parents=True, exist_ok=True)
        if os.path.lexists(directory) and (
            directory.is_symlink() or directory.resolve() != directory or os.path.lexists(directory / ".git")
        ):
            raise ValueError(f"El subdirectorio {name} debe ser un directorio privado fuera de Git.")
        return directory

    def new_validation_run(self) -> Path:
        return Path(tempfile.mkdtemp(prefix="red-", dir=self.directory("runs")))

"""Importación y verificación de copias locales de cartuchos."""

from __future__ import annotations

import hashlib
import os
import re
import stat
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path

from .storage import LocalStorage


_GB_EXTENSIONS = {".gb", ".gbc"}
_GB_SIZES = {
    **{code: 32_768 << code for code in range(9)},
    0x52: 72 * 16_384,
    0x53: 80 * 16_384,
    0x54: 96 * 16_384,
}
_GBA_MAX = 32 * 1024 * 1024
_HEADER_SIZE = 0x150


@dataclass(frozen=True)
class ImportedRom:
    sha256: str
    system: str
    title: str
    size_bytes: int
    path: Path


def _title(raw: bytes) -> str:
    return raw.split(b"\0", 1)[0].decode("ascii", errors="replace").strip()


def _classify(header: bytes, size: int, extension: str) -> tuple[str, str]:
    if extension in _GB_EXTENSIONS:
        if len(header) < _HEADER_SIZE or _GB_SIZES.get(header[0x148]) != size:
            raise ValueError("Tamaño de Game Boy incompatible con la cabecera del cartucho.")
        checksum = (-sum(header[0x134:0x14D]) - 25) & 0xFF
        if checksum != header[0x14D]:
            raise ValueError("La suma de comprobación de la cabecera de Game Boy es incorrecta.")
        if header[0x143] in (0x80, 0xC0):
            return "GBC", _title(header[0x134:0x143])
        return "GB", _title(header[0x134:0x144])

    checksum = (-sum(header[0xA0:0xBD]) - 0x19) & 0xFF
    if size < 0xC0 or header[0xB2] != 0x96 or checksum != header[0xBD]:
        raise ValueError("Cabecera de Game Boy Advance no válida.")
    return "GBA", _title(header[0xA0:0xAC])


def _read_rom(path: Path) -> bytes:
    with path.open("rb") as file:
        info = os.fstat(file.fileno())
        if not stat.S_ISREG(info.st_mode) or info.st_size > _GBA_MAX:
            raise ValueError("La ROM debe ser un archivo de hasta 32 MiB.")
        data = file.read(_GBA_MAX + 1)
    if len(data) > _GBA_MAX:
        raise ValueError("La ROM debe ser un archivo de hasta 32 MiB.")
    return data


def _read_published_copy(path: Path) -> bytes:
    for delay in (0.01, 0.02, 0.04, 0.08):
        try:
            return _read_rom(path)
        except PermissionError as exc:
            # En Windows, open() puede comunicar una infracción de uso compartido como EACCES sin winerror.
            if os.name != "nt" or getattr(exc, "winerror", None) not in (None, 32):
                raise
            time.sleep(delay)
    return _read_rom(path)


def _publish_copy(destination: Path, data: bytes) -> None:
    if not os.path.lexists(destination):
        with tempfile.NamedTemporaryFile(prefix="import-", dir=destination.parent, delete=False) as temporary:
            pending = Path(temporary.name)
            try:
                temporary.write(data)
                temporary.flush()
                os.fsync(temporary.fileno())
                temporary.close()
                if os.name == "nt":
                    pending.rename(destination)  # Windows impide sustituir un destino existente.
                else:
                    os.link(pending, destination)
                return
            except FileExistsError:
                pass  # Otro proceso publicó la misma referencia durante la copia.
            finally:
                pending.unlink(missing_ok=True)
    if destination.is_symlink() or not destination.is_file() or _read_published_copy(destination) != data:
        raise ValueError("La copia privada existente no coincide con su SHA-256.")


def import_rom(storage: LocalStorage, source: Path) -> ImportedRom:
    source = source.expanduser().resolve(strict=True)
    extension = source.suffix.lower()
    if extension not in {".gb", ".gbc", ".gba"} or not source.is_file():
        raise ValueError("Indica un archivo local .gb, .gbc o .gba exportado desde Playback.")
    data = _read_rom(source)
    system, title = _classify(data[:_HEADER_SIZE], len(data), extension)
    sha256 = hashlib.sha256(data).hexdigest()
    directory = storage.directory("roms")
    destination = directory / (sha256 + (".gba" if system == "GBA" else ".gb"))
    _publish_copy(destination, data)
    return ImportedRom(sha256, system, title, len(data), destination)


def locate_red(storage: LocalStorage, sha256: str) -> ImportedRom:
    sha256 = sha256.lower()
    if re.fullmatch(r"[0-9a-f]{64}", sha256) is None:
        raise ValueError("Indica el SHA-256 de 64 caracteres devuelto por import-rom.")
    path = storage.directory("roms", create=False) / f"{sha256}.gb"
    if path.is_symlink() or not path.is_file():
        raise ValueError("No se encuentra una ROM de Game Boy importada con ese SHA-256.")
    data = _read_rom(path)
    if hashlib.sha256(data).hexdigest() != sha256:
        raise ValueError("La copia privada existente no coincide con su SHA-256.")
    system, title = _classify(data[:_HEADER_SIZE], len(data), ".gb")
    if system != "GB" or title != "POKEMON RED":
        raise ValueError("La cabecera no identifica una copia de Pokémon Rojo para Game Boy.")
    return ImportedRom(sha256, system, title, len(data), path)

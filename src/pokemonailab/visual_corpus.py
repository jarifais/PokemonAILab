"""Corpus visual privado con particiones por sesión y ubicación."""

import json
import re
from dataclasses import dataclass
from io import StringIO
from pathlib import Path

from .emulators import ScreenFrame
from .perception import Scene
from .storage import LocalStorage


SPLITS = ("entrenamiento", "validacion", "prueba")


def unique_json_keys(pairs):
    """Construye un objeto JSON sin permitir que una clave oculte otra."""
    data = {}
    for key, value in pairs:
        if key in data:
            raise ValueError(f"Clave duplicada: {key!r}.")
        data[key] = value
    return data


@dataclass(frozen=True, slots=True)
class VisualSample:
    scene: Scene
    split: str
    session: str
    location: str
    frame: ScreenFrame
    sequence: str | None = None
    reviewed: bool = False
    checkpoint_sha256: str | None = None


def _signature(frame: ScreenFrame) -> int:
    """Firma perceptual de diferencias de luminancia en ambos ejes."""
    values = []
    for y in range(9):
        for x in range(9):
            total = 0
            for dy in (2, 6, 10, 14):
                for dx in (2, 6, 10, 14):
                    offset = ((y * 16 + dy) * 160 + x * 17 + dx) * 3
                    r, g, b = frame.rgb[offset : offset + 3]
                    total += 3 * r + 6 * g + b
            values.append(total)
    bits = 0
    for y in range(8):
        for x in range(8):
            start = y * 9 + x
            bits = (bits << 1) | (values[start] > values[start + 1])
            bits = (bits << 1) | (values[start] > values[start + 9])
    return bits


def read_corpus(root: Path, *, near_distance: int = 6, manifest_data: bytes | None = None) -> list[VisualSample]:
    """Valida el manifiesto UTF-8 y rechaza fugas detectadas antes de usarlo."""
    if not 0 <= near_distance <= 128:
        raise ValueError("Distancia perceptual inválida.")
    root = LocalStorage(root).root
    result = []
    sessions: dict[str, str] = {}
    locations: dict[str, str] = {}
    sequences: dict[str, str] = {}
    checkpoints: dict[str, str] = {}
    signatures: list[tuple[str, str, int]] = []
    seen: set[str] = set()
    seen_times: set[tuple[str, str, int]] = set()
    manifest = (root / "manifest.jsonl").open(encoding="utf-8") if manifest_data is None else StringIO(
        manifest_data.decode("utf-8"), newline=None
    )
    with manifest as file:
        for line_number, line in enumerate(file, 1):
            try:
                row = json.loads(line, object_pairs_hook=unique_json_keys)
                split = row["split"]
                session = row["sesion"].strip().casefold()
                location = row["ubicacion"].strip().casefold()
                number = row["fotograma"]
                if split not in SPLITS or not session or not location or type(number) is not int or number < 0:
                    raise ValueError("Partición, sesión, ubicación o fotograma no válido.")
                original_path = root / row["archivo"]
                path = original_path.resolve()
                if path.parent != root or path.suffix != ".rgb" or original_path.is_symlink():
                    raise ValueError("Se requiere un archivo RGB local al manifiesto.")
                if sessions.setdefault(session, split) != split or locations.setdefault(location, split) != split:
                    raise ValueError("Sesión o ubicación compartida entre particiones.")
                sequence = row.get("secuencia")
                if sequence is not None:
                    if not isinstance(sequence, str) or not sequence.strip():
                        raise ValueError("El identificador de secuencia debe ser texto.")
                    sequence = sequence.strip().casefold()
                    if sequences.setdefault(sequence, split) != split:
                        raise ValueError("Secuencia compartida entre particiones.")
                    key = (session, sequence, number)
                    if key in seen_times:
                        raise ValueError("Número de fotograma duplicado dentro de la secuencia.")
                    seen_times.add(key)
                checkpoint = row.get("checkpoint_sha256")
                if checkpoint is not None:
                    if not isinstance(checkpoint, str) or re.fullmatch(r"[a-f0-9]{64}", checkpoint) is None:
                        raise ValueError("Huella del checkpoint inválida.")
                    if checkpoints.setdefault(checkpoint, split) != split:
                        raise ValueError("Checkpoint compartido entre particiones.")
                frame = ScreenFrame(number, 160, 144, path.read_bytes())
                digest = frame.sha256
                signature = _signature(frame)
                if digest in seen:
                    raise ValueError("Fotograma exacto duplicado.")
                for other_split, other_name, other in signatures:
                    if split != other_split and (signature ^ other).bit_count() <= near_distance:
                        raise ValueError(f"Fotograma similar en otra partición ({other_name}).")
                seen.add(digest)
                signatures.append((split, path.name, signature))
                result.append(VisualSample(
                    Scene(row["escena"]), split, session, location, frame, sequence,
                    row.get("origen_etiqueta") == "revision_visual",
                    checkpoint,
                ))
            except (KeyError, AttributeError, TypeError, OSError, ValueError) as error:
                raise ValueError(f"Manifiesto, línea {line_number}: {error}") from error
    if not result:
        raise ValueError("El corpus está vacío.")
    return result

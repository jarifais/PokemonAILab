"""Backend-independent input, observation and laboratory state."""

from __future__ import annotations

import base64
import binascii
import hashlib
import json
from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class EmulatorError(RuntimeError):
    """The emulator could not perform the requested operation."""


class ModeError(EmulatorError):
    """The selected mode does not permit the requested operation."""


class Button(StrEnum):
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"
    A = "a"
    B = "b"
    START = "start"
    SELECT = "select"
    L = "l"
    R = "r"


class EmulatorMode(StrEnum):
    HUMAN = "humano"
    LABORATORY = "laboratorio"
    ASSISTED = "asistido"


@dataclass(frozen=True, slots=True)
class ScreenFrame:
    """An immutable, row-major snapshot of the screen in RGB888."""

    frame_number: int
    width: int
    height: int
    rgb: bytes

    def __post_init__(self) -> None:
        if self.width <= 0 or self.height <= 0 or len(self.rgb) != self.width * self.height * 3:
            raise ValueError("Dimensiones o datos RGB no válidos.")

    @property
    def sha256(self) -> str:
        return hashlib.sha256(self.rgb).hexdigest()


@dataclass(frozen=True, slots=True)
class Checkpoint:
    """A versioned local state, tied to the exact ROM and emulator build."""

    backend: str
    backend_version: str
    rom_sha256: str
    frame_number: int
    state: bytes

    def to_bytes(self) -> bytes:
        payload = {
            "schema": 1,
            "backend": self.backend,
            "backend_version": self.backend_version,
            "rom_sha256": self.rom_sha256,
            "mode": EmulatorMode.LABORATORY.value,
            "frame_number": self.frame_number,
            "state_sha256": hashlib.sha256(self.state).hexdigest(),
            "state": base64.b64encode(self.state).decode("ascii"),
        }
        return json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")

    @classmethod
    def from_bytes(cls, data: bytes) -> Checkpoint:
        try:
            payload = json.loads(data)
            if not isinstance(payload, dict) or type(payload.get("schema")) is not int:
                raise ValueError("Formato de checkpoint desconocido.")
            if payload["schema"] != 1 or payload.get("mode") != EmulatorMode.LABORATORY:
                raise ValueError("Formato o modo de checkpoint no compatible.")
            state = base64.b64decode(payload["state"], validate=True)
            if not state or hashlib.sha256(state).hexdigest() != payload["state_sha256"]:
                raise ValueError("El contenido del checkpoint no coincide con su SHA-256.")
            frame_number = payload["frame_number"]
            if type(frame_number) is not int or frame_number < 0:
                raise ValueError("El número de fotograma del checkpoint no es válido.")
            backend, version, digest = (
                payload["backend"], payload["backend_version"], payload["rom_sha256"]
            )
            if not all(isinstance(field, str) and field for field in (backend, version, digest)):
                raise ValueError("Faltan los datos de identificación del checkpoint.")
        except (KeyError, TypeError, binascii.Error, UnicodeError) as error:
            raise ValueError("Checkpoint ilegible o incompleto.") from error
        return cls(backend, version, digest, frame_number, state)


class Emulator(Protocol):
    """The screen and virtual controls available to any play mode."""

    @property
    def frame_number(self) -> int: ...

    def capture_screen(self) -> ScreenFrame: ...

    def step(self, frames: int = 1) -> ScreenFrame: ...

    def press(self, button: Button, frames: int = 1) -> ScreenFrame:
        """Return the last held frame, then process one release frame."""
        ...

    def close(self) -> None: ...


class LaboratoryEmulator(Emulator, Protocol):
    """Extra capabilities for controlled experiments."""

    def save_checkpoint(self) -> Checkpoint: ...

    def restore_checkpoint(self, checkpoint: Checkpoint) -> None: ...

    def read_memory(self, start: int, length: int) -> bytes: ...

"""Headless GB and GBC emulation using PyBoy's public API."""

from __future__ import annotations

import hashlib
from importlib.metadata import version
from io import BytesIO
from pathlib import Path
from types import TracebackType
from typing import Self

from .base import Button, Checkpoint, EmulatorError, EmulatorMode, ModeError, ScreenFrame


class PyBoyEmulator:
    """Run a local cartridge image with isolated, disposable battery and RTC data."""

    backend = "pyboy"

    def __init__(
        self,
        rom_path: Path,
        *,
        mode: EmulatorMode = EmulatorMode.LABORATORY,
        expected_rom_sha256: str | None = None,
    ) -> None:
        try:
            from pyboy import PyBoy
        except ImportError as error:
            raise EmulatorError("PyBoy no está disponible en este entorno.") from error

        self._mode = EmulatorMode(mode)
        rom_data = rom_path.read_bytes()
        self.rom_sha256 = hashlib.sha256(rom_data).hexdigest()
        if expected_rom_sha256 is not None and self.rom_sha256 != expected_rom_sha256:
            raise EmulatorError("El contenido de la ROM no coincide con el SHA-256 registrado.")

        self.backend_version = version("pyboy")
        # A stream prevents automatic reads of battery RAM, RTC and symbols next to the file.
        try:
            with BytesIO(rom_data) as rom:
                self._pyboy = PyBoy(
                    rom, window="null", sound_emulated=False, sgb_border=False, log_level="CRITICAL"
                )
            self._pyboy.set_emulation_speed(0)
        except Exception as error:
            raise EmulatorError("PyBoy no pudo arrancar con la ROM local.") from error
        self._frame_number = 0
        self._closed = False

    @property
    def mode(self) -> EmulatorMode:
        return self._mode

    @property
    def frame_number(self) -> int:
        return self._frame_number

    def __enter__(self) -> Self:
        self._require_open()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc_value: BaseException | None,
        traceback: TracebackType | None,
    ) -> None:
        self.close()

    def _require_open(self) -> None:
        if self._closed:
            raise EmulatorError("El emulador está cerrado.")

    def _require_laboratory(self) -> None:
        self._require_open()
        if self.mode is not EmulatorMode.LABORATORY:
            raise ModeError("Esta operación requiere el modo laboratorio.")

    def capture_screen(self) -> ScreenFrame:
        self._require_open()
        pixels = self._pyboy.screen.ndarray
        height, width = pixels.shape[:2]
        return ScreenFrame(self._frame_number, width, height, pixels[:, :, :3].tobytes())

    def _tick(self, frames: int) -> None:
        try:
            running = self._pyboy.tick(frames, render=True, sound=False)
        except Exception as error:
            self.close()
            raise EmulatorError("PyBoy falló al avanzar la emulación.") from error
        if not running:
            self.close()
            raise EmulatorError("PyBoy se detuvo durante la emulación.")
        self._frame_number += frames

    def step(self, frames: int = 1) -> ScreenFrame:
        self._require_open()
        self._validate_frame_count(frames)
        self._tick(frames)
        return self.capture_screen()

    @staticmethod
    def _validate_frame_count(frames: int) -> None:
        if type(frames) is not int or frames < 1:
            raise ValueError("El número de fotogramas debe ser un entero positivo.")

    def press(self, button: Button, frames: int = 1) -> ScreenFrame:
        """Hold for the requested frames and process one additional release frame."""
        self._require_open()
        button = Button(button)
        if button in (Button.L, Button.R):
            raise ValueError("Game Boy y Game Boy Color no tienen botones L ni R.")
        self._validate_frame_count(frames)
        self._pyboy.button_press(button.value)
        try:
            self._tick(frames)
            held = self.capture_screen()
        finally:
            if not self._closed:
                self._pyboy.button_release(button.value)
                self._tick(1)
        return held

    def save_checkpoint(self) -> Checkpoint:
        self._require_laboratory()
        with BytesIO() as data:
            try:
                self._pyboy.save_state(data)
            except Exception as error:
                raise EmulatorError("PyBoy no pudo guardar el checkpoint.") from error
            return Checkpoint(
                self.backend, self.backend_version, self.rom_sha256, self.frame_number, data.getvalue()
            )

    def restore_checkpoint(self, checkpoint: Checkpoint) -> None:
        self._require_laboratory()
        if (checkpoint.backend, checkpoint.backend_version) != (self.backend, self.backend_version):
            raise EmulatorError("El checkpoint requiere el mismo emulador y versión.")
        if checkpoint.rom_sha256 != self.rom_sha256:
            raise EmulatorError("El checkpoint corresponde a otra ROM.")
        if not checkpoint.state or type(checkpoint.frame_number) is not int or checkpoint.frame_number < 0:
            raise ValueError("Checkpoint vacío o número de fotograma no válido.")

        # A failed load may have applied part of the state. Discard that instance.
        try:
            with BytesIO(checkpoint.state) as data:
                self._pyboy.load_state(data)
        except Exception as error:
            self.close()
            raise EmulatorError("PyBoy no pudo restaurar el checkpoint.") from error
        self._frame_number = checkpoint.frame_number

    def read_memory(self, start: int, length: int) -> bytes:
        self._require_laboratory()
        if (
            type(start) is not int or type(length) is not int
            or start < 0 or length < 1 or start + length > 0x10000
        ):
            raise ValueError("El intervalo debe estar dentro de las 65 536 direcciones de Game Boy.")
        return bytes(self._pyboy.memory[start : start + length])

    def close(self) -> None:
        if not self._closed:
            self._closed = True
            self._pyboy.stop(save=False)

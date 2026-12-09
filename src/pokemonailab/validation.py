"""Reproducible, laboratory-mode smoke checks for the PyBoy backend."""

from __future__ import annotations

import hashlib
import struct
import zlib
from dataclasses import asdict, dataclass
from pathlib import Path

from .emulators import Button, Checkpoint, EmulatorMode, PyBoyEmulator, ScreenFrame


@dataclass(frozen=True, slots=True)
class Action:
    button: Button
    hold_frames: int
    settle_frames: int
    release_frames: int = 1


# Start skips the intro and opens the title menu. A confirms the highlighted option.
# The finite pauses let transitions settle without assuming game-specific RAM addresses.
_ACTIONS = (
    Action(Button.START, hold_frames=8, settle_frames=90),
    Action(Button.START, hold_frames=8, settle_frames=45),
    Action(Button.A, hold_frames=8, settle_frames=90),
)


@dataclass(frozen=True, slots=True)
class ValidationReport:
    """Screen hashes sample the last held frame and final settled frame of each action."""

    edition: str
    rom_sha256: str
    backend: str
    backend_version: str
    mode: str
    frame_width: int
    frame_height: int
    initial_frame: int
    final_frame: int
    actions: tuple[Action, ...]
    before_sha256: str
    after_sha256: str
    restored_sha256: str
    replay_sha256: str
    control_sha256: str
    input_sample_sha256: tuple[str, ...]
    control_sample_sha256: tuple[str, ...]
    replay_sample_sha256: tuple[str, ...]
    checkpoint_state_sha256: str
    final_state_sha256: str
    replay_state_sha256: str
    screen_verified: bool
    input_verified: bool
    restore_verified: bool
    deterministic_replay: bool
    screenshot_written: bool
    checkpoint_written: bool

    @property
    def passed(self) -> bool:
        return (
            self.screen_verified and self.input_verified
            and self.restore_verified and self.deterministic_replay
        )

    def to_dict(self) -> dict[str, object]:
        data = asdict(self)
        data["passed"] = self.passed
        return data


def _play(emulator: PyBoyEmulator, *, send_input: bool) -> tuple[tuple[str, ...], ScreenFrame]:
    hashes = []
    for action in _ACTIONS:
        if send_input:
            held = emulator.press(action.button, action.hold_frames)
        else:
            held = emulator.step(action.hold_frames)
            emulator.step(action.release_frames)
        settled = emulator.step(action.settle_frames)
        hashes.extend((held.sha256, settled.sha256))
    return tuple(hashes), settled


def _png_chunk(kind: bytes, payload: bytes) -> bytes:
    body = kind + payload
    return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body))


def _to_png(frame: ScreenFrame) -> bytes:
    header = struct.pack(">IIBBBBB", frame.width, frame.height, 8, 2, 0, 0, 0)
    row_size = frame.width * 3
    rows = (
        b"\x00" + frame.rgb[start : start + row_size]
        for start in range(0, len(frame.rgb), row_size)
    )
    return b"".join((
        b"\x89PNG\r\n\x1a\n",
        _png_chunk(b"IHDR", header),
        _png_chunk(b"IDAT", zlib.compress(b"".join(rows))),
        _png_chunk(b"IEND", b""),
    ))


def _write_new(path: Path, content: bytes) -> None:
    # Exclusive creation protects existing ROMs, saves and earlier reports.
    with path.open("xb") as file:
        file.write(content)


def validate_pyboy(
    rom_path: Path,
    *,
    edition: str,
    screenshot_path: Path | None = None,
    checkpoint_path: Path | None = None,
    boot_frames: int = 480,
    expected_rom_sha256: str | None = None,
) -> ValidationReport:
    """Compare button input with an idle control and replay it from a saved state."""
    with PyBoyEmulator(
        rom_path, mode=EmulatorMode.LABORATORY, expected_rom_sha256=expected_rom_sha256
    ) as emulator:
        before = emulator.step(boot_frames)
        checkpoint = emulator.save_checkpoint()
        checkpoint_data = checkpoint.to_bytes()
        restored_checkpoint = Checkpoint.from_bytes(checkpoint_data)

        action_hashes, after = _play(emulator, send_input=True)
        final_state = emulator.save_checkpoint().state
        emulator.restore_checkpoint(restored_checkpoint)
        restored = emulator.capture_screen()
        restored_state = emulator.save_checkpoint().state
        control_hashes, control = _play(emulator, send_input=False)

        emulator.restore_checkpoint(restored_checkpoint)
        replay_hashes, replay = _play(emulator, send_input=True)
        replay_state = emulator.save_checkpoint().state

    frame_count = before.frame_number + sum(
        action.hold_frames + action.release_frames + action.settle_frames for action in _ACTIONS
    )
    screen_verified = all(
        (frame.width, frame.height) == (160, 144) for frame in (before, after, control)
    ) and any(
        frame.rgb != frame.rgb[:3] * (frame.width * frame.height)
        for frame in (before, after, control)
    )
    input_verified = (
        after.frame_number == control.frame_number == frame_count and action_hashes != control_hashes
    )
    restore_verified = (
        restored.frame_number == before.frame_number
        and restored.rgb == before.rgb
        and restored_state == checkpoint.state
    )
    deterministic_replay = (
        replay.frame_number == after.frame_number == frame_count
        and replay_hashes == action_hashes
        and replay_state == final_state
    )
    if screenshot_path is not None:
        _write_new(screenshot_path, _to_png(after))
    if checkpoint_path is not None:
        _write_new(checkpoint_path, checkpoint_data)
    return ValidationReport(
        edition=edition,
        rom_sha256=checkpoint.rom_sha256,
        backend=checkpoint.backend,
        backend_version=checkpoint.backend_version,
        mode=EmulatorMode.LABORATORY.value,
        frame_width=before.width,
        frame_height=before.height,
        initial_frame=before.frame_number,
        final_frame=after.frame_number,
        actions=_ACTIONS,
        before_sha256=before.sha256,
        after_sha256=after.sha256,
        restored_sha256=restored.sha256,
        replay_sha256=replay.sha256,
        control_sha256=control.sha256,
        input_sample_sha256=action_hashes,
        control_sample_sha256=control_hashes,
        replay_sample_sha256=replay_hashes,
        checkpoint_state_sha256=hashlib.sha256(checkpoint.state).hexdigest(),
        final_state_sha256=hashlib.sha256(final_state).hexdigest(),
        replay_state_sha256=hashlib.sha256(replay_state).hexdigest(),
        screen_verified=screen_verified,
        input_verified=input_verified,
        restore_verified=restore_verified,
        deterministic_replay=deterministic_replay,
        screenshot_written=screenshot_path is not None,
        checkpoint_written=checkpoint_path is not None,
    )

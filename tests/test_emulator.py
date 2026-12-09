import hashlib
import json
from dataclasses import replace

import pytest

from pokemonailab.emulators import (
    Button,
    Checkpoint,
    EmulatorError,
    EmulatorMode,
    ModeError,
    PyBoyEmulator,
)
from synthetic_rom import write_synthetic_rom


@pytest.mark.integration
def test_screen_virtual_buttons_and_automatic_release(tmp_path):
    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    with PyBoyEmulator(rom) as emulator:
        idle = emulator.step(150)
        assert (idle.width, idle.height, idle.frame_number) == (160, 144, 150)
        assert len(idle.rgb) == 160 * 144 * 3
        assert emulator.read_memory(0xC000, 1) == b"\xe4"

        held = emulator.press(Button.A, 8)
        assert held.frame_number == 158
        assert held.rgb != idle.rgb
        assert emulator.frame_number == 159
        assert emulator.read_memory(0xC000, 1) == b"\xe4"
        assert emulator.step().rgb == idle.rgb

    with pytest.raises(EmulatorError, match="cerrado"):
        emulator.step()


@pytest.mark.integration
def test_checkpoint_roundtrip_across_isolated_instances(tmp_path):
    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    with PyBoyEmulator(rom) as emulator:
        expected = emulator.step(150)
        saved = emulator.save_checkpoint()
        assert saved.rom_sha256 == hashlib.sha256(rom.read_bytes()).hexdigest()
        checkpoint = Checkpoint.from_bytes(saved.to_bytes())
        assert checkpoint == saved
        expected_pressed = emulator.press(Button.START, 9)

    with PyBoyEmulator(rom) as restored:
        restored.restore_checkpoint(checkpoint)
        assert restored.capture_screen() == expected
        assert restored.press(Button.START, 9) == expected_pressed

    other_rom = write_synthetic_rom(tmp_path / "other.gb", title=b"OTHER TEST")
    with PyBoyEmulator(other_rom) as other:
        with pytest.raises(EmulatorError, match="otra ROM"):
            other.restore_checkpoint(checkpoint)
        with pytest.raises(EmulatorError, match="mismo emulador y versión"):
            other.restore_checkpoint(replace(checkpoint, backend_version="0.0"))


@pytest.mark.integration
@pytest.mark.parametrize("mode", [EmulatorMode.HUMAN, EmulatorMode.ASSISTED])
def test_play_modes_reject_laboratory_features(tmp_path, mode):
    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    checkpoint = Checkpoint("pyboy", "2.9.0", "abc", 150, b"state")
    with PyBoyEmulator(rom, mode=mode) as emulator:
        assert emulator.step(150).frame_number == 150
        assert emulator.press(Button.A).frame_number == 151
        with pytest.raises(ModeError):
            emulator.read_memory(0xC000, 1)
        with pytest.raises(ModeError):
            emulator.save_checkpoint()
        with pytest.raises(ModeError):
            emulator.restore_checkpoint(checkpoint)


@pytest.mark.integration
def test_battery_files_are_neither_loaded_nor_written(tmp_path):
    rom = write_synthetic_rom(tmp_path / "synthetic.gb", battery=True)
    sidecar = rom.with_suffix(".gb.ram")
    prior_save = b"\x7e" * (8 * 1024)
    sidecar.write_bytes(prior_save)
    original_rom = rom.read_bytes()

    with PyBoyEmulator(rom) as emulator:
        emulator.step(150)
        assert emulator.read_memory(0xA000, 1) != prior_save[:1]
    assert sidecar.read_bytes() == prior_save
    assert rom.read_bytes() == original_rom

    sidecar.unlink()
    with PyBoyEmulator(rom) as emulator:
        emulator.step(150)
    assert not sidecar.exists()


@pytest.mark.integration
def test_rejects_rom_with_unexpected_hash(tmp_path):
    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    with pytest.raises(EmulatorError, match="SHA-256 registrado"):
        PyBoyEmulator(rom, expected_rom_sha256="0" * 64)


def test_corrupt_checkpoint_rejected_before_backend():
    original = Checkpoint("pyboy", "2.9.0", "abc", 150, b"state")
    payload = json.loads(original.to_bytes())
    payload["state"] = "AAAA"
    with pytest.raises(ValueError, match="SHA-256"):
        Checkpoint.from_bytes(json.dumps(payload).encode())

import hashlib
import json
import struct

import pytest

from pokemonailab.emulators import Checkpoint, PyBoyEmulator
from pokemonailab.validation import validate_pyboy
from synthetic_rom import write_synthetic_rom


@pytest.mark.integration
def test_synthetic_smoke_proves_controls_state_and_deterministic_replay(tmp_path):
    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    screenshot = tmp_path / "screen.png"
    checkpoint = tmp_path / "test.palstate"
    report = validate_pyboy(rom, edition="sintetica", screenshot_path=screenshot, checkpoint_path=checkpoint)
    data = json.loads(json.dumps(report.to_dict()))
    assert data["passed"]
    assert data["edition"] == "sintetica"
    assert data["mode"] == "laboratorio"
    assert data["rom_sha256"] == hashlib.sha256(rom.read_bytes()).hexdigest()
    assert data["initial_frame"] == 480
    assert data["final_frame"] == 732
    assert data["before_sha256"] == data["restored_sha256"]
    assert data["after_sha256"] == data["replay_sha256"]
    assert data["final_state_sha256"] == data["replay_state_sha256"]
    assert data["input_sample_sha256"] == data["replay_sample_sha256"]
    assert data["input_sample_sha256"] != data["control_sample_sha256"]
    assert data["input_verified"]
    png = screenshot.read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert struct.unpack_from(">II", png, offset=16) == (160, 144)
    assert data["screenshot_written"] and data["checkpoint_written"]
    saved = Checkpoint.from_bytes(checkpoint.read_bytes())
    with PyBoyEmulator(rom) as fresh:
        fresh.restore_checkpoint(saved)
        assert fresh.capture_screen().sha256 == data["before_sha256"]


@pytest.mark.integration
def test_no_input_effect_does_not_pass(tmp_path):
    rom = write_synthetic_rom(tmp_path / "synthetic.gb", responds=False)
    report = validate_pyboy(rom, edition="sintetica")
    assert report.screen_verified
    assert report.restore_verified
    assert report.deterministic_replay
    assert report.before_sha256 != report.after_sha256
    assert report.after_sha256 == report.control_sha256
    assert not report.input_verified
    assert not report.passed


@pytest.mark.integration
def test_validation_never_overwrites_an_existing_file(tmp_path):
    rom = write_synthetic_rom(tmp_path / "synthetic.gb")
    original = rom.read_bytes()
    with pytest.raises(FileExistsError):
        validate_pyboy(rom, edition="sintetica", screenshot_path=rom)
    assert rom.read_bytes() == original

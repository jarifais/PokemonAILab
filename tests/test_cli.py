import json
from types import SimpleNamespace

import pytest

from pokemonailab import cli
from synthetic_rom import write_synthetic_rom


@pytest.mark.parametrize("passed", [True, False])
def test_validation_command_writes_report_and_returns_correct_status(tmp_path, monkeypatch, capsys, passed):
    rom = SimpleNamespace(sha256="c" * 64, path=tmp_path / "copia.gb")
    monkeypatch.setattr(cli, "locate_red", lambda storage, digest: rom)

    def validate(path, *, edition, screenshot_path, checkpoint_path, boot_frames, expected_rom_sha256):
        assert path == rom.path and edition == "Pokémon Rojo"
        assert expected_rom_sha256 == rom.sha256 and boot_frames == 504
        assert screenshot_path.parent == checkpoint_path.parent
        assert screenshot_path.parent.parent == (tmp_path / "runs").resolve()
        return SimpleNamespace(to_dict=lambda: {"passed": passed, "mode": "laboratorio"})

    monkeypatch.setattr(cli, "validate_pyboy", validate)
    result = cli.main(["--data-dir", str(tmp_path), "validate-red", rom.sha256, "--boot-frames", "504"])

    assert result == (0 if passed else 1)
    report = json.loads(capsys.readouterr().out)
    (path,) = (tmp_path / "runs").glob("red-*/report.json")
    assert report == json.loads(path.read_text(encoding="utf-8"))
    assert report["rom_sha256"] == rom.sha256 and report["passed"] is passed


def test_missing_rom_returns_usage_error_without_creating_data(tmp_path, capsys):
    storage = tmp_path / "privada"
    assert cli.main(["--data-dir", str(storage), "validate-red", "1" * 64]) == 2
    assert "No se encuentra una ROM" in capsys.readouterr().err
    assert not storage.exists()


@pytest.mark.integration
def test_import_and_validate_red_commands_with_synthetic_cartridge(tmp_path, capsys):
    # La cabecera selecciona el comando; el programa ejecutado es la prueba sintética.
    rom = write_synthetic_rom(tmp_path / "sintetica.gb", title=b"POKEMON RED")
    args = ["--data-dir", str(tmp_path / "private")]
    assert cli.main([*args, "import-rom", str(rom)]) == 0
    imported = json.loads(capsys.readouterr().out)

    assert cli.main([*args, "validate-red", imported["sha256"]]) == 0
    report = json.loads(capsys.readouterr().out)
    assert report["rom_sha256"] == imported["sha256"]
    assert report["passed"] and report["screenshot_written"] and report["checkpoint_written"]

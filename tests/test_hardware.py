import json
import shutil

import pytest

from pokemonailab import hardware


def test_windows_report_loads_cim_and_nvidia_data(monkeypatch, tmp_path):
    def run(*command, timeout=5):
        if command[0] == "powershell.exe":
            assert command[1:4] == ("-NoProfile", "-NonInteractive", "-Command")
            return json.dumps(
                {
                    "processors": [
                        {"Name": " CPU de prueba ", "NumberOfCores": 4},
                        {"Name": " CPU de prueba ", "NumberOfCores": 4},
                    ],
                    "memory": {"TotalVisibleMemorySize": 8192, "FreePhysicalMemory": 0},
                    "adapters": [{"Name": "NVIDIA de prueba", "DriverVersion": "1.2"}],
                }
            )
        assert command[0] == "nvidia-smi"
        return "NVIDIA de prueba, 1.2, 1024\nNVIDIA de prueba 2, 1.2, [N/A]"

    monkeypatch.setattr(hardware.platform, "system", lambda: "Windows")
    monkeypatch.setattr(hardware.shutil, "which", lambda command: command)
    monkeypatch.setattr(hardware, "_run", run)
    monkeypatch.setattr(hardware, "find_spec", lambda name: None)

    missing_storage = tmp_path / "datos" / "registros"
    report = hardware.inspect_hardware(missing_storage)
    assert json.loads(json.dumps(report)) == report
    assert report["cpu"]["model"] == "CPU de prueba"
    assert report["cpu"]["physical_cores"] == 8
    assert report["memory"] == {"total_bytes": 8192 * 1024, "available_bytes": 0}
    assert report["gpus"][0]["name"] == "NVIDIA de prueba"
    driver = report["acceleration"]["nvidia_driver"]
    assert [device["memory_bytes"] for device in driver] == [1024**3, None]
    assert report["acceleration"]["pytorch_state"] == "ausente"
    assert report["acceleration"]["cuda"] is None
    assert report["storage"]["path"] == str(missing_storage)
    assert report["storage"]["measured_at"] == str(tmp_path)
    assert report["storage"]["total_bytes"] == shutil.disk_usage(tmp_path).total
    assert not missing_storage.parent.exists()
    assert report["warnings"] == []


@pytest.mark.parametrize(
    ("probe_output", "status", "expected_rocm"),
    [
        ("", "sin_verificar", None),
        (
            '{"pytorch_version":"2.0","cuda":false,"rocm":true,"mps":false,"xpu":false}',
            "disponible",
            True,
        ),
    ],
)
def test_acceleration_distinguishes_unverified_from_available(
    monkeypatch, probe_output, status, expected_rocm
):
    def run(*command, timeout=5):
        assert command[:2] == (hardware.sys.executable, "-c")
        assert timeout == 15
        return probe_output

    monkeypatch.setattr(hardware, "find_spec", lambda name: object())
    monkeypatch.setattr(hardware, "_run", run)

    result = hardware._acceleration([])

    assert result["pytorch_state"] == status
    assert result["rocm"] is expected_rocm
    assert result["cuda"] is (False if expected_rocm else None)


def test_report_degrades_when_platform_tools_are_unavailable(monkeypatch, tmp_path):
    monkeypatch.setattr(hardware.platform, "system", lambda: "Windows")
    monkeypatch.setattr(hardware, "find_spec", lambda name: None)
    monkeypatch.setattr(hardware.shutil, "which", lambda command: None)

    report = hardware.inspect_hardware(tmp_path)

    assert report["memory"]["total_bytes"] is None
    assert report["gpus"] == []
    assert report["storage"]["free_bytes"] >= 0
    assert len(report["warnings"]) == 2

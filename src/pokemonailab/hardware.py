"""Diagnóstico local y de solo lectura de los recursos del equipo."""

from __future__ import annotations

import csv
import json
import os
import platform
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from importlib.util import find_spec
from pathlib import Path


_WINDOWS_INVENTORY = """
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$processors = @(Get-CimInstance Win32_Processor -ErrorAction SilentlyContinue)
$osInfo = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
$adapters = @(Get-CimInstance Win32_VideoController -ErrorAction SilentlyContinue)
@{
    processors = @($processors | Select-Object Name, NumberOfCores)
    memory = $osInfo | Select-Object TotalVisibleMemorySize, FreePhysicalMemory
    adapters = @($adapters | Select-Object Name, DriverVersion)
} | ConvertTo-Json -Compress -Depth 4
"""

_PYTORCH_ACCELERATION = """
import json
import torch

cuda_or_hip = torch.cuda.is_available()
print(json.dumps({
    "pytorch_version": torch.__version__,
    "cuda": bool(torch.version.cuda and cuda_or_hip),
    "rocm": bool(torch.version.hip and cuda_or_hip),
    "mps": bool(hasattr(torch.backends, "mps") and torch.backends.mps.is_available()),
    "xpu": bool(hasattr(torch, "xpu") and torch.xpu.is_available()),
}))
"""

_PCI_GPU_VENDORS = {
    "0x1002": "AMD",
    "0x10de": "NVIDIA",
    "0x8086": "Intel",
}


@dataclass
class _Host:
    cpu_model: str | None = None
    physical_cores: int | None = None
    total_memory_bytes: int | None = None
    available_memory_bytes: int | None = None
    gpus: list[dict[str, object]] = field(default_factory=list)


def _run(*command: str, timeout: int = 5) -> str:
    try:
        result = subprocess.run(
            command,
            capture_output=True,
            check=True,
            encoding="utf-8-sig",
            errors="replace",
            timeout=timeout,
        )
    except (OSError, subprocess.SubprocessError):
        return ""
    return result.stdout.strip()


def _run_json(*command: str, timeout: int = 5) -> dict:
    try:
        data = json.loads(_run(*command, timeout=timeout))
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace").strip()
    except OSError:
        return ""


def _int_or_none(value: object) -> int | None:
    try:
        return int(str(value))
    except ValueError:
        return None


def _kib_to_bytes(value: object) -> int | None:
    size = _int_or_none(value)
    return None if size is None else size * 1024


def _windows_inventory() -> _Host:
    powershell = shutil.which("powershell.exe") or shutil.which("pwsh")
    if not powershell:
        return _Host()

    data = _run_json(
        powershell, "-NoProfile", "-NonInteractive", "-Command", _WINDOWS_INVENTORY
    )
    processors = data.get("processors") or []
    models = dict.fromkeys(
        cpu["Name"].strip() for cpu in processors if cpu.get("Name")
    )
    cores = [_int_or_none(cpu.get("NumberOfCores")) for cpu in processors]
    memory = data.get("memory") or {}
    return _Host(
        cpu_model=", ".join(models) or None,
        physical_cores=(
            sum(count for count in cores if count is not None)
            if cores and all(cores)
            else None
        ),
        total_memory_bytes=_kib_to_bytes(memory.get("TotalVisibleMemorySize")),
        available_memory_bytes=_kib_to_bytes(memory.get("FreePhysicalMemory")),
        gpus=[
            {
                "name": adapter["Name"],
                "driver_version": adapter.get("DriverVersion"),
                "source": "CIM",
            }
            for adapter in (data.get("adapters") or [])
            if adapter.get("Name")
        ],
    )


def _linux_inventory() -> _Host:
    memory = {}
    for line in _read(Path("/proc/meminfo")).splitlines():
        key, _, value = line.partition(":")
        if key in {"MemTotal", "MemAvailable"}:
            memory[key] = _kib_to_bytes(value.split()[0]) if value.strip() else None

    model = None
    for line in _read(Path("/proc/cpuinfo")).splitlines():
        key, _, value = line.partition(":")
        if key.strip() == "model name":
            model = value.strip()
            break

    gpus: list[dict[str, object]] = []
    for device_dir in sorted(Path("/sys/bus/pci/devices").glob("*")):
        pci_class = _read(device_dir / "class")
        if not pci_class.startswith("0x03"):
            continue
        vendor_id = _read(device_dir / "vendor")
        device_id = _read(device_dir / "device")
        vendor = _PCI_GPU_VENDORS.get(vendor_id)
        gpus.append(
            {
                "name": vendor,
                "pci_vendor_id": vendor_id or None,
                "pci_device_id": device_id or None,
                "source": "sysfs",
            }
        )
    return _Host(
        cpu_model=model,
        total_memory_bytes=memory.get("MemTotal"),
        available_memory_bytes=memory.get("MemAvailable"),
        gpus=gpus,
    )


def _mac_inventory() -> _Host:
    adapters = _run_json("system_profiler", "SPDisplaysDataType", "-json")
    return _Host(
        cpu_model=_run("sysctl", "-n", "machdep.cpu.brand_string") or None,
        physical_cores=_int_or_none(_run("sysctl", "-n", "hw.physicalcpu")),
        total_memory_bytes=_int_or_none(_run("sysctl", "-n", "hw.memsize")),
        gpus=[
            {"name": adapter["sppci_model"], "source": "system_profiler"}
            for adapter in adapters.get("SPDisplaysDataType", [])
            if adapter.get("sppci_model")
        ],
    )


def _nvidia_devices() -> list[dict[str, object]]:
    executable = shutil.which("nvidia-smi")
    if not executable:
        return []
    details = _run(
        executable,
        "--query-gpu=name,driver_version,memory.total",
        "--format=csv,noheader,nounits",
    )
    devices = []
    for row in csv.reader(details.splitlines(), skipinitialspace=True):
        if len(row) != 3:
            continue
        name, driver, memory = (field.strip() for field in row)
        vram = _int_or_none(memory)
        devices.append(
            {
                "name": name,
                "driver_version": driver,
                "memory_bytes": None if vram is None else vram * 1024**2,
                "source": "nvidia-smi",
            }
        )
    return devices


def _acceleration(nvidia_devices: list[dict[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {
        "nvidia_driver": nvidia_devices,
        "pytorch_state": "ausente",
        "pytorch_version": None,
        "cuda": None,
        "rocm": None,
        "mps": None,
        "xpu": None,
    }
    if find_spec("torch") is not None:
        available = _run_json(sys.executable, "-c", _PYTORCH_ACCELERATION, timeout=15)
        result["pytorch_state"] = "sin_verificar"
        if available.get("pytorch_version") and all(
            isinstance(available.get(backend), bool) for backend in ("cuda", "rocm", "mps", "xpu")
        ):
            result.update(available)
            result["pytorch_state"] = "disponible"
    return result


def _storage(storage_path: str | Path) -> dict[str, object]:
    target = Path(storage_path).expanduser().absolute()
    result: dict[str, object] = {
        "path": str(target),
        "measured_at": None,
        "total_bytes": None,
        "free_bytes": None,
    }
    for candidate in (target, *target.parents):
        try:
            if candidate.is_dir():
                usage = shutil.disk_usage(candidate)
                result.update(
                    measured_at=str(candidate), total_bytes=usage.total, free_bytes=usage.free
                )
                break
        except OSError:
            continue
    return result


def inspect_hardware(storage_path: str | Path) -> dict[str, object]:
    """Devuelve inventario y capacidades de cómputo en formato compatible con JSON."""
    system = platform.system()
    inventory = {
        "Windows": _windows_inventory,
        "Linux": _linux_inventory,
        "Darwin": _mac_inventory,
    }.get(system, _Host)()
    nvidia_devices = _nvidia_devices()
    gpus = inventory.gpus or nvidia_devices
    storage = _storage(storage_path)
    acceleration = _acceleration(nvidia_devices)
    warnings = []
    if inventory.total_memory_bytes is None:
        warnings.append("No se pudo determinar la memoria física total.")
    if not gpus:
        warnings.append("No se obtuvieron datos sobre los adaptadores gráficos.")
    if storage["measured_at"] is None:
        warnings.append("No se pudo consultar el almacenamiento de la ruta de datos.")
    if acceleration["pytorch_state"] == "sin_verificar":
        warnings.append("No se pudo comprobar la aceleración con PyTorch.")
    return {
        "platform": {
            "system": system,
            "release": platform.release(),
            "architecture": platform.machine(),
        },
        "cpu": {
            "model": inventory.cpu_model or platform.processor() or None,
            "physical_cores": inventory.physical_cores,
            "logical_cores": os.cpu_count(),
        },
        "memory": {
            "total_bytes": inventory.total_memory_bytes,
            "available_bytes": inventory.available_memory_bytes,
        },
        "storage": storage,
        "gpus": gpus,
        "acceleration": acceleration,
        "warnings": warnings,
    }

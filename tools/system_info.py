"""Non-sensitive, read-only system inspection functions."""

import os
import platform
import time
from pathlib import Path

import psutil


def _bytes_to_gib(value):
    return round(value / (1024 ** 3), 2)


def get_system_info():
    """Return system identification, not a hardware health diagnosis."""
    return {
        "operating_system": platform.system(),
        "os_release": platform.release(),
        "os_version": platform.version(),
        "architecture": platform.machine(),
        "python_version": platform.python_version(),
    }


def get_system_metrics(metrics):
    """Return only the explicitly requested, non-sensitive measurements."""
    result = {}
    if "cpu" in metrics:
        result["cpu"] = {
            "logical_cores": psutil.cpu_count(logical=True),
            "physical_cores": psutil.cpu_count(logical=False),
            "utilization_percent": psutil.cpu_percent(interval=0.1),
        }
    if "memory" in metrics:
        memory = psutil.virtual_memory()
        result["memory"] = {
            "total_gib": _bytes_to_gib(memory.total),
            "used_gib": _bytes_to_gib(memory.used),
            "available_gib": _bytes_to_gib(memory.available),
            "utilization_percent": memory.percent,
        }
    if "disk" in metrics:
        system_root = Path(os.environ.get("SystemDrive", "C:") + os.sep).anchor
        disk = psutil.disk_usage(system_root)
        result["disk"] = {
            "total_gib": _bytes_to_gib(disk.total),
            "used_gib": _bytes_to_gib(disk.used),
            "free_gib": _bytes_to_gib(disk.free),
            "utilization_percent": disk.percent,
        }
    if "uptime" in metrics:
        seconds = max(0, int(time.time() - psutil.boot_time()))
        result["uptime"] = {
            "seconds": seconds,
            "days": round(seconds / 86400, 2),
        }
    return result

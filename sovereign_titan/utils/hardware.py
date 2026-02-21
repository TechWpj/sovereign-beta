from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import time
from typing import Any, Dict, Optional


class HardwareInfo:
    """Detect and report hardware capabilities."""

    _cache: Optional[Dict[str, Any]] = None
    _cache_time: float = 0
    _cache_duration: float = 60.0

    @classmethod
    def detect(cls, force_refresh: bool = False) -> Dict[str, Any]:
        """Detect hardware capabilities with caching."""
        now = time.time()
        if not force_refresh and cls._cache and (now - cls._cache_time) < cls._cache_duration:
            return cls._cache

        info = {
            "cpu": cls._detect_cpu(),
            "memory": cls._detect_memory(),
            "gpu": cls._detect_gpu(),
            "storage": cls._detect_storage(),
            "platform": cls._detect_platform()
        }

        cls._cache = info
        cls._cache_time = now
        return info

    @classmethod
    def _detect_cpu(cls) -> Dict[str, Any]:
        """Detect CPU information (cross-platform)."""
        cpu_count = os.cpu_count() or 1
        model = "Unknown"

        system = platform.system()
        if system == "Windows":
            model = platform.processor() or os.environ.get("PROCESSOR_IDENTIFIER", "Unknown")
        else:
            try:
                with open("/proc/cpuinfo", "r") as f:
                    cpuinfo = f.read()
                    model_match = re.search(r"model name\s*:\s*(.+)", cpuinfo)
                    model = model_match.group(1).strip() if model_match else "Unknown"
            except Exception:
                pass

        return {
            "cores": cpu_count,
            "model": model,
            "threads": cpu_count
        }

    @classmethod
    def _detect_memory(cls) -> Dict[str, Any]:
        """Detect memory information (cross-platform)."""
        system = platform.system()

        if system == "Windows":
            try:
                import ctypes
                import ctypes.wintypes

                class MEMORYSTATUSEX(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", ctypes.wintypes.DWORD),
                        ("dwMemoryLoad", ctypes.wintypes.DWORD),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]

                mem = MEMORYSTATUSEX()
                mem.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
                ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem))

                total_gb = mem.ullTotalPhys / (1024 ** 3)
                available_gb = mem.ullAvailPhys / (1024 ** 3)
                used_percent = mem.dwMemoryLoad
                return {
                    "total_gb": round(total_gb, 2),
                    "available_gb": round(available_gb, 2),
                    "used_percent": used_percent
                }
            except Exception:
                return {"total_gb": 0, "available_gb": 0, "used_percent": 0}
        else:
            try:
                with open("/proc/meminfo", "r") as f:
                    meminfo = f.read()
                    total_match = re.search(r"MemTotal:\s*(\d+)", meminfo)
                    available_match = re.search(r"MemAvailable:\s*(\d+)", meminfo)

                    total_kb = int(total_match.group(1)) if total_match else 0
                    available_kb = int(available_match.group(1)) if available_match else 0

                    return {
                        "total_gb": round(total_kb / (1024 * 1024), 2),
                        "available_gb": round(available_kb / (1024 * 1024), 2),
                        "used_percent": round(((total_kb - available_kb) / total_kb * 100), 1) if total_kb else 0
                    }
            except Exception:
                return {"total_gb": 0, "available_gb": 0, "used_percent": 0}

    @classmethod
    def _detect_gpu(cls) -> Dict[str, Any]:
        """Detect GPU information."""
        gpu_info: Dict[str, Any] = {
            "available": False,
            "devices": [],
            "total_vram_gb": 0,
            "device_count": 0,
            "cuda_version": None,
            "driver_version": None
        }

        # Try nvidia-smi (NVIDIA GPUs)
        try:
            result = subprocess.run(
                ["nvidia-smi", "--query-gpu=name,memory.total,memory.free,driver_version",
                 "--format=csv,noheader,nounits"],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                gpu_info["available"] = True
                total_vram = 0
                for line in result.stdout.strip().split("\n"):
                    parts = [p.strip() for p in line.split(",")]
                    if len(parts) >= 4:
                        vram_mb = float(parts[1])
                        total_vram += vram_mb
                        gpu_info["devices"].append({
                            "name": parts[0],
                            "vram_mb": vram_mb,
                            "vram_free_mb": float(parts[2]),
                            "driver": parts[3]
                        })
                        gpu_info["driver_version"] = parts[3]
                gpu_info["total_vram_gb"] = total_vram / 1024
                gpu_info["device_count"] = len(gpu_info["devices"])
        except Exception:
            pass

        # Try to detect AMD GPU via vulkaninfo or rocm-smi
        if not gpu_info["available"]:
            try:
                # Check for AMD via dxdiag on Windows (quick check)
                if platform.system() == "Windows":
                    result = subprocess.run(
                        ["wmic", "path", "win32_VideoController", "get",
                         "Name,AdapterRAM", "/format:csv"],
                        capture_output=True, text=True, timeout=10
                    )
                    if result.returncode == 0:
                        for line in result.stdout.strip().split("\n")[1:]:
                            parts = [p.strip() for p in line.split(",")]
                            if len(parts) >= 3 and parts[1]:
                                try:
                                    vram_bytes = int(parts[1])
                                    vram_mb = vram_bytes / (1024 * 1024)
                                    if vram_mb > 512:  # Skip integrated GPUs
                                        gpu_info["available"] = True
                                        gpu_info["devices"].append({
                                            "name": parts[2] if len(parts) > 2 else "Unknown GPU",
                                            "vram_mb": vram_mb,
                                            "vram_free_mb": vram_mb * 0.9,
                                            "driver": "N/A"
                                        })
                                        gpu_info["total_vram_gb"] = vram_mb / 1024
                                        gpu_info["device_count"] = len(gpu_info["devices"])
                                except (ValueError, IndexError):
                                    pass
            except Exception:
                pass

        # Try to get CUDA version
        try:
            result = subprocess.run(
                ["nvcc", "--version"],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                match = re.search(r"release (\d+\.\d+)", result.stdout)
                if match:
                    gpu_info["cuda_version"] = match.group(1)
        except Exception:
            pass

        return gpu_info

    @classmethod
    def _detect_storage(cls) -> Dict[str, Any]:
        """Detect storage information (cross-platform)."""
        try:
            # shutil.disk_usage works on all platforms
            path = "/" if platform.system() != "Windows" else os.environ.get("SYSTEMDRIVE", "C:\\")
            usage = shutil.disk_usage(path)
            return {
                "total_gb": round(usage.total / (1024 ** 3), 2),
                "free_gb": round(usage.free / (1024 ** 3), 2),
                "used_percent": round((usage.used / usage.total) * 100, 1) if usage.total else 0
            }
        except Exception:
            return {"total_gb": 0, "free_gb": 0, "used_percent": 0}

    @classmethod
    def _detect_platform(cls) -> Dict[str, Any]:
        """Detect platform information."""
        return {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python_version": platform.python_version()
        }

    @classmethod
    def get_hardware_profile(cls) -> str:
        """Determine hardware profile for model selection."""
        info = cls.detect()
        vram = info["gpu"]["total_vram_gb"]

        if vram >= 96:
            return "enterprise"
        elif vram >= 48:
            return "enterprise_quantized"
        elif vram >= 20:
            return "standard"
        elif vram >= 8:
            return "consumer"
        else:
            return "cpu_only"

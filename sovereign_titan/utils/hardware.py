from __future__ import annotations

import os
import re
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
        """Detect CPU information."""
        cpu_count = os.cpu_count() or 1
        try:
            with open("/proc/cpuinfo", "r") as f:
                cpuinfo = f.read()
                model_match = re.search(r"model name\s*:\s*(.+)", cpuinfo)
                model = model_match.group(1).strip() if model_match else "Unknown"
        except Exception:
            model = "Unknown"

        return {
            "cores": cpu_count,
            "model": model,
            "threads": cpu_count
        }

    @classmethod
    def _detect_memory(cls) -> Dict[str, Any]:
        """Detect memory information."""
        try:
            with open("/proc/meminfo", "r") as f:
                meminfo = f.read()
                total_match = re.search(r"MemTotal:\s*(\d+)", meminfo)
                available_match = re.search(r"MemAvailable:\s*(\d+)", meminfo)

                total_kb = int(total_match.group(1)) if total_match else 0
                available_kb = int(available_match.group(1)) if available_match else 0

                return {
                    "total_gb": total_kb / (1024 * 1024),
                    "available_gb": available_kb / (1024 * 1024),
                    "used_percent": ((total_kb - available_kb) / total_kb * 100) if total_kb else 0
                }
        except Exception:
            return {"total_gb": 0, "available_gb": 0, "used_percent": 0}

    @classmethod
    def _detect_gpu(cls) -> Dict[str, Any]:
        """Detect GPU information."""
        gpu_info = {
            "available": False,
            "devices": [],
            "total_vram_gb": 0,
            "cuda_version": None,
            "driver_version": None
        }

        # Try nvidia-smi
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
        """Detect storage information."""
        try:
            stat = os.statvfs("/")
            total = stat.f_blocks * stat.f_frsize
            free = stat.f_bavail * stat.f_frsize
            return {
                "total_gb": total / (1024**3),
                "free_gb": free / (1024**3),
                "used_percent": ((total - free) / total * 100) if total else 0
            }
        except Exception:
            return {"total_gb": 0, "free_gb": 0, "used_percent": 0}

    @classmethod
    def _detect_platform(cls) -> Dict[str, Any]:
        """Detect platform information."""
        import platform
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

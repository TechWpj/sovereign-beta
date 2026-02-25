"""Broadly-used optional imports with graceful degradation."""
from __future__ import annotations

import asyncio
from typing import AsyncGenerator  # noqa: F401

# NumPy
try:
    import numpy as np
    NUMPY_AVAILABLE = True
except ImportError:
    NUMPY_AVAILABLE = False
    np = None  # type: ignore[assignment]

# PyTorch
try:
    import torch
    TORCH_AVAILABLE = torch.cuda.is_available() if hasattr(torch, 'cuda') else False
except ImportError:
    TORCH_AVAILABLE = False
    torch = None  # type: ignore[assignment]

# Resource module (Unix only)
try:
    import resource  # noqa: F401
    RESOURCE_AVAILABLE = True
except ImportError:
    RESOURCE_AVAILABLE = False

# llama-cpp-python (register ROCm/HIP DLL paths on Windows before import)
try:
    import os, sys
    if sys.platform == "win32":
        _hip_default = r"C:\Program Files\AMD\ROCm\7.1"
        if "HIP_PATH" not in os.environ and os.path.isdir(_hip_default):
            os.environ["HIP_PATH"] = _hip_default
        _hip = os.environ.get("HIP_PATH", "")
        if _hip:
            _hip_bin = os.path.join(_hip, "bin")
            if os.path.isdir(_hip_bin):
                os.add_dll_directory(_hip_bin)
                if _hip_bin not in os.environ.get("PATH", ""):
                    os.environ["PATH"] = _hip_bin + os.pathsep + os.environ.get("PATH", "")
            # Point rocBLAS to its kernel libraries in the ROCm installation
            _rocblas_lib = os.path.join(_hip, "bin", "rocblas", "library")
            if os.path.isdir(_rocblas_lib) and "ROCBLAS_TENSILE_LIBPATH" not in os.environ:
                os.environ["ROCBLAS_TENSILE_LIBPATH"] = _rocblas_lib
    from llama_cpp import Llama  # noqa: F401
    LLAMA_CPP_AVAILABLE = True
except (ImportError, RuntimeError, OSError):
    LLAMA_CPP_AVAILABLE = False

# HuggingFace Hub (for model downloads)
try:
    import huggingface_hub  # noqa: F401
    HF_AVAILABLE = True
except ImportError:
    HF_AVAILABLE = False

# bitsandbytes (Linux/CUDA only)
try:
    import bitsandbytes  # noqa: F401
    BNB_AVAILABLE = True
except ImportError:
    BNB_AVAILABLE = False

# vLLM (Linux only)
try:
    from vllm import LLM  # noqa: F401
    VLLM_AVAILABLE = True
except ImportError:
    VLLM_AVAILABLE = False

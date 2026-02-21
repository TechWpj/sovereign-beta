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

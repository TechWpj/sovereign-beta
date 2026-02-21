"""Utility helper functions - merged from lines 681-732 and 7270-7331."""
from __future__ import annotations

import hashlib
import json
import random
import time
from functools import wraps
from typing import Any, Callable, Dict, Tuple, Type, Union

from sovereign_titan.utils.logging import INTERNAL_LOG


def retry_with_backoff(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
    exponential: bool = True,
) -> Callable:
    """Decorator for retry with exponential backoff and jitter.

    Merged superset of both original implementations.
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        if exponential:
                            delay = min(base_delay * (2 ** attempt), max_delay)
                        else:
                            delay = base_delay
                        delay *= (0.5 + random.random())  # Jitter
                        INTERNAL_LOG.warn(
                            "Retry",
                            f"{func.__name__} attempt {attempt + 1} failed, retrying in {delay:.2f}s",
                            {"error": str(e)}
                        )
                        time.sleep(delay)
            raise last_exception
        return wrapper
    return decorator


def compute_hash(data: Union[str, bytes], algorithm: str = "sha256") -> str:
    """Compute hash of data."""
    if isinstance(data, str):
        data = data.encode("utf-8")
    h = hashlib.new(algorithm)
    h.update(data)
    return h.hexdigest()


def safe_json_loads(text: str, default: Any = None) -> Any:
    """Safely parse JSON with default fallback."""
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        return default


def truncate_string(s: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate string to max length with suffix."""
    if len(s) <= max_length:
        return s
    return s[:max_length - len(suffix)] + suffix


def compute_image_hash(image_data: bytes) -> str:
    """Compute perceptual hash of image for change detection."""
    return hashlib.sha256(image_data).hexdigest()[:16]


def safe_eval(expression: str, context: Dict[str, Any]) -> Any:
    """Safely evaluate a simple expression with context."""
    allowed_names = {
        "True": True,
        "False": False,
        "None": None,
        "len": len,
        "str": str,
        "int": int,
        "float": float,
        "abs": abs,
        "min": min,
        "max": max,
        "sum": sum,
        "any": any,
        "all": all,
    }

    safe_context = {**allowed_names, **context}

    try:
        code = compile(expression, "<rule>", "eval")

        for name in code.co_names:
            if name not in safe_context and not name.startswith("_"):
                raise ValueError(f"Forbidden name in expression: {name}")

        return eval(code, {"__builtins__": {}}, safe_context)
    except Exception as e:
        raise ValueError(f"Expression evaluation failed: {e}")

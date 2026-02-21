"""Unified Timer - merged from lines 659 and 7251 of the monolith."""
from __future__ import annotations

import logging
import time
from typing import Optional

from sovereign_titan.utils.logging import INTERNAL_LOG


class Timer:
    """Context manager for timing operations.

    Supports both INTERNAL_LOG (default) and standard logger backends.
    """

    def __init__(self, name: str = "operation", log: bool = True,
                 logger: Optional[logging.Logger] = None):
        self.name = name
        self.log = log
        self.logger = logger
        self.start_time: float = 0
        self.end_time: float = 0
        self.elapsed: float = 0

    def __enter__(self) -> Timer:
        self.start_time = time.perf_counter()
        return self

    def __exit__(self, *args) -> None:
        self.end_time = time.perf_counter()
        self.elapsed = self.end_time - self.start_time
        if self.logger:
            self.logger.debug(f"{self.name}: {self.elapsed * 1000:.2f}ms")
        elif self.log:
            INTERNAL_LOG.trace("Timer", f"{self.name} completed",
                               {"elapsed_ms": self.elapsed * 1000})

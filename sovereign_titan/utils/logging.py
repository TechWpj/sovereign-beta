from __future__ import annotations

import re
import time
import threading
from collections import defaultdict, deque
from enum import IntEnum
from typing import Any, Deque, Dict, List, Optional


class LogLevel(IntEnum):
    """Log levels for internal logging."""
    TRACE = 5
    DEBUG = 10
    INFO = 20
    WARN = 30
    ERROR = 40
    CRITICAL = 50


class InternalLogBuffer:
    """
    Thread-safe circular buffer for internal logs.
    Logs are hidden from external observers but available for introspection.
    """

    def __init__(self, max_size: int = 10000):
        self.max_size = max_size
        self.buffer: Deque[Dict[str, Any]] = deque(maxlen=max_size)
        self.lock = threading.RLock()
        self.log_counts: Dict[str, int] = defaultdict(int)
        self.start_time = time.time()

    def log(self, level: LogLevel, component: str, message: str,
            data: Optional[Dict[str, Any]] = None) -> None:
        """Add a log entry to the buffer."""
        with self.lock:
            entry = {
                "timestamp": time.time(),
                "elapsed": time.time() - self.start_time,
                "level": level.name,
                "component": component,
                "message": message,
                "data": data or {},
                "thread": threading.current_thread().name
            }
            self.buffer.append(entry)
            self.log_counts[level.name] += 1

    def trace(self, component: str, message: str, data: Optional[Dict] = None):
        self.log(LogLevel.TRACE, component, message, data)

    def debug(self, component: str, message: str, data: Optional[Dict] = None):
        self.log(LogLevel.DEBUG, component, message, data)

    def info(self, component: str, message: str, data: Optional[Dict] = None):
        self.log(LogLevel.INFO, component, message, data)

    def warn(self, component: str, message: str, data: Optional[Dict] = None):
        self.log(LogLevel.WARN, component, message, data)

    def error(self, component: str, message: str, data: Optional[Dict] = None):
        self.log(LogLevel.ERROR, component, message, data)

    def critical(self, component: str, message: str, data: Optional[Dict] = None):
        self.log(LogLevel.CRITICAL, component, message, data)

    def get_recent(self, count: int = 100,
                   min_level: LogLevel = LogLevel.DEBUG) -> List[Dict[str, Any]]:
        """Get recent log entries above minimum level."""
        with self.lock:
            filtered = [
                entry for entry in self.buffer
                if LogLevel[entry["level"]] >= min_level
            ]
            return list(filtered)[-count:]

    def get_stats(self) -> Dict[str, Any]:
        """Get logging statistics."""
        with self.lock:
            return {
                "total_entries": len(self.buffer),
                "max_size": self.max_size,
                "counts_by_level": dict(self.log_counts),
                "uptime_seconds": time.time() - self.start_time
            }

    def search(self, pattern: str, component: Optional[str] = None) -> List[Dict]:
        """Search logs by regex pattern."""
        with self.lock:
            regex = re.compile(pattern, re.IGNORECASE)
            results = []
            for entry in self.buffer:
                if component and entry["component"] != component:
                    continue
                if regex.search(entry["message"]):
                    results.append(entry)
            return results

    def clear(self) -> int:
        """Clear the buffer and return count of cleared entries."""
        with self.lock:
            count = len(self.buffer)
            self.buffer.clear()
            return count


# Global internal log
INTERNAL_LOG = InternalLogBuffer()

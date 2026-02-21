from __future__ import annotations

import logging
import time
from typing import Any, Callable, Dict


class HealthChecker:
    """
    Health check system for all components.
    """

    def __init__(self):
        self.checks: Dict[str, Callable[[], bool]] = {}
        self.last_check: Dict[str, Dict] = {}
        self.logger = logging.getLogger("HealthChecker")

    def register(self, name: str, check_fn: Callable[[], bool]):
        """Register a health check."""
        self.checks[name] = check_fn
        self.logger.info(f"Registered health check: {name}")

    def check(self, name: str) -> Dict[str, Any]:
        """Run a single health check."""
        if name not in self.checks:
            return {"healthy": False, "error": "Unknown check"}

        start = time.time()
        try:
            healthy = self.checks[name]()
            result = {
                "healthy": healthy,
                "latency": time.time() - start,
                "timestamp": time.time()
            }
        except Exception as e:
            result = {
                "healthy": False,
                "error": str(e),
                "latency": time.time() - start,
                "timestamp": time.time()
            }

        self.last_check[name] = result
        return result

    def check_all(self) -> Dict[str, Any]:
        """Run all health checks."""
        results = {}
        all_healthy = True

        for name in self.checks:
            results[name] = self.check(name)
            if not results[name].get("healthy"):
                all_healthy = False

        return {
            "healthy": all_healthy,
            "checks": results,
            "timestamp": time.time()
        }

    def get_status(self) -> Dict[str, Any]:
        """Get cached health status."""
        all_healthy = all(
            r.get("healthy", False) for r in self.last_check.values()
        )
        return {
            "healthy": all_healthy,
            "checks": self.last_check
        }

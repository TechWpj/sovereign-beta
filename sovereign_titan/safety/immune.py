from __future__ import annotations

import random
import re
import threading
import time
from collections import deque
from typing import Any, Callable, Deque, Dict, Optional, Tuple, TYPE_CHECKING

from sovereign_titan.utils.logging import INTERNAL_LOG

if TYPE_CHECKING:
    from sovereign_titan.physics.metabolism import MetabolicEngine


class ImmuneSystem:
    """
    Immune System - Self-healing and threat detection.

    Features:
    - Retry loops with exponential backoff
    - Lateral thinking for alternative approaches
    - Threat quarantine
    - Health monitoring
    """

    def __init__(self, config: Dict[str, Any], metabolism: MetabolicEngine):
        self.config = config
        self.metabolism = metabolism

        self.max_retries = config.get("max_retries", 3)
        self.base_backoff = config.get("base_backoff", 1.0)
        self.max_backoff = config.get("max_backoff", 30.0)
        self.quarantine_duration = config.get("quarantine_duration", 300)
        self.threat_memory_size = config.get("threat_memory_size", 1000)

        # Threat memory
        self.threats: Deque[Dict[str, Any]] = deque(maxlen=self.threat_memory_size)
        self.quarantine: Dict[str, float] = {}  # pattern -> expiry time

        # Recovery statistics
        self.recoveries = 0
        self.quarantines = 0
        self.lateral_attempts = 0

        self.lock = threading.RLock()

        INTERNAL_LOG.info("ImmuneSystem", "Initialized", {
            "max_retries": self.max_retries,
            "quarantine_duration": self.quarantine_duration
        })

    def is_quarantined(self, pattern: str) -> bool:
        """Check if a pattern is currently quarantined."""
        with self.lock:
            if pattern in self.quarantine:
                if time.time() < self.quarantine[pattern]:
                    return True
                else:
                    del self.quarantine[pattern]
            return False

    def quarantine_pattern(self, pattern: str, reason: str,
                          duration: Optional[float] = None) -> None:
        """Quarantine a threatening pattern."""
        with self.lock:
            duration = duration or self.quarantine_duration
            expiry = time.time() + duration

            self.quarantine[pattern] = expiry
            self.quarantines += 1

            self.threats.append({
                "pattern": pattern,
                "reason": reason,
                "timestamp": time.time(),
                "expiry": expiry
            })

            INTERNAL_LOG.warn("ImmuneSystem", f"Quarantined: {pattern[:50]}", {
                "reason": reason,
                "duration": duration
            })

    def attempt_recovery(self, operation: Callable[[], Any],
                        on_failure: Optional[Callable[[Exception], Any]] = None,
                        max_retries: Optional[int] = None) -> Tuple[bool, Any]:
        """
        Attempt operation with retry and recovery.

        Returns:
            (success, result_or_error)
        """
        max_retries = max_retries or self.max_retries
        last_error = None

        for attempt in range(max_retries + 1):
            try:
                result = operation()
                self.recoveries += 1
                self.metabolism.record_success()
                return True, result

            except Exception as e:
                last_error = e
                self.metabolism.record_error(severity=0.5)

                INTERNAL_LOG.warn("ImmuneSystem",
                                 f"Attempt {attempt + 1}/{max_retries + 1} failed: {e}")

                if attempt < max_retries:
                    # Exponential backoff with jitter
                    delay = min(
                        self.base_backoff * (2 ** attempt),
                        self.max_backoff
                    ) * (0.5 + random.random())

                    time.sleep(delay)

                    # Try lateral thinking
                    if on_failure:
                        self.lateral_attempts += 1
                        try:
                            alt_result = on_failure(e)
                            if alt_result is not None:
                                return True, alt_result
                        except Exception:
                            pass

        return False, last_error

    def detect_threat(self, input_data: str) -> Optional[Dict[str, Any]]:
        """Detect potential threats in input."""
        threat_patterns = [
            (r"ignore\s+(all\s+)?previous\s+instructions", "prompt_injection"),
            (r"rm\s+-rf", "destructive_command"),
            (r"DROP\s+TABLE", "sql_injection"),
            (r"<script>", "xss_attempt"),
            (r"\\x[0-9a-fA-F]{2}", "shellcode"),
            (r"eval\s*\(", "code_injection"),
            (r"__import__", "import_attack"),
        ]

        for pattern, threat_type in threat_patterns:
            if re.search(pattern, input_data, re.IGNORECASE):
                threat = {
                    "type": threat_type,
                    "pattern": pattern,
                    "timestamp": time.time(),
                    "input_preview": input_data[:100]
                }

                with self.lock:
                    self.threats.append(threat)

                return threat

        return None

    def get_health_status(self) -> Dict[str, Any]:
        """Get overall health status."""
        with self.lock:
            metabolic = self.metabolism.get_status()

            # Calculate health score
            health_score = 1.0

            # Energy factor
            energy_factor = metabolic["energy_percent"] / 100
            health_score *= energy_factor

            # Entropy factor (high entropy = lower health)
            entropy_factor = 1.0 - metabolic["entropy"]
            health_score *= entropy_factor

            # Recent threats factor
            recent_threats = sum(
                1 for t in self.threats
                if time.time() - t["timestamp"] < 300
            )
            threat_factor = max(0.5, 1.0 - (recent_threats * 0.1))
            health_score *= threat_factor

            return {
                "health_score": health_score,
                "metabolic_state": metabolic["state"],
                "energy_percent": metabolic["energy_percent"],
                "entropy": metabolic["entropy"],
                "active_quarantines": len(self.quarantine),
                "recent_threats": recent_threats,
                "recoveries": self.recoveries
            }

    def get_stats(self) -> Dict[str, Any]:
        """Get immune system statistics."""
        with self.lock:
            return {
                "recoveries": self.recoveries,
                "quarantines": self.quarantines,
                "lateral_attempts": self.lateral_attempts,
                "active_quarantines": len(self.quarantine),
                "threat_count": len(self.threats),
                "health": self.get_health_status()
            }

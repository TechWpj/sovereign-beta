from __future__ import annotations

import threading
import time
from collections import deque
from typing import Any, Deque, Dict, Optional, TYPE_CHECKING

from sovereign_titan.utils.logging import INTERNAL_LOG

if TYPE_CHECKING:
    from sovereign_titan.physics.metabolism import MetabolicEngine
    from sovereign_titan.physics.memory import HolographicMemory
    from sovereign_titan.safety.immune import ImmuneSystem


class HealthMonitor:
    """
    Health Monitor - Continuous system health tracking.

    Monitors:
    - Metabolic state
    - Memory usage
    - Error rates
    - Response times
    """

    def __init__(self, config: Dict[str, Any], metabolism: MetabolicEngine,
                 memory: HolographicMemory, immune: ImmuneSystem):
        self.config = config
        self.metabolism = metabolism
        self.memory = memory
        self.immune = immune

        # Health history
        self.health_history: Deque[Dict[str, Any]] = deque(maxlen=1000)
        self.alerts: Deque[Dict[str, Any]] = deque(maxlen=100)

        # Thresholds
        self.energy_warning = 300
        self.energy_critical = 150
        self.entropy_warning = 0.6
        self.entropy_critical = 0.8

        # Monitoring state
        self.monitoring = False
        self.monitor_interval = 5.0  # seconds
        self.monitor_thread: Optional[threading.Thread] = None

        INTERNAL_LOG.info("HealthMonitor", "Initialized")

    def start_monitoring(self) -> None:
        """Start background health monitoring."""
        if self.monitoring:
            return

        self.monitoring = True
        self.monitor_thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.monitor_thread.start()

        INTERNAL_LOG.info("HealthMonitor", "Monitoring started")

    def stop_monitoring(self) -> None:
        """Stop background health monitoring."""
        self.monitoring = False
        if self.monitor_thread:
            self.monitor_thread.join(timeout=2.0)

        INTERNAL_LOG.info("HealthMonitor", "Monitoring stopped")

    def _monitor_loop(self) -> None:
        """Background monitoring loop."""
        while self.monitoring:
            try:
                health = self.check_health()
                self.health_history.append(health)

                # Check for alerts
                self._check_alerts(health)

            except Exception as e:
                INTERNAL_LOG.error("HealthMonitor", f"Monitor error: {e}")

            time.sleep(self.monitor_interval)

    def check_health(self) -> Dict[str, Any]:
        """Perform health check."""
        metabolic = self.metabolism.get_status()
        memory_stats = self.memory.get_stats()
        immune_health = self.immune.get_health_status()

        health = {
            "timestamp": time.time(),
            "metabolic": {
                "energy": metabolic["energy"],
                "entropy": metabolic["entropy"],
                "state": metabolic["state"]
            },
            "memory": {
                "count": memory_stats["memory_count"],
                "codebook_size": memory_stats["codebook_size"]
            },
            "immune": {
                "health_score": immune_health["health_score"],
                "active_quarantines": immune_health["active_quarantines"]
            },
            "overall_status": "healthy"
        }

        # Determine overall status
        if metabolic["energy"] < self.energy_critical:
            health["overall_status"] = "critical"
        elif metabolic["energy"] < self.energy_warning:
            health["overall_status"] = "warning"
        elif metabolic["entropy"] > self.entropy_critical:
            health["overall_status"] = "critical"
        elif metabolic["entropy"] > self.entropy_warning:
            health["overall_status"] = "warning"
        elif immune_health["health_score"] < 0.5:
            health["overall_status"] = "warning"

        return health

    def _check_alerts(self, health: Dict[str, Any]) -> None:
        """Check if health state warrants an alert."""
        if health["overall_status"] in ["warning", "critical"]:
            alert = {
                "timestamp": time.time(),
                "status": health["overall_status"],
                "details": health
            }
            self.alerts.append(alert)

            INTERNAL_LOG.warn("HealthMonitor",
                             f"Health alert: {health['overall_status']}", health)

    def get_health_summary(self) -> Dict[str, Any]:
        """Get health summary."""
        current = self.check_health()

        # Calculate trends from history
        if len(self.health_history) >= 2:
            recent = list(self.health_history)[-10:]
            energy_trend = (
                recent[-1]["metabolic"]["energy"] - recent[0]["metabolic"]["energy"]
            ) / len(recent)
            entropy_trend = (
                recent[-1]["metabolic"]["entropy"] - recent[0]["metabolic"]["entropy"]
            ) / len(recent)
        else:
            energy_trend = 0
            entropy_trend = 0

        return {
            "current": current,
            "energy_trend": energy_trend,
            "entropy_trend": entropy_trend,
            "recent_alerts": len([a for a in self.alerts
                                 if time.time() - a["timestamp"] < 300]),
            "monitoring_active": self.monitoring
        }

    def get_stats(self) -> Dict[str, Any]:
        """Get health monitor statistics."""
        return {
            "history_size": len(self.health_history),
            "alert_count": len(self.alerts),
            "monitoring": self.monitoring,
            "current_health": self.check_health()
        }

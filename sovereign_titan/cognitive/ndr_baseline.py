"""NDR Baseline — structured security monitoring with behavioral learning.

Replaces text-dump comparison with structured process reputation tracking,
time-of-day baselines, and scored anomaly detection. Processes build
reputation over time, making repeated benign connections fade from alerts
while genuinely new activity gets flagged.
"""
from __future__ import annotations

import json
import logging
import re
import time
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from sovereign_titan import settings

logger = logging.getLogger("NDRBaseline")


# Escalation levels by anomaly score
ESCALATION_LEVELS = {
    "normal": (0.0, 0.3),
    "notable": (0.3, 0.6),
    "concerning": (0.6, 0.8),
    "critical": (0.8, 1.0),
}

# Well-known ports that are typical for most processes
_TYPICAL_PORTS = frozenset({80, 443, 8080, 8443, 3000, 8000, 5000})

# Time-of-day periods (0-23 hour mapped to period name)
_TIME_PERIODS = {
    range(0, 6): "night",
    range(6, 12): "morning",
    range(12, 18): "afternoon",
    range(18, 24): "evening",
}


def _get_time_period(hour: Optional[int] = None) -> str:
    """Map hour to time-of-day period."""
    if hour is None:
        from datetime import datetime
        hour = datetime.now().hour
    for hours, period in _TIME_PERIODS.items():
        if hour in hours:
            return period
    return "night"


class ProcessReputation:
    """Reputation score for a known process."""

    def __init__(self, name: str):
        self.name: str = name
        self.score: float = 0.3  # New processes start at 0.3
        self.seen_count: int = 0
        self.first_seen: float = time.time()
        self.last_seen: float = time.time()
        self.typical_ports: List[int] = []
        self.time_periods_seen: Dict[str, int] = defaultdict(int)

    def update(self, port: Optional[int] = None, time_period: Optional[str] = None) -> None:
        """Update reputation after seeing this process again."""
        self.seen_count += 1
        self.last_seen = time.time()
        # Reputation grows slowly, caps at 0.95
        self.score = min(0.95, self.score + 0.02)

        if port is not None and port not in self.typical_ports:
            if len(self.typical_ports) < 20:
                self.typical_ports.append(port)

        if time_period:
            self.time_periods_seen[time_period] += 1

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "score": round(self.score, 3),
            "seen_count": self.seen_count,
            "first_seen": self.first_seen,
            "last_seen": self.last_seen,
            "typical_ports": self.typical_ports,
            "time_periods_seen": dict(self.time_periods_seen),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> ProcessReputation:
        rep = cls(data["name"])
        rep.score = data.get("score", 0.3)
        rep.seen_count = data.get("seen_count", 0)
        rep.first_seen = data.get("first_seen", time.time())
        rep.last_seen = data.get("last_seen", time.time())
        rep.typical_ports = data.get("typical_ports", [])
        rep.time_periods_seen = defaultdict(int, data.get("time_periods_seen", {}))
        return rep


class Anomaly:
    """A detected anomaly from baseline comparison."""

    def __init__(
        self,
        process: str,
        remote: str,
        port: int,
        score: float,
        reason: str,
        level: str = "normal",
    ):
        self.process = process
        self.remote = remote
        self.port = port
        self.score = score
        self.reason = reason
        self.level = level

    def to_dict(self) -> Dict[str, Any]:
        return {
            "process": self.process,
            "remote": self.remote,
            "port": self.port,
            "score": round(self.score, 3),
            "reason": self.reason,
            "level": self.level,
        }


class NDRBaseline:
    """Structured NDR with behavioral learning."""

    def __init__(self, persist_path: Optional[str] = None):
        self._persist_path = persist_path or getattr(
            settings, "TITAN_NDR_BASELINE_PERSIST_PATH",
            "./workspace/security/ndr_baseline.json",
        )
        self._reputations: Dict[str, ProcessReputation] = {}
        self._scan_count: int = 0
        self._last_scan: float = 0.0
        self._last_anomalies: Dict[str, float] = {}

        self._load()

    # ------------------------------------------------------------------
    # Parsing
    # ------------------------------------------------------------------

    def parse_powershell_output(self, raw: str) -> List[Dict[str, Any]]:
        """Parse PowerShell table output into structured connection dicts.

        Handles the format from:
          Get-NetTCPConnection ... | ForEach-Object { ... } | Format-Table
        Producing rows like: Process  PID  Remote
                             chrome   1234 142.250.80.46:443
        """
        connections = []
        if not raw or not raw.strip():
            return connections

        lines = raw.strip().splitlines()

        for line in lines:
            line = line.strip()
            if not line:
                continue
            # Skip header/separator lines
            if line.startswith("---") or line.startswith("Process") or line.startswith("==="):
                continue

            # Try to parse: ProcessName  PID  RemoteAddr:RemotePort
            # Flexible regex to handle various whitespace
            m = re.match(
                r'(\S+)\s+(\d+)\s+(\S+):(\d+)',
                line,
            )
            if m:
                connections.append({
                    "process": m.group(1),
                    "pid": int(m.group(2)),
                    "remote_addr": m.group(3),
                    "remote_port": int(m.group(4)),
                })
                continue

            # Alternate format: just process and remote
            m2 = re.match(r'(\S+)\s+(\S+):(\d+)', line)
            if m2:
                connections.append({
                    "process": m2.group(1),
                    "pid": 0,
                    "remote_addr": m2.group(2),
                    "remote_port": int(m2.group(3)),
                })

        return connections

    # ------------------------------------------------------------------
    # Baseline update
    # ------------------------------------------------------------------

    def update_baseline(
        self,
        connections: List[Dict[str, Any]],
        time_of_day: Optional[str] = None,
    ) -> List[Anomaly]:
        """Update baseline with new scan data. Returns list of anomalies."""
        if time_of_day is None:
            time_of_day = _get_time_period()

        self._scan_count += 1
        now = time.time()
        self._last_scan = now
        cooldown = getattr(settings, "TITAN_SECURITY_ALERT_COOLDOWN", 600)
        anomalies: List[Anomaly] = []

        for conn in connections:
            process = conn.get("process", "unknown")
            port = conn.get("remote_port", 0)
            remote = conn.get("remote_addr", "")
            remote_str = f"{remote}:{port}"

            is_new = process not in self._reputations
            if is_new:
                # New process — start with low reputation
                self._reputations[process] = ProcessReputation(process)
                logger.info("[NDR] New process seen: %s (remote: %s)", process, remote_str)

            rep = self._reputations[process]
            rep.update(port=port, time_period=time_of_day)

            # Score this connection for anomalousness
            anomaly_score = self.score_anomaly(process, port, time_of_day)
            if anomaly_score >= 0.3:
                # Suppress if reported within cooldown window
                anomaly_key = f"{process}:{port}:{remote}"
                last_reported = self._last_anomalies.get(anomaly_key)
                if last_reported is not None and (now - last_reported) < cooldown:
                    continue
                self._last_anomalies[anomaly_key] = now

                level = self._get_level(anomaly_score)
                reason_parts = []
                if is_new:
                    reason_parts.append("new process")
                if port not in _TYPICAL_PORTS and port not in rep.typical_ports:
                    reason_parts.append(f"unusual port {port}")
                if time_of_day not in rep.time_periods_seen:
                    reason_parts.append(f"first seen during {time_of_day}")

                anomaly = Anomaly(
                    process=process,
                    remote=remote_str,
                    port=port,
                    score=anomaly_score,
                    reason="; ".join(reason_parts) if reason_parts else "elevated score",
                    level=level,
                )
                anomalies.append(anomaly)

        self._save()
        return anomalies

    def score_anomaly(
        self,
        process: str,
        port: int,
        time_of_day: Optional[str] = None,
    ) -> float:
        """Score how anomalous a process+port+time combination is.

        Score = newness * port_factor * time_factor
        """
        rep = self._reputations.get(process)

        # Newness factor (inverse of reputation)
        if rep is None:
            newness = 1.0
        else:
            newness = max(0.0, 1.0 - rep.score)

        # Port factor
        if rep and port in rep.typical_ports:
            port_factor = 0.1
        elif port in _TYPICAL_PORTS:
            port_factor = 0.2
        else:
            port_factor = 0.8

        # Time factor
        if time_of_day is None:
            time_of_day = _get_time_period()

        if rep and rep.time_periods_seen.get(time_of_day, 0) > 0:
            time_factor = 0.2
        else:
            time_factor = 0.7

        return min(1.0, newness * port_factor * time_factor)

    # ------------------------------------------------------------------
    # Query
    # ------------------------------------------------------------------

    def get_reputation_table(self) -> List[Dict[str, Any]]:
        """Return all process reputations sorted by score (ascending = least trusted)."""
        reps = sorted(
            self._reputations.values(),
            key=lambda r: r.score,
        )
        return [r.to_dict() for r in reps]

    def get_stats(self) -> Dict[str, Any]:
        """Return baseline statistics."""
        return {
            "known_processes": len(self._reputations),
            "scan_count": self._scan_count,
            "last_scan": self._last_scan,
            "reputation_table": self.get_reputation_table(),
        }

    def build_security_prompt(
        self,
        anomalies: List[Anomaly],
        connections: List[Dict[str, Any]],
    ) -> str:
        """Build a structured security analysis prompt from parsed data."""
        parts = ["STRUCTURED SECURITY ANALYSIS:"]

        # Reputation summary (show low-trust processes)
        low_trust = [
            r for r in self._reputations.values()
            if r.score < 0.6
        ]
        if low_trust:
            parts.append("\nLOW-TRUST PROCESSES:")
            for r in sorted(low_trust, key=lambda x: x.score)[:10]:
                parts.append(
                    f"  {r.name}: reputation={r.score:.2f}, "
                    f"seen={r.seen_count}x, ports={r.typical_ports[:5]}"
                )

        # Anomalies
        if anomalies:
            parts.append(f"\nANOMALIES DETECTED ({len(anomalies)}):")
            for a in sorted(anomalies, key=lambda x: x.score, reverse=True)[:10]:
                parts.append(
                    f"  [{a.level.upper()}] {a.process} -> {a.remote} "
                    f"(score={a.score:.2f}, reason: {a.reason})"
                )
        else:
            parts.append("\nNo anomalies detected — all connections within baseline.")

        # Connection summary
        parts.append(f"\nTotal connections scanned: {len(connections)}")
        parts.append(f"Known processes in baseline: {len(self._reputations)}")

        return "\n".join(parts)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    @staticmethod
    def _get_level(score: float) -> str:
        """Map anomaly score to escalation level."""
        if score >= 0.8:
            return "critical"
        elif score >= 0.6:
            return "concerning"
        elif score >= 0.3:
            return "notable"
        return "normal"

    # ------------------------------------------------------------------
    # Persistence
    # ------------------------------------------------------------------

    def _save(self) -> None:
        """Persist baseline to JSON."""
        try:
            import tempfile
            import os
            data = {
                "reputations": {
                    name: rep.to_dict()
                    for name, rep in self._reputations.items()
                },
                "scan_count": self._scan_count,
                "last_scan": self._last_scan,
            }
            target = Path(self._persist_path)
            target.parent.mkdir(parents=True, exist_ok=True)
            fd, tmp = tempfile.mkstemp(
                dir=str(target.parent), suffix=".tmp", prefix=".ndr_",
            )
            try:
                with os.fdopen(fd, "w", encoding="utf-8") as f:
                    json.dump(data, f, indent=2)
                    f.flush()
                    os.fsync(f.fileno())
                os.replace(tmp, str(target))
            except Exception:
                try:
                    os.unlink(tmp)
                except OSError:
                    pass
                raise
        except Exception as exc:
            logger.debug("Failed to save NDR baseline: %s", exc)

    def _load(self) -> None:
        """Load baseline from JSON."""
        try:
            p = Path(self._persist_path)
            if not p.exists():
                return
            data = json.loads(p.read_text(encoding="utf-8"))

            for name, rdata in data.get("reputations", {}).items():
                self._reputations[name] = ProcessReputation.from_dict(rdata)

            self._scan_count = data.get("scan_count", 0)
            self._last_scan = data.get("last_scan", 0.0)

            logger.info("Loaded NDR baseline: %d processes, %d scans",
                        len(self._reputations), self._scan_count)
        except Exception as exc:
            logger.debug("Failed to load NDR baseline: %s", exc)

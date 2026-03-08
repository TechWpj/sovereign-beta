"""Active Security Response Engine -- response ladder for NDR anomalies.

Escalation levels:
  Notable (0.3-0.6): Log to SecurityEventLog only
  Concerning (0.6-0.8): Log + broadcast security_alert SSE event
  Critical (0.8+): Log + SSE + auto-block remote IP via Windows firewall rule
"""
from __future__ import annotations

import logging
import subprocess
import time
from typing import Any, Callable, Dict, List, Optional

from sovereign_titan import settings
from sovereign_titan.cognitive.security_events import SecurityEvent, SecurityEventLog

logger = logging.getLogger("SecurityResponse")

# Processes that must NEVER be killed or have their connections blocked.
# These are core Windows services, the Python runtime, and common browsers.
IMMUNE_PROCESSES: frozenset = frozenset({
    "csrss",
    "svchost",
    "explorer",
    "python",
    "chrome",
    "msedge",
    "firefox",
    "System",
    "Idle",
    "wininit",
    "winlogon",
    "dwm",
    "lsass",
    "services",
    "smss",
    "conhost",
    "RuntimeBroker",
    "SearchHost",
    "StartMenuExperienceHost",
    "ShellExperienceHost",
    "sihost",
    "taskhostw",
    "fontdrvhost",
    "ctfmon",
})


class SecurityResponseEngine:
    """Evaluates NDR anomalies and executes the response ladder.

    - Notable  (0.3-0.6) : log only
    - Concerning (0.6-0.8): log + SSE broadcast
    - Critical  (0.8+)   : log + SSE + firewall block (if enabled)
    """

    def __init__(
        self,
        event_log: SecurityEventLog,
        broadcast_callback: Optional[Callable[..., Any]] = None,
    ) -> None:
        self._event_log = event_log
        self._broadcast = broadcast_callback
        self._handled_anomalies: Dict[str, float] = {}

    # ------------------------------------------------------------------
    # Safe-process list
    # ------------------------------------------------------------------

    def _get_safe_processes(self) -> frozenset:
        """Return IMMUNE_PROCESSES merged with user-configured extras."""
        extra_raw: str = getattr(
            settings, "TITAN_SECURITY_SAFE_PROCESSES", ""
        )
        if extra_raw:
            user_extras = frozenset(
                name.strip().lower()
                for name in extra_raw.split(",")
                if name.strip()
            )
        else:
            user_extras = frozenset()
        return IMMUNE_PROCESSES | user_extras

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------

    async def handle_anomalies(
        self,
        anomalies: list,
        loop: Any,
    ) -> List[SecurityEvent]:
        """Process a batch of anomalies through the response ladder.

        Parameters
        ----------
        anomalies:
            Iterable of anomaly objects (from NDRBaseline.update_baseline).
            Expected attributes: .score, .process, .reason, .remote, .port
        loop:
            The running asyncio event loop (used for run_in_executor calls).

        Returns
        -------
        List of SecurityEvent objects that were created and logged.
        """
        events: List[SecurityEvent] = []
        safe_processes = self._get_safe_processes()
        now = time.time()
        cooldown = getattr(settings, "TITAN_SECURITY_ALERT_COOLDOWN", 600)

        for anomaly in anomalies:
            score: float = getattr(anomaly, "score", 0.0)

            # --- classify --------------------------------------------------
            if score < 0.3:
                continue  # below threshold, ignore
            elif score < 0.6:
                level = "notable"
            elif score < 0.8:
                level = "concerning"
            else:
                level = "critical"

            process: str = getattr(anomaly, "process", "unknown")
            remote: str = getattr(anomaly, "remote", "")
            port: int = getattr(anomaly, "port", 0)
            reason: str = getattr(anomaly, "reason", "")

            # --- dedup: skip if handled within cooldown --------------------
            anomaly_key = f"{process}:{remote}:{port}"
            last_handled = self._handled_anomalies.get(anomaly_key)
            if last_handled is not None and (now - last_handled) < cooldown:
                continue
            self._handled_anomalies[anomaly_key] = now

            # --- create event ----------------------------------------------
            event = SecurityEvent(
                level=level,
                event_type="anomaly_detected",
                process=process,
                remote=remote,
                port=port,
                anomaly_score=score,
                details=reason,
                action_taken="logged",
            )

            # --- notable: log only -----------------------------------------
            self._event_log.log_event(event)
            logger.info(
                "[%s] process=%s remote=%s score=%.3f reason=%s",
                level.upper(),
                process,
                remote,
                score,
                reason,
            )

            # --- concerning / critical: broadcast SSE ----------------------
            if level in ("concerning", "critical") and self._broadcast is not None:
                try:
                    self._broadcast({
                        "type": "security_alert",
                        "event": event.to_frontend_format(),
                    })
                except Exception as exc:  # noqa: BLE001
                    logger.warning("Failed to broadcast security alert: %s", exc)

            # --- critical: auto-block via firewall -------------------------
            if level == "critical" and getattr(
                settings, "TITAN_SECURITY_AUTO_KILL_ENABLED", False
            ):
                # Check immune list (case-insensitive)
                if process.lower() in {p.lower() for p in safe_processes}:
                    logger.info(
                        "Process %s is immune -- downgrading to alert only",
                        process,
                    )
                    event.action_taken = "immune_process_alert"
                else:
                    # Block remote IP if we have one
                    if remote:
                        # Strip port suffix if present (e.g. "1.2.3.4:443")
                        ip = remote.split(":")[0] if ":" in remote else remote
                        if ip:
                            blocked = await self._block_ip(ip, loop)
                            if blocked:
                                event.action_taken = "firewall_blocked"
                                logger.info(
                                    "Blocked IP %s for process %s",
                                    ip,
                                    process,
                                )
                            else:
                                event.action_taken = "block_failed"
                                logger.warning(
                                    "Failed to block IP %s for process %s",
                                    ip,
                                    process,
                                )
                        else:
                            logger.debug(
                                "No usable IP in remote=%r -- skipping firewall rule",
                                remote,
                            )
                    else:
                        logger.debug(
                            "No remote address for critical anomaly on %s "
                            "-- skipping firewall rule",
                            process,
                        )

            events.append(event)

        return events

    # ------------------------------------------------------------------
    # Firewall helpers
    # ------------------------------------------------------------------

    async def _block_ip(self, ip: str, loop: Any) -> bool:
        """Create a Windows Firewall outbound-block rule for *ip*.

        Runs ``New-NetFirewallRule`` via PowerShell in an executor so the
        async loop is not blocked.

        Returns True on success, False on failure.
        """
        rule_name = f"Titan_Block_{ip}"
        cmd = [
            "powershell",
            "-NoProfile",
            "-Command",
            (
                f'New-NetFirewallRule -DisplayName "{rule_name}" '
                f"-Direction Outbound -Action Block "
                f"-RemoteAddress {ip}"
            ),
        ]

        try:
            result = await loop.run_in_executor(
                None,
                lambda: subprocess.run(
                    cmd,
                    capture_output=True,
                    text=True,
                    timeout=15,
                ),
            )
            if result.returncode == 0:
                logger.info("Firewall rule '%s' created successfully", rule_name)
                return True
            else:
                logger.warning(
                    "Firewall rule '%s' failed (rc=%d): %s",
                    rule_name,
                    result.returncode,
                    result.stderr.strip(),
                )
                return False
        except subprocess.TimeoutExpired:
            logger.error("Firewall rule '%s' timed out", rule_name)
            return False
        except Exception as exc:  # noqa: BLE001
            logger.error("Firewall rule '%s' error: %s", rule_name, exc)
            return False

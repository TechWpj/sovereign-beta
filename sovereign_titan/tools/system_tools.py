"""System hardware mapping, screen capture, and clock tools."""
from __future__ import annotations

import datetime
import tempfile
import time
from typing import Any, Dict, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult


class SystemMapTool(BaseTool):
    """Tool for querying system hardware, peripherals, and running processes."""

    name = "system_map"
    description = (
        "Get a comprehensive map of the computer's hardware, peripherals, "
        "and running processes. Use query_type to get specific info or 'summary' "
        "for a human-readable overview."
    )
    parameters = {
        "query_type": {
            "type": "string",
            "description": (
                "What to query: 'summary' (human-readable overview), 'all' (full JSON), "
                "'displays', 'monitors' (real EDID names), 'audio', 'cameras', "
                "'usb', 'bluetooth', 'printers', 'network', 'processes', "
                "'services', 'startup', 'motherboard', 'bios', "
                "'storage', 'disks' (individual partitions), "
                "'firewall', 'antivirus', 'docker', 'wsl', 'software'"
            ),
            "required": True,
        }
    }

    def __init__(self):
        super().__init__()
        self._mapper = None

    def _get_mapper(self):
        if self._mapper is None:
            from sovereign_titan.system.hardware_map import HardwareMapper
            self._mapper = HardwareMapper()
        return self._mapper

    def execute(self, query_type: str = "summary") -> ToolResult:
        mapper = self._get_mapper()
        query_type = query_type.lower().strip()

        try:
            if query_type in ("summary", "all"):
                # 'all' is redirected to summary — full JSON is too large
                # for small models and causes repetition loops.
                summary = mapper.to_summary()
                return ToolResult(True, summary)

            method_map = {
                "displays": mapper.get_displays,
                "monitors": mapper.get_monitor_names,
                "audio": mapper.get_audio_devices,
                "cameras": mapper.get_cameras,
                "usb": mapper.get_usb_devices,
                "bluetooth": mapper.get_bluetooth_devices,
                "printers": mapper.get_printers,
                "network": mapper.get_network,
                "processes": mapper.get_processes,
                "services": mapper.get_services,
                "startup": mapper.get_startup_programs,
                "motherboard": mapper.get_motherboard,
                "bios": mapper.get_bios,
                "disks": mapper.get_disk_partitions,
                "firewall": mapper.get_firewall,
                "antivirus": mapper.get_antivirus,
                "docker": mapper.get_docker_containers,
                "wsl": mapper.get_wsl_distros,
                "software": mapper.get_installed_software,
            }

            if query_type in method_map:
                result = method_map[query_type]()
                # For list-heavy results, convert to compact text so the
                # model doesn't choke on large JSON blobs.
                if query_type == "software" and isinstance(result, dict):
                    items = result.get("software", [])
                    lines = [f"Installed software ({len(items)} programs):"]
                    for s in items:
                        name = s.get("name", "?")
                        ver = s.get("version", "")
                        lines.append(f"  - {name}" + (f" v{ver}" if ver else ""))
                    return ToolResult(True, "\n".join(lines))
                if query_type == "processes" and isinstance(result, dict):
                    procs = result.get("top_processes", result.get("processes", []))
                    lines = [f"Running processes ({len(procs)}):"]
                    for p in procs[:30]:
                        lines.append(
                            f"  - {p.get('name','?')} (PID {p.get('pid','?')}, "
                            f"{p.get('memory_mb',0):.0f} MB)")
                    if len(procs) > 30:
                        lines.append(f"  ... and {len(procs)-30} more")
                    return ToolResult(True, "\n".join(lines))
                return ToolResult(True, result)

            if query_type == "storage":
                try:
                    from sovereign_titan.utils.hardware import HardwareInfo
                    info = HardwareInfo.detect()
                    return ToolResult(True, info.get("storage", {}))
                except Exception as exc:
                    return ToolResult(False, None, f"Storage query failed: {exc}")

            return ToolResult(
                False, None,
                f"Unknown query_type: {query_type}. "
                f"Use: all, summary, displays, monitors, audio, cameras, usb, bluetooth, "
                f"printers, network, processes, services, startup, motherboard, bios, "
                f"storage, disks, firewall, antivirus, docker, wsl, software"
            )

        except Exception as exc:
            return ToolResult(False, None, f"System map error: {exc}")


class ScreenCaptureTool(BaseTool):
    """Tool for capturing screenshots of the screen."""

    name = "screen_capture"
    description = (
        "Capture a screenshot of the screen or a specific region. "
        "Returns the file path and dimensions. Optionally describes what's on screen."
    )
    parameters = {
        "region": {
            "type": "string",
            "description": (
                "Screen region to capture: 'full' for entire screen, "
                "or 'x,y,width,height' for a specific region"
            ),
            "required": False,
        }
    }

    def execute(self, region: str = "full") -> ToolResult:
        try:
            from sovereign_titan.computer_use.desktop import DesktopController
            desktop = DesktopController()

            if not desktop.available:
                return ToolResult(
                    False, None,
                    "Screen capture not available (pyautogui not installed)"
                )

            # Parse region
            capture_region = None
            if region and region.lower() != "full":
                try:
                    parts = [int(x.strip()) for x in region.split(",")]
                    if len(parts) == 4:
                        capture_region = tuple(parts)
                except (ValueError, TypeError):
                    return ToolResult(
                        False, None,
                        f"Invalid region format: {region}. Use 'full' or 'x,y,width,height'"
                    )

            # Capture screenshot
            save_path = tempfile.mktemp(suffix=".png", prefix="titan_screenshot_")
            result = desktop.screenshot(region=capture_region, save_path=save_path)

            if not result.get("success"):
                return ToolResult(False, None, result.get("error", "Screenshot failed"))

            output = {
                "path": result.get("path", save_path),
                "region": region,
            }

            # Try to get image dimensions
            try:
                from PIL import Image
                img = Image.open(output["path"])
                output["width"] = img.width
                output["height"] = img.height
                img.close()
            except Exception:
                pass

            # Try to describe the screenshot using vision
            try:
                from sovereign_titan.vision.engine import VisionEngine
                vision = VisionEngine()
                if vision.ocr_available:
                    desc = vision.describe_screenshot(output["path"])
                    if desc.get("success"):
                        output["description"] = desc.get("analysis", "")
            except Exception:
                pass

            return ToolResult(True, output)

        except Exception as exc:
            return ToolResult(False, None, f"Screen capture error: {exc}")


class ClockTool(BaseTool):
    """Lightweight tool that returns the current date and time."""

    name = "clock"
    description = (
        "Get the current date and time. Use this for any question about "
        "the current time, date, day of the week, or timezone."
    )
    parameters = {}

    def execute(self) -> ToolResult:
        now = datetime.datetime.now()
        utc_now = datetime.datetime.utcnow()
        return ToolResult(True, {
            "local": now.strftime("%Y-%m-%d %I:%M:%S %p"),
            "date": now.strftime("%A, %B %d, %Y"),
            "time": now.strftime("%I:%M %p"),
            "day_of_week": now.strftime("%A"),
            "timezone": time.tzname[0],
            "utc": utc_now.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "unix": int(now.timestamp()),
        })

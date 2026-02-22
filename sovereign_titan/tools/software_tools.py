"""Software management tool using Windows Package Manager (winget)."""
from __future__ import annotations

import subprocess

from sovereign_titan.tools.base import BaseTool, ToolResult


class SoftwareControlTool(BaseTool):
    """Manage software using Windows Package Manager (winget)."""

    name = "software_control"
    description = (
        "Manage software using Windows Package Manager (winget): search for packages, "
        "install or uninstall software, list installed programs, check for updates, "
        "and upgrade packages."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": (
                "Action: 'search', 'install', 'uninstall', 'list', "
                "'upgrade', 'upgrade_all', 'show'"
            ),
            "required": True,
        },
        "package": {
            "type": "string",
            "description": (
                "Package name or ID (e.g., 'Mozilla.Firefox', 'vscode', 'Python.Python.3.12'). "
                "Not required for 'list' and 'upgrade_all'."
            ),
            "required": False,
        },
    }

    def _run_winget(self, args, timeout=120):
        cmd = ["winget"] + args + ["--accept-source-agreements"]
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)

    def execute(self, action: str, package: str = "") -> ToolResult:
        action = action.lower().strip()

        try:
            if action == "search":
                return self._search(package)
            elif action == "install":
                return self._install(package)
            elif action == "uninstall":
                return self._uninstall(package)
            elif action == "list":
                return self._list_installed(package)
            elif action == "upgrade":
                return self._upgrade(package)
            elif action == "upgrade_all":
                return self._upgrade_all()
            elif action == "show":
                return self._show(package)
            else:
                return ToolResult(
                    False, None,
                    f"Unknown action: {action}. Use: search, install, uninstall, list, upgrade, upgrade_all, show"
                )
        except FileNotFoundError:
            return ToolResult(False, None, "winget not found. Windows Package Manager is not installed.")
        except subprocess.TimeoutExpired:
            return ToolResult(False, None, f"Action '{action}' timed out")
        except Exception as exc:
            return ToolResult(False, None, f"Software control error: {exc}")

    def _search(self, query: str) -> ToolResult:
        if not query:
            return ToolResult(False, None, "No search query provided")
        r = self._run_winget(["search", query], timeout=30)
        output = r.stdout.strip()
        if not output or "No package found" in output:
            return ToolResult(True, f"No packages found for '{query}'")
        # Truncate to first 30 lines
        lines = output.split("\n")
        if len(lines) > 32:
            output = "\n".join(lines[:32]) + f"\n... ({len(lines) - 32} more results)"
        return ToolResult(True, output)

    def _install(self, package: str) -> ToolResult:
        if not package:
            return ToolResult(False, None, "No package name provided")
        r = self._run_winget(["install", package, "--accept-package-agreements"], timeout=300)
        output = r.stdout.strip()
        if r.returncode == 0 or "Successfully installed" in output or "already installed" in output.lower():
            return ToolResult(True, f"Installed: {package}\n{output[-500:]}")
        return ToolResult(False, None, f"Install failed: {output[:500]} {r.stderr[:200]}")

    # Critical packages that must never be uninstalled
    PROTECTED_PACKAGES = {
        # Security
        'microsoft.windowsdefender', 'windows defender', 'windowssecurity',
        'microsoft.securitycenter',
        # Core runtime
        'microsoft.dotnet', '.net runtime', '.net desktop runtime',
        'microsoft.vcredist', 'visual c++ redistributable',
        'microsoft.directx',
        # System components
        'microsoft.windowsterminal',
        'microsoft.edge', 'microsoft edge',
        'microsoft.webexperience',  # Widgets
        # Drivers — generic patterns checked with 'in' not exact match
    }

    # Patterns that indicate a driver or system component (substring match)
    PROTECTED_PATTERNS = [
        'driver', 'nvidia driver', 'amd driver', 'intel driver',
        'realtek', 'synaptics', 'chipset',
        'windows update', 'windows installer',
        'microsoft visual c++',
    ]

    def _uninstall(self, package: str) -> ToolResult:
        if not package:
            return ToolResult(False, None, "No package name provided")

        pkg_lower = package.lower().strip()

        # Block uninstall of critical packages
        for protected in self.PROTECTED_PACKAGES:
            if protected in pkg_lower or pkg_lower in protected:
                return ToolResult(
                    False, None,
                    f"Cannot uninstall protected system component: {package}. "
                    f"This is a critical Windows component."
                )

        # Block uninstall of drivers and system components
        for pattern in self.PROTECTED_PATTERNS:
            if pattern in pkg_lower:
                return ToolResult(
                    False, None,
                    f"Cannot uninstall '{package}' — it appears to be a driver or critical system component."
                )

        r = self._run_winget(["uninstall", package], timeout=120)
        output = r.stdout.strip()
        if r.returncode == 0 or "Successfully uninstalled" in output:
            return ToolResult(True, f"Uninstalled: {package}")
        return ToolResult(False, None, f"Uninstall failed: {output[:500]} {r.stderr[:200]}")

    def _list_installed(self, filter_str: str = "") -> ToolResult:
        cmd = ["list"]
        if filter_str:
            cmd.append(filter_str)
        r = self._run_winget(cmd, timeout=30)
        output = r.stdout.strip()
        lines = output.split("\n")
        if len(lines) > 52:
            output = "\n".join(lines[:52]) + f"\n... ({len(lines) - 52} more)"
        return ToolResult(True, output if output else "No packages found")

    def _upgrade(self, package: str) -> ToolResult:
        if not package:
            return ToolResult(False, None, "No package name provided")
        r = self._run_winget(["upgrade", package], timeout=300)
        output = r.stdout.strip()
        if r.returncode == 0 or "Successfully" in output:
            return ToolResult(True, f"Upgraded: {package}\n{output[-500:]}")
        return ToolResult(False, None, f"Upgrade failed: {output[:500]}")

    def _upgrade_all(self) -> ToolResult:
        r = self._run_winget(["upgrade", "--all", "--include-unknown"], timeout=600)
        return ToolResult(True, r.stdout.strip()[-1000:] if r.stdout else "No updates available")

    def _show(self, package: str) -> ToolResult:
        if not package:
            return ToolResult(False, None, "No package name provided")
        r = self._run_winget(["show", package], timeout=15)
        output = r.stdout.strip()
        return ToolResult(True, output[:1500] if output else "Package not found")

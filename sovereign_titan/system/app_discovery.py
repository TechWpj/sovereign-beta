"""Dynamic application discovery service.

Discovers installed applications on Windows and resolves human-friendly
names (e.g. "Spotify", "vscode") to executable paths.  Falls back
gracefully on non-Windows or when discovery sources are unavailable.
"""
from __future__ import annotations

import difflib
import logging
import os
import re
import subprocess
import time
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class AppDiscovery:
    """Discovers installed applications and resolves human-friendly names to executable paths."""

    # Built-in aliases: genuine shorthand only — Get-StartApps provides
    # canonical display names, so we only need nicknames that differ.
    _BUILTIN_ALIASES: Dict[str, str] = {
        # Editors / IDEs
        "vscode": "visual studio code",
        "vs code": "visual studio code",
        "npp": "notepad++",
        "notepad plus": "notepad++",
        "notepad plus plus": "notepad++",
        # Browsers
        "edge": "microsoft edge",
        "ie": "internet explorer",
        # Office
        "ppt": "microsoft powerpoint",
        # Adobe
        "acrobat": "adobe acrobat",
        "photoshop": "adobe photoshop",
        "illustrator": "adobe illustrator",
        "premiere": "adobe premiere pro",
        # Windows built-ins
        "ps": "powershell",
        "cmd": "command prompt",
        "explorer": "file explorer",
        "files": "file explorer",
        "calc": "calculator",
        "task manager": "taskmgr",
        "taskman": "taskmgr",
        "snip": "snippingtool",
        "snipping tool": "snippingtool",
        "wt": "terminal",
        # Media
        "obs": "obs studio",
        "vlc": "vlc media player",
        # Games
        "rsi": "rsi launcher",
        "star citizen": "rsi launcher",
        # Archives
        "7zip": "7-zip",
        "7z": "7-zip",
    }

    # Well-known apps with guaranteed paths. These take highest priority
    # and prevent fuzzy matching from returning wrong executables.
    _WELL_KNOWN_APPS: Dict[str, List[str]] = {
        "notepad": [r"C:\WINDOWS\system32\notepad.exe"],
        "calculator": [
            r"C:\WINDOWS\system32\calc.exe",
            # UWP calculator — launch via start
        ],
        "calc": [r"C:\WINDOWS\system32\calc.exe"],
        "chrome": [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ],
        "firefox": [
            r"C:\Program Files\Mozilla Firefox\firefox.exe",
            r"C:\Program Files (x86)\Mozilla Firefox\firefox.exe",
        ],
        "microsoft edge": [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
            r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        ],
        "msedge": [
            r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        ],
        "discord": [
            os.path.expandvars(r"%LocalAppData%\Discord\app-*\Discord.exe"),
        ],
        "spotify": [
            os.path.expandvars(r"%AppData%\Spotify\Spotify.exe"),
            os.path.expandvars(r"%LocalAppData%\Microsoft\WindowsApps\Spotify.exe"),
        ],
        "steam": [
            r"C:\Program Files (x86)\Steam\steam.exe",
            r"C:\Program Files\Steam\steam.exe",
        ],
        "vlc": [
            r"C:\Program Files\VideoLAN\VLC\vlc.exe",
            r"C:\Program Files (x86)\VideoLAN\VLC\vlc.exe",
        ],
        "obs": [
            r"C:\Program Files\obs-studio\bin\64bit\obs64.exe",
        ],
        "obs studio": [
            r"C:\Program Files\obs-studio\bin\64bit\obs64.exe",
        ],
        "blender": [
            r"C:\Program Files\Blender Foundation\Blender*\blender.exe",
        ],
        "gimp": [
            r"C:\Program Files\GIMP 2\bin\gimp-2.10.exe",
            r"C:\Program Files\GIMP 3\bin\gimp.exe",
        ],
        "audacity": [
            r"C:\Program Files\Audacity\audacity.exe",
            r"C:\Program Files (x86)\Audacity\audacity.exe",
        ],
        "mspaint": [
            os.path.expandvars(r"%LocalAppData%\Microsoft\WindowsApps\mspaint.exe"),
            r"C:\WINDOWS\system32\mspaint.exe",
        ],
        "taskmgr": [r"C:\WINDOWS\system32\taskmgr.exe"],
        "file explorer": [r"C:\WINDOWS\explorer.exe"],
        "windows terminal": [
            os.path.expandvars(r"%LocalAppData%\Microsoft\WindowsApps\wt.exe"),
        ],
        "powershell": [
            r"C:\WINDOWS\System32\WindowsPowerShell\v1.0\powershell.exe",
        ],
        "code": [
            os.path.expandvars(r"%LocalAppData%\Programs\Microsoft VS Code\Code.exe"),
        ],
        "microsoft word": [
            r"C:\Program Files\Microsoft Office\root\Office16\WINWORD.EXE",
        ],
        "microsoft excel": [
            r"C:\Program Files\Microsoft Office\root\Office16\EXCEL.EXE",
        ],
        "microsoft powerpoint": [
            r"C:\Program Files\Microsoft Office\root\Office16\POWERPNT.EXE",
        ],
        "aida64": [
            r"C:\Program Files (x86)\FinalWire\AIDA64 Extreme\aida64.exe",
        ],
    }

    def __init__(self):
        self._cache: Dict[str, str] = {}       # canonical name → exe path
        self._aliases: Dict[str, str] = {}      # alias → canonical name
        self._last_scan: float = 0
        self._cache_ttl: int = 300              # 5 minutes

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def scan(self) -> None:
        """Rebuild the app cache from all discovery sources."""
        start = time.time()
        self._cache.clear()
        self._aliases.clear()

        # Load built-in aliases
        self._aliases.update(self._BUILTIN_ALIASES)

        # Discovery sources (priority order: later overwrites earlier)
        self._scan_path_executables()
        self._scan_common_locations()
        self._scan_registry()
        self._scan_start_menu()
        self._scan_start_apps()  # Get-StartApps: universal catalog (UWP + Win32)
        self._merge_known_apps()
        self._merge_well_known_apps()  # Highest priority — fixes fuzzy match errors

        self._last_scan = time.time()
        elapsed = time.time() - start
        logger.info("AppDiscovery scan complete: %d apps in %.2fs", len(self._cache), elapsed)

    def resolve(self, name: str) -> Optional[str]:
        """Resolve a human-friendly name to an executable path.

        Tries exact match, alias lookup, and fuzzy matching.
        Returns None if no match found.
        """
        if time.time() - self._last_scan > self._cache_ttl:
            self.scan()

        name_lower = name.lower().strip()

        def _valid(path: str) -> bool:
            """Return True if *path* is a usable value (file on disk or shell: URI)."""
            return path.startswith("shell:") or os.path.isfile(path)

        # 1. Exact match in cache
        if name_lower in self._cache:
            path = self._cache[name_lower]
            if _valid(path):
                return path

        # 2. Alias lookup
        canonical = self._aliases.get(name_lower)
        if canonical and canonical in self._cache:
            path = self._cache[canonical]
            if _valid(path):
                return path

        # 3. Try without common suffixes/prefixes
        for variant in self._name_variants(name_lower):
            if variant in self._cache:
                path = self._cache[variant]
                if _valid(path):
                    return path
            canon = self._aliases.get(variant)
            if canon and canon in self._cache:
                path = self._cache[canon]
                if _valid(path):
                    return path

        # 4. Substring match — "spotify" in "spotify music", "discord" in "discord inc"
        # Guard: the overlapping portion must be ≥80% of the longer string
        # to prevent "notepad" matching "notepad++" (7/9 = 0.78 → blocked).
        best_sub: Optional[str] = None
        best_sub_ratio = 0.0
        for cached_name in self._cache:
            if name_lower == cached_name:
                continue  # exact already checked
            if name_lower in cached_name or cached_name in name_lower:
                shorter = min(len(name_lower), len(cached_name))
                longer = max(len(name_lower), len(cached_name))
                ratio = shorter / longer if longer else 0
                if ratio >= 0.8 and ratio > best_sub_ratio:
                    path = self._cache[cached_name]
                    if _valid(path):
                        best_sub = path
                        best_sub_ratio = ratio
        if best_sub:
            return best_sub

        # 5. Fuzzy match (strict cutoff + first-char check to avoid
        # false positives like "spotify" → "mpnotify")
        all_names = list(self._cache.keys()) + list(self._aliases.keys())
        matches = difflib.get_close_matches(name_lower, all_names, n=3, cutoff=0.85)
        for match in matches:
            # Extra guard: first character must match to prevent wild mismatches
            if match and name_lower and match[0] != name_lower[0]:
                continue
            # Length guard: fuzzy match is for typos (±1 char), not different
            # programs ("notepad++" ≠ "notepad", diff=2)
            if abs(len(match) - len(name_lower)) > 1:
                continue
            if match in self._cache:
                path = self._cache[match]
                if _valid(path):
                    return path
            canonical = self._aliases.get(match)
            if canonical and canonical in self._cache:
                path = self._cache[canonical]
                if _valid(path):
                    return path

        return None

    def suggest_similar(self, name: str, max_suggestions: int = 3) -> List[str]:
        """Return close app name matches for 'did you mean?' suggestions.

        Only returns names that start with the same letter and pass a
        reasonable similarity threshold, to avoid confusing suggestions
        like 'spotfy' → 'mpnotify'.
        """
        if time.time() - self._last_scan > self._cache_ttl:
            self.scan()
        name_lower = name.lower().strip()
        all_names = sorted(set(list(self._cache.keys()) + list(self._aliases.keys())))
        # Use a moderate cutoff — 0.6 is enough to catch typos
        raw = difflib.get_close_matches(name_lower, all_names, n=max_suggestions * 2, cutoff=0.6)
        # Filter: first character must match to avoid wild mismatches
        filtered = []
        seen = set()
        for match in raw:
            if match and name_lower and match[0] != name_lower[0]:
                continue
            # De-duplicate: if an alias and its canonical name are both present, keep one
            if match in seen:
                continue
            seen.add(match)
            filtered.append(match)
            if len(filtered) >= max_suggestions:
                break
        return filtered

    def list_apps(self) -> List[Dict[str, str]]:
        """List all discovered apps with names and paths."""
        if time.time() - self._last_scan > self._cache_ttl:
            self.scan()
        return [{"name": name, "path": path} for name, path in sorted(self._cache.items())]

    # Well-known user-facing apps to prioritize in the summary
    _PRIORITY_APPS = {
        "chrome", "firefox", "microsoft edge", "brave", "opera",
        "discord", "slack", "spotify", "steam", "epic games launcher",
        "notepad", "notepad++", "word", "excel", "powerpoint",
        "visual studio code", "code", "sublime text",
        "obs studio", "obs64", "vlc", "7-zip", "winrar",
        "git", "python", "node", "docker", "powershell",
        "file explorer", "task manager", "calculator",
        "paint", "snipping tool", "terminal",
        "zoom", "teams", "outlook", "onenote",
        "adobe acrobat", "photoshop", "illustrator",
        "blender", "gimp", "audacity", "handbrake",
        "rsi launcher", "star citizen",
    }

    def get_app_summary(self, max_apps: int = 40) -> str:
        """Return a short summary string of installed apps for the system prompt."""
        if time.time() - self._last_scan > self._cache_ttl:
            self.scan()

        if not self._cache:
            return ""

        # Filter: prioritize known user-facing apps, skip internal tools
        priority = []
        others = []
        for name in sorted(self._cache.keys()):
            lower = name.lower()
            # Skip names that are clearly internal tools
            if (len(name) <= 2
                    or lower.startswith("aacsetup")
                    or lower.startswith("accelerate")
                    or "_" in name and not any(
                        k in lower for k in ("studio", "code", "launcher")
                    )):
                continue
            if lower in self._PRIORITY_APPS:
                priority.append(name)
            else:
                # Only include names with spaces or capitals (human-readable)
                if " " in name or name[0].isupper():
                    others.append(name)

        # Combine: priority first, then fill with others
        selected = priority[:max_apps]
        remaining = max_apps - len(selected)
        if remaining > 0:
            selected.extend(others[:remaining])

        app_list = ", ".join(selected)
        total = len(self._cache)
        return f"Installed apps ({total} total): {app_list}"

    # ------------------------------------------------------------------
    # Discovery sources
    # ------------------------------------------------------------------

    def _scan_start_menu(self) -> None:
        """Walk Start Menu shortcuts and resolve .lnk targets."""
        start_dirs = [
            os.path.expandvars(r"%AppData%\Microsoft\Windows\Start Menu\Programs"),
            os.path.expandvars(r"%ProgramData%\Microsoft\Windows\Start Menu\Programs"),
        ]

        lnk_files: List[str] = []
        for base in start_dirs:
            if not os.path.isdir(base):
                continue
            try:
                for root, _dirs, files in os.walk(base):
                    for f in files:
                        if f.lower().endswith(".lnk"):
                            lnk_files.append(os.path.join(root, f))
            except PermissionError:
                continue

        if not lnk_files:
            return

        # Batch resolve .lnk files via PowerShell for speed
        # Process in batches of 50 to avoid command line length limits
        batch_size = 50
        for i in range(0, len(lnk_files), batch_size):
            batch = lnk_files[i:i + batch_size]
            self._resolve_lnk_batch(batch)

    def _resolve_lnk_batch(self, lnk_files: List[str]) -> None:
        """Resolve a batch of .lnk files to their target paths via PowerShell."""
        # Build PowerShell script to resolve all shortcuts
        lines = ["$ws = New-Object -ComObject WScript.Shell"]
        for lnk in lnk_files:
            escaped = lnk.replace("'", "''")
            lines.append(
                f"try {{ $s = $ws.CreateShortcut('{escaped}'); "
                f"Write-Output \"$($s.TargetPath)|{os.path.basename(lnk)}\" }} "
                f"catch {{ }}"
            )
        script = "; ".join(lines)

        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                capture_output=True, text=True, timeout=15,
            )
            if r.returncode != 0:
                return

            for line in r.stdout.strip().splitlines():
                line = line.strip()
                if "|" not in line:
                    continue
                target_path, lnk_name = line.rsplit("|", 1)
                target_path = target_path.strip()
                if not target_path or not target_path.lower().endswith(".exe"):
                    continue
                if not os.path.isfile(target_path):
                    continue

                # Extract display name from .lnk filename
                display_name = lnk_name.replace(".lnk", "").strip()
                canonical = display_name.lower()
                self._cache[canonical] = target_path

                # Also add the exe name as an alias
                exe_name = os.path.basename(target_path).lower().removesuffix(".exe")
                if exe_name != canonical:
                    self._aliases[exe_name] = canonical

        except (subprocess.TimeoutExpired, OSError) as exc:
            logger.debug("Start Menu scan failed: %s", exc)

    def _scan_registry(self) -> None:
        """Read installed programs from Windows Registry uninstall keys."""
        reg_paths = [
            r"HKLM:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*",
            r"HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\*",
        ]

        for reg_path in reg_paths:
            try:
                cmd = (
                    f"Get-ItemProperty {reg_path} -ErrorAction SilentlyContinue | "
                    f"Where-Object {{ $_.DisplayName }} | "
                    f"Select-Object DisplayName, InstallLocation, DisplayIcon | "
                    f"ConvertTo-Json -Compress"
                )
                r = subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
                    capture_output=True, text=True, timeout=15,
                )
                if r.returncode != 0 or not r.stdout.strip():
                    continue

                import json
                data = json.loads(r.stdout)
                if isinstance(data, dict):
                    data = [data]

                for entry in data:
                    display_name = (entry.get("DisplayName") or "").strip()
                    if not display_name:
                        continue

                    # Try to find exe path from DisplayIcon or InstallLocation
                    exe_path = self._extract_exe_from_registry_entry(entry)
                    if exe_path and os.path.isfile(exe_path):
                        self._cache[display_name.lower()] = exe_path

            except (subprocess.TimeoutExpired, OSError, Exception) as exc:
                logger.debug("Registry scan failed for %s: %s", reg_path, exc)

    def _extract_exe_from_registry_entry(self, entry: Dict) -> Optional[str]:
        """Extract an exe path from a registry uninstall entry."""
        # DisplayIcon often contains the exe path
        icon = (entry.get("DisplayIcon") or "").strip()
        if icon:
            # Strip icon index (e.g. "C:\path\app.exe,0")
            icon_path = icon.split(",")[0].strip().strip('"')
            if icon_path.lower().endswith(".exe") and os.path.isfile(icon_path):
                return icon_path

        # Try InstallLocation + look for exe
        install_loc = (entry.get("InstallLocation") or "").strip().strip('"')
        if install_loc and os.path.isdir(install_loc):
            try:
                for f in os.listdir(install_loc):
                    if f.lower().endswith(".exe"):
                        full = os.path.join(install_loc, f)
                        if os.path.isfile(full):
                            return full
            except PermissionError:
                pass

        return None

    def _scan_path_executables(self) -> None:
        """Scan directories in PATH for .exe files."""
        path_dirs = os.environ.get("PATH", "").split(os.pathsep)
        for d in path_dirs:
            if not os.path.isdir(d):
                continue
            try:
                for f in os.listdir(d):
                    if f.lower().endswith(".exe"):
                        name = f.lower().removesuffix(".exe")
                        full_path = os.path.join(d, f)
                        # Don't overwrite existing entries (PATH is lowest priority)
                        if name not in self._cache:
                            self._cache[name] = full_path
            except PermissionError:
                continue

    def _scan_common_locations(self) -> None:
        """Quick scan of Program Files and common install directories."""
        search_dirs = [
            os.path.expandvars(r"%ProgramFiles%"),
            os.path.expandvars(r"%ProgramFiles(x86)%"),
            os.path.expandvars(r"%LocalAppData%\Programs"),
        ]

        for base in search_dirs:
            if not os.path.isdir(base):
                continue
            try:
                for root, dirs, files in os.walk(base):
                    depth = root.replace(base, "").count(os.sep)
                    if depth > 3:
                        dirs.clear()
                        continue
                    for f in files:
                        if f.lower().endswith(".exe"):
                            name = f.lower().removesuffix(".exe")
                            full_path = os.path.join(root, f)
                            if name not in self._cache:
                                self._cache[name] = full_path
            except PermissionError:
                continue

    # Junk patterns for Get-StartApps entries that are not launchable apps
    _START_APPS_JUNK_RE = re.compile(
        r'(?:^https?://)'           # URLs
        r'|(?:\.(?:html?|url|txt|pdf|chm)$)'  # doc extensions
        r'|(?:uninstall|documentation|manuals?|faq|readme|read me'
        r'|samples?|license|release notes|changelog|what\'s new'
        r'|getting started|help$)',
        re.IGNORECASE,
    )

    def _scan_start_apps(self) -> None:
        """Discover ALL apps via ``Get-StartApps`` (UWP + Win32).

        ``Get-StartApps`` returns the display name and AppUserModelId for
        every app registered in the Start Menu — both packaged (UWP/MSIX)
        and classic Win32 shortcuts.  Both kinds can be launched via
        ``shell:AppsFolder\\{AppID}`` using Shell.Application COM.

        We store every entry as a ``shell:AppsFolder\\{AppID}`` URI,
        making this the universal app catalog.
        """
        cmd = "Get-StartApps | Select-Object Name, AppID | ConvertTo-Json -Compress"
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
                capture_output=True, text=True, timeout=15,
            )
            if r.returncode != 0 or not r.stdout.strip():
                return

            import json
            data = json.loads(r.stdout)
            if isinstance(data, dict):
                data = [data]

            for entry in data:
                display = (entry.get("Name") or "").strip()
                app_id = (entry.get("AppID") or "").strip()
                if not display or not app_id:
                    continue

                # Skip junk entries (URLs, docs, uninstallers, etc.)
                if self._START_APPS_JUNK_RE.search(display) or self._START_APPS_JUNK_RE.search(app_id):
                    continue

                uri = f"shell:AppsFolder\\{app_id}"
                canonical = display.lower()

                # Store under the display name (e.g. "xbox", "calculator", "discord")
                self._cache[canonical] = uri

                # For GUID-based Win32 entries like "{GUID}\...\aida64.exe",
                # register the exe stem as an alias so "aida64" resolves.
                if app_id.startswith("{") and app_id.lower().endswith(".exe"):
                    exe_stem = app_id.rsplit("\\", 1)[-1].lower().removesuffix(".exe")
                    if exe_stem and exe_stem != canonical:
                        self._aliases[exe_stem] = canonical

        except (subprocess.TimeoutExpired, OSError, Exception) as exc:
            logger.debug("Start apps scan failed: %s", exc)

    def _merge_known_apps(self) -> None:
        """Merge static KNOWN_APPS config as highest-priority overrides."""
        try:
            from sovereign_titan.config import KNOWN_APPS
            for name, path in KNOWN_APPS.items():
                name_lower = name.lower()
                if os.path.isfile(path):
                    self._cache[name_lower] = path
        except ImportError:
            pass

    def _merge_well_known_apps(self) -> None:
        """Merge well-known app paths — fixes fuzzy matching errors.

        For each well-known app, tries each candidate path in order.
        Supports glob patterns (e.g. Discord/app-*/Discord.exe).
        Overwrites any existing cache entry.
        """
        import glob as _glob
        for name, candidates in self._WELL_KNOWN_APPS.items():
            for candidate in candidates:
                if "*" in candidate:
                    # Glob pattern — find newest match
                    found = sorted(_glob.glob(candidate), reverse=True)
                    if found and os.path.isfile(found[0]):
                        self._cache[name] = found[0]
                        break
                elif os.path.isfile(candidate):
                    self._cache[name] = candidate
                    break

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _name_variants(name: str) -> List[str]:
        """Generate common name variants for matching."""
        variants = []
        # Remove "microsoft " prefix
        if name.startswith("microsoft "):
            variants.append(name[10:])
        # Remove spaces
        no_spaces = name.replace(" ", "")
        if no_spaces != name:
            variants.append(no_spaces)
        # Add .exe suffix
        if not name.endswith(".exe"):
            variants.append(name + ".exe")
        return variants

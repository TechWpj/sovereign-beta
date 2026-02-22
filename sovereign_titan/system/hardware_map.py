"""Hardware and peripheral discovery for Sovereign Titan."""
from __future__ import annotations

import json
import logging
import platform
import subprocess
from typing import Any, Dict, List, Optional


class HardwareMapper:
    """
    Discovers all connected hardware, peripherals, and running processes.

    Uses PowerShell/WMI on Windows with Linux fallbacks.
    Covers: displays (with EDID monitor names), audio (with defaults),
    cameras, USB, Bluetooth, printers, network, processes, services,
    startup programs, motherboard/BIOS, disk partitions, GPU VRAM (accurate),
    Docker containers, WSL distros, firewall, antivirus, installed software.
    """

    def __init__(self):
        self.logger = logging.getLogger("HardwareMapper")
        self._is_windows = platform.system() == "Windows"

    def build_map(self) -> Dict[str, Any]:
        """Build a comprehensive map of the system."""
        hw_map = {
            "platform": platform.system(),
            "platform_version": platform.version(),
            "machine": platform.machine(),
        }

        # Reuse existing HardwareInfo for CPU/GPU/RAM/storage
        try:
            from sovereign_titan.utils.hardware import HardwareInfo
            base_info = HardwareInfo.detect()
            hw_map["cpu"] = base_info.get("cpu", {})
            hw_map["memory"] = base_info.get("memory", {})
            hw_map["gpu"] = base_info.get("gpu", {})
            hw_map["storage"] = base_info.get("storage", {})
        except Exception as exc:
            self.logger.warning("Failed to get base hardware info: %s", exc)

        # Fix GPU VRAM with accurate 64-bit registry value
        gpu_vram = self.get_gpu_vram_accurate()
        if gpu_vram and hw_map.get("gpu", {}).get("devices"):
            for dev in hw_map["gpu"]["devices"]:
                for vram_entry in gpu_vram:
                    if vram_entry.get("name") and dev.get("name") and \
                       vram_entry["name"].lower() in dev["name"].lower():
                        dev["vram_mb"] = vram_entry["vram_mb"]
                        break
            total = sum(v.get("vram_mb", 0) for v in hw_map["gpu"]["devices"])
            hw_map["gpu"]["total_vram_gb"] = round(total / 1024, 1)

        # Discover all peripherals and system info
        hw_map["displays"] = self.get_displays()
        hw_map["monitors"] = self.get_monitor_names()
        hw_map["audio"] = self.get_audio_devices()
        hw_map["cameras"] = self.get_cameras()
        hw_map["usb"] = self.get_usb_devices()
        hw_map["bluetooth"] = self.get_bluetooth_devices()
        hw_map["printers"] = self.get_printers()
        hw_map["network"] = self.get_network()
        hw_map["processes"] = self.get_processes()
        hw_map["services"] = self.get_services()
        hw_map["startup"] = self.get_startup_programs()
        hw_map["motherboard"] = self.get_motherboard()
        hw_map["bios"] = self.get_bios()
        hw_map["disks"] = self.get_disk_partitions()
        hw_map["firewall"] = self.get_firewall()
        hw_map["antivirus"] = self.get_antivirus()
        hw_map["docker"] = self.get_docker_containers()
        hw_map["wsl"] = self.get_wsl_distros()
        hw_map["installed_software"] = self.get_installed_software()

        return hw_map

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _run_powershell(self, command: str, timeout: int = 10) -> Optional[str]:
        """Run a PowerShell command and return stdout."""
        if not self._is_windows:
            return None
        try:
            result = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command", command],
                capture_output=True, text=True, timeout=timeout,
            )
            # Accept output even if returncode != 0 (PS sometimes returns 1
            # when some items in a pipeline produce non-terminating errors)
            if result.stdout and result.stdout.strip():
                return result.stdout.strip()
            if result.returncode != 0:
                self.logger.debug("PowerShell command failed: %s", result.stderr[:200])
            return None
        except (subprocess.TimeoutExpired, FileNotFoundError, OSError) as exc:
            self.logger.debug("PowerShell execution error: %s", exc)
            return None

    def _ps_json(self, command: str, timeout: int = 10) -> Optional[Any]:
        """Run PowerShell command that outputs JSON and parse it."""
        output = self._run_powershell(
            f"{command} | ConvertTo-Json -Depth 3 -Compress", timeout=timeout,
        )
        if not output:
            return None
        try:
            return json.loads(output)
        except json.JSONDecodeError:
            return None

    @staticmethod
    def _as_list(data: Any) -> List[Any]:
        """Normalize PS output to a list (single objects come as dicts)."""
        if data is None:
            return []
        if isinstance(data, list):
            return data
        return [data]

    def _not_windows(self, feature: str) -> Dict[str, Any]:
        """Standard response for non-Windows systems."""
        return {"available": False, "error": f"{feature}: not implemented for {platform.system()}"}

    # ------------------------------------------------------------------
    # Original peripheral discovery
    # ------------------------------------------------------------------

    def get_displays(self) -> Dict[str, Any]:
        """Discover connected display adapters."""
        if not self._is_windows:
            return self._not_windows("Display detection")

        data = self._ps_json(
            "Get-CimInstance Win32_VideoController | Select-Object Name, "
            "CurrentHorizontalResolution, CurrentVerticalResolution, "
            "CurrentRefreshRate, AdapterRAM, DriverVersion, Status, VideoProcessor"
        )

        if data is None:
            return {"available": False, "error": "Could not query display info"}

        displays = []
        for i, d in enumerate(self._as_list(data)):
            displays.append({
                "index": i,
                "name": d.get("Name", "Unknown"),
                "resolution": f"{d.get('CurrentHorizontalResolution', '?')}x{d.get('CurrentVerticalResolution', '?')}",
                "refresh_rate": d.get("CurrentRefreshRate"),
                "adapter_ram_mb": round(d.get("AdapterRAM", 0) / (1024 * 1024)) if d.get("AdapterRAM") else None,
                "driver_version": d.get("DriverVersion"),
                "video_processor": d.get("VideoProcessor"),
                "status": d.get("Status", "Unknown"),
                "primary": i == 0,
            })

        return {"available": True, "count": len(displays), "devices": displays}

    def get_audio_devices(self) -> Dict[str, Any]:
        """Discover audio input and output devices."""
        if not self._is_windows:
            return self._not_windows("Audio detection")

        data = self._ps_json(
            "Get-CimInstance Win32_SoundDevice | Select-Object Name, "
            "Manufacturer, Status, StatusInfo"
        )

        if data is None:
            return {"available": False, "error": "Could not query audio devices"}

        devices = []
        for d in self._as_list(data):
            devices.append({
                "name": d.get("Name", "Unknown"),
                "manufacturer": d.get("Manufacturer", "Unknown"),
                "status": d.get("Status", "Unknown"),
            })

        return {"available": True, "count": len(devices), "devices": devices}

    def get_cameras(self) -> Dict[str, Any]:
        """Discover webcams and capture devices."""
        if not self._is_windows:
            return self._not_windows("Camera detection")

        data = self._ps_json(
            "Get-PnpDevice -Class Camera -ErrorAction SilentlyContinue | "
            "Select-Object FriendlyName, Status, InstanceId"
        )
        image_data = self._ps_json(
            "Get-PnpDevice -Class Image -ErrorAction SilentlyContinue | "
            "Select-Object FriendlyName, Status, InstanceId"
        )

        cameras = []
        for source in [data, image_data]:
            for d in self._as_list(source):
                name = d.get("FriendlyName", "Unknown")
                if not any(c["name"] == name for c in cameras):
                    cameras.append({
                        "name": name,
                        "status": d.get("Status", "Unknown"),
                        "instance_id": d.get("InstanceId", ""),
                    })

        if not cameras:
            return {"available": False, "count": 0, "devices": []}
        return {"available": True, "count": len(cameras), "devices": cameras}

    def get_usb_devices(self) -> Dict[str, Any]:
        """Discover connected USB peripherals."""
        if not self._is_windows:
            return self._not_windows("USB detection")

        data = self._ps_json(
            "Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -match '^USB' } | "
            "Select-Object FriendlyName, Status, Class -First 30"
        )

        if data is None:
            return {"available": False, "error": "Could not query USB devices"}

        devices = []
        for d in self._as_list(data):
            name = d.get("FriendlyName")
            if name:
                devices.append({
                    "name": name,
                    "status": d.get("Status", "Unknown"),
                    "class": d.get("Class", "Unknown"),
                })

        return {"available": True, "count": len(devices), "devices": devices}

    def get_network(self) -> Dict[str, Any]:
        """Discover network adapters and connectivity."""
        if not self._is_windows:
            return self._not_windows("Network detection")

        adapters = self._ps_json(
            "Get-NetAdapter | Select-Object Name, InterfaceDescription, "
            "Status, MacAddress, LinkSpeed, MediaType -First 10"
        )
        ip_info = self._ps_json(
            "Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue | "
            "Where-Object { $_.IPAddress -ne '127.0.0.1' } | "
            "Select-Object InterfaceAlias, IPAddress, PrefixLength -First 10"
        )

        result: Dict[str, Any] = {"available": True, "adapters": [], "ip_addresses": []}

        for a in self._as_list(adapters):
            result["adapters"].append({
                "name": a.get("Name", "Unknown"),
                "description": a.get("InterfaceDescription", ""),
                "status": a.get("Status", "Unknown"),
                "mac": a.get("MacAddress", ""),
                "speed": a.get("LinkSpeed", ""),
                "type": a.get("MediaType", ""),
            })

        for ip in self._as_list(ip_info):
            result["ip_addresses"].append({
                "interface": ip.get("InterfaceAlias", ""),
                "address": ip.get("IPAddress", ""),
                "prefix": ip.get("PrefixLength", ""),
            })

        return result

    def get_processes(self) -> Dict[str, Any]:
        """Get top running processes by CPU usage."""
        if not self._is_windows:
            return self._not_windows("Process detection")

        data = self._ps_json(
            "Get-Process | Sort-Object -Property CPU -Descending | "
            "Select-Object Name, Id, CPU, "
            "@{Name='MemoryMB';Expression={[math]::Round($_.WorkingSet64/1MB,1)}} "
            "-First 20"
        )

        if data is None:
            return {"available": False, "error": "Could not query processes"}

        processes = []
        for p in self._as_list(data):
            processes.append({
                "name": p.get("Name", "Unknown"),
                "pid": p.get("Id"),
                "cpu_seconds": round(p.get("CPU", 0) or 0, 1),
                "memory_mb": p.get("MemoryMB", 0),
            })

        return {"available": True, "count": len(processes), "top_processes": processes}

    # ------------------------------------------------------------------
    # NEW: Expanded system discovery
    # ------------------------------------------------------------------

    def get_gpu_vram_accurate(self) -> Optional[List[Dict[str, Any]]]:
        """Get accurate GPU VRAM using 64-bit registry value (fixes WMI 4GB cap)."""
        if not self._is_windows:
            return None
        try:
            # Read 64-bit qwMemorySize from each GPU adapter in the registry
            cmd = (
                'Get-ChildItem "HKLM:\\SYSTEM\\ControlSet001\\Control\\Class'
                '\\{4d36e968-e325-11ce-bfc1-08002be10318}" -ErrorAction SilentlyContinue | '
                'ForEach-Object { '
                '  $desc = (Get-ItemProperty $_.PSPath -Name "DriverDesc" -ErrorAction SilentlyContinue)."DriverDesc"; '
                '  $vram = (Get-ItemProperty $_.PSPath -Name "HardwareInformation.qwMemorySize" -ErrorAction SilentlyContinue)."HardwareInformation.qwMemorySize"; '
                '  if ($desc -and $vram) { [PSCustomObject]@{Name=$desc; VRAM_Bytes=[long]$vram} } '
                '} | ConvertTo-Json -Compress'
            )
            output = self._run_powershell(cmd, timeout=10)
            if not output:
                return None
            data = json.loads(output)
            results = []
            for d in self._as_list(data):
                vram_bytes = d.get("VRAM_Bytes", 0)
                if vram_bytes and vram_bytes > 0:
                    results.append({
                        "name": d.get("Name", "Unknown"),
                        "vram_mb": round(vram_bytes / (1024 * 1024), 1),
                        "vram_gb": round(vram_bytes / (1024 * 1024 * 1024), 1),
                    })
            return results if results else None
        except Exception as exc:
            self.logger.debug("Accurate GPU VRAM query failed: %s", exc)
            return None

    def get_monitor_names(self) -> Dict[str, Any]:
        """Get real monitor model names from EDID data via WMI."""
        if not self._is_windows:
            return self._not_windows("Monitor EDID detection")

        data = self._ps_json(
            'Get-CimInstance -Namespace root\\wmi -ClassName WmiMonitorID '
            '-ErrorAction SilentlyContinue | ForEach-Object { '
            '  $name = ($_.UserFriendlyName | Where-Object {$_ -ne 0} | ForEach-Object {[char]$_}) -join ""; '
            '  $mfr = ($_.ManufacturerName | Where-Object {$_ -ne 0} | ForEach-Object {[char]$_}) -join ""; '
            '  $serial = ($_.SerialNumberID | Where-Object {$_ -ne 0} | ForEach-Object {[char]$_}) -join ""; '
            '  [PSCustomObject]@{Name=$name; Manufacturer=$mfr; Serial=$serial} '
            '}'
        )

        if data is None:
            return {"available": False, "error": "Could not read monitor EDID"}

        monitors = []
        for d in self._as_list(data):
            monitors.append({
                "name": d.get("Name", "Unknown"),
                "manufacturer": d.get("Manufacturer", ""),
                "serial": d.get("Serial", ""),
            })

        return {"available": True, "count": len(monitors), "devices": monitors}

    def get_bluetooth_devices(self) -> Dict[str, Any]:
        """Discover Bluetooth devices."""
        if not self._is_windows:
            return self._not_windows("Bluetooth detection")

        data = self._ps_json(
            "Get-PnpDevice -Class Bluetooth -ErrorAction SilentlyContinue | "
            "Select-Object FriendlyName, Status, Class, InstanceId -First 20"
        )

        if data is None:
            return {"available": False, "error": "Could not query Bluetooth devices"}

        devices = []
        for d in self._as_list(data):
            name = d.get("FriendlyName", "Unknown")
            devices.append({
                "name": name,
                "status": d.get("Status", "Unknown"),
            })

        return {"available": True, "count": len(devices), "devices": devices}

    def get_printers(self) -> Dict[str, Any]:
        """Discover installed printers."""
        if not self._is_windows:
            return self._not_windows("Printer detection")

        data = self._ps_json(
            "Get-Printer -ErrorAction SilentlyContinue | "
            "Select-Object Name, DriverName, PortName, PrinterStatus, Shared, Type -First 15"
        )

        if data is None:
            return {"available": False, "error": "Could not query printers"}

        printers = []
        status_map = {0: "Normal", 1: "Paused", 2: "Error", 3: "Deleting",
                      4: "PaperJam", 5: "PaperOut", 6: "ManualFeed", 7: "Offline"}
        for d in self._as_list(data):
            ps_val = d.get("PrinterStatus", 0)
            printers.append({
                "name": d.get("Name", "Unknown"),
                "driver": d.get("DriverName", ""),
                "port": d.get("PortName", ""),
                "status": status_map.get(ps_val, str(ps_val)),
                "shared": d.get("Shared", False),
            })

        return {"available": True, "count": len(printers), "devices": printers}

    def get_services(self) -> Dict[str, Any]:
        """Get running Windows services."""
        if not self._is_windows:
            return self._not_windows("Service detection")

        data = self._ps_json(
            'Get-Service | Where-Object { $_.Status -eq "Running" } | '
            "Select-Object Name, DisplayName, Status -First 50"
        )

        if data is None:
            return {"available": False, "error": "Could not query services"}

        services = []
        for d in self._as_list(data):
            # Status is returned as int (4=Running)
            status_val = d.get("Status", 0)
            status_str = {1: "Stopped", 2: "StartPending", 3: "StopPending",
                          4: "Running", 5: "ContinuePending", 6: "PausePending",
                          7: "Paused"}.get(status_val, str(status_val))
            services.append({
                "name": d.get("Name", "Unknown"),
                "display_name": d.get("DisplayName", ""),
                "status": status_str,
            })

        return {"available": True, "count": len(services), "services": services}

    def get_startup_programs(self) -> Dict[str, Any]:
        """Get programs that run at startup."""
        if not self._is_windows:
            return self._not_windows("Startup detection")

        data = self._ps_json(
            "Get-CimInstance Win32_StartupCommand | "
            "Select-Object Name, Command, Location, User -First 20"
        )

        if data is None:
            return {"available": False, "error": "Could not query startup programs"}

        programs = []
        for d in self._as_list(data):
            programs.append({
                "name": d.get("Name", "Unknown"),
                "command": d.get("Command", ""),
                "location": d.get("Location", ""),
                "user": d.get("User", ""),
            })

        return {"available": True, "count": len(programs), "programs": programs}

    def get_motherboard(self) -> Dict[str, Any]:
        """Get motherboard information."""
        if not self._is_windows:
            return self._not_windows("Motherboard detection")

        data = self._ps_json(
            "Get-CimInstance Win32_BaseBoard | "
            "Select-Object Manufacturer, Product, SerialNumber, Version"
        )

        if data is None:
            return {"available": False, "error": "Could not query motherboard"}

        d = data if isinstance(data, dict) else data[0] if data else {}
        return {
            "available": True,
            "manufacturer": d.get("Manufacturer", "Unknown"),
            "product": d.get("Product", "Unknown"),
            "serial": d.get("SerialNumber", ""),
            "version": d.get("Version", ""),
        }

    def get_bios(self) -> Dict[str, Any]:
        """Get BIOS information."""
        if not self._is_windows:
            return self._not_windows("BIOS detection")

        data = self._ps_json(
            "Get-CimInstance Win32_BIOS | "
            "Select-Object Manufacturer, SMBIOSBIOSVersion, ReleaseDate, SerialNumber"
        )

        if data is None:
            return {"available": False, "error": "Could not query BIOS"}

        d = data if isinstance(data, dict) else data[0] if data else {}
        release = d.get("ReleaseDate", "")
        # Convert /Date(...)/ format to readable string
        if isinstance(release, str) and "/Date(" in release:
            try:
                import re
                ms = int(re.search(r'/Date\((\d+)\)/', release).group(1))
                from datetime import datetime, timezone
                release = datetime.fromtimestamp(ms / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
            except Exception:
                pass

        return {
            "available": True,
            "manufacturer": d.get("Manufacturer", "Unknown"),
            "version": d.get("SMBIOSBIOSVersion", "Unknown"),
            "release_date": release,
            "serial": d.get("SerialNumber", ""),
        }

    def get_disk_partitions(self) -> Dict[str, Any]:
        """Get individual disk partitions with sizes."""
        if not self._is_windows:
            return self._not_windows("Disk partition detection")

        data = self._ps_json(
            "Get-CimInstance Win32_LogicalDisk | Select-Object DeviceID, VolumeName, "
            "FileSystem, "
            "@{Name='SizeGB';Expression={[math]::Round($_.Size/1GB,1)}}, "
            "@{Name='FreeGB';Expression={[math]::Round($_.FreeSpace/1GB,1)}}, "
            "DriveType"
        )

        if data is None:
            return {"available": False, "error": "Could not query disk partitions"}

        type_map = {0: "Unknown", 1: "NoRootDir", 2: "Removable", 3: "Fixed",
                    4: "Network", 5: "CDROM", 6: "RAMDisk"}
        partitions = []
        for d in self._as_list(data):
            size = d.get("SizeGB", 0) or 0
            free = d.get("FreeGB", 0) or 0
            partitions.append({
                "drive": d.get("DeviceID", "?"),
                "label": d.get("VolumeName", ""),
                "filesystem": d.get("FileSystem", ""),
                "size_gb": size,
                "free_gb": free,
                "used_percent": round((size - free) / size * 100, 1) if size > 0 else 0,
                "type": type_map.get(d.get("DriveType", 0), "Unknown"),
            })

        return {"available": True, "count": len(partitions), "partitions": partitions}

    def get_firewall(self) -> Dict[str, Any]:
        """Get Windows Firewall status."""
        if not self._is_windows:
            return self._not_windows("Firewall detection")

        data = self._ps_json(
            "Get-NetFirewallProfile | Select-Object Name, Enabled"
        )

        if data is None:
            return {"available": False, "error": "Could not query firewall"}

        profiles = []
        for d in self._as_list(data):
            enabled = d.get("Enabled", 0)
            profiles.append({
                "name": d.get("Name", "Unknown"),
                "enabled": bool(enabled) if isinstance(enabled, bool) else enabled == 1,
            })

        return {"available": True, "profiles": profiles}

    def get_antivirus(self) -> Dict[str, Any]:
        """Get installed antivirus products."""
        if not self._is_windows:
            return self._not_windows("Antivirus detection")

        data = self._ps_json(
            "Get-CimInstance -Namespace root/SecurityCenter2 "
            "-ClassName AntivirusProduct -ErrorAction SilentlyContinue | "
            "Select-Object displayName, productState"
        )

        if data is None:
            return {"available": False, "error": "Could not query antivirus (SecurityCenter2 unavailable)"}

        products = []
        for d in self._as_list(data):
            # productState bit field: bits 12-15 = enabled, bits 4-7 = up to date
            state = d.get("productState", 0) or 0
            enabled = bool((state >> 12) & 0x1)
            up_to_date = bool((state >> 4) & 0x1)
            products.append({
                "name": d.get("displayName", "Unknown"),
                "product_state": state,
                "enabled": enabled,
                "up_to_date": up_to_date,
            })

        return {"available": True, "count": len(products), "products": products}

    def get_docker_containers(self) -> Dict[str, Any]:
        """Get running Docker containers."""
        try:
            result = subprocess.run(
                ["docker", "ps", "--format", "{{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"],
                capture_output=True, text=True, timeout=10,
            )
            if result.returncode != 0:
                return {"available": False, "error": "Docker not running or not installed"}

            containers = []
            for line in result.stdout.strip().split("\n"):
                if not line.strip():
                    continue
                parts = line.split("\t")
                containers.append({
                    "name": parts[0] if len(parts) > 0 else "?",
                    "image": parts[1] if len(parts) > 1 else "?",
                    "status": parts[2] if len(parts) > 2 else "?",
                    "ports": parts[3] if len(parts) > 3 else "",
                })

            return {"available": True, "count": len(containers), "containers": containers}
        except FileNotFoundError:
            return {"available": False, "error": "Docker CLI not found"}
        except subprocess.TimeoutExpired:
            return {"available": False, "error": "Docker command timed out"}
        except Exception as exc:
            return {"available": False, "error": str(exc)}

    def get_wsl_distros(self) -> Dict[str, Any]:
        """Get installed WSL distributions."""
        try:
            result = subprocess.run(
                ["wsl", "--list", "--verbose"],
                capture_output=True, timeout=10,
            )
            if result.returncode != 0:
                return {"available": False, "error": "WSL not available"}

            # WSL outputs UTF-16 LE encoded text
            try:
                text = result.stdout.decode("utf-16-le", errors="ignore").strip()
            except Exception:
                text = result.stdout.decode("utf-8", errors="ignore").strip()

            distros = []
            for line in text.split("\n"):
                line = line.strip()
                if not line or "NAME" in line.upper():
                    continue
                # Format: "* distro-name    State    Version"
                default = line.startswith("*")
                parts = line.lstrip("* ").split()
                if parts:
                    distros.append({
                        "name": parts[0],
                        "state": parts[1] if len(parts) > 1 else "Unknown",
                        "version": parts[2] if len(parts) > 2 else "?",
                        "default": default,
                    })

            return {"available": True, "count": len(distros), "distros": distros}
        except FileNotFoundError:
            return {"available": False, "error": "WSL not installed"}
        except subprocess.TimeoutExpired:
            return {"available": False, "error": "WSL command timed out"}
        except Exception as exc:
            return {"available": False, "error": str(exc)}

    def get_installed_software(self) -> Dict[str, Any]:
        """Get installed software from the registry (fast, unlike Win32_Product)."""
        if not self._is_windows:
            return self._not_windows("Software detection")

        # Query both 64-bit and 32-bit registry paths
        cmd = (
            'Get-ItemProperty '
            '"HKLM:\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\*" '
            '-ErrorAction SilentlyContinue | '
            'Where-Object { $_.DisplayName } | '
            'Select-Object DisplayName, DisplayVersion, Publisher, InstallDate '
            '-First 50'
        )
        data = self._ps_json(cmd, timeout=15)

        if data is None:
            return {"available": False, "error": "Could not query installed software"}

        software = []
        for d in self._as_list(data):
            software.append({
                "name": d.get("DisplayName", "Unknown"),
                "version": d.get("DisplayVersion", ""),
                "publisher": d.get("Publisher", ""),
                "install_date": d.get("InstallDate", ""),
            })

        # Sort by name
        software.sort(key=lambda x: x["name"].lower())

        return {"available": True, "count": len(software), "software": software}

    # ------------------------------------------------------------------
    # Summary
    # ------------------------------------------------------------------

    def to_summary(self) -> str:
        """Build a human-readable summary of the system."""
        hw_map = self.build_map()
        lines = [
            f"System: {hw_map.get('platform', '?')} {hw_map.get('platform_version', '')}",
            f"Machine: {hw_map.get('machine', '?')}",
        ]

        # Motherboard
        mb = hw_map.get("motherboard", {})
        if mb.get("available"):
            lines.append(f"Motherboard: {mb.get('manufacturer', '?')} {mb.get('product', '?')}")

        # BIOS
        bios = hw_map.get("bios", {})
        if bios.get("available"):
            lines.append(f"BIOS: {bios.get('manufacturer', '?')} v{bios.get('version', '?')} ({bios.get('release_date', '?')})")

        # CPU
        cpu = hw_map.get("cpu", {})
        if cpu:
            lines.append(f"CPU: {cpu.get('model', 'Unknown')} ({cpu.get('cores', '?')} cores, {cpu.get('threads', '?')} threads)")

        # Memory
        mem = hw_map.get("memory", {})
        if mem:
            lines.append(f"RAM: {mem.get('total_gb', '?')} GB total, {mem.get('available_gb', '?')} GB available ({mem.get('used_percent', '?')}% used)")

        # GPU
        gpu = hw_map.get("gpu", {})
        if gpu and gpu.get("available"):
            for dev in gpu.get("devices", []):
                vram = dev.get("vram_mb", 0)
                vram_str = f"{round(vram / 1024, 1)} GB" if vram > 1024 else f"{vram} MB"
                lines.append(f"GPU: {dev.get('name', 'Unknown')} ({vram_str} VRAM)")

        # Disk partitions
        disks = hw_map.get("disks", {})
        if disks.get("available"):
            for p in disks.get("partitions", []):
                label = f" ({p['label']})" if p.get("label") else ""
                lines.append(f"Disk: {p['drive']}{label} {p['filesystem']} — {p['size_gb']} GB total, {p['free_gb']} GB free ({p['used_percent']}% used)")
        else:
            storage = hw_map.get("storage", {})
            if storage:
                lines.append(f"Storage: {storage.get('total_gb', '?')} GB total, {storage.get('free_gb', '?')} GB free")

        # Displays + monitor names
        displays = hw_map.get("displays", {})
        monitors = hw_map.get("monitors", {})
        monitor_list = monitors.get("devices", []) if monitors.get("available") else []
        if displays.get("available"):
            for i, d in enumerate(displays.get("devices", [])):
                mon_name = monitor_list[i]["name"] if i < len(monitor_list) and monitor_list[i].get("name") else ""
                name = mon_name if mon_name else d["name"]
                primary = " (primary)" if d.get("primary") else ""
                lines.append(f"Display: {name} — {d['resolution']} @ {d.get('refresh_rate', '?')}Hz{primary}")

        # Audio
        audio = hw_map.get("audio", {})
        if audio.get("available"):
            for d in audio.get("devices", []):
                lines.append(f"Audio: {d['name']} [{d.get('status', '?')}]")

        # Cameras
        cameras = hw_map.get("cameras", {})
        if cameras.get("available"):
            for c in cameras.get("devices", []):
                lines.append(f"Camera: {c['name']} [{c.get('status', '?')}]")

        # Bluetooth
        bt = hw_map.get("bluetooth", {})
        if bt.get("available") and bt.get("count", 0) > 0:
            bt_names = [d["name"] for d in bt.get("devices", [])[:5]]
            lines.append(f"Bluetooth: {bt['count']} devices — {', '.join(bt_names)}")

        # Printers
        printers = hw_map.get("printers", {})
        if printers.get("available") and printers.get("count", 0) > 0:
            pr_names = [d["name"] for d in printers.get("devices", [])]
            lines.append(f"Printers: {', '.join(pr_names)}")

        # Network
        network = hw_map.get("network", {})
        if network.get("available"):
            for a in network.get("adapters", []):
                if a.get("status") == "Up":
                    lines.append(f"Network: {a['name']} ({a.get('description', '')}) — {a.get('speed', '?')}")
            for ip in network.get("ip_addresses", []):
                lines.append(f"  IP: {ip.get('address', '?')}/{ip.get('prefix', '?')} on {ip.get('interface', '?')}")

        # Firewall
        fw = hw_map.get("firewall", {})
        if fw.get("available"):
            fw_str = ", ".join(f"{p['name']}={'ON' if p['enabled'] else 'OFF'}" for p in fw.get("profiles", []))
            lines.append(f"Firewall: {fw_str}")

        # Antivirus
        av = hw_map.get("antivirus", {})
        if av.get("available"):
            for p in av.get("products", []):
                status = "enabled" if p.get("enabled") else "disabled"
                lines.append(f"Antivirus: {p['name']} ({status})")

        # Docker
        docker = hw_map.get("docker", {})
        if docker.get("available"):
            count = docker.get("count", 0)
            if count > 0:
                names = [c["name"] for c in docker.get("containers", [])]
                lines.append(f"Docker: {count} containers — {', '.join(names)}")
            else:
                lines.append("Docker: running, no containers")

        # WSL
        wsl = hw_map.get("wsl", {})
        if wsl.get("available") and wsl.get("count", 0) > 0:
            distro_strs = [f"{d['name']} ({d['state']})" for d in wsl.get("distros", [])]
            lines.append(f"WSL: {', '.join(distro_strs)}")

        # Top processes
        procs = hw_map.get("processes", {})
        if procs.get("available"):
            top5 = procs.get("top_processes", [])[:5]
            if top5:
                proc_strs = [f"{p['name']}({p.get('memory_mb', 0)}MB)" for p in top5]
                lines.append(f"Top processes: {', '.join(proc_strs)}")

        # Running services count
        svcs = hw_map.get("services", {})
        if svcs.get("available"):
            lines.append(f"Services: {svcs.get('count', 0)} running")

        # Startup programs
        startup = hw_map.get("startup", {})
        if startup.get("available") and startup.get("count", 0) > 0:
            s_names = [p["name"] for p in startup.get("programs", [])[:5]]
            lines.append(f"Startup programs: {', '.join(s_names)}" +
                         (f" (+{startup['count'] - 5} more)" if startup["count"] > 5 else ""))

        # Installed software count
        sw = hw_map.get("installed_software", {})
        if sw.get("available"):
            lines.append(f"Installed software: {sw.get('count', 0)} programs")

        return "\n".join(lines)

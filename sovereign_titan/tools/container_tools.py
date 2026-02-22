"""Docker and WSL management tools."""
from __future__ import annotations

import json
import subprocess
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult


class ContainerControlTool(BaseTool):
    """Manage Docker containers/images and WSL distributions."""

    name = "container_control"
    description = (
        "Manage Docker containers and WSL distributions: list/start/stop/restart/remove "
        "containers, pull/list images, run new containers, execute commands inside "
        "containers, view logs, and run commands in WSL distros."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": (
                "Action: 'docker_ps', 'docker_start', 'docker_stop', 'docker_restart', "
                "'docker_rm', 'docker_run', 'docker_pull', 'docker_logs', 'docker_exec', "
                "'docker_images', 'docker_build', 'wsl_exec', 'wsl_list'"
            ),
            "required": True,
        },
        "target": {
            "type": "string",
            "description": (
                "Target: container name/ID (docker_start/stop/restart/rm/exec/logs), "
                "image name (docker_pull/run), or WSL distro name (wsl_exec)"
            ),
            "required": False,
        },
        "command": {
            "type": "string",
            "description": (
                "Command to execute: for docker_run (full run args like '-d -p 8080:80 nginx'), "
                "docker_exec (command inside container), wsl_exec (command in WSL), "
                "docker_build (build context path)"
            ),
            "required": False,
        },
    }

    def execute(self, action: str, target: str = "", command: str = "") -> ToolResult:
        action = action.lower().strip()

        try:
            # Docker actions
            if action == "docker_ps":
                return self._docker_ps(target)
            elif action == "docker_start":
                return self._docker_simple("start", target)
            elif action == "docker_stop":
                return self._docker_simple("stop", target)
            elif action == "docker_restart":
                return self._docker_simple("restart", target)
            elif action == "docker_rm":
                return self._docker_simple("rm -f", target)
            elif action == "docker_run":
                return self._docker_run(command)
            elif action == "docker_pull":
                return self._docker_simple("pull", target)
            elif action == "docker_logs":
                return self._docker_logs(target, command)
            elif action == "docker_exec":
                return self._docker_exec(target, command)
            elif action == "docker_images":
                return self._docker_images()
            elif action == "docker_build":
                return self._docker_build(target, command)
            # WSL actions
            elif action == "wsl_exec":
                return self._wsl_exec(target, command)
            elif action == "wsl_list":
                return self._wsl_list()
            else:
                return ToolResult(
                    False, None,
                    f"Unknown action: {action}. Use: docker_ps, docker_start, docker_stop, "
                    "docker_restart, docker_rm, docker_run, docker_pull, docker_logs, "
                    "docker_exec, docker_images, docker_build, wsl_exec, wsl_list"
                )
        except FileNotFoundError as exc:
            return ToolResult(False, None, f"Command not found: {exc}")
        except subprocess.TimeoutExpired:
            return ToolResult(False, None, f"Action '{action}' timed out")
        except Exception as exc:
            return ToolResult(False, None, f"Container control error: {exc}")

    def _run(self, args, timeout=30):
        return subprocess.run(args, capture_output=True, text=True, timeout=timeout)

    # -- Docker --

    def _docker_ps(self, flags: str = "") -> ToolResult:
        cmd = ["docker", "ps"]
        if flags and "-a" in flags:
            cmd.append("-a")
        cmd.extend(["--format", "table {{.Names}}\t{{.Image}}\t{{.Status}}\t{{.Ports}}"])
        r = self._run(cmd)
        if r.returncode != 0:
            return ToolResult(False, None, f"docker ps failed: {r.stderr[:300]}")
        return ToolResult(True, r.stdout.strip() or "No containers running")

    def _docker_simple(self, subcmd: str, target: str) -> ToolResult:
        if not target:
            return ToolResult(False, None, f"No target provided for docker {subcmd}")
        parts = ["docker"] + subcmd.split() + [target]
        r = self._run(parts, timeout=60)
        if r.returncode != 0:
            return ToolResult(False, None, f"docker {subcmd} failed: {r.stderr[:300]}")
        return ToolResult(True, f"docker {subcmd} {target}: {r.stdout.strip()}")

    def _docker_run(self, command: str) -> ToolResult:
        if not command:
            return ToolResult(False, None, "No run arguments provided (e.g., '-d -p 8080:80 nginx')")
        parts = ["docker", "run"] + command.split()
        r = self._run(parts, timeout=120)
        if r.returncode != 0:
            return ToolResult(False, None, f"docker run failed: {r.stderr[:300]}")
        return ToolResult(True, f"Container started: {r.stdout.strip()[:200]}")

    def _docker_logs(self, target: str, extra: str = "") -> ToolResult:
        if not target:
            return ToolResult(False, None, "No container name/ID provided")
        cmd = ["docker", "logs", "--tail", "50", target]
        r = self._run(cmd, timeout=10)
        # docker logs writes to stderr for some containers
        output = r.stdout.strip() or r.stderr.strip()
        return ToolResult(True, output[:2000] if output else "No logs")

    def _docker_exec(self, target: str, command: str) -> ToolResult:
        if not target or not command:
            return ToolResult(False, None, "Provide both container name and command")
        parts = ["docker", "exec", target] + command.split()
        r = self._run(parts, timeout=30)
        if r.returncode != 0:
            return ToolResult(False, None, f"docker exec failed: {r.stderr[:300]}")
        return ToolResult(True, r.stdout.strip()[:2000])

    def _docker_images(self) -> ToolResult:
        r = self._run(["docker", "images", "--format",
                        "table {{.Repository}}\t{{.Tag}}\t{{.Size}}\t{{.CreatedSince}}"])
        if r.returncode != 0:
            return ToolResult(False, None, f"docker images failed: {r.stderr[:300]}")
        return ToolResult(True, r.stdout.strip() or "No images")

    def _docker_build(self, target: str, command: str) -> ToolResult:
        if not command:
            return ToolResult(False, None, "Provide build context path")
        cmd = ["docker", "build"]
        if target:
            cmd.extend(["-t", target])
        cmd.append(command)
        r = self._run(cmd, timeout=300)
        if r.returncode != 0:
            return ToolResult(False, None, f"docker build failed: {r.stderr[:500]}")
        return ToolResult(True, f"Build complete: {r.stdout[-500:]}")

    # -- WSL --

    def _wsl_exec(self, distro: str, command: str) -> ToolResult:
        if not command:
            return ToolResult(False, None, "No command provided for WSL")
        cmd = ["wsl"]
        if distro:
            cmd.extend(["-d", distro])
        cmd.extend(["--", "bash", "-c", command])
        r = self._run(cmd, timeout=30)
        output = r.stdout.strip()
        if r.returncode != 0 and r.stderr.strip():
            output += f"\nSTDERR: {r.stderr.strip()}"
        return ToolResult(r.returncode == 0, output[:2000] if output else "No output")

    def _wsl_list(self) -> ToolResult:
        try:
            r = subprocess.run(["wsl", "--list", "--verbose"],
                                capture_output=True, timeout=10)
            try:
                text = r.stdout.decode("utf-16-le", errors="ignore").strip()
            except Exception:
                text = r.stdout.decode("utf-8", errors="ignore").strip()

            if not text:
                return ToolResult(False, None, "WSL not available")
            return ToolResult(True, text)
        except FileNotFoundError:
            return ToolResult(False, None, "WSL not installed")

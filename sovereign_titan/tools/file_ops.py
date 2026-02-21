from __future__ import annotations

from pathlib import Path
from typing import Dict, Any

from sovereign_titan.tools.base import BaseTool, ToolResult


def _is_within_allowed(target: Path, allowed_dirs: list) -> bool:
    """Check that *resolved* target is under an allowed directory."""
    # Resolve BEFORE checking — defeats symlink traversal
    try:
        resolved = target.resolve(strict=False)
    except (OSError, ValueError):
        return False

    for d in allowed_dirs:
        try:
            d_resolved = d.resolve(strict=False)
            if d_resolved.exists() and resolved.is_relative_to(d_resolved):
                return True
        except (OSError, ValueError):
            continue
    return False


class FileReadTool(BaseTool):
    """Read file contents."""

    name = "file_read"
    description = "Read the contents of a file. Supports text files, JSON, CSV, etc."
    parameters = {
        "path": {"type": "string", "description": "Path to the file", "required": True},
        "encoding": {"type": "string", "description": "File encoding (default utf-8)", "required": False}
    }

    def execute(self, path: str, encoding: str = "utf-8") -> ToolResult:
        try:
            file_path = Path(path)
            allowed_dirs = [Path.cwd(), Path.home(), Path("/tmp")]

            if not _is_within_allowed(file_path, allowed_dirs):
                return ToolResult(False, None, "Access denied: Path not in allowed directories")

            resolved = file_path.resolve(strict=False)

            if not resolved.exists():
                return ToolResult(False, None, f"File not found: {path}")

            if not resolved.is_file():
                return ToolResult(False, None, f"Not a file: {path}")

            # Check file size
            if resolved.stat().st_size > 10 * 1024 * 1024:  # 10MB limit
                return ToolResult(False, None, "File too large (>10MB)")

            content = resolved.read_text(encoding=encoding)

            # Truncate if too long
            if len(content) > 50000:
                content = content[:50000] + "\n\n[Content truncated...]"

            return ToolResult(True, content, metadata={"path": str(path), "size": len(content)})
        except Exception as e:
            return ToolResult(False, None, f"Read error: {e}")


class FileWriteTool(BaseTool):
    """Write content to a file."""

    name = "file_write"
    description = "Write content to a file. Creates the file if it doesn't exist."
    parameters = {
        "path": {"type": "string", "description": "Path to the file", "required": True},
        "content": {"type": "string", "description": "Content to write", "required": True},
        "mode": {"type": "string", "description": "Write mode: 'w' (overwrite) or 'a' (append)", "required": False}
    }

    def execute(self, path: str, content: str, mode: str = "w") -> ToolResult:
        try:
            file_path = Path(path)
            allowed_dirs = [Path.cwd(), Path("/tmp"), Path.home() / "titan_outputs"]

            if not _is_within_allowed(file_path, allowed_dirs):
                return ToolResult(False, None, "Access denied: Cannot write to this location")

            resolved = file_path.resolve(strict=False)

            # Create parent directories
            resolved.parent.mkdir(parents=True, exist_ok=True)

            # Write
            if mode not in ('w', 'a'):
                mode = 'w'

            with open(resolved, mode, encoding='utf-8') as f:
                f.write(content)

            return ToolResult(True, f"Written {len(content)} bytes to {path}",
                              metadata={"path": str(path), "size": len(content), "mode": mode})
        except Exception as e:
            return ToolResult(False, None, f"Write error: {e}")

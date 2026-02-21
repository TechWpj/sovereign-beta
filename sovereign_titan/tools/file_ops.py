from __future__ import annotations

from pathlib import Path
from typing import Dict, Any

from sovereign_titan.tools.base import BaseTool, ToolResult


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

            # Security: Restrict to certain directories
            allowed_dirs = [Path.cwd(), Path.home(), Path("/tmp")]
            if not any(file_path.resolve().is_relative_to(d.resolve()) for d in allowed_dirs if d.exists()):
                return ToolResult(False, None, "Access denied: Path not in allowed directories")

            if not file_path.exists():
                return ToolResult(False, None, f"File not found: {path}")

            if not file_path.is_file():
                return ToolResult(False, None, f"Not a file: {path}")

            # Check file size
            if file_path.stat().st_size > 10 * 1024 * 1024:  # 10MB limit
                return ToolResult(False, None, "File too large (>10MB)")

            content = file_path.read_text(encoding=encoding)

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

            # Security: Only allow writing to certain directories
            allowed_dirs = [Path.cwd(), Path("/tmp"), Path.home() / "titan_outputs"]
            if not any(file_path.resolve().parent.is_relative_to(d.resolve()) for d in allowed_dirs if d.exists()):
                return ToolResult(False, None, "Access denied: Cannot write to this location")

            # Create parent directories
            file_path.parent.mkdir(parents=True, exist_ok=True)

            # Write
            if mode not in ['w', 'a']:
                mode = 'w'

            with open(file_path, mode, encoding='utf-8') as f:
                f.write(content)

            return ToolResult(True, f"Written {len(content)} bytes to {path}",
                            metadata={"path": str(path), "size": len(content), "mode": mode})
        except Exception as e:
            return ToolResult(False, None, f"Write error: {e}")

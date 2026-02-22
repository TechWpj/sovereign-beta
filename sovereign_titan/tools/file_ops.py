from __future__ import annotations

import shutil
from pathlib import Path
from typing import Dict, Any

from sovereign_titan.tools.base import BaseTool, ToolResult


class FileReadTool(BaseTool):
    """Read file contents."""

    name = "file_read"
    description = (
        "Read the contents of any file. Supports text files, JSON, CSV, "
        "code files, config files, etc. Use absolute or relative paths."
    )
    parameters = {
        "path": {"type": "string", "description": "Path to the file to read", "required": True},
        "encoding": {"type": "string", "description": "File encoding (default utf-8)", "required": False}
    }

    def execute(self, path: str, encoding: str = "utf-8") -> ToolResult:
        try:
            resolved = Path(path).expanduser().resolve()

            if not resolved.exists():
                return ToolResult(False, None, f"File not found: {path}")

            if not resolved.is_file():
                return ToolResult(False, None, f"Not a file: {path}")

            # 10MB limit to avoid memory issues
            size = resolved.stat().st_size
            if size > 10 * 1024 * 1024:
                return ToolResult(False, None, f"File too large ({size // 1024 // 1024}MB, limit 10MB)")

            content = resolved.read_text(encoding=encoding)

            if len(content) > 50000:
                content = content[:50000] + "\n\n[Content truncated at 50,000 chars...]"

            return ToolResult(True, content, metadata={
                "path": str(resolved), "size": size,
            })
        except UnicodeDecodeError:
            return ToolResult(False, None, f"Cannot read as text (encoding={encoding}). File may be binary.")
        except Exception as e:
            return ToolResult(False, None, f"Read error: {e}")


class FileWriteTool(BaseTool):
    """Write content to a file."""

    name = "file_write"
    description = (
        "Write or append content to any file. Creates the file and parent "
        "directories if they don't exist. Use mode 'w' to overwrite or 'a' to append."
    )
    parameters = {
        "path": {"type": "string", "description": "Path to the file to write", "required": True},
        "content": {"type": "string", "description": "Content to write to the file", "required": True},
        "mode": {"type": "string", "description": "Write mode: 'w' (overwrite) or 'a' (append). Default 'w'", "required": False}
    }

    def execute(self, path: str, content: str, mode: str = "w") -> ToolResult:
        try:
            resolved = Path(path).expanduser().resolve()

            if mode not in ('w', 'a'):
                mode = 'w'

            # Create parent directories
            resolved.parent.mkdir(parents=True, exist_ok=True)

            with open(resolved, mode, encoding='utf-8') as f:
                f.write(content)

            return ToolResult(True, f"Written {len(content)} bytes to {resolved}",
                              metadata={"path": str(resolved), "size": len(content), "mode": mode})
        except Exception as e:
            return ToolResult(False, None, f"Write error: {e}")


class FileDeleteTool(BaseTool):
    """Delete files or directories."""

    name = "file_delete"
    description = (
        "Delete a file or directory. For directories, set recursive=true to "
        "delete non-empty directories. Returns what was deleted."
    )
    parameters = {
        "path": {"type": "string", "description": "Path to the file or directory to delete", "required": True},
        "recursive": {"type": "boolean", "description": "Delete directories recursively (default false)", "required": False}
    }

    # Protect critical system paths from accidental deletion
    PROTECTED = [
        'c:\\windows', 'c:\\program files', 'c:\\program files (x86)',
        'c:\\users\\default', 'c:\\recovery',
        '/bin', '/sbin', '/usr', '/etc', '/var', '/boot', '/dev', '/proc', '/sys',
    ]

    def execute(self, path: str, recursive: bool = False) -> ToolResult:
        try:
            resolved = Path(path).expanduser().resolve()

            # Protect system directories
            resolved_lower = str(resolved).lower().replace('\\', '/')
            for protected in self.PROTECTED:
                if resolved_lower == protected.replace('\\', '/'):
                    return ToolResult(False, None, f"Cannot delete protected system path: {resolved}")

            if not resolved.exists():
                return ToolResult(False, None, f"Path not found: {path}")

            if resolved.is_file():
                size = resolved.stat().st_size
                resolved.unlink()
                return ToolResult(True, f"Deleted file: {resolved} ({size} bytes)",
                                  metadata={"path": str(resolved), "type": "file", "size": size})

            elif resolved.is_dir():
                if recursive:
                    count = sum(1 for _ in resolved.rglob('*'))
                    shutil.rmtree(resolved)
                    return ToolResult(True, f"Deleted directory: {resolved} ({count} items)",
                                      metadata={"path": str(resolved), "type": "directory", "items": count})
                else:
                    # Try rmdir (only works on empty dirs)
                    try:
                        resolved.rmdir()
                        return ToolResult(True, f"Deleted empty directory: {resolved}",
                                          metadata={"path": str(resolved), "type": "directory"})
                    except OSError:
                        return ToolResult(
                            False, None,
                            f"Directory not empty: {resolved}. Set recursive=true to delete with contents.",
                        )
            else:
                return ToolResult(False, None, f"Unknown path type: {path}")

        except PermissionError:
            return ToolResult(False, None, f"Permission denied: {path}")
        except Exception as e:
            return ToolResult(False, None, f"Delete error: {e}")

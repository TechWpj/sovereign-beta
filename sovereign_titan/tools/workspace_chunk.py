"""workspace_flush_chunk — Append content chunks to workspace files.

Enforces strict professional naming schemas and manages VRAM by writing
chunks to disk rather than accumulating in the LLM context window.

Naming conventions:
  - Code files:     [Domain]_[Function]_[Version].ext   (e.g. auth_middleware_v2.py)
  - Documents:      [Project]_[Type]_[Date].ext         (e.g. Q3_Audit_2026-03-09.docx)
  - Data files:     [Dataset]_[Descriptor]_[Version].ext

Rejects generic names like test.py, untitled.txt, etc.
"""
from __future__ import annotations

import logging
import os
import re
from typing import Any, Dict

from sovereign_titan.tools.base import BaseTool, ToolResult
from sovereign_titan import settings

logger = logging.getLogger("WorkspaceChunkTool")

# Naming patterns — at least two segments separated by underscore, plus extension
_VALID_NAME_RE = re.compile(
    r'^[A-Za-z0-9][\w-]*_[\w-]+(?:_[\w.-]+)*\.[a-zA-Z0-9]{1,10}$'
)

# Rejected generic names
_REJECTED_NAMES = frozenset({
    "test.py", "test.txt", "temp.py", "temp.txt", "untitled.txt",
    "untitled.py", "output.txt", "data.txt", "file.txt", "new_file.py",
    "script.py", "main.py", "index.js", "app.py", "run.py",
})


def _validate_filename(filename: str) -> str | None:
    """Validate filename against naming conventions.

    Returns None if valid, or an error message if invalid.
    """
    basename = os.path.basename(filename)

    if basename.lower() in _REJECTED_NAMES:
        return (
            f"Rejected generic filename '{basename}'. "
            f"Use professional naming: [Domain]_[Function]_[Version].ext "
            f"(e.g. auth_middleware_v2.py) or [Project]_[Type]_[Date].ext "
            f"(e.g. Q3_Audit_2026-03-09.docx)"
        )

    if not _VALID_NAME_RE.match(basename):
        return (
            f"Filename '{basename}' does not match naming schema. "
            f"Required: [Segment]_[Segment].[ext] with at least 2 segments. "
            f"Examples: data_pipeline_v3.py, sales_report_2026-03.docx"
        )

    return None


class WorkspaceFlushChunkTool(BaseTool):
    """Append a content chunk to a workspace file on disk.

    Designed for long document/code generation — writes incrementally
    to prevent VRAM exhaustion from accumulating large outputs in context.
    """

    name = "workspace_flush_chunk"
    description = (
        "Append a chunk of content (code, text, data) to a file in the workspace. "
        "Use for long outputs to avoid VRAM exhaustion. "
        "Enforces strict naming: Code=[Domain]_[Function]_[Version].ext, "
        "Docs=[Project]_[Type]_[Date].ext. "
        "Rejects generic names (test.py, untitled.txt)."
    )
    parameters = {
        "filename": {
            "type": "string",
            "description": (
                "Target filename with professional naming. "
                "Code: [Domain]_[Function]_[Version].ext (e.g. auth_middleware_v2.py). "
                "Docs: [Project]_[Type]_[Date].ext (e.g. Q3_Audit_2026-03-09.docx)."
            ),
            "required": True,
        },
        "chunk": {
            "type": "string",
            "description": "The content chunk to append to the file.",
            "required": True,
        },
        "workspace": {
            "type": "string",
            "description": (
                "Subdirectory within the workspace root. "
                "Defaults to 'output'. Examples: 'code', 'docs', 'reports'."
            ),
            "required": False,
        },
    }

    def execute(self, **kwargs) -> ToolResult:
        kwargs = self._sanitize_kwargs(kwargs)
        filename = kwargs.get("filename", "")
        chunk = kwargs.get("chunk", "")
        workspace = kwargs.get("workspace", "output")

        if not filename:
            return ToolResult(
                success=False, output="",
                error="Missing required parameter: filename",
            )
        if not chunk:
            return ToolResult(
                success=False, output="",
                error="Missing required parameter: chunk",
            )

        # Validate naming convention
        name_error = _validate_filename(filename)
        if name_error:
            return ToolResult(success=False, output="", error=name_error)

        # Build full path
        workspace_root = getattr(settings, "TITAN_WORKSPACE_ROOT", "./workspace")
        target_dir = os.path.join(workspace_root, workspace)
        os.makedirs(target_dir, exist_ok=True)

        filepath = os.path.join(target_dir, filename)

        # Security: prevent path traversal
        real_target = os.path.realpath(target_dir)
        real_file = os.path.realpath(filepath)
        if not real_file.startswith(real_target):
            return ToolResult(
                success=False, output="",
                error="Path traversal detected — filename must stay within workspace.",
            )

        try:
            # Append chunk to file
            existed = os.path.exists(filepath)
            with open(filepath, "a", encoding="utf-8") as f:
                f.write(chunk)

            file_size = os.path.getsize(filepath)
            chunk_len = len(chunk)

            action = "Appended to" if existed else "Created"
            result_msg = (
                f"{action} {filepath} — "
                f"chunk: {chunk_len} chars, "
                f"total file: {file_size} bytes"
            )

            logger.info(result_msg)
            return ToolResult(
                success=True,
                output=result_msg,
                metadata={
                    "filepath": filepath,
                    "chunk_size": chunk_len,
                    "file_size": file_size,
                    "action": action.lower().replace(" ", "_"),
                },
            )

        except Exception as exc:
            return ToolResult(
                success=False, output="",
                error=f"Failed to write chunk: {exc}",
            )


class WorkspacePatchTool(BaseTool):
    """Read and patch a workspace file — used by Doc Check for drift correction."""

    name = "workspace_patch"
    description = (
        "Read a workspace file and apply a targeted patch (find-and-replace). "
        "Used by the Doc Check system to correct drift in long documents."
    )
    parameters = {
        "filename": {
            "type": "string",
            "description": "The workspace file to patch.",
            "required": True,
        },
        "find": {
            "type": "string",
            "description": "The text to find in the file.",
            "required": True,
        },
        "replace": {
            "type": "string",
            "description": "The replacement text.",
            "required": True,
        },
        "workspace": {
            "type": "string",
            "description": "Subdirectory within workspace root. Defaults to 'output'.",
            "required": False,
        },
    }

    def execute(self, **kwargs) -> ToolResult:
        kwargs = self._sanitize_kwargs(kwargs)
        filename = kwargs.get("filename", "")
        find_text = kwargs.get("find", "")
        replace_text = kwargs.get("replace", "")
        workspace = kwargs.get("workspace", "output")

        if not filename or not find_text:
            return ToolResult(
                success=False, output="",
                error="Missing required parameters: filename and find",
            )

        workspace_root = getattr(settings, "TITAN_WORKSPACE_ROOT", "./workspace")
        filepath = os.path.join(workspace_root, workspace, filename)

        if not os.path.exists(filepath):
            return ToolResult(
                success=False, output="",
                error=f"File not found: {filepath}",
            )

        try:
            with open(filepath, "r", encoding="utf-8") as f:
                content = f.read()

            if find_text not in content:
                return ToolResult(
                    success=False, output="",
                    error=f"Text not found in {filename}. File has {len(content)} chars.",
                )

            count = content.count(find_text)
            content = content.replace(find_text, replace_text)

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(content)

            return ToolResult(
                success=True,
                output=f"Patched {count} occurrence(s) in {filename}.",
                metadata={"filepath": filepath, "replacements": count},
            )

        except Exception as exc:
            return ToolResult(
                success=False, output="",
                error=f"Patch failed: {exc}",
            )

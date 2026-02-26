"""Pydantic parameter schemas for all tools.

Every tool call must pass through typed validation before execution.
The LLM cannot execute a tool — it submits an "Intent Request" that
must pass programmatic checks.
"""
from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional, Union

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Tool Parameter Models
# ---------------------------------------------------------------------------

class SystemControlParams(BaseModel):
    """Parameters for system_control tool."""
    action: Literal[
        "start_program", "kill_process", "start_service",
        "stop_service", "restart_service",
    ]
    target: str = Field(..., min_length=1, max_length=500)
    params: Optional[str] = None

    class Config:
        extra = "forbid"


class WebSearchParams(BaseModel):
    """Parameters for web_search tool."""
    query: str = Field(..., min_length=1, max_length=500)
    max_results: int = Field(default=5, ge=1, le=20)

    class Config:
        extra = "forbid"


class WebFetchParams(BaseModel):
    """Parameters for web_fetch tool."""
    url: str = Field(..., min_length=1, max_length=2000)
    extract_text: bool = Field(default=True)

    class Config:
        extra = "forbid"

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError("URL must start with http:// or https://")
        return v


class CodeExecuteParams(BaseModel):
    """Parameters for code_execute tool."""
    code: str = Field(..., min_length=1, max_length=50000)
    language: str = Field(default="python")

    class Config:
        extra = "forbid"


class CalculatorParams(BaseModel):
    """Parameters for calculator tool."""
    expression: str = Field(..., min_length=1, max_length=1000)

    class Config:
        extra = "forbid"


class FileReadParams(BaseModel):
    """Parameters for file_read tool."""
    path: str = Field(..., min_length=1, max_length=1000)

    class Config:
        extra = "forbid"


class FileWriteParams(BaseModel):
    """Parameters for file_write tool."""
    path: str = Field(..., min_length=1, max_length=1000)
    content: str = Field(...)

    class Config:
        extra = "forbid"


class FileDeleteParams(BaseModel):
    """Parameters for file_delete tool."""
    path: str = Field(..., min_length=1, max_length=1000)

    class Config:
        extra = "forbid"


class ShellParams(BaseModel):
    """Parameters for shell tool."""
    command: str = Field(..., min_length=1, max_length=5000)

    class Config:
        extra = "forbid"


class RAGQueryParams(BaseModel):
    """Parameters for rag_query tool."""
    query: str = Field(..., min_length=1, max_length=1000)
    collection: str = Field(default="default")
    n_results: int = Field(default=5, ge=1, le=50)

    class Config:
        extra = "forbid"


class SystemMapParams(BaseModel):
    """Parameters for system_map tool."""
    query_type: str = Field(default="general")

    class Config:
        extra = "forbid"


class ScreenCaptureParams(BaseModel):
    """Parameters for screen_capture tool."""
    region: Optional[str] = None

    class Config:
        extra = "forbid"


class AudioControlParams(BaseModel):
    """Parameters for audio_control tool."""
    action: str = Field(..., min_length=1)
    text: Optional[str] = None
    value: Optional[str] = None

    class Config:
        extra = "forbid"


class ContainerControlParams(BaseModel):
    """Parameters for container_control tool."""
    action: str = Field(..., min_length=1)
    container: Optional[str] = None
    image: Optional[str] = None

    class Config:
        extra = "forbid"


class SoftwareControlParams(BaseModel):
    """Parameters for software_control tool."""
    action: Literal["install", "uninstall", "update", "list"]
    package: str = Field(default="")

    class Config:
        extra = "forbid"


class ScreenInteractParams(BaseModel):
    """Parameters for screen_interact tool."""
    action: Literal[
        "look", "click", "type", "scroll", "drag",
        "double_click", "right_click", "hotkey",
        "find_text", "wait",
    ]
    x: Optional[int] = Field(default=None, ge=0, le=3840)
    y: Optional[int] = Field(default=None, ge=0, le=2160)
    text: Optional[str] = None
    key: Optional[str] = None
    direction: Optional[str] = None
    amount: Optional[int] = None

    class Config:
        extra = "forbid"


class BrowserInteractParams(BaseModel):
    """Parameters for browser_interact tool."""
    action: str = Field(..., min_length=1)
    url: Optional[str] = None
    selector: Optional[str] = None
    text: Optional[str] = None
    value: Optional[str] = None

    class Config:
        extra = "forbid"


class WindowControlParams(BaseModel):
    """Parameters for window_control tool."""
    action: Literal[
        "list", "focus", "minimize", "maximize",
        "close", "resize", "move",
    ]
    target: Optional[str] = None
    width: Optional[int] = None
    height: Optional[int] = None
    x: Optional[int] = None
    y: Optional[int] = None

    class Config:
        extra = "forbid"


class ClipboardParams(BaseModel):
    """Parameters for clipboard tool."""
    action: Literal["read", "write"]
    text: Optional[str] = None

    class Config:
        extra = "forbid"


class ClockParams(BaseModel):
    """Parameters for clock tool."""

    class Config:
        extra = "forbid"


# ---------------------------------------------------------------------------
# Registry mapping: tool_name -> schema class
# ---------------------------------------------------------------------------

TOOL_SCHEMAS: Dict[str, type] = {
    "system_control": SystemControlParams,
    "web_search": WebSearchParams,
    "web_fetch": WebFetchParams,
    "code_execute": CodeExecuteParams,
    "calculator": CalculatorParams,
    "file_read": FileReadParams,
    "file_write": FileWriteParams,
    "file_delete": FileDeleteParams,
    "shell": ShellParams,
    "rag_query": RAGQueryParams,
    "system_map": SystemMapParams,
    "screen_capture": ScreenCaptureParams,
    "audio_control": AudioControlParams,
    "container_control": ContainerControlParams,
    "software_control": SoftwareControlParams,
    "screen_interact": ScreenInteractParams,
    "browser_interact": BrowserInteractParams,
    "window_control": WindowControlParams,
    "clipboard": ClipboardParams,
    "clock": ClockParams,
    "memory_search": RAGQueryParams,
}


def validate_tool_params(tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Validate tool parameters against its Pydantic schema.

    Returns the validated (and coerced) parameters as a dict.
    Raises ``ValidationError`` if validation fails.
    Returns params unchanged if no schema exists for the tool.
    """
    schema_cls = TOOL_SCHEMAS.get(tool_name)
    if schema_cls is None:
        return params
    validated = schema_cls(**params)
    return validated.model_dump(exclude_none=True)

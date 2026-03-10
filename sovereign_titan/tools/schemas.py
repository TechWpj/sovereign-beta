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
        "start_program", "kill_process",
        "start_service", "stop_service", "restart_service",
        "set_resolution",
        "connect_wifi", "disconnect_wifi",
        "enable_adapter", "disable_adapter",
        "connect_bluetooth", "disconnect_bluetooth",
        "print_file",
        "add_firewall_rule", "remove_firewall_rule",
        "lock", "sleep", "shutdown", "restart_computer",
    ]
    target: str = Field(default="", max_length=500)
    params: Optional[str] = None

    class Config:
        extra = "forbid"


class WebSearchParams(BaseModel):
    """Parameters for web_search tool."""
    query: str = Field(..., min_length=1, max_length=500)
    max_results: int = Field(default=5, ge=1, le=20)

    class Config:
        extra = "forbid"

    @field_validator("max_results", mode="before")
    @classmethod
    def coerce_max_results(cls, v):
        """Model sometimes sends string like '3' instead of int."""
        if isinstance(v, str):
            try:
                return int(v)
            except ValueError:
                return 5
        return v


class WebFetchParams(BaseModel):
    """Parameters for web_fetch tool."""
    url: str = Field(..., min_length=1, max_length=2000)
    extract_text: bool = Field(default=True)

    class Config:
        extra = "forbid"

    @field_validator("extract_text", mode="before")
    @classmethod
    def coerce_extract_text(cls, v):
        """Model often sends strings like 'text/html' instead of bool."""
        if isinstance(v, str):
            return v.lower() in ("true", "1", "yes")
        return v

    @field_validator("url")
    @classmethod
    def validate_url(cls, v: str) -> str:
        if not v.startswith(("http://", "https://")):
            raise ValueError(
                f"URL must start with http:// or https://. Got: '{v[:80]}'. "
                "Do NOT pass article titles, search result text, or descriptions as URLs. "
                "Use web_search first to find real URLs, then pass the actual URL "
                "(starting with https://) to web_fetch."
            )
        # Reject URLs that contain spaces (likely article titles with http prepended)
        if " " in v.strip():
            raise ValueError(
                f"URL contains spaces — this is not a valid URL: '{v[:80]}'. "
                "Copy the exact URL from web_search results (no spaces allowed)."
            )
        return v


class CodeExecuteParams(BaseModel):
    """Parameters for code_execute tool."""
    code: str = Field(..., min_length=1, max_length=50000)
    language: str = Field(default="python")
    timeout: int = Field(default=30, ge=1, le=300)

    class Config:
        extra = "forbid"

    @field_validator("code", mode="before")
    @classmethod
    def coerce_code(cls, v):
        """Model sometimes sends code as a list of lines instead of a string."""
        if isinstance(v, list):
            return "\n".join(str(line) for line in v)
        return v


class CalculatorParams(BaseModel):
    """Parameters for calculator tool."""
    expression: str = Field(..., min_length=1, max_length=1000)

    class Config:
        extra = "forbid"


class FileReadParams(BaseModel):
    """Parameters for file_read tool."""
    path: str = Field(..., min_length=1, max_length=1000)
    encoding: str = Field(default="utf-8", max_length=50)

    class Config:
        extra = "forbid"


class FileWriteParams(BaseModel):
    """Parameters for file_write tool."""
    path: str = Field(..., min_length=1, max_length=1000)
    content: str = Field(...)
    mode: Literal["w", "a"] = Field(default="w")

    class Config:
        extra = "forbid"


class FileDeleteParams(BaseModel):
    """Parameters for file_delete tool."""
    path: str = Field(..., min_length=1, max_length=1000)
    recursive: bool = Field(default=False)

    class Config:
        extra = "forbid"


class ShellParams(BaseModel):
    """Parameters for shell tool.

    command defaults to empty string so that when the model calls shell
    with no params, validation passes and execute() returns a clear error
    message rather than a cryptic Pydantic traceback.
    """
    command: str = Field(default="", max_length=5000)
    timeout: int = Field(default=60, ge=1, le=600)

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
    value: Optional[str] = None

    class Config:
        extra = "forbid"


class ContainerControlParams(BaseModel):
    """Parameters for container_control tool."""
    action: str = Field(..., min_length=1)
    target: Optional[str] = None
    command: Optional[str] = None

    class Config:
        extra = "forbid"


class SoftwareControlParams(BaseModel):
    """Parameters for software_control tool."""
    action: Literal[
        "search", "install", "uninstall", "list",
        "upgrade", "upgrade_all", "show",
    ]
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
    x2: Optional[int] = Field(default=None, ge=0, le=3840)
    y2: Optional[int] = Field(default=None, ge=0, le=2160)
    text: Optional[str] = None
    keys: Optional[str] = None
    clicks: Optional[int] = None
    seconds: Optional[float] = Field(default=None, ge=0, le=10)

    class Config:
        extra = "forbid"


class BrowserInteractParams(BaseModel):
    """Parameters for browser_interact tool."""
    action: str = Field(..., min_length=1)
    url: Optional[str] = None
    selector: Optional[str] = None
    text: Optional[str] = None
    value: Optional[str] = None
    key: Optional[str] = None
    script: Optional[str] = None
    timeout: Optional[int] = Field(default=None, ge=1, le=60000)

    class Config:
        extra = "forbid"


class WindowControlParams(BaseModel):
    """Parameters for window_control tool."""
    action: Literal[
        "list", "focus", "minimize", "maximize",
        "close", "snap_left", "snap_right",
    ]
    title: Optional[str] = None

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


class ExternalAIParams(BaseModel):
    """Parameters for external_ai tool."""
    provider: Literal["gemini", "claude", "chatgpt"]
    prompt: str = Field(..., min_length=1, max_length=50000)
    model: Optional[str] = None
    max_tokens: int = Field(default=1024, ge=1, le=16384)
    image_prompt: Optional[str] = Field(default=None, max_length=2000)

    class Config:
        extra = "forbid"


class DocumentCreateParams(BaseModel):
    """Parameters for document_create tool."""
    action: Literal["word", "docx", "excel", "xlsx", "pdf"]
    path: str = Field(default="", max_length=500)
    title: str = Field(default="", max_length=500)
    content: str = Field(..., min_length=1, max_length=100000)

    class Config:
        extra = "forbid"


class UserCredentialsParams(BaseModel):
    """Parameters for user_credentials tool."""
    action: Literal["get_credentials", "get_profile_field"]
    site: str = Field(default="", max_length=500)
    field: str = Field(default="", max_length=100)

    class Config:
        extra = "forbid"


class ClaudeCodeParams(BaseModel):
    """Parameters for claude_code tool."""
    prompt: str = Field(..., min_length=1, max_length=100000)
    working_dir: str = Field(default="", max_length=1000)
    model: Literal["sonnet", "opus", "haiku"] = Field(default="sonnet")
    max_budget: float = Field(default=5.00, ge=0.01, le=25.0)
    allowed_tools: str = Field(default="", max_length=500)
    mode: Literal["direct", "propose"] = Field(default="propose")
    trigger: Literal["user", "autonomous"] = Field(default="user")

    class Config:
        extra = "forbid"


class AcademicSearchParams(BaseModel):
    """Parameters for academic_search tool."""
    query: str = Field(..., min_length=1, max_length=500)
    max_results: int = Field(default=3, ge=1, le=10)
    domain: str = Field(default="", max_length=50)

    class Config:
        extra = "forbid"

    @field_validator("max_results", mode="before")
    @classmethod
    def coerce_max_results(cls, v):
        if isinstance(v, str):
            try:
                return int(v)
            except ValueError:
                return 3
        return v


class NetworkMonitorParams(BaseModel):
    """Parameters for network_monitor tool."""
    action: Literal[
        "snapshot", "connections", "bandwidth",
        "process_connections", "geolookup", "summary",
    ]
    target: str = Field(default="", max_length=500)
    filter_status: str = Field(default="", max_length=50)
    filter_protocol: str = Field(default="", max_length=50)

    class Config:
        extra = "forbid"


class EncryptedTrafficParams(BaseModel):
    """Parameters for encrypted_traffic tool."""
    action: Literal["analyze", "cert_check", "process_ratio", "summary"]
    target: str = Field(default="", max_length=500)
    port: int = Field(default=443, ge=1, le=65535)

    class Config:
        extra = "forbid"

    @field_validator("port", mode="before")
    @classmethod
    def coerce_port(cls, v):
        if isinstance(v, str):
            try:
                return int(v)
            except ValueError:
                return 443
        return v


class DNSIntelParams(BaseModel):
    """Parameters for dns_intel tool."""
    action: Literal["analyze", "cache", "check_domain", "domain_age", "summary"]
    target: str = Field(default="", max_length=500)

    class Config:
        extra = "forbid"


class PortScannerParams(BaseModel):
    """Parameters for port_scanner tool."""
    action: Literal["local_scan", "remote_scan", "save_baseline", "compare"]
    target: str = Field(default="", max_length=500)
    ports: str = Field(default="", max_length=500)

    class Config:
        extra = "forbid"


class IDSParams(BaseModel):
    """Parameters for ids_scan tool."""
    action: Literal[
        "analyze", "alerts", "rules",
        "enable_rule", "disable_rule", "summary",
    ]
    target: str = Field(default="", max_length=200)

    class Config:
        extra = "forbid"


class LedgerReadParams(BaseModel):
    """Parameters for ledger_read tool."""
    heading: str = Field(default="", max_length=200)

    class Config:
        extra = "forbid"


class QuantumStateParams(BaseModel):
    """Parameters for quantum_state tool."""
    action: Literal[
        "summary", "dominant", "measure", "excite",
        "coherence", "entanglement_graph",
    ]
    concept_id: Optional[int] = Field(default=None, ge=0, le=26)
    energy: Optional[float] = Field(default=None, ge=-1.0, le=1.0)

    class Config:
        extra = "forbid"

    @field_validator("concept_id", mode="before")
    @classmethod
    def coerce_concept_id(cls, v):
        if isinstance(v, str):
            try:
                return int(v)
            except ValueError:
                return None
        return v

    @field_validator("energy", mode="before")
    @classmethod
    def coerce_energy(cls, v):
        if isinstance(v, str):
            try:
                return float(v)
            except ValueError:
                return None
        return v


class LedgerWriteParams(BaseModel):
    """Parameters for ledger_write tool.

    ``content`` allows empty strings at the schema level — the tool itself
    returns a helpful error so the model can retry rather than hitting a
    cryptic Pydantic validation crash.
    """
    heading: str = Field(..., min_length=1, max_length=200)
    content: str = Field(default="", max_length=10000)

    class Config:
        extra = "forbid"


class WorkspaceFlushChunkParams(BaseModel):
    """Parameters for workspace_flush_chunk tool."""
    filename: str = Field(
        ..., min_length=3, max_length=200,
        description=(
            "Target filename with professional naming. "
            "Code: [Domain]_[Function]_[Version].ext. "
            "Docs: [Project]_[Type]_[Date].ext."
        ),
    )
    chunk: str = Field(
        ..., min_length=1, max_length=50000,
        description="The content chunk to append to the file.",
    )
    workspace: str = Field(
        default="output", max_length=100,
        description="Subdirectory within workspace root.",
    )

    class Config:
        extra = "forbid"


class WorkspacePatchParams(BaseModel):
    """Parameters for workspace_patch tool."""
    filename: str = Field(..., min_length=3, max_length=200)
    find: str = Field(..., min_length=1, max_length=10000)
    replace: str = Field(default="", max_length=10000)
    workspace: str = Field(default="output", max_length=100)

    class Config:
        extra = "forbid"


class AdvancedResearchParams(BaseModel):
    """Parameters for advanced_research tool."""
    url: str = Field(..., min_length=1, max_length=2000)
    action: str = Field(default="extract_article", max_length=50)

    class Config:
        extra = "forbid"


class ProDocumentParams(BaseModel):
    """Parameters for pro_document tool."""
    content: str = Field(..., min_length=1, max_length=100000)
    output_path: str = Field(..., min_length=1, max_length=500)
    title: str = Field(default="", max_length=200)

    class Config:
        extra = "forbid"


class MediaProcessingParams(BaseModel):
    """Parameters for media_processing tool."""
    url: str = Field(..., min_length=1, max_length=2000)
    action: str = Field(default="download_audio", max_length=50)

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
    "external_ai": ExternalAIParams,
    "document_create": DocumentCreateParams,
    "user_credentials": UserCredentialsParams,
    "claude_code": ClaudeCodeParams,
    "ledger_read": LedgerReadParams,
    "ledger_write": LedgerWriteParams,
    "academic_search": AcademicSearchParams,
    "network_monitor": NetworkMonitorParams,
    "encrypted_traffic": EncryptedTrafficParams,
    "dns_intel": DNSIntelParams,
    "port_scanner": PortScannerParams,
    "ids_scan": IDSParams,
    "quantum_state": QuantumStateParams,
    "workspace_flush_chunk": WorkspaceFlushChunkParams,
    "workspace_patch": WorkspacePatchParams,
    "advanced_research": AdvancedResearchParams,
    "pro_document": ProDocumentParams,
    "media_processing": MediaProcessingParams,
}


# ---------------------------------------------------------------------------
# Parameter name aliases — coerce common model mistakes before validation
# ---------------------------------------------------------------------------

PARAM_ALIASES: Dict[str, Dict[str, str]] = {
    "ledger_write": {
        "param1": "heading",
        "param2": "content",
        "title": "heading",
        "text": "content",
        "body": "content",
        "data": "content",
    },
    "ledger_read": {
        "param1": "heading",
        "title": "heading",
        "section": "heading",
        "name": "heading",
    },
    "web_fetch": {
        "query": "url",
        "search_query": "url",
        "link": "url",
        "href": "url",
        "source": "url",
    },
    "document_create": {
        "format": "action",
        "type": "action",
        "document_type": "action",
        "doc_type": "action",
    },
    "audio_control": {
        "text": "value",
        "message": "value",
    },
}


def validate_tool_params(tool_name: str, params: Dict[str, Any]) -> Dict[str, Any]:
    """Validate tool parameters against its Pydantic schema.

    Returns the validated (and coerced) parameters as a dict.
    Raises ``ValidationError`` if validation fails.
    Returns params unchanged if no schema exists for the tool.

    Parameter name aliases are applied first (e.g. ``param1`` → ``heading``
    for ledger_write) so that common model mistakes are auto-corrected.
    Extra parameters not defined in the schema are then silently stripped
    so that small-model hallucinations don't cause hard failures.
    """
    schema_cls = TOOL_SCHEMAS.get(tool_name)
    if schema_cls is None:
        return params

    # Phase 1: Apply parameter name aliases for this tool
    aliases = PARAM_ALIASES.get(tool_name)
    if aliases:
        coerced: Dict[str, Any] = {}
        for k, v in params.items():
            canonical = aliases.get(k)
            if canonical and canonical not in params and canonical not in coerced:
                # Alias hit — rename to the canonical field name
                coerced[canonical] = v
            else:
                coerced[k] = v
        if coerced != params:
            import logging
            logging.getLogger("ToolSchemas").debug(
                "Coerced param names for %s: %s → %s",
                tool_name,
                set(params.keys()),
                set(coerced.keys()),
            )
        params = coerced

    # Phase 2: Strip unknown keys before validation — the model frequently
    # hallucinates extra params like "_id", "_type", "id", etc.
    known_fields = set(schema_cls.model_fields.keys())
    cleaned = {k: v for k, v in params.items() if k in known_fields}
    if len(cleaned) < len(params):
        import logging
        stripped = set(params.keys()) - known_fields
        logging.getLogger("ToolSchemas").debug(
            "Stripped unknown params from %s: %s", tool_name, stripped,
        )

    validated = schema_cls(**cleaned)
    return validated.model_dump(exclude_none=True)

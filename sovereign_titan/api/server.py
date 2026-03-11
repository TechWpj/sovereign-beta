from __future__ import annotations

import asyncio
import hmac
import json
import logging
import os
import re
import secrets
import time
import uuid
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sovereign_titan import settings
from sovereign_titan.cognitive.model_lock import model_lock
from sovereign_titan.cognitive.gpu_scheduler import gpu_scheduler, P0_CRITICAL

# FastAPI (optional)
try:
    from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import JSONResponse, StreamingResponse
    from pydantic import BaseModel, Field
    import uvicorn
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False
    FastAPI = None  # type: ignore[assignment,misc]
    uvicorn = None  # type: ignore[assignment]

from pathlib import Path

from sovereign_titan.tools.registry import ToolRegistry
from sovereign_titan.tools.rag_tool import RAGQueryTool
from sovereign_titan.memory.vector_store import VectorMemoryStore
from sovereign_titan.memory.conversation import ConversationMemory
from sovereign_titan.memory.rag import RAGPipeline
from sovereign_titan.agents.react import ReActAgent
from sovereign_titan.agents.tool_memory import ToolOutcomeMemory
from sovereign_titan.agents.deep_analysis import DeepAnalysisPipeline
from sovereign_titan.security.types import ActionCategory
from sovereign_titan.tools.audio_tools import AudioControlTool
from sovereign_titan.cognitive.model_lock import model_lock
from sovereign_titan.cognitive.inner_monologue import InnerMonologue
from sovereign_titan.autonomous.background_tasks import BackgroundTaskManager
from sovereign_titan.self_improvement.proposals import ProposalManager

if TYPE_CHECKING:
    from sovereign_titan.kernel.v101 import SovereignTitanV101Unified


def _trim_repetitive_output(text: str, min_chunk: int = 40) -> str:
    """Detect and cut off repetitive multi-token loops in model output.

    Small models often repeat entire phrases/paragraphs. This scans for
    any substring of length >= *min_chunk* that appears 3+ times and
    truncates the text at the start of the third occurrence.
    """
    if len(text) < min_chunk * 3:
        return text

    # Slide a window looking for repeated chunks
    best_cut = len(text)
    for chunk_len in (120, 80, 60, 40):
        if len(text) < chunk_len * 3:
            continue
        seen: dict[str, list[int]] = {}
        for i in range(0, len(text) - chunk_len + 1, 10):
            chunk = text[i:i + chunk_len]
            positions = seen.setdefault(chunk, [])
            positions.append(i)
            if len(positions) >= 3:
                # Cut at the second occurrence
                cut = positions[1]
                if cut < best_cut:
                    best_cut = cut
                break
        if best_cut < len(text):
            break

    if best_cut < len(text):
        trimmed = text[:best_cut].rstrip()
        # Try to end at a sentence boundary
        last_period = max(trimmed.rfind('. '), trimmed.rfind('.\n'))
        if last_period > best_cut // 2:
            trimmed = trimmed[:last_period + 1]
        return trimmed

    return text


# Pydantic models for API (only defined if FastAPI available)
if FASTAPI_AVAILABLE:
    class ChatMessage(BaseModel):
        role: str
        content: str

    class ChatCompletionRequest(BaseModel):
        model: str = "sovereign-titan"
        messages: List[ChatMessage]
        temperature: float = 0.7
        max_tokens: int = 2048
        stream: bool = False
        tools: Optional[List[Dict]] = None
        verbosity: Optional[str] = None  # terminal | assistant | debug

    class ChatCompletionChoice(BaseModel):
        index: int
        message: ChatMessage
        finish_reason: str

    class Usage(BaseModel):
        prompt_tokens: int
        completion_tokens: int
        total_tokens: int

    class ChatCompletionResponse(BaseModel):
        id: str
        object: str = "chat.completion"
        created: int
        model: str
        choices: List[ChatCompletionChoice]
        usage: Usage
        metadata: Optional[Dict[str, Any]] = None

    class MemoryAddRequest(BaseModel):
        text: str
        metadata: Dict[str, Any] = {}
        collection: str = "default"

    class MemorySearchRequest(BaseModel):
        query: str
        n_results: int = 5
        collection: str = "default"

    class ToolExecuteRequest(BaseModel):
        tool: str
        parameters: Dict[str, Any] = {}


# Endpoints that never require authentication
_PUBLIC_PATHS = frozenset({"/", "/health", "/docs", "/openapi.json", "/redoc", "/favicon.svg"})
_PUBLIC_PREFIXES = ("/assets/",)


def _build_server_hud() -> str:
    """Build a lightweight HUD context header for non-agent code paths."""
    parts = []
    try:
        from datetime import datetime
        parts.append(f"Time: {datetime.now().strftime('%H:%M')}")
    except Exception:
        pass
    try:
        import psutil
        parts.append(f"CPU: {psutil.cpu_percent(interval=0)}%")
        mem = psutil.virtual_memory()
        parts.append(f"RAM: {mem.percent}%")
    except Exception:
        pass
    if parts:
        return "[SYSTEM CONTEXT: " + " | ".join(parts) + "]"
    return ""


class _TokenBucket:
    """Simple in-memory token bucket for rate limiting."""

    def __init__(self, rate: int, per: float = 60.0):
        self.rate = rate            # tokens per period
        self.per = per              # period in seconds
        self._buckets: Dict[str, list] = {}  # key -> [tokens, last_refill]

    def allow(self, key: str) -> bool:
        """Return True if the request is allowed, False if rate-limited."""
        now = time.time()
        if key not in self._buckets:
            self._buckets[key] = [self.rate - 1, now]
            return True

        tokens, last_refill = self._buckets[key]
        elapsed = now - last_refill
        # Refill tokens based on elapsed time
        tokens = min(self.rate, tokens + elapsed * (self.rate / self.per))
        self._buckets[key] = [tokens, now]

        if tokens >= 1:
            self._buckets[key][0] = tokens - 1
            return True
        return False

    def retry_after(self, key: str) -> float:
        """Seconds until a new token is available."""
        if key not in self._buckets:
            return 0.0
        tokens, last_refill = self._buckets[key]
        if tokens >= 1:
            return 0.0
        return self.per / self.rate


def _tokenize_preserving_format(text: str) -> list:
    """Split text into streamable tokens that preserve markdown formatting.

    Returns a list of strings where each token is either a word followed by
    a space, or a newline character.  This keeps paragraph breaks, bullet
    points, headers, and other markdown structure intact when streamed
    word-by-word via SSE.
    """
    tokens: list = []
    for line in text.split("\n"):
        # Emit words on this line
        words = line.split()
        if words:
            for w in words[:-1]:
                tokens.append(w + " ")
            # Last word on the line: no trailing space (newline follows)
            tokens.append(words[-1])
        # Emit the newline (even for blank lines — preserves paragraph breaks)
        tokens.append("\n")
    # Remove the trailing newline added after the last line
    if tokens and tokens[-1] == "\n":
        tokens.pop()
    return tokens


class TitanAPIServer:
    """
    REST API Server for Sovereign Titan.

    Provides:
    - OpenAI-compatible chat completions endpoint
    - Streaming responses via SSE
    - Memory/RAG endpoints
    - Tool execution endpoints
    - WebSocket for real-time chat
    - API-key authentication middleware
    - Configurable CORS
    """

    def __init__(self, titan: SovereignTitanV101Unified):
        self.titan = titan
        self.logger = logging.getLogger("TitanAPI")

        # Reuse titan's components instead of creating new ones (3a fix)
        self.vector_store: Optional[VectorMemoryStore] = getattr(titan, "vector_store", None)
        self.tool_registry: Optional[ToolRegistry] = getattr(titan, "tool_registry", None)
        self.react_agent: Optional[ReActAgent] = getattr(titan, "react_agent", None)
        self.rag_pipeline: Optional[RAGPipeline] = getattr(titan, "rag_pipeline", None)
        self.conversation_memory: Optional[ConversationMemory] = getattr(titan, "conversation_memory", None)

        # User profile
        self.user_profile = getattr(titan, "user_profile", None)

        # Automation engine
        self.automation_engine = getattr(titan, "automation_engine", None)

        # Consciousness and background tasks
        self.inner_monologue: Optional[InnerMonologue] = getattr(titan, "inner_monologue", None)
        self.bg_manager: Optional[BackgroundTaskManager] = getattr(titan, "bg_manager", None)

        # Security event log (Consciousness Overhaul)
        self._security_event_log = getattr(titan, '_security_event_log', None)

        # Proposal manager for Claude Code self-improvement
        self.proposal_manager: Optional[ProposalManager] = getattr(titan, "proposal_manager", None)

        # Consciousness dialogue (persistent user<->consciousness thread)
        self.consciousness_dialogue = getattr(titan, "consciousness_dialogue", None)
        if self.proposal_manager is None:
            try:
                self.proposal_manager = ProposalManager()
            except Exception:
                self.proposal_manager = None

        # Fallback: initialize own components if titan doesn't have them yet
        self._initialize_fallback_components()

        # Notification queue for async background task completions
        self._notification_queue: List[str] = []
        self._ws_clients: List[Any] = []  # Active WebSocket connections

        # Register completion callback on bg_manager
        if self.bg_manager:
            self.bg_manager.on_complete = self._on_task_complete

        self.app = self._create_app() if FASTAPI_AVAILABLE else None

        # Rate limiters
        self._ip_limiter = _TokenBucket(rate=settings.TITAN_RATE_LIMIT_PER_IP)
        self._key_limiter = _TokenBucket(rate=settings.TITAN_RATE_LIMIT_PER_KEY)

        self._stats = {
            "requests": 0,
            "errors": 0,
            "start_time": time.time(),
        }

    def _on_task_complete(self, task_name: str, result: str) -> None:
        """Callback invoked when a background task completes."""
        note = f"Background task '{task_name}' completed: {result[:200]}"
        # Try WebSocket push first
        if self._ws_clients:
            for ws in list(self._ws_clients):
                try:
                    asyncio.get_event_loop().create_task(
                        ws.send_json({"type": "notification", "content": note})
                    )
                except Exception:
                    pass
        else:
            # Queue for next-turn prepend
            self._notification_queue.append(note)

    def _drain_notifications(self) -> str:
        """Drain queued notifications into a prefix string, then clear."""
        if not self._notification_queue:
            return ""
        notes = self._notification_queue[:]
        self._notification_queue.clear()
        return " ".join(f"[Note: {n}]" for n in notes)

    def _initialize_fallback_components(self):
        """Initialize components only if titan didn't provide them."""
        if self.vector_store is None:
            self.vector_store = VectorMemoryStore()
            self.logger.info("Vector memory initialized (API-local)")

        if self.tool_registry is None:
            self.tool_registry = ToolRegistry()

        rag_tool = self.tool_registry.get("memory_search")
        if rag_tool and isinstance(rag_tool, RAGQueryTool):
            rag_tool.set_memory_store(self.vector_store)

        self.logger.info(f"Tools registered: {self.tool_registry.list_tools()}")

        if self.react_agent is None and self.titan.cognitive_core and hasattr(self.titan.cognitive_core, 'model_nexus'):
            tool_memory = getattr(self.titan, 'tool_memory', None)
            if tool_memory is None:
                tool_memory = ToolOutcomeMemory("./tool_outcomes.json")
            self_improve = getattr(self.titan, 'self_improve', None)
            self.react_agent = ReActAgent(
                self.titan.cognitive_core.model_nexus,
                self.tool_registry,
                tool_memory=tool_memory,
                self_improvement=self_improve,
                inner_monologue=self.inner_monologue,
            )
            self.logger.info("ReAct agent initialized")

        if self.rag_pipeline is None and self.titan.cognitive_core and hasattr(self.titan.cognitive_core, 'model_nexus'):
            self.rag_pipeline = RAGPipeline(
                self.titan.cognitive_core.model_nexus,
                self.vector_store,
            )
            self.logger.info("RAG pipeline initialized")

        if self.conversation_memory is None:
            self.conversation_memory = ConversationMemory(self.vector_store)
            self.logger.info("Conversation memory initialized")

    # ------------------------------------------------------------------
    # Authentication helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _extract_api_key(request: 'Request') -> Optional[str]:
        """Extract API key from Authorization header or X-API-Key."""
        auth = request.headers.get("authorization", "")
        if auth.lower().startswith("bearer "):
            return auth[7:].strip()
        return request.headers.get("x-api-key")

    def _verify_api_key(self, key: Optional[str]) -> bool:
        """Timing-safe comparison of API key."""
        expected = settings.TITAN_API_KEY
        if not expected:
            return True  # No key configured → auth disabled
        if not key:
            return False
        return hmac.compare_digest(key, expected)

    # ------------------------------------------------------------------
    # SecurityKernel gate
    # ------------------------------------------------------------------

    def _authorize_action(self, category: ActionCategory, params: Optional[Dict] = None) -> bool:
        """Check clearance via SecurityKernel. Returns True if allowed."""
        if not self.titan.security:
            return True
        session = self.titan.security.get_current_session()
        if not session:
            return True  # No session → security kernel not enforcing
        ok, _, _ = self.titan.security.authorize_action(session, category, params or {})
        return ok

    # ------------------------------------------------------------------
    # App factory
    # ------------------------------------------------------------------

    # Path to built frontend (frontend/dist relative to project root)
    _FRONTEND_DIR = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"

    def _create_app(self) -> FastAPI:
        """Create and configure the FastAPI application."""
        app = FastAPI(
            title="Sovereign Titan API",
            description="Enterprise AI Operating System API — OpenAI Compatible",
            version="101.0.0",
        )

        # --- CORS (3c fix) ---
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.TITAN_CORS_ORIGINS,
            allow_credentials=False,
            allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
            allow_headers=["Authorization", "Content-Type", "X-API-Key"],
        )

        # --- Auth + Rate Limiting middleware ---
        @app.middleware("http")
        async def auth_middleware(request: Request, call_next):
            path = request.url.path
            is_public = path in _PUBLIC_PATHS or any(path.startswith(p) for p in _PUBLIC_PREFIXES)
            if settings.TITAN_REQUIRE_AUTH and not is_public:
                key = self._extract_api_key(request)
                if not self._verify_api_key(key):
                    return JSONResponse(
                        status_code=401,
                        content={"detail": "Invalid or missing API key"},
                    )

            # Rate limiting (skip for health, public, and lightweight polling paths)
            _rate_exempt = path in {
                "/v1/voice/status", "/v1/voice/events",
                "/v1/voice/settings", "/v1/voice/stop-speaking",
                "/v1/voice/speak-response",
            }
            if not is_public and not _rate_exempt:
                client_ip = request.client.host if request.client else "unknown"
                api_key = self._extract_api_key(request) or client_ip

                if not self._ip_limiter.allow(client_ip):
                    retry = self._ip_limiter.retry_after(client_ip)
                    return JSONResponse(
                        status_code=429,
                        content={"detail": "Rate limit exceeded"},
                        headers={"Retry-After": str(int(retry + 1))},
                    )
                if api_key != client_ip and not self._key_limiter.allow(api_key):
                    retry = self._key_limiter.retry_after(api_key)
                    return JSONResponse(
                        status_code=429,
                        content={"detail": "Rate limit exceeded for API key"},
                        headers={"Retry-After": str(int(retry + 1))},
                    )

            response = await call_next(request)
            return response

        # --- Startup event: start consciousness + background tasks ---
        @app.on_event("startup")
        async def startup_event():
            model_nexus = None
            # Prefer fleet reasoning proxy for consciousness if available
            fleet = getattr(self.titan, "model_fleet", None)
            if fleet:
                model_nexus = fleet.get_model("reasoning")
            elif self.titan.cognitive_core and hasattr(self.titan.cognitive_core, "model_nexus"):
                model_nexus = self.titan.cognitive_core.model_nexus
            if model_nexus and self.inner_monologue:
                hw_map = getattr(self.titan, "hardware_map", None)
                await self.inner_monologue.start(
                    model_nexus, self.vector_store,
                    tool_registry=self.tool_registry,
                    hardware_map=hw_map,
                )
            if model_nexus and self.bg_manager:
                await self.bg_manager.start(
                    model_nexus, self.tool_registry, self.inner_monologue,
                )
            # Start workflow scheduler
            workflow_engine = getattr(self.titan, 'workflows', None)
            if workflow_engine:
                asyncio.create_task(workflow_engine.start_scheduler())

            # Voice: auto-start continuous listening if enabled
            # Processing is handled by the frontend through the normal
            # chat pipeline — the voice loop only transcribes and emits events.
            voice = getattr(self.titan, "voice", None)
            if voice:

                if voice.listening:
                    voice._bg_task = asyncio.create_task(voice.run_background_loop())

        self._register_routes(app)
        self._mount_frontend(app)

        return app

    def _mount_frontend(self, app: FastAPI):
        """Serve the React frontend from frontend/dist if it exists."""
        dist = self._FRONTEND_DIR
        if not dist.is_dir():
            self.logger.info("No frontend/dist found — UI disabled, Swagger at /docs")
            return

        from fastapi.staticfiles import StaticFiles
        from fastapi.responses import FileResponse

        assets_dir = dist / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="frontend-assets")

        index_html = dist / "index.html"

        @app.get("/favicon.svg", include_in_schema=False)
        async def favicon():
            fav = dist / "favicon.svg"
            if fav.exists():
                return FileResponse(str(fav), media_type="image/svg+xml")
            from fastapi import HTTPException as _H
            raise _H(status_code=404)

        # SPA catch-all: any path not matched by API routes serves index.html
        @app.get("/{path:path}", include_in_schema=False)
        async def spa_catch_all(path: str):
            if index_html.exists():
                return FileResponse(str(index_html), media_type="text/html")
            from fastapi import HTTPException as _H
            raise _H(status_code=404)

        self.logger.info(f"Frontend mounted from {dist}")

    def _register_routes(self, app: FastAPI):
        """Register API routes."""

        @app.get("/", include_in_schema=False)
        async def root():
            # Serve frontend if available, otherwise fall back to Swagger
            index_html = self._FRONTEND_DIR / "index.html"
            if index_html.exists():
                from fastapi.responses import FileResponse
                return FileResponse(str(index_html), media_type="text/html")
            from fastapi.responses import RedirectResponse
            return RedirectResponse(url="/docs")

        @app.get("/health")
        async def health():
            result = {
                "status": "healthy",
                "uptime": time.time() - self._stats["start_time"],
                "requests": self._stats["requests"],
                "errors": self._stats["errors"],
            }
            if self.inner_monologue:
                result["consciousness"] = {
                    "active": True,
                    "thoughts": len(self.inner_monologue._thoughts),
                    "mode_weights": self.inner_monologue.get_mode_weights(),
                    "recent_modes": [e["mode"] for e in self.inner_monologue.get_mode_history()[-5:]],
                    **self.inner_monologue.get_time_context(),
                }
            if self.bg_manager:
                result["tasks"] = self.bg_manager.get_stats()
            fleet = getattr(self.titan, 'model_fleet', None)
            if fleet:
                result["fleet"] = fleet.get_stats()
            kg = getattr(self.titan, 'knowledge_graph', None)
            if kg:
                try:
                    result["knowledge_graph"] = kg.get_stats()
                except Exception:
                    pass
            autonomy = getattr(self.titan, 'autonomy', None)
            if autonomy:
                try:
                    result["autonomy"] = autonomy.get_stats()
                except Exception:
                    pass
            return result

        @app.get("/v1/models")
        async def list_models():
            models = [
                {
                    "id": "sovereign-titan",
                    "object": "model",
                    "created": int(time.time()),
                    "owned_by": "sovereign-titan",
                },
                {
                    "id": "sovereign-titan-agent",
                    "object": "model",
                    "created": int(time.time()),
                    "owned_by": "sovereign-titan",
                },
                {
                    "id": "sovereign-titan-deep",
                    "object": "model",
                    "created": int(time.time()),
                    "owned_by": "sovereign-titan",
                },
            ]
            # Fleet-specific model names
            fleet = getattr(self.titan, "model_fleet", None)
            if fleet and not fleet._simulation_mode:
                for role in ("coding", "reasoning", "tool_calling"):
                    models.append({
                        "id": f"sovereign-titan-{role}",
                        "object": "model",
                        "created": int(time.time()),
                        "owned_by": "sovereign-titan-fleet",
                    })
            return {"object": "list", "data": models}

        @app.post("/v1/chat/completions")
        async def chat_completions(request: ChatCompletionRequest):
            self._stats["requests"] += 1

            # Pause consciousness during user interaction
            if self.inner_monologue:
                self.inner_monologue.notify_user_interaction()

            try:
                system_prompt = None
                user_messages = []

                for msg in request.messages:
                    if msg.role == "system":
                        system_prompt = msg.content
                    else:
                        user_messages.append({"role": msg.role, "content": msg.content})

                last_user_msg = ""
                for msg in reversed(request.messages):
                    if msg.role == "user":
                        last_user_msg = msg.content
                        break

                if self.conversation_memory:
                    self.conversation_memory.add_turn("user", last_user_msg)

                # Build cognitive + conversation context for prompt augmentation
                cognitive_ctx = ""
                if self.inner_monologue:
                    try:
                        cognitive_ctx = self.inner_monologue.get_cognitive_context(last_user_msg)
                    except Exception as exc:
                        self.logger.debug("Cognitive context failed: %s", exc)

                conv_ctx = ""
                if self.conversation_memory:
                    try:
                        conv_ctx = self.conversation_memory.get_context_for_query(
                            last_user_msg, n_recent=5, n_relevant=2,
                        )
                    except Exception as exc:
                        self.logger.debug("Conversation context failed: %s", exc)

                use_deep = request.model == "sovereign-titan-deep"
                use_agent = request.tools is not None
                self.logger.info("Routing: model=%r use_deep=%s use_agent=%s", request.model, use_deep, use_agent)

                # Fleet-specific model routing (e.g. sovereign-titan-coding, fleet-tool)
                fleet = getattr(self.titan, "model_fleet", None)
                fleet_role = None
                _FLEET_ROLE_NAMES = ("coding", "reasoning", "tool_calling")
                # Map fleet-{short} names to roles
                _FLEET_SHORT_MAP = {
                    "tool": "tool_calling",
                    "coding": "coding",
                    "reasoning": "reasoning",
                }
                if fleet:
                    if request.model.startswith("sovereign-titan-"):
                        suffix = request.model[len("sovereign-titan-"):]
                        if suffix in _FLEET_ROLE_NAMES:
                            fleet_role = suffix
                    elif request.model.startswith("fleet-"):
                        suffix = request.model[len("fleet-"):]
                        fleet_role = _FLEET_SHORT_MAP.get(suffix)

                # tool_calling fleet role → ReAct agent (not raw generation)
                if fleet_role == "tool_calling" and self.react_agent:
                    use_agent = True
                    fleet_role = None  # Don't also do raw fleet generation

                # Use classifier to decide routing for the default "agent" model
                # and any request that hasn't been explicitly routed yet.
                if not use_agent and not use_deep and not fleet_role and self.react_agent:
                    # ALWAYS route through the ReAct agent by default.
                    # The agent has auto-search, tool access, refusal interception,
                    # and fast-paths for common queries.  Routing to the raw model
                    # bypasses all of that and causes the model to hallucinate
                    # (e.g. "I don't have internet access") because it has no tools.
                    use_agent = True

                # Apply per-request verbosity override
                if request.verbosity and self.react_agent:
                    self.react_agent._verbosity_override = request.verbosity
                elif self.react_agent:
                    self.react_agent._verbosity_override = None

                loop = asyncio.get_event_loop()
                agent_metadata = {"route": "unknown", "tools_used": [], "iterations": 0}

                if fleet_role and fleet:
                    # Direct fleet role routing (e.g. sovereign-titan-coding)
                    hud = _build_server_hud()
                    if hud:
                        last_user_msg = f"{hud}\n{last_user_msg}"
                    fleet_system = system_prompt or ""
                    if cognitive_ctx:
                        fleet_system = (fleet_system + "\n" + cognitive_ctx).strip()
                    if conv_ctx:
                        fleet_system = (fleet_system + "\n" + conv_ctx).strip()
                    # Inject skill content for fleet-routed queries
                    _skill_reg = getattr(
                        getattr(self, 'react_agent', None), '_skill_registry', None
                    )
                    if _skill_reg:
                        try:
                            _skill = _skill_reg.get_matched_content(last_user_msg)
                            if _skill:
                                fleet_system = (fleet_system + "\n\n" + _skill[:3000]).strip()
                        except Exception:
                            pass

                    # Streaming: use _stream_direct_response for thinking visibility
                    if request.stream:
                        _fs = fleet_system or None
                        _fr = fleet_role
                        completion_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
                        return StreamingResponse(
                            self._stream_direct_response(
                                last_user_msg, _fs, completion_id, request.model,
                                generate_fn=lambda: fleet.generate(
                                    last_user_msg,
                                    system=_fs,
                                    temperature=request.temperature,
                                    max_tokens=request.max_tokens,
                                    role=_fr,
                                ),
                                route_label=f"fleet_{fleet_role}",
                            ),
                            media_type="text/event-stream",
                        )

                    async with gpu_scheduler.acquire(P0_CRITICAL):
                        response_text = await loop.run_in_executor(
                            None,
                            lambda: fleet.generate(
                                last_user_msg,
                                system=fleet_system or None,
                                temperature=request.temperature,
                                max_tokens=request.max_tokens,
                                role=fleet_role,
                            ),
                        )
                    # Trim repetitive output from small models that loop
                    # on multi-token phrases (repeat_penalty only helps
                    # single-token repetition).
                    response_text = _trim_repetitive_output(response_text)
                    agent_metadata["route"] = f"fleet_{fleet_role}"
                elif use_deep and self.vector_store:
                    # SecurityKernel gate
                    if not self._authorize_action(ActionCategory.EXECUTE_TRADE, {"source": "api_deep"}):
                        raise HTTPException(status_code=403, detail="Action denied by security policy")

                    deep_system = system_prompt or ""
                    if cognitive_ctx:
                        deep_system = (deep_system + "\n" + cognitive_ctx).strip()
                    if conv_ctx:
                        deep_system = (deep_system + "\n" + conv_ctx).strip()

                    completion_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
                    return StreamingResponse(
                        self._stream_deep_analysis_response(
                            last_user_msg, deep_system or None, completion_id, request.model,
                        ),
                        media_type="text/event-stream",
                    )
                elif use_agent and self.react_agent:
                    # SecurityKernel gate
                    if not self._authorize_action(ActionCategory.EXECUTE_TRADE, {"source": "api_agent"}):
                        raise HTTPException(status_code=403, detail="Action denied by security policy")

                    if request.stream:
                        completion_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
                        return StreamingResponse(
                            self._stream_agent_response(
                                last_user_msg, system_prompt, completion_id, request.model,
                                conv_ctx=conv_ctx,
                            ),
                            media_type="text/event-stream",
                        )

                    agent_context = system_prompt or ""
                    if conv_ctx:
                        agent_context = (agent_context + "\n" + conv_ctx).strip()
                    async with gpu_scheduler.acquire(P0_CRITICAL):
                        result = await loop.run_in_executor(
                            None,
                            lambda: self.react_agent.run(last_user_msg, context=agent_context or None),
                        )
                    response_text = result["answer"]
                    agent_metadata = {
                        "tools_used": result.get("tools_used", []),
                        "iterations": result.get("iterations", 0),
                        "incomplete": result.get("incomplete", False),
                        "route": "react_agent",
                    }
                    if result.get("path_name"):
                        agent_metadata["execution_path"] = result["path_name"]
                else:
                    # Default: route through fleet (auto-classifies) or model_nexus
                    model_nexus = None
                    if self.titan.cognitive_core and hasattr(self.titan.cognitive_core, 'model_nexus'):
                        model_nexus = self.titan.cognitive_core.model_nexus
                    if model_nexus and not model_nexus._simulation_mode:
                        effective_system = system_prompt or ""
                        if cognitive_ctx:
                            effective_system = (effective_system + "\n" + cognitive_ctx).strip()
                        if conv_ctx:
                            effective_system = (effective_system + "\n" + conv_ctx).strip()
                        # Inject skill content for model_nexus-routed queries
                        _skill_reg = getattr(
                            getattr(self, 'react_agent', None), '_skill_registry', None
                        )
                        if _skill_reg:
                            try:
                                _skill = _skill_reg.get_matched_content(last_user_msg)
                                if _skill:
                                    effective_system = (effective_system + "\n\n" + _skill[:3000]).strip()
                            except Exception:
                                pass

                        # Streaming: use _stream_direct_response for thinking visibility
                        if request.stream:
                            _es = effective_system or None
                            completion_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"
                            return StreamingResponse(
                                self._stream_direct_response(
                                    last_user_msg, _es, completion_id, request.model,
                                    generate_fn=lambda: model_nexus.generate(
                                        last_user_msg,
                                        system=_es,
                                        temperature=request.temperature,
                                        max_tokens=request.max_tokens,
                                    ),
                                    route_label="model_nexus",
                                ),
                                media_type="text/event-stream",
                            )

                        async with gpu_scheduler.acquire(P0_CRITICAL):
                            response_text = await loop.run_in_executor(
                                None,
                                lambda: model_nexus.generate(
                                    last_user_msg,
                                    system=effective_system or None,
                                    temperature=request.temperature,
                                    max_tokens=request.max_tokens,
                                ),
                            )
                        agent_metadata["route"] = "model_nexus"
                    elif self.titan.cognitive_core:
                        async with gpu_scheduler.acquire(P0_CRITICAL):
                            result = await loop.run_in_executor(
                                None,
                                lambda: self.titan.process(last_user_msg),
                            )
                        response_text = result.get("response", "")
                        agent_metadata["route"] = "cognitive_core"
                    else:
                        response_text = "Cognitive core not available"
                        agent_metadata["route"] = "fallback"

                # Drain any queued notifications into the response
                note_prefix = self._drain_notifications()
                if note_prefix:
                    response_text = f"{note_prefix} {response_text}"

                # Strip <think>...</think> tags from reasoning model
                response_text = re.sub(r'<think>.*?</think>\s*', '', response_text, flags=re.DOTALL)
                # Strip \boxed{...} LaTeX wrapper
                response_text = re.sub(r'\\boxed\{([^}]*)\}', r'\1', response_text)
                response_text = response_text.strip()
                # Trim repetitive multi-token loops from any model output
                response_text = _trim_repetitive_output(response_text)

                if self.conversation_memory:
                    self.conversation_memory.add_turn("assistant", response_text)

                # Index conversation snippet in "default" collection for LEARN/THINK discovery
                if self.vector_store and last_user_msg and response_text:
                    try:
                        snippet = f"User asked: {last_user_msg[:200]}\nAssistant replied: {response_text[:300]}"
                        self.vector_store.add(
                            text=snippet,
                            metadata={"type": "conversation_snippet", "timestamp": time.time()},
                            collection="default",
                        )
                    except Exception as exc:
                        self.logger.debug("Failed to store conversation snippet: %s", exc)

                # Auto-track interaction for self-improvement
                self_improve = getattr(self.titan, 'self_improve', None)
                if self_improve and last_user_msg and response_text:
                    try:
                        self_improve.add_feedback(
                            query=last_user_msg, response=response_text[:500], rating=0.6,
                        )
                    except Exception:
                        pass

                # Emit workflow event
                workflow_engine = getattr(self.titan, 'workflows', None)
                if workflow_engine:
                    try:
                        workflow_engine.emit_event("conversation_end", {"query": last_user_msg[:200]})
                    except Exception:
                        pass

                completion_id = f"chatcmpl-{uuid.uuid4().hex[:8]}"

                if request.stream:
                    return StreamingResponse(
                        self._stream_response(response_text, completion_id, request.model),
                        media_type="text/event-stream",
                    )

                return ChatCompletionResponse(
                    id=completion_id,
                    created=int(time.time()),
                    model=request.model,
                    choices=[
                        ChatCompletionChoice(
                            index=0,
                            message=ChatMessage(role="assistant", content=response_text),
                            finish_reason="stop",
                        )
                    ],
                    usage=Usage(
                        prompt_tokens=len(last_user_msg) // 4,
                        completion_tokens=len(response_text) // 4,
                        total_tokens=(len(last_user_msg) + len(response_text)) // 4,
                    ),
                    metadata=agent_metadata,
                )

            except HTTPException:
                raise
            except Exception as e:
                self._stats["errors"] += 1
                import traceback
                tb = traceback.format_exc()
                self.logger.error(f"Chat completion error: {e}\n{tb}")
                raise HTTPException(status_code=500, detail=str(e))

        @app.post("/v1/memory/add")
        async def memory_add(request: MemoryAddRequest):
            if not self.vector_store:
                raise HTTPException(status_code=503, detail="Memory store not available")

            doc_id = self.vector_store.add(
                text=request.text,
                metadata=request.metadata,
                collection=request.collection,
            )
            return {"success": True, "id": doc_id}

        @app.post("/v1/memory/search")
        async def memory_search(request: MemorySearchRequest):
            if not self.vector_store:
                raise HTTPException(status_code=503, detail="Memory store not available")

            results = self.vector_store.search(
                query=request.query,
                n_results=request.n_results,
                collection=request.collection,
            )
            return {"results": results}

        @app.get("/v1/memory/stats")
        async def memory_stats():
            if not self.vector_store:
                raise HTTPException(status_code=503, detail="Memory store not available")
            return self.vector_store.get_stats()

        # -- User Profile endpoints (always require admin key) --

        def _require_admin_key(request: Request):
            """Verify admin key on profile endpoints regardless of global auth setting."""
            admin_key = settings.TITAN_ADMIN_KEY
            if not admin_key:
                raise HTTPException(status_code=503, detail="User profile not configured (no admin key)")
            provided = self._extract_api_key(request)
            if not provided or not hmac.compare_digest(provided, admin_key):
                raise HTTPException(status_code=401, detail="Invalid or missing admin key")

        @app.get("/v1/user/profile")
        async def get_user_profile(request: Request):
            _require_admin_key(request)
            if not self.user_profile:
                raise HTTPException(status_code=503, detail="User profile not configured")
            profile = self.user_profile.get_profile()
            # Mask passwords for API display
            for acct in profile.get("accounts", []):
                if acct.get("password"):
                    acct["password"] = "\u2022\u2022\u2022\u2022"
            if profile.get("google_password"):
                profile["google_password"] = "\u2022\u2022\u2022\u2022"
            # Mask SSN
            if profile.get("ssn"):
                profile["ssn"] = "\u2022\u2022\u2022-\u2022\u2022-" + profile["ssn"][-4:] if len(profile["ssn"]) >= 4 else "\u2022\u2022\u2022\u2022"
            return profile

        @app.put("/v1/user/profile")
        async def update_user_profile(request: Request):
            _require_admin_key(request)
            if not self.user_profile:
                raise HTTPException(status_code=503, detail="User profile not configured")
            try:
                body = await request.json()
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid JSON body")

            # Preserve existing passwords when masked value is sent back
            existing = self.user_profile.get_profile()
            if "accounts" in body and isinstance(body["accounts"], list):
                existing_accts = {a.get("site", ""): a for a in existing.get("accounts", [])}
                for acct in body["accounts"]:
                    if acct.get("password") == "\u2022\u2022\u2022\u2022":
                        prev = existing_accts.get(acct.get("site", ""), {})
                        acct["password"] = prev.get("password", "")
            # Preserve existing google password when masked value is sent back
            if body.get("google_password") == "\u2022\u2022\u2022\u2022":
                body["google_password"] = existing.get("google_password", "")
            # Preserve existing SSN when masked value is sent back
            if "ssn" in body and isinstance(body["ssn"], str) and "\u2022" in body["ssn"]:
                body["ssn"] = existing.get("ssn", "")

            updated = self.user_profile.update_profile(body)
            # Mask for response
            for acct in updated.get("accounts", []):
                if acct.get("password"):
                    acct["password"] = "\u2022\u2022\u2022\u2022"
            if updated.get("google_password"):
                updated["google_password"] = "\u2022\u2022\u2022\u2022"
            if updated.get("ssn"):
                updated["ssn"] = "\u2022\u2022\u2022-\u2022\u2022-" + updated["ssn"][-4:] if len(updated["ssn"]) >= 4 else "\u2022\u2022\u2022\u2022"
            return updated

        @app.get("/v1/tools")
        async def list_tools():
            if not self.tool_registry:
                raise HTTPException(status_code=503, detail="Tool registry not available")
            return {
                "tools": self.tool_registry.list_tools(),
                "schemas": self.tool_registry.get_schemas(),
            }

        @app.post("/v1/tools/execute")
        async def execute_tool(request: ToolExecuteRequest):
            if not self.tool_registry:
                raise HTTPException(status_code=503, detail="Tool registry not available")

            # SecurityKernel gate (3h)
            if not self._authorize_action(ActionCategory.EXECUTE_TRADE, {"tool": request.tool}):
                raise HTTPException(status_code=403, detail="Action denied by security policy")

            result = self.tool_registry.execute(request.tool, **request.parameters)
            return result.to_dict()

        # ---------------------------------------------------------------
        # HITL Approval endpoints (Phase 6)
        # ---------------------------------------------------------------

        @app.get("/v1/approvals")
        async def list_approvals():
            """List all pending HITL approval requests."""
            from sovereign_titan.security.decorators import ApprovalQueue
            queue = ApprovalQueue.get_instance()
            return {"pending": queue.get_pending()}

        @app.post("/v1/approvals/{request_id}")
        async def respond_to_approval(request_id: str, approved: bool = True):
            """Approve or deny a pending action.

            POST /v1/approvals/abc12345?approved=true
            POST /v1/approvals/abc12345?approved=false
            """
            from sovereign_titan.security.decorators import ApprovalQueue
            queue = ApprovalQueue.get_instance()
            found = queue.respond(request_id, approved)
            if not found:
                raise HTTPException(
                    status_code=404,
                    detail=f"No pending approval with ID '{request_id}'",
                )
            return {
                "request_id": request_id,
                "approved": approved,
                "status": "responded",
            }

        @app.get("/v1/tools/stats")
        async def tool_stats():
            if not self.tool_registry:
                raise HTTPException(status_code=503, detail="Tool registry not available")
            return self.tool_registry.get_stats()

        @app.post("/v1/rag/query")
        async def rag_query(query: str, n_context: int = 5, collection: str = "knowledge"):
            if not self.rag_pipeline:
                raise HTTPException(status_code=503, detail="RAG pipeline not available")
            return self.rag_pipeline.query(query, n_context, collection)

        @app.post("/v1/agent/run")
        async def agent_run(task: str, context: Optional[str] = None):
            if not self.react_agent:
                raise HTTPException(status_code=503, detail="Agent not available")
            if not self._authorize_action(ActionCategory.EXECUTE_TRADE, {"source": "api_agent"}):
                raise HTTPException(status_code=403, detail="Action denied by security policy")
            return self.react_agent.run(task, context)

        # -- Voice endpoints --

        @app.post("/v1/voice/speak")
        async def voice_speak(request: Request):
            """Convert text to speech audio. Accepts JSON {"text": "..."}.
            Returns audio file (mp3 or wav).
            """
            try:
                body = await request.json()
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid JSON body")
            text = body.get("text", "")
            if not text:
                raise HTTPException(status_code=400, detail="No text provided")

            import tempfile
            import os

            audio_tool = AudioControlTool()

            # Try edge-tts for high quality
            try:
                import edge_tts
                audio_path = tempfile.mktemp(suffix=".mp3", prefix="titan_speak_")

                async def _tts():
                    communicate = edge_tts.Communicate(text, "en-US-GuyNeural")
                    await communicate.save(audio_path)

                await _tts()

                if os.path.exists(audio_path):
                    from fastapi.responses import FileResponse
                    return FileResponse(
                        audio_path,
                        media_type="audio/mpeg",
                        filename="speech.mp3",
                        background=None,
                    )
            except ImportError:
                pass
            except Exception as exc:
                self.logger.debug("edge-tts failed for voice endpoint: %s", exc)

            # Fallback: pyttsx3 → wav
            try:
                import pyttsx3
                audio_path = tempfile.mktemp(suffix=".wav", prefix="titan_speak_")
                engine = pyttsx3.init()
                engine.save_to_file(text, audio_path)
                engine.runAndWait()
                if os.path.exists(audio_path):
                    from fastapi.responses import FileResponse
                    return FileResponse(
                        audio_path,
                        media_type="audio/wav",
                        filename="speech.wav",
                        background=None,
                    )
            except Exception as exc:
                self.logger.debug("pyttsx3 failed for voice endpoint: %s", exc)

            raise HTTPException(status_code=503, detail="No TTS backend available")

        @app.post("/v1/voice/transcribe")
        async def voice_transcribe(request: Request):
            """Transcribe uploaded audio to text.
            Accepts multipart/form-data with an 'audio' file field.
            Returns JSON {"text": "..."}.
            """
            from fastapi import UploadFile, File, Form
            import tempfile
            import os

            content_type = request.headers.get("content-type", "")

            if "multipart/form-data" in content_type:
                form = await request.form()
                audio_file = form.get("audio")
                if not audio_file:
                    raise HTTPException(status_code=400, detail="No audio file provided")

                # Save uploaded audio to temp file
                suffix = ".wav"
                if hasattr(audio_file, "filename") and audio_file.filename:
                    ext = os.path.splitext(audio_file.filename)[1]
                    if ext:
                        suffix = ext

                tmp_path = tempfile.mktemp(suffix=suffix, prefix="titan_transcribe_")
                contents = await audio_file.read()
                with open(tmp_path, "wb") as f:
                    f.write(contents)
            elif "application/json" in content_type:
                # Accept JSON with base64 audio
                import base64
                body = await request.json()
                audio_b64 = body.get("audio", "")
                if not audio_b64:
                    raise HTTPException(status_code=400, detail="No audio data provided")
                audio_bytes = base64.b64decode(audio_b64)
                tmp_path = tempfile.mktemp(suffix=".wav", prefix="titan_transcribe_")
                with open(tmp_path, "wb") as f:
                    f.write(audio_bytes)
            else:
                raise HTTPException(
                    status_code=400,
                    detail="Send multipart/form-data with 'audio' file or JSON with base64 'audio'",
                )

            # Convert non-WAV formats (WebM, MP4, OGG) to WAV using pydub + ffmpeg
            wav_path = tmp_path
            if not tmp_path.lower().endswith(".wav"):
                try:
                    from pydub import AudioSegment
                    audio_seg = AudioSegment.from_file(tmp_path)
                    wav_path = tempfile.mktemp(suffix=".wav", prefix="titan_converted_")
                    audio_seg.export(wav_path, format="wav")
                    os.unlink(tmp_path)  # remove original
                    self.logger.info("Converted %s → WAV for transcription", suffix)
                except Exception as conv_exc:
                    self.logger.warning("Audio conversion failed: %s — trying raw file", conv_exc)
                    wav_path = tmp_path  # fall back to original

            # Try SpeechRecognition
            try:
                import speech_recognition as sr
                recognizer = sr.Recognizer()
                with sr.AudioFile(wav_path) as source:
                    audio_data = recognizer.record(source)
                text = recognizer.recognize_google(audio_data)
                os.unlink(wav_path)
                return {"text": text, "source": "google"}
            except ImportError:
                pass
            except Exception as exc:
                self.logger.debug("SpeechRecognition failed: %s", exc)

            # Try whisper
            try:
                import whisper
                model = whisper.load_model("base")
                result = model.transcribe(wav_path)
                os.unlink(wav_path)
                return {"text": result["text"].strip(), "source": "whisper"}
            except ImportError:
                pass
            except Exception as exc:
                self.logger.debug("Whisper failed: %s", exc)

            # Cleanup
            try:
                os.unlink(wav_path)
            except OSError:
                pass

            raise HTTPException(
                status_code=503,
                detail="No STT backend available (install SpeechRecognition or openai-whisper)",
            )

        # ---------------------------------------------------------------
        # Voice control endpoints (continuous listening + auto respond)
        # ---------------------------------------------------------------

        @app.get("/v1/voice/status")
        async def voice_status():
            """Get full voice subsystem status."""
            voice = getattr(self.titan, "voice", None)
            if not voice:
                return {
                    "stt_available": False,
                    "tts_available": False,
                    "continuous_listening": False,
                    "auto_respond": False,
                    "wake_word": None,
                }
            return voice.get_status()

        @app.post("/v1/voice/listen/toggle")
        async def voice_listen_toggle():
            """Toggle continuous listening on/off.

            If turning on and background loop not running, starts it.
            Returns {"listening": bool}.
            """
            voice = getattr(self.titan, "voice", None)
            if not voice:
                raise HTTPException(status_code=503, detail="Voice interface not available")
            new_state = voice.toggle_listening()
            if new_state:
                # Start background loop if not already running
                if voice._bg_task is None or voice._bg_task.done():
                    voice._bg_task = asyncio.create_task(voice.run_background_loop())
            return {"listening": new_state}

        @app.post("/v1/voice/auto-respond/toggle")
        async def voice_auto_respond_toggle():
            """Toggle auto voice respond on/off.

            Returns {"auto_respond": bool}.
            """
            voice = getattr(self.titan, "voice", None)
            if not voice:
                raise HTTPException(status_code=503, detail="Voice interface not available")
            new_state = voice.toggle_auto_respond()
            return {"auto_respond": new_state}

        @app.post("/v1/voice/speak-response")
        async def voice_speak_response(request: Request):
            """TTS a response text, muting mic during playback.

            Called by the frontend after a voice-initiated chat stream completes.
            Strips URLs before speaking.
            """
            voice = getattr(self.titan, "voice", None)
            if not voice or not voice.tts.available:
                raise HTTPException(status_code=503, detail="TTS not available")
            try:
                body = await request.json()
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid JSON")
            text = body.get("text", "").strip()
            if not text:
                return {"success": False, "error": "No text"}

            import re as _re
            # Strip URLs
            text = _re.sub(r'https?://\S+', '', text).strip()
            # Strip markdown link syntax [text](url) → text
            text = _re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', text)
            if not text:
                return {"success": True, "skipped": True}

            loop = asyncio.get_running_loop()

            def _speak():
                voice.phase = "speaking"
                voice._stop_speaking = False
                try:
                    voice.tts.speak(text)
                finally:
                    voice.phase = "scanning" if voice.listening else "idle"

            await loop.run_in_executor(None, _speak)
            return {"success": True}

        @app.post("/v1/voice/stop-speaking")
        async def voice_stop_speaking():
            """Interrupt TTS playback. Returns {"stopped": bool}."""
            voice = getattr(self.titan, "voice", None)
            if not voice:
                raise HTTPException(status_code=503, detail="Voice interface not available")
            stopped = voice.stop_speaking()
            return {"stopped": stopped, "phase": voice.phase}

        @app.post("/v1/voice/settings")
        async def voice_settings(request: Request):
            """Update voice settings at runtime.

            Accepts JSON body with optional keys:
            - energy_threshold (float): RMS energy threshold for VAD
            Returns the updated status.
            """
            voice = getattr(self.titan, "voice", None)
            if not voice:
                raise HTTPException(status_code=503, detail="Voice interface not available")
            body = await request.json()
            if "energy_threshold" in body:
                voice.set_energy_threshold(float(body["energy_threshold"]))
            return voice.get_status()

        @app.get("/v1/voice/events")
        async def voice_events():
            """Return and clear pending voice exchange events.

            Each event: {"type": "user"|"assistant", "text": str, "timestamp": float}
            """
            voice = getattr(self.titan, "voice", None)
            if not voice:
                return {"events": []}
            return {"events": voice.drain_events()}

        # ---------------------------------------------------------------
        # Consciousness + Background Task endpoints
        # ---------------------------------------------------------------

        @app.get("/v1/events")
        async def event_stream(request: Request):
            """SSE stream for consciousness thoughts and task updates."""
            queue: asyncio.Queue = asyncio.Queue()

            def on_thought(thought):
                queue.put_nowait({"event": "consciousness_thought", "data": thought})

            def on_task_progress(task_id, step):
                queue.put_nowait({
                    "event": f"task_{step.get('type', 'progress')}",
                    "data": {"task_id": task_id, **step},
                })

            def on_task_complete(bg_task):
                event_type = "task_completed" if bg_task.status == "completed" else "task_failed"
                queue.put_nowait({
                    "event": event_type,
                    "data": bg_task.to_dict(),
                })

            def on_security_event(event):
                queue.put_nowait({"event": "security_alert", "data": event})

            def on_dialogue(msg):
                queue.put_nowait({"event": "consciousness_question", "data": msg})

            # Register callbacks
            if self.inner_monologue:
                self.inner_monologue.register_broadcast(on_thought)
                self.inner_monologue.register_security_broadcast(on_security_event)
            if self.bg_manager:
                self.bg_manager.register_progress_callback(on_task_progress)
                self.bg_manager.register_completion_callback(on_task_complete)
            if self.consciousness_dialogue:
                self.consciousness_dialogue.register_broadcast(on_dialogue)

            async def generate():
                try:
                    while True:
                        try:
                            msg = await asyncio.wait_for(queue.get(), timeout=30.0)
                            yield f"event: {msg['event']}\ndata: {json.dumps(msg['data'])}\n\n"
                        except asyncio.TimeoutError:
                            # Heartbeat with time context
                            heartbeat = {}
                            if self.inner_monologue:
                                heartbeat = self.inner_monologue.get_time_context()
                            yield f"event: heartbeat\ndata: {json.dumps(heartbeat)}\n\n"
                except asyncio.CancelledError:
                    pass
                finally:
                    # Unregister callbacks (use lock to prevent race conditions)
                    if self.inner_monologue:
                        try:
                            with self.inner_monologue._broadcast_lock:
                                self.inner_monologue._broadcast_callbacks.remove(on_thought)
                        except (ValueError, AttributeError):
                            pass
                        try:
                            with self.inner_monologue._broadcast_lock:
                                self.inner_monologue._security_broadcast_callbacks.remove(on_security_event)
                        except (ValueError, AttributeError):
                            pass
                    if self.bg_manager:
                        try:
                            self.bg_manager._progress_callbacks.remove(on_task_progress)
                        except (ValueError, AttributeError):
                            pass
                        try:
                            self.bg_manager._completion_callbacks.remove(on_task_complete)
                        except (ValueError, AttributeError):
                            pass

            return StreamingResponse(generate(), media_type="text/event-stream")

        @app.post("/v1/tasks")
        async def submit_task(request: Request):
            """Submit a background task."""
            if not self.bg_manager:
                raise HTTPException(status_code=503, detail="Background task manager not available")
            try:
                body = await request.json()
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid JSON body")
            description = body.get("description", "")
            if not description:
                raise HTTPException(status_code=400, detail="No task description provided")
            task = self.bg_manager.submit(description)
            return task.to_dict()

        @app.get("/v1/tasks")
        async def list_bg_tasks(status: Optional[str] = None):
            """List all background tasks."""
            if not self.bg_manager:
                raise HTTPException(status_code=503, detail="Background task manager not available")
            tasks = self.bg_manager.list_tasks(status_filter=status)
            return {"tasks": [t.to_dict() for t in tasks]}

        @app.get("/v1/tasks/{task_id}")
        async def get_task(task_id: str):
            """Get a single background task."""
            if not self.bg_manager:
                raise HTTPException(status_code=503, detail="Background task manager not available")
            task = self.bg_manager.get(task_id)
            if not task:
                raise HTTPException(status_code=404, detail="Task not found")
            return task.to_dict()

        @app.delete("/v1/tasks/{task_id}")
        async def cancel_task(task_id: str):
            """Cancel a queued background task."""
            if not self.bg_manager:
                raise HTTPException(status_code=503, detail="Background task manager not available")
            ok = self.bg_manager.cancel(task_id)
            if not ok:
                raise HTTPException(status_code=400, detail="Task cannot be cancelled (not queued)")
            return {"success": True, "task_id": task_id}

        # -- Automation endpoints (require admin key) --

        @app.post("/v1/automation/start")
        async def start_automation(request: Request):
            """Start a new browser automation task."""
            _require_admin_key(request)
            if not self.automation_engine:
                raise HTTPException(status_code=503, detail="Automation engine not available")
            try:
                body = await request.json()
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid JSON body")
            description = body.get("description", "")
            if not description:
                raise HTTPException(status_code=400, detail="No task description provided")
            headless = body.get("headless", False)
            field_values = body.get("field_values")    # Dict[str, str]
            preferences = body.get("preferences")      # Dict[str, Any]
            task = await self.automation_engine.start(
                description, headless=headless,
                field_values=field_values, preferences=preferences,
            )
            return {"task_id": task.id, "state": task.state.value, "description": task.description}

        @app.get("/v1/automation/{task_id}/stream")
        async def automation_stream(task_id: str, request: Request):
            """SSE stream for automation task events."""
            # Auth via query param for EventSource (can't set headers)
            key_param = request.query_params.get("key")
            admin_key = settings.TITAN_ADMIN_KEY
            if admin_key:
                provided = key_param or self._extract_api_key(request)
                if not provided or not hmac.compare_digest(provided, admin_key):
                    raise HTTPException(status_code=401, detail="Invalid or missing admin key")

            if not self.automation_engine:
                raise HTTPException(status_code=503, detail="Automation engine not available")

            queue = self.automation_engine.get_event_queue(task_id)
            if queue is None:
                raise HTTPException(status_code=404, detail="Task not found")

            async def generate():
                try:
                    while True:
                        try:
                            event = await asyncio.wait_for(queue.get(), timeout=30.0)
                            yield f"data: {json.dumps(event)}\n\n"
                            if event.get("type") in ("completed", "failed", "cancelled"):
                                return
                        except asyncio.TimeoutError:
                            yield f"data: {json.dumps({'type': 'heartbeat'})}\n\n"
                except asyncio.CancelledError:
                    pass

            return StreamingResponse(generate(), media_type="text/event-stream")

        @app.post("/v1/automation/{task_id}/confirm")
        async def confirm_automation(task_id: str, request: Request):
            """Confirm mapped fields and resume automation."""
            _require_admin_key(request)
            if not self.automation_engine:
                raise HTTPException(status_code=503, detail="Automation engine not available")
            try:
                body = await request.json()
            except Exception:
                body = {}
            overrides = body.get("field_overrides")
            try:
                await self.automation_engine.confirm(task_id, overrides)
            except ValueError as exc:
                raise HTTPException(status_code=404, detail=str(exc))
            return {"success": True, "task_id": task_id}

        @app.post("/v1/automation/{task_id}/cancel")
        async def cancel_automation(task_id: str, request: Request):
            """Cancel a running automation."""
            _require_admin_key(request)
            if not self.automation_engine:
                raise HTTPException(status_code=503, detail="Automation engine not available")
            try:
                await self.automation_engine.cancel(task_id)
            except ValueError as exc:
                raise HTTPException(status_code=404, detail=str(exc))
            return {"success": True, "task_id": task_id}

        @app.get("/v1/automation/tasks")
        async def list_automations(request: Request):
            """List all automation tasks."""
            _require_admin_key(request)
            if not self.automation_engine:
                raise HTTPException(status_code=503, detail="Automation engine not available")
            return {"tasks": self.automation_engine.list_tasks()}

        @app.get("/v1/automation/{task_id}/results")
        async def get_automation_results(task_id: str, request: Request):
            """Get parsed results for an automation task."""
            _require_admin_key(request)
            if not self.automation_engine:
                raise HTTPException(status_code=503, detail="Automation engine not available")
            task = self.automation_engine.active_tasks.get(task_id)
            if not task:
                raise HTTPException(status_code=404, detail="Task not found")
            return {
                "task_id": task_id,
                "state": task.state.value,
                "parsed_results": task.parsed_results,
                "selected_result": task.selected_result,
                "preferences": task.preferences,
            }

        @app.get("/v1/automation/{task_id}/booking-options")
        async def get_booking_options(task_id: str, request: Request):
            """Get booking class options for an automation task."""
            _require_admin_key(request)
            if not self.automation_engine:
                raise HTTPException(status_code=503, detail="Automation engine not available")
            task = self.automation_engine.active_tasks.get(task_id)
            if not task:
                raise HTTPException(status_code=404, detail="Task not found")
            return {
                "task_id": task_id,
                "state": task.state.value,
                "booking_options": task.booking_options,
                "selected_class": task.selected_class,
            }

        @app.post("/v1/automation/{task_id}/select-class")
        async def select_booking_class(task_id: str, request: Request):
            """Select a booking class option by index."""
            _require_admin_key(request)
            if not self.automation_engine:
                raise HTTPException(status_code=503, detail="Automation engine not available")
            body = await request.json()
            option_index = body.get("option_index")
            if option_index is None:
                raise HTTPException(status_code=400, detail="option_index is required")
            try:
                await self.automation_engine.select_class(task_id, int(option_index))
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc))
            return {"status": "class_selected", "option_index": option_index}

        @app.get("/v1/automation/{task_id}/fare-options")
        async def get_fare_options(task_id: str, request: Request):
            """Get airline fare class options (e.g. Main Basic, Classic, Extra) for an automation task."""
            _require_admin_key(request)
            if not self.automation_engine:
                raise HTTPException(status_code=503, detail="Automation engine not available")
            task = self.automation_engine.active_tasks.get(task_id)
            if not task:
                raise HTTPException(status_code=404, detail="Task not found")
            return {
                "task_id": task_id,
                "state": task.state.value,
                "airline_fares": task.airline_fares,
                "selected_fare": task.selected_fare,
            }

        @app.post("/v1/automation/{task_id}/select-fare")
        async def select_fare(task_id: str, request: Request):
            """Select an airline fare class option by index."""
            _require_admin_key(request)
            if not self.automation_engine:
                raise HTTPException(status_code=503, detail="Automation engine not available")
            body = await request.json()
            option_index = body.get("option_index")
            if option_index is None:
                raise HTTPException(status_code=400, detail="option_index is required")
            try:
                await self.automation_engine.select_fare(task_id, int(option_index))
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc))
            return {"status": "fare_selected", "option_index": option_index}

        @app.get("/v1/consciousness/thoughts")
        async def get_thoughts(n: int = 10):
            """Get recent consciousness thoughts."""
            if not self.inner_monologue:
                return {"thoughts": []}
            return {"thoughts": self.inner_monologue.get_recent_thoughts(n)}

        @app.get("/v1/consciousness/modes")
        async def consciousness_modes():
            """Get consciousness mode history and weight distribution."""
            if not self.inner_monologue:
                return {"mode_weights": {}, "mode_history": []}
            return {
                "mode_weights": self.inner_monologue.get_mode_weights(),
                "mode_history": self.inner_monologue.get_mode_history(),
            }

        @app.get("/v1/consciousness/ledgers")
        async def consciousness_ledgers():
            """Get consciousness sub-ledger contents."""
            if not self.inner_monologue:
                return {"ledgers": {"persona": "", "knowledge": "", "security": "", "goals": ""}}
            ledgers = {}
            im = self.inner_monologue
            for name, attr in [
                ("persona", "_consciousness_persona"),
                ("knowledge", "_consciousness_knowledge"),
                ("security", "_consciousness_security"),
                ("goals", "_consciousness_goals"),
            ]:
                ledger = getattr(im, attr, None)
                ledgers[name] = ledger.get_all_content() if ledger else ""
            return {"ledgers": ledgers}

        @app.get("/v1/consciousness/quality")
        async def consciousness_quality():
            """Get thought quality scoring history and growth metrics."""
            tq = getattr(self.titan, '_thought_quality', None)
            if not tq:
                return {"enabled": False, "history": [], "growth_metrics": {}}
            return {
                "enabled": True,
                "history": tq.get_history(20),
                "growth_metrics": tq.get_growth_metrics(),
                "category_averages": tq.get_category_averages(),
            }

        @app.get("/v1/consciousness/threads")
        async def consciousness_threads():
            """Get cognitive threads (active and concluded)."""
            tm = getattr(self.titan, '_thread_manager', None)
            if not tm:
                return {"enabled": False, "active": [], "concluded": [], "stats": {}}
            data = tm.get_all_threads()
            data["enabled"] = True
            return data

        @app.get("/v1/consciousness/security/baseline")
        async def consciousness_security_baseline():
            """Get NDR baseline process reputation table."""
            ndr = getattr(self.titan, '_ndr_baseline', None)
            if not ndr:
                return {"enabled": False, "stats": {}}
            data = ndr.get_stats()
            data["enabled"] = True
            return data

        @app.get("/v1/consciousness/engagement")
        async def consciousness_engagement():
            """Get goal engagement and growth data."""
            if not self.inner_monologue:
                return {"engagement": 0.0, "goal_related": 0, "total_scored": 0}
            return {
                "engagement": self.inner_monologue.get_goal_engagement_score(),
                "goal_related": self.inner_monologue._goal_related_thoughts,
                "total_scored": self.inner_monologue._total_scored_thoughts,
            }

        @app.get("/v1/security/events")
        async def security_events(level: str = None, limit: int = 100):
            """Get filtered security event log."""
            if not self._security_event_log:
                return {"events": []}
            events = self._security_event_log.get_events(level=level, limit=limit)
            return {"events": [e.to_frontend_format() for e in events]}

        @app.post("/v1/security/scan")
        async def trigger_security_scan():
            """Manually trigger a security scan and return a structured report."""
            if not self.inner_monologue:
                raise HTTPException(status_code=503, detail="Consciousness not available")
            report = await self.inner_monologue.run_manual_scan()
            return report

        @app.get("/v1/security/report")
        async def security_report():
            """Get a comprehensive security report with event history and baseline stats."""
            events = []
            if self._security_event_log:
                events = self._security_event_log.get_events(limit=50)

            baseline_stats = {}
            if self.inner_monologue and self.inner_monologue._ndr_baseline:
                ndr = self.inner_monologue._ndr_baseline
                baseline_stats = {
                    "baseline_size": len(ndr._reputations),
                    "scan_count": ndr._scan_count,
                    "last_scan": ndr._last_scan,
                }

            critical_count = sum(1 for e in events if e.level == "critical")
            concerning_count = sum(1 for e in events if e.level == "concerning")

            return {
                "generated_at": time.time(),
                "threat_level": "critical" if critical_count > 0 else ("elevated" if concerning_count > 0 else "normal"),
                "events": [e.to_frontend_format() for e in events],
                "event_summary": {
                    "total": len(events),
                    "critical": critical_count,
                    "concerning": concerning_count,
                    "notable": sum(1 for e in events if e.level == "notable"),
                },
                "baseline": baseline_stats,
            }

        @app.get("/v1/consciousness/health")
        async def consciousness_health():
            """Get metacognitive health metrics, Thompson stats, temporal patterns."""
            if not self.inner_monologue:
                return {"metacognitive": {}, "thompson": {}, "temporal": {}, "working_memory": {}}
            return self.inner_monologue.get_consciousness_health()

        @app.get("/v1/knowledge/stats")
        async def knowledge_stats():
            """Get knowledge graph statistics."""
            kg = getattr(self.titan, 'knowledge_graph', None)
            if not kg:
                raise HTTPException(status_code=503, detail="Knowledge graph not available")
            return kg.get_stats()

        @app.post("/v1/knowledge/query")
        async def knowledge_query(request: Request):
            """Query knowledge graph by natural language."""
            kg = getattr(self.titan, 'knowledge_graph', None)
            if not kg:
                raise HTTPException(status_code=503, detail="Knowledge graph not available")
            try:
                body = await request.json()
            except Exception:
                raise HTTPException(status_code=400, detail="Invalid JSON body")
            query_text = body.get("query", "")
            if not query_text:
                raise HTTPException(status_code=400, detail="No query provided")
            # Search entities by name match
            results = []
            query_lower = query_text.lower()
            for eid, entity in kg.entities.items():
                if query_lower in entity.name.lower():
                    relations = kg.get_relations(eid)
                    results.append({
                        "entity": {"id": eid, "name": entity.name, "type": entity.entity_type},
                        "relations": [
                            {"type": r.relation_type, "target": r.target_id}
                            for r in relations
                        ],
                    })
            return {"query": query_text, "results": results[:20]}

        @app.get("/v1/self-improvement/report")
        async def self_improvement_report():
            """Get performance report from self-improvement engine."""
            si = getattr(self.titan, 'self_improve', None)
            if not si:
                raise HTTPException(status_code=503, detail="Self-improvement engine not available")
            return {
                "report": si.get_performance_report(),
                "summary": si.get_improvement_summary(),
                "stats": si.get_stats(),
            }

        @app.post("/v1/self-improvement/feedback")
        async def self_improvement_feedback(request: Request):
            """Submit feedback for the self-improvement loop."""
            si = getattr(self.titan, 'self_improve', None)
            if not si:
                raise HTTPException(status_code=503, detail="Self-improvement engine not available")
            body = await request.json()
            query = body.get("query", "")
            response_text = body.get("response", "")
            rating = float(body.get("rating", 0.5))
            feedback_text = body.get("feedback", "")
            if not query:
                raise HTTPException(status_code=400, detail="'query' field is required")
            entry = si.add_feedback(query, response_text, rating, feedback_text)
            return {
                "id": entry.id,
                "rating": rating,
                "patterns_learned": si.get_stats().get("patterns_learned", 0),
                "should_retrain": si.should_retrain(),
            }

        @app.get("/v1/autonomy/goals")
        async def autonomy_goals():
            """Get active and completed goals."""
            autonomy = getattr(self.titan, 'autonomy', None)
            if not autonomy:
                raise HTTPException(status_code=503, detail="Autonomy engine not available")
            return {
                "current_goal": autonomy.get_current_goal(),
                "stats": autonomy.get_stats(),
            }

        # ---------------------------------------------------------------
        # Proposal Management (Claude Code Self-Improvement)
        # ---------------------------------------------------------------

        @app.get("/v1/proposals")
        async def list_proposals(status: Optional[str] = None):
            """List proposals, optionally filtered by status."""
            if not self.proposal_manager:
                raise HTTPException(status_code=503, detail="Proposal manager not available")
            if status == "pending":
                proposals = self.proposal_manager.list_pending()
            else:
                proposals = self.proposal_manager.list_all()
            if status and status != "pending":
                proposals = [p for p in proposals if p.status == status]
            return {
                "proposals": [p.to_dict() for p in proposals],
                "total": len(proposals),
            }

        @app.get("/v1/proposals/{proposal_id}")
        async def get_proposal(proposal_id: str):
            """Get full proposal detail including diff and analysis."""
            if not self.proposal_manager:
                raise HTTPException(status_code=503, detail="Proposal manager not available")
            proposal = self.proposal_manager.get(proposal_id)
            if not proposal:
                raise HTTPException(status_code=404, detail=f"Proposal {proposal_id} not found")
            return proposal.to_dict()

        @app.post("/v1/proposals/{proposal_id}/approve")
        async def approve_proposal(proposal_id: str):
            """Approve a proposal — merge its branch into current branch."""
            if not self.proposal_manager:
                raise HTTPException(status_code=503, detail="Proposal manager not available")
            try:
                proposal = self.proposal_manager.approve(proposal_id)
                return {"status": "approved", "proposal": proposal.to_dict()}
            except KeyError:
                raise HTTPException(status_code=404, detail=f"Proposal {proposal_id} not found")
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc))
            except RuntimeError as exc:
                raise HTTPException(status_code=409, detail=str(exc))

        @app.post("/v1/proposals/{proposal_id}/reject")
        async def reject_proposal(proposal_id: str):
            """Reject a proposal — discard branch."""
            if not self.proposal_manager:
                raise HTTPException(status_code=503, detail="Proposal manager not available")
            try:
                proposal = self.proposal_manager.reject(proposal_id)
                return {"status": "rejected", "proposal": proposal.to_dict()}
            except KeyError:
                raise HTTPException(status_code=404, detail=f"Proposal {proposal_id} not found")
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc))

        # ---------------------------------------------------------------
        # Consciousness Dialogue (persistent user<->consciousness thread)
        # ---------------------------------------------------------------

        @app.post("/v1/consciousness/dialogue")
        async def consciousness_dialogue_reply(request: Request):
            """User replies to consciousness. Thread is append-only and undeletable."""
            if not self.consciousness_dialogue:
                raise HTTPException(status_code=503, detail="Consciousness dialogue not available")
            body = await request.json()
            text = body.get("text", "").strip()
            if not text:
                raise HTTPException(status_code=400, detail="text required")
            msg = self.consciousness_dialogue.reply(text)
            # Feed reply into consciousness so it can process it
            if self.inner_monologue:
                self.inner_monologue.on_dialogue_reply(text)
            return JSONResponse({"status": "ok", "message": msg})

        @app.get("/v1/consciousness/dialogue")
        async def consciousness_dialogue_history(request: Request):
            """Get dialogue history (cannot be deleted)."""
            if not self.consciousness_dialogue:
                raise HTTPException(status_code=503, detail="Consciousness dialogue not available")
            limit = int(request.query_params.get("limit", "50"))
            history = self.consciousness_dialogue.get_history(limit)
            return JSONResponse({"messages": history})

        # ---------------------------------------------------------------
        # Training / Fine-Tuning endpoints
        # ---------------------------------------------------------------

        @app.post("/v1/training/generate-data")
        async def training_generate_data():
            """Generate tool-calling training data."""
            from sovereign_titan.finetuning.data_generator import ToolTrainingDataGenerator
            try:
                generator = ToolTrainingDataGenerator(
                    output_dir=settings.TITAN_TRAINING_DATA_DIR,
                )
                path = generator.generate_all()
                # Count examples
                count = 0
                with open(path, "r", encoding="utf-8") as f:
                    for _ in f:
                        count += 1
                return {"path": path, "examples": count}
            except Exception as e:
                raise HTTPException(status_code=500, detail=str(e))

        @app.post("/v1/training/start")
        async def training_start():
            """Start fine-tuning in a background thread."""
            finetuning = getattr(self.titan, "finetuning", None)
            if not finetuning:
                raise HTTPException(status_code=503, detail="Fine-tuning pipeline not available")
            if finetuning.training_active:
                raise HTTPException(status_code=409, detail="Training already in progress")

            from sovereign_titan.finetuning.config import FineTuningConfig
            import threading

            config = FineTuningConfig.tool_calling_preset()
            config.output_dir = settings.TITAN_FINETUNED_MODEL_DIR
            data_path = os.path.join(settings.TITAN_TRAINING_DATA_DIR, "tool_calling.jsonl")

            if not os.path.exists(data_path):
                raise HTTPException(
                    status_code=404,
                    detail=f"Training data not found at {data_path}. Run /v1/training/generate-data first.",
                )

            def _run():
                finetuning.full_pipeline(data_path, config)

            thread = threading.Thread(target=_run, daemon=True)
            thread.start()
            return {"status": "started", "config": config.to_dict(), "data_path": data_path}

        @app.get("/v1/training/status")
        async def training_status():
            """Get training progress."""
            finetuning = getattr(self.titan, "finetuning", None)
            if not finetuning:
                raise HTTPException(status_code=503, detail="Fine-tuning pipeline not available")
            return finetuning.get_status()

        @app.post("/v1/training/validate")
        async def training_validate():
            """Run validation suite on the fine-tuned model."""
            finetuning = getattr(self.titan, "finetuning", None)
            if not finetuning:
                raise HTTPException(status_code=503, detail="Fine-tuning pipeline not available")

            from sovereign_titan.finetuning.validator import TrainingValidator

            merged_path = os.path.join(settings.TITAN_FINETUNED_MODEL_DIR, "merged")
            if not os.path.exists(merged_path):
                raise HTTPException(
                    status_code=404,
                    detail=f"No merged model found at {merged_path}. Run training first.",
                )

            load_result = finetuning.load_finetuned(merged_path)
            if not load_result.get("success"):
                raise HTTPException(status_code=500, detail=load_result.get("error", "Failed to load model"))

            validator = TrainingValidator(
                model=finetuning.model,
                tokenizer=finetuning.tokenizer,
                threshold=settings.TITAN_VALIDATION_THRESHOLD,
            )
            report = validator.run_all()
            return report.to_dict()

        @app.post("/v1/training/deploy")
        async def training_deploy():
            """Deploy a validated GGUF model."""
            finetuning = getattr(self.titan, "finetuning", None)
            if not finetuning:
                raise HTTPException(status_code=503, detail="Fine-tuning pipeline not available")

            gguf_path = os.path.join(settings.TITAN_FINETUNED_MODEL_DIR, "model.gguf")
            if not os.path.exists(gguf_path):
                raise HTTPException(
                    status_code=404,
                    detail=f"No GGUF model found at {gguf_path}. Run the full pipeline first.",
                )

            # Use fleet hot-swap if available
            fleet = getattr(self.titan, "model_fleet", None)
            result = finetuning.deploy(gguf_path, fleet=fleet, fleet_role="tool_calling")
            if not result.get("success"):
                raise HTTPException(status_code=500, detail=result.get("error", "Deployment failed"))
            return result

        @app.websocket("/ws/notifications")
        async def websocket_notifications(websocket: WebSocket):
            """Real-time push notifications for background task completions."""
            await websocket.accept()
            self._ws_clients.append(websocket)
            try:
                while True:
                    # Keep connection alive; client sends pings
                    await websocket.receive_text()
            except WebSocketDisconnect:
                pass
            finally:
                if websocket in self._ws_clients:
                    self._ws_clients.remove(websocket)

        @app.websocket("/ws/chat")
        async def websocket_chat(websocket: WebSocket):
            await websocket.accept()

            try:
                while True:
                    try:
                        data = await websocket.receive_json()
                    except Exception:
                        await websocket.send_json({"type": "error", "content": "Invalid JSON"})
                        continue

                    message = data.get("message", "").strip()
                    if not message:
                        await websocket.send_json({"type": "error", "content": "Empty message"})
                        continue

                    # Log to conversation memory
                    if self.conversation_memory:
                        try:
                            self.conversation_memory.add_turn("user", message)
                        except Exception:
                            pass

                    # Build context
                    ws_cognitive_ctx = ""
                    if self.inner_monologue:
                        try:
                            ws_cognitive_ctx = self.inner_monologue.get_cognitive_context(message)
                        except Exception as exc:
                            self.logger.debug("WS cognitive context failed: %s", exc)

                    response = ""
                    if self.react_agent:
                        try:
                            agent_ctx = ws_cognitive_ctx or None
                            result = self.react_agent.run(message, context=agent_ctx)
                            response = result.get("answer", "")
                        except Exception as proc_err:
                            response = f"Processing error: {proc_err}"
                    elif self.titan.cognitive_core:
                        try:
                            result = self.titan.process(message)
                            response = result.get("response", "")
                        except Exception as proc_err:
                            response = f"Processing error: {proc_err}"
                    else:
                        response = "Cognitive core not available"

                    # Log response to conversation memory
                    if self.conversation_memory and response:
                        try:
                            self.conversation_memory.add_turn("assistant", response)
                        except Exception:
                            pass

                    await websocket.send_json({
                        "type": "response",
                        "content": response,
                    })

            except WebSocketDisconnect:
                self.logger.info("WebSocket disconnected")
            except Exception as e:
                self.logger.error(f"WebSocket error: {e}")
                try:
                    await websocket.close()
                except Exception:
                    pass

    async def _stream_agent_response(
        self, task: str, system_prompt: Optional[str],
        completion_id: str, model: str,
        conv_ctx: str = "",
    ):
        """Stream ReAct agent steps as SSE events, then stream the final answer."""
        import queue as _queue

        loop = asyncio.get_event_loop()
        step_queue: _queue.Queue = _queue.Queue()

        def _run_agent():
            """Run the synchronous generator in a thread, pushing steps to a queue."""
            try:
                gen = self.react_agent.run_streaming(
                    task,
                    context=conv_ctx or None,
                    system_prompt_override=system_prompt,
                )
                for step in gen:
                    step_queue.put(step)
                step_queue.put(None)  # Sentinel: done
            except Exception as exc:
                step_queue.put({"type": "error", "content": str(exc)})
                step_queue.put(None)

        # Acquire GPU scheduler lock (P0_CRITICAL) so that:
        # 1. Concurrent chat requests queue instead of deadlocking on the
        #    LlamaCppBackend threading lock
        # 2. Consciousness sees skip_if_busy()=True and skips GPU fallback
        # 3. The non-streaming path already does this (line ~804)
        async with gpu_scheduler.acquire(P0_CRITICAL):
            agent_future = loop.run_in_executor(None, _run_agent)

            answer_text = ""

            try:
                while True:
                    # Poll the queue without blocking the event loop
                    step = None
                    while step is None:
                        try:
                            step = step_queue.get_nowait()
                        except _queue.Empty:
                            await asyncio.sleep(0.05)

                    if step is None:
                        break  # Sentinel — generator exhausted

                    if step["type"] == "error":
                        answer_text = f"An error occurred during tool execution: {step['content']}"
                        break

                    if step["type"] == "answer":
                        answer_text = step["content"]
                        break

                    # Emit status events with a dedicated "status" field
                    if step["type"] == "status":
                        chunk = {
                            "id": completion_id,
                            "object": "chat.completion.chunk",
                            "created": int(time.time()),
                            "model": model,
                            "choices": [{
                                "index": 0,
                                "delta": {"content": "", "status": step["content"]},
                                "finish_reason": None,
                            }],
                        }
                        yield f"data: {json.dumps(chunk)}\n\n"
                        continue

                    # Emit intermediate step as tool_meta SSE event
                    chunk = {
                        "id": completion_id,
                        "object": "chat.completion.chunk",
                        "created": int(time.time()),
                        "model": model,
                        "choices": [{
                            "index": 0,
                            "delta": {"content": "", "tool_meta": step},
                            "finish_reason": None,
                        }],
                    }
                    yield f"data: {json.dumps(chunk)}\n\n"
            except Exception as exc:
                self.logger.error(f"Agent streaming error: {exc}")
                answer_text = f"An error occurred during tool execution: {exc}"

            # Ensure the thread finishes before releasing the GPU lock
            await agent_future

        # Clean up answer text (strip <think> tags, ReAct markers, etc.)
        if answer_text:
            import re as _re
            answer_text = _re.sub(r'<think>.*?</think>\s*', '', answer_text, flags=_re.DOTALL)
            answer_text = _re.sub(r'\\boxed\{([^}]*)\}', r'\1', answer_text)
            answer_text = _re.sub(
                r'^(THOUGHT|ACTION|ACTION_INPUT|OBSERVATION)\s*:.*$',
                '', answer_text, flags=_re.MULTILINE | _re.IGNORECASE,
            )
            answer_text = _re.sub(r'\n{3,}', '\n\n', answer_text).strip()

        # Save to conversation memory
        if self.conversation_memory and answer_text:
            self.conversation_memory.add_turn("assistant", answer_text)

        # Stream the final answer as normal content deltas
        if answer_text:
            tokens = _tokenize_preserving_format(answer_text)
            for token in tokens:
                chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": model,
                    "choices": [{
                        "index": 0,
                        "delta": {"content": token},
                        "finish_reason": None,
                    }],
                }
                yield f"data: {json.dumps(chunk)}\n\n"
                if token != "\n":
                    await asyncio.sleep(0.02)

        # Final stop chunk
        final_chunk = {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": model,
            "choices": [{
                "index": 0,
                "delta": {},
                "finish_reason": "stop",
            }],
        }
        yield f"data: {json.dumps(final_chunk)}\n\n"
        yield "data: [DONE]\n\n"

    async def _stream_direct_response(
        self, task: str, system_prompt: Optional[str],
        completion_id: str, model: str,
        generate_fn=None, route_label: str = "direct",
        conv_ctx: str = "",
    ):
        """Stream a fleet/nexus response with thinking visibility.

        Calls the model once, extracts <think> blocks and THOUGHT: lines
        as visible thinking steps, then streams the cleaned answer.
        """
        loop = asyncio.get_event_loop()

        # Emit "thinking" status
        status_chunk = {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": model,
            "choices": [{
                "index": 0,
                "delta": {"content": "", "status": "thinking..."},
                "finish_reason": None,
            }],
        }
        yield f"data: {json.dumps(status_chunk)}\n\n"

        # Generate the full response
        try:
            async with gpu_scheduler.acquire(P0_CRITICAL):
                raw_text = await loop.run_in_executor(None, generate_fn)
        except Exception as exc:
            self.logger.error("Direct streaming error: %s", exc)
            raw_text = f"An error occurred: {exc}"

        if not raw_text:
            raw_text = ""

        # Extract <think>...</think> blocks as thought events
        import re as _re
        think_blocks = _re.findall(
            r'<think>(.*?)</think>', raw_text, flags=_re.DOTALL,
        )
        for thought in think_blocks:
            thought = thought.strip()
            if thought:
                thought_chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": model,
                    "choices": [{
                        "index": 0,
                        "delta": {
                            "content": "",
                            "tool_meta": {"type": "thought", "content": thought},
                        },
                        "finish_reason": None,
                    }],
                }
                yield f"data: {json.dumps(thought_chunk)}\n\n"

        # Extract THOUGHT: lines as thought events
        thought_lines = _re.findall(
            r'^THOUGHT:\s*(.+?)$', raw_text, flags=_re.MULTILINE | _re.IGNORECASE,
        )
        for tl in thought_lines:
            tl = tl.strip()
            if tl:
                thought_chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": model,
                    "choices": [{
                        "index": 0,
                        "delta": {
                            "content": "",
                            "tool_meta": {"type": "thought", "content": tl},
                        },
                        "finish_reason": None,
                    }],
                }
                yield f"data: {json.dumps(thought_chunk)}\n\n"

        # Clean the answer text
        answer_text = _re.sub(
            r'<think>.*?</think>\s*', '', raw_text, flags=_re.DOTALL,
        )
        answer_text = _re.sub(r'\\boxed\{([^}]*)\}', r'\1', answer_text)
        answer_text = _re.sub(
            r'^(THOUGHT|ACTION|ACTION_INPUT|OBSERVATION|ANSWER)\s*:.*$',
            '', answer_text, flags=_re.MULTILINE | _re.IGNORECASE,
        )
        answer_text = _re.sub(r'\n{3,}', '\n\n', answer_text).strip()

        # Trim repetitive output
        answer_text = _trim_repetitive_output(answer_text)

        # Save to conversation memory
        if self.conversation_memory and answer_text:
            self.conversation_memory.add_turn("assistant", answer_text)

        # Stream answer as word-level tokens
        if answer_text:
            tokens = _tokenize_preserving_format(answer_text)
            for token in tokens:
                chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": model,
                    "choices": [{
                        "index": 0,
                        "delta": {"content": token},
                        "finish_reason": None,
                    }],
                }
                yield f"data: {json.dumps(chunk)}\n\n"
                if token != "\n":
                    await asyncio.sleep(0.02)

        # Final stop chunk
        final_chunk = {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": model,
            "choices": [{
                "index": 0,
                "delta": {},
                "finish_reason": "stop",
            }],
        }
        yield f"data: {json.dumps(final_chunk)}\n\n"
        yield "data: [DONE]\n\n"

    async def _stream_deep_analysis_response(
        self, task: str, system_prompt: Optional[str],
        completion_id: str, model: str,
    ):
        """Stream deep analysis pipeline phases as SSE events."""
        model_nexus = None
        if self.titan.cognitive_core and hasattr(self.titan.cognitive_core, 'model_nexus'):
            model_nexus = self.titan.cognitive_core.model_nexus

        if not model_nexus:
            error_chunk = {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "created": int(time.time()),
                "model": model,
                "choices": [{"index": 0, "delta": {"content": "Model not available for deep analysis."}, "finish_reason": "stop"}],
            }
            yield f"data: {json.dumps(error_chunk)}\n\n"
            yield "data: [DONE]\n\n"
            return

        pipeline = DeepAnalysisPipeline(model_nexus, self.tool_registry, self.vector_store)

        # Wire subsystems from the main titan instance so the pipeline
        # has access to ledger, workspace, skills, distiller, etc.
        titan = self.titan
        parent_deep = getattr(titan, 'deep_analysis', None)
        if parent_deep:
            for attr in (
                '_context_ledger', '_workspace', '_skill_registry',
                '_prompt_compiler', '_prompt_registry',
                'tool_memory', 'inner_monologue', 'distiller',
                '_knowledge_graph',
            ):
                val = getattr(parent_deep, attr, None)
                if val:
                    setattr(pipeline, attr, val)

        loop = asyncio.get_event_loop()
        gen = pipeline.run_streaming(task, system_prompt_override=system_prompt)

        answer_text = ""

        def _next(g):
            try:
                return next(g)
            except StopIteration:
                return None

        try:
            while True:
                async with gpu_scheduler.acquire(P0_CRITICAL):
                    step = await loop.run_in_executor(None, _next, gen)
                if step is None:
                    break

                if step["type"] == "answer":
                    answer_text = step["content"]
                    break

                # Emit phase/tool events as tool_meta SSE event
                chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": model,
                    "choices": [{
                        "index": 0,
                        "delta": {"content": "", "tool_meta": step},
                        "finish_reason": None,
                    }],
                }
                yield f"data: {json.dumps(chunk)}\n\n"
        except Exception as exc:
            self.logger.error(f"Deep analysis streaming error: {exc}")
            answer_text = f"An error occurred during deep analysis: {exc}"

        # Save to conversation memory
        if self.conversation_memory and answer_text:
            self.conversation_memory.add_turn("assistant", answer_text)

        # Stream the final answer as normal content deltas
        if answer_text:
            tokens = _tokenize_preserving_format(answer_text)
            for token in tokens:
                chunk = {
                    "id": completion_id,
                    "object": "chat.completion.chunk",
                    "created": int(time.time()),
                    "model": model,
                    "choices": [{
                        "index": 0,
                        "delta": {"content": token},
                        "finish_reason": None,
                    }],
                }
                yield f"data: {json.dumps(chunk)}\n\n"
                if token != "\n":
                    await asyncio.sleep(0.02)

        # Final stop chunk
        final_chunk = {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": model,
            "choices": [{
                "index": 0,
                "delta": {},
                "finish_reason": "stop",
            }],
        }
        yield f"data: {json.dumps(final_chunk)}\n\n"
        yield "data: [DONE]\n\n"

    async def _stream_response(self, text: str, completion_id: str, model: str):
        """Stream response as SSE events."""
        tokens = _tokenize_preserving_format(text)

        for token in tokens:
            chunk = {
                "id": completion_id,
                "object": "chat.completion.chunk",
                "created": int(time.time()),
                "model": model,
                "choices": [{
                    "index": 0,
                    "delta": {"content": token},
                    "finish_reason": None,
                }],
            }
            yield f"data: {json.dumps(chunk)}\n\n"
            if token != "\n":
                await asyncio.sleep(0.02)

        final_chunk = {
            "id": completion_id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": model,
            "choices": [{
                "index": 0,
                "delta": {},
                "finish_reason": "stop",
            }],
        }
        yield f"data: {json.dumps(final_chunk)}\n\n"
        yield "data: [DONE]\n\n"

    def run(self, host: Optional[str] = None, port: Optional[int] = None):
        """Run the API server."""
        if not FASTAPI_AVAILABLE:
            self.logger.error("FastAPI not available. Install: pip install fastapi uvicorn")
            return

        host = host or settings.TITAN_API_HOST
        port = port or settings.TITAN_API_PORT
        self.logger.info(f"Starting Sovereign Titan API on {host}:{port}")
        uvicorn.run(self.app, host=host, port=port)

    async def run_async(self, host: Optional[str] = None, port: Optional[int] = None):
        """Run the API server asynchronously."""
        if not FASTAPI_AVAILABLE:
            self.logger.error("FastAPI not available")
            return

        host = host or settings.TITAN_API_HOST
        port = port or settings.TITAN_API_PORT
        config = uvicorn.Config(self.app, host=host, port=port)
        server = uvicorn.Server(config)
        await server.serve()

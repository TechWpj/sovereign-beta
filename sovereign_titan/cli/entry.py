"""CLI entry point for Sovereign Titan."""
from __future__ import annotations

import asyncio
import json
import os
import secrets
import sys
from typing import Any, Dict, Optional

from sovereign_titan import settings

# FastAPI availability check
try:
    from fastapi import FastAPI  # noqa: F401
    FASTAPI_AVAILABLE = True
except ImportError:
    FASTAPI_AVAILABLE = False


def create_enhanced_titan(config: Optional[Dict] = None):
    """
    Create an enhanced Sovereign Titan instance with ALL capabilities.

    Includes:
    - Tool registry with ReAct agent
    - Vector memory store with RAG pipeline
    - Multi-agent orchestration system
    - Vision engine for multimodal
    - Observability stack (metrics, logging, health)
    - Plugin manager
    - Autonomous task runner
    - Document ingestion pipeline
    - Voice interface
    - Computer use (desktop + browser)
    - MCP client support
    - Speculative decoding (when enabled)
    - Web UI dashboard
    - API server
    """
    from sovereign_titan.kernel.v101 import SovereignTitanV101Unified
    from sovereign_titan.tools.registry import ToolRegistry
    from sovereign_titan.tools.rag_tool import RAGQueryTool
    from sovereign_titan.memory.vector_store import VectorMemoryStore
    from sovereign_titan.memory.conversation import ConversationMemory
    from sovereign_titan.memory.rag import RAGPipeline
    from sovereign_titan.agents.react import ReActAgent
    from sovereign_titan.agents.tool_memory import ToolOutcomeMemory
    from sovereign_titan.agents.orchestrator import AgentOrchestrator
    from sovereign_titan.vision.engine import VisionEngine
    from sovereign_titan.observability.stack import ObservabilityStack
    from sovereign_titan.plugins.manager import PluginManager
    from sovereign_titan.autonomous.runner import AutonomousRunner
    from sovereign_titan.documents.pipeline import DocumentIngestionPipeline
    from sovereign_titan.voice.interface import VoiceInterface
    from sovereign_titan.computer_use.interface import ComputerUseInterface
    from sovereign_titan.mcp.manager import MCPManager
    from sovereign_titan.api.server import TitanAPIServer
    from sovereign_titan.web_ui.server import WebUIServer
    from sovereign_titan.knowledge.graph import KnowledgeGraph
    from sovereign_titan.workflows.engine import WorkflowEngine
    from sovereign_titan.database.manager import DatabaseManager
    from sovereign_titan.finetuning.pipeline import FineTuningPipeline
    from sovereign_titan.email_calendar.assistant import EmailCalendarAssistant
    from sovereign_titan.routing.router import ModelRouter
    from sovereign_titan.image_gen.generator import ImageGenerator
    from sovereign_titan.self_improvement.engine import SelfImprovementEngine
    from sovereign_titan.agents.deep_analysis import DeepAnalysisPipeline
    from sovereign_titan.system.hardware_map import HardwareMapper
    from sovereign_titan.system.app_discovery import AppDiscovery
    from sovereign_titan.cognitive.inner_monologue import InnerMonologue
    from sovereign_titan.autonomous.background_tasks import BackgroundTaskManager

    # When legacy fleet mode is enabled, prevent the default ModelNexus from
    # loading a model (it would waste VRAM). The fleet will replace it after init.
    if settings.TITAN_FLEET_ENABLED:
        config = config or {}
        config.setdefault("cognitive_engines", {})
        config["cognitive_engines"]["model_nexus"] = {"backend": "simulation"}

    titan = SovereignTitanV101Unified(config)

    # Core components
    titan.vector_store = VectorMemoryStore()
    titan.tool_registry = ToolRegistry()
    titan.conversation_memory = ConversationMemory(titan.vector_store)

    # Wire up RAG tool
    rag_tool = titan.tool_registry.get("memory_search")
    if rag_tool and isinstance(rag_tool, RAGQueryTool):
        rag_tool.set_memory_store(titan.vector_store)

    # Vision engine
    titan.vision = VisionEngine(
        titan.cognitive_core.model_nexus if titan.cognitive_core else None
    )

    # Model Router (used by legacy fleet mode if enabled)
    titan.router = ModelRouter()

    # ---------------------------------------------------------------
    # Tool outcome memory (persists tool success/failure knowledge)
    # ---------------------------------------------------------------
    titan.tool_memory = ToolOutcomeMemory("./tool_outcomes.json")

    # ---------------------------------------------------------------
    # Model wiring (single model by default; legacy fleet optional)
    # ---------------------------------------------------------------
    titan.model_fleet = None

    if settings.TITAN_FLEET_ENABLED:
        from sovereign_titan.cognitive.model_fleet import ModelFleet

        fleet = ModelFleet(router=titan.router)
        titan.model_fleet = fleet

        # Role-locked proxies for each consumer
        tool_model = fleet.get_model("tool_calling")
        reasoning_model = fleet.get_model("reasoning")
        coding_model = fleet.get_model("coding")

        titan.react_agent = ReActAgent(
            tool_model, titan.tool_registry, max_iterations=15,
            tool_memory=titan.tool_memory,
        )
        titan.react_agent.coding_model = coding_model
        titan.deep_analysis = DeepAnalysisPipeline(
            reasoning_model, titan.tool_registry, titan.vector_store,
            tool_memory=titan.tool_memory,
        )
        titan.rag_pipeline = RAGPipeline(reasoning_model, titan.vector_store)
        titan.orchestrator = AgentOrchestrator(reasoning_model, titan.tool_registry)
        titan.autonomous_runner = AutonomousRunner(reasoning_model, titan.tool_registry, titan.orchestrator)

        # Replace the cognitive core's model_nexus with auto-routing fleet
        if titan.cognitive_core:
            titan.cognitive_core.model_nexus = fleet

    elif titan.cognitive_core and hasattr(titan.cognitive_core, 'model_nexus'):
        model = titan.cognitive_core.model_nexus

        # Initialize Titan-Worker (3B CPU) in background if swarm enabled
        if settings.TITAN_SWARM_ENABLED:
            model.init_worker()

        titan.react_agent = ReActAgent(
            model, titan.tool_registry, max_iterations=15,
            tool_memory=titan.tool_memory,
        )
        titan.react_agent.coding_model = model
        titan.deep_analysis = DeepAnalysisPipeline(
            model, titan.tool_registry, titan.vector_store,
            tool_memory=titan.tool_memory,
        )
        titan.rag_pipeline = RAGPipeline(model, titan.vector_store)
        titan.orchestrator = AgentOrchestrator(model, titan.tool_registry)
        titan.autonomous_runner = AutonomousRunner(model, titan.tool_registry, titan.orchestrator)

    else:
        # Neither fleet nor cognitive core available — set attributes to None
        # so downstream code can safely check rather than AttributeError
        titan.react_agent = None
        titan.deep_analysis = None
        titan.rag_pipeline = None
        titan.orchestrator = None
        titan.autonomous_runner = None
        INTERNAL_LOG.warn("Entry", "No model available — agents not initialized")

    # Document ingestion
    titan.ingestion = DocumentIngestionPipeline(titan.vector_store)

    # Voice interface
    # Parse input device setting (int index or string name)
    _raw_dev = settings.TITAN_VOICE_INPUT_DEVICE.strip()
    _input_device: int | str | None = None
    if _raw_dev:
        try:
            _input_device = int(_raw_dev)
        except ValueError:
            _input_device = _raw_dev

    titan.voice = VoiceInterface(
        whisper_model=settings.TITAN_VOICE_WHISPER_MODEL,
        wake_word=settings.TITAN_VOICE_WAKE_WORD or None,
        listen_duration=settings.TITAN_VOICE_LISTEN_DURATION,
        input_device=_input_device,
        energy_threshold=settings.TITAN_VOICE_ENERGY_THRESHOLD,
    )
    if settings.TITAN_VOICE_CONTINUOUS_LISTENING:
        titan.voice.listening = True
    if settings.TITAN_VOICE_AUTO_RESPOND:
        titan.voice.auto_respond = True

    # Computer use
    titan.computer = ComputerUseInterface(titan.vision)

    # Wire computer interface into ReAct agent for visual verification
    if hasattr(titan, 'react_agent') and titan.react_agent:
        titan.react_agent.computer_interface = titan.computer

    # Wire computer interface into screen_interact tool
    screen_tool = titan.tool_registry.get("screen_interact")
    if screen_tool:
        screen_tool.set_computer_interface(titan.computer)

    # Wire computer interface into browser_interact tool
    browser_tool = titan.tool_registry.get("browser_interact")
    if browser_tool:
        browser_tool.set_computer_interface(titan.computer)

    # MCP manager
    titan.mcp = MCPManager()

    # Observability
    titan.observability = ObservabilityStack("sovereign_titan")

    titan.observability.health.register(
        "cognitive_core",
        lambda: titan.cognitive_core is not None
    )
    titan.observability.health.register(
        "vector_store",
        lambda: titan.vector_store is not None
    )
    titan.observability.health.register(
        "tools",
        lambda: len(titan.tool_registry.list_tools()) > 0
    )

    # Plugin manager
    titan.plugins = PluginManager()

    # Novelty Gate (LLM-powered novelty + hallucination filter)
    from sovereign_titan.cognitive.novelty_gate import NoveltyGate
    titan._novelty_gate = NoveltyGate()

    # Consciousness (Inner Monologue) — must be before API server so it picks them up
    if settings.TITAN_CONSCIOUSNESS_ENABLED:
        titan.inner_monologue = InnerMonologue(config={
            "idle_interval": settings.TITAN_CONSCIOUSNESS_INTERVAL,
            "min_interval": 60,
            "max_tokens": settings.TITAN_CONSCIOUSNESS_MAX_TOKENS,
        })
    else:
        titan.inner_monologue = None

    # Background Task Manager
    titan.bg_manager = BackgroundTaskManager()

    # Wire bg_manager into react_agent for HUD header
    if hasattr(titan, 'react_agent') and titan.react_agent:
        titan.react_agent._bg_manager = titan.bg_manager

    # Wire InferenceCache into model nexus
    try:
        from sovereign_titan.cognitive.inference_cache import InferenceCache
        if titan.cognitive_core and hasattr(titan.cognitive_core, 'model_nexus'):
            titan.cognitive_core.model_nexus._cache = InferenceCache()
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("InferenceCache init failed: %s", exc)

    # Wire ConversationSession into react_agent (multi-turn memory pipeline)
    try:
        from sovereign_titan.memory.session import ConversationSession
        if hasattr(titan, 'react_agent') and titan.react_agent:
            titan.react_agent._session = ConversationSession(
                conversation_memory=titan.conversation_memory,
                vector_store=titan.vector_store,
            )
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("ConversationSession init failed: %s", exc)

    # Wire PromptCompiler into react_agent (adaptive token budgeting)
    try:
        from sovereign_titan.agents.prompt_compiler import PromptCompiler
        if hasattr(titan, 'react_agent') and titan.react_agent:
            ctx_len = settings.TITAN_CONTEXT_LENGTH
            titan.react_agent._prompt_compiler = PromptCompiler(
                max_context=ctx_len,
                reserve=settings.TITAN_PROMPT_BUDGET_RESERVE,
            )
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("PromptCompiler init failed: %s", exc)

    # Wire Tri-Graph ContextPagingManager into react_agent
    try:
        from sovereign_titan.memory.memory_manager import ContextPagingManager
        if hasattr(titan, 'react_agent') and titan.react_agent:
            kg = getattr(titan, 'knowledge_graph', None)
            titan.react_agent._context_pager = ContextPagingManager(
                knowledge_graph=kg,
                max_context_tokens=settings.TITAN_CONTEXT_LENGTH,
            )
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("ContextPagingManager init failed: %s", exc)

    # Wire DocCheckTracker into react_agent (mid-flight doc verification)
    try:
        from sovereign_titan.agents.doc_check import DocCheckTracker
        if hasattr(titan, 'react_agent') and titan.react_agent:
            pager = getattr(titan.react_agent, '_context_pager', None)
            titan.react_agent._doc_checker = DocCheckTracker(
                check_interval=3,
                context_pager=pager,
            )
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("DocCheckTracker init failed: %s", exc)

    # Wire MCTSSandboxEngine into react_agent (sequential code verification)
    try:
        from sovereign_titan.agents.mcts_sandbox import MCTSSandboxEngine
        from sovereign_titan import settings as _mcts_settings
        if (hasattr(titan, 'react_agent') and titan.react_agent
                and _mcts_settings.TITAN_MCTS_ENABLED):
            titan.react_agent._mcts_engine = MCTSSandboxEngine(model=model)
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("MCTSSandboxEngine init failed: %s", exc)

    # Wire PromptRegistry into react_agent (Improvement 6)
    try:
        from sovereign_titan.prompts.registry import PromptRegistry
        if hasattr(titan, 'react_agent') and titan.react_agent:
            titan.react_agent._prompt_registry = PromptRegistry()
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("PromptRegistry init failed: %s", exc)

    # Wire SkillRegistry into react_agent (loads *skill*.txt files for task-specific guidance)
    try:
        from sovereign_titan.prompts.skill_registry import SkillRegistry
        if hasattr(titan, 'react_agent') and titan.react_agent:
            titan.react_agent._skill_registry = SkillRegistry()
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("SkillRegistry init failed: %s", exc)

    # Wire ObservationDistiller into react_agent (Phase 3: compresses long observations)
    try:
        from sovereign_titan.agents.distiller import ObservationDistiller
        if hasattr(titan, 'react_agent') and titan.react_agent:
            # Prefer fleet reasoning model if available, else main model
            distill_model = None
            if settings.TITAN_FLEET_ENABLED and titan.model_fleet:
                distill_model = titan.model_fleet.get_model("reasoning")
            if distill_model is None:
                distill_model = getattr(titan.react_agent, 'coding_model', None)
            titan.react_agent.distiller = ObservationDistiller(model=distill_model)
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("ObservationDistiller init failed: %s", exc)

    # Wire consciousness into agents created before inner_monologue existed
    if hasattr(titan, 'react_agent') and titan.react_agent and titan.inner_monologue:
        titan.react_agent.inner_monologue = titan.inner_monologue
    if hasattr(titan, 'deep_analysis') and titan.deep_analysis and titan.inner_monologue:
        titan.deep_analysis.inner_monologue = titan.inner_monologue
    if hasattr(titan, 'deep_analysis') and titan.deep_analysis and titan.tool_memory:
        titan.deep_analysis.tool_memory = titan.tool_memory

    # Wire skill/prompt infrastructure into DeepAnalysis so per-phase agents get skills
    if hasattr(titan, 'deep_analysis') and titan.deep_analysis:
        if hasattr(titan, 'react_agent') and titan.react_agent:
            for attr in ('_skill_registry', '_prompt_compiler', '_prompt_registry'):
                val = getattr(titan.react_agent, attr, None)
                if val:
                    setattr(titan.deep_analysis, attr, val)

    # Wire ObservationDistiller into DeepAnalysis (Risk Fix: prevents hallucination poisoning)
    if hasattr(titan, 'deep_analysis') and titan.deep_analysis:
        if hasattr(titan, 'react_agent') and titan.react_agent:
            distiller = getattr(titan.react_agent, 'distiller', None)
            if distiller:
                titan.deep_analysis.distiller = distiller

    # Wire MapReduceResearchDAG for factual research tasks (Phase 4)
    try:
        from sovereign_titan.agents.research_dag import MapReduceResearchDAG
        if hasattr(titan, 'deep_analysis') and titan.deep_analysis:
            distiller = getattr(titan.deep_analysis, 'distiller', None)
            titan.research_dag = MapReduceResearchDAG(
                model_nexus=titan.deep_analysis.model,
                tool_registry=titan.tool_registry,
                distiller=distiller,
            )
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("MapReduceResearchDAG init failed: %s", exc)
        titan.research_dag = None

    # ---------------------------------------------------------------
    # Semantic Tool Routing (Phase 4)
    # ---------------------------------------------------------------
    if settings.TITAN_SEMANTIC_ROUTING:
        try:
            from sovereign_titan.routing.embeddings import SemanticToolMatcher, SemanticTaskClassifier
            if hasattr(titan, 'react_agent') and titan.react_agent:
                matcher = SemanticToolMatcher(titan.tool_registry)
                if matcher.initialize():
                    titan.react_agent._semantic_matcher = matcher

                classifier = SemanticTaskClassifier()
                if classifier.initialize():
                    titan.react_agent._semantic_classifier = classifier
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("Semantic routing init failed: %s", exc)

    # ---------------------------------------------------------------
    # DAG Task Execution (Phase 5)
    # ---------------------------------------------------------------
    if settings.TITAN_DAG_ENABLED:
        try:
            from sovereign_titan.agents.task_planner import TaskPlanner
            from sovereign_titan.agents.dag_executor import DAGExecutor
            if hasattr(titan, 'react_agent') and titan.react_agent:
                # Use fleet reasoning model for planning if available
                plan_model = None
                if settings.TITAN_FLEET_ENABLED and titan.model_fleet:
                    plan_model = titan.model_fleet.get_model("reasoning")
                if plan_model is None and titan.cognitive_core:
                    plan_model = titan.cognitive_core.model_nexus
                if plan_model:
                    titan.react_agent._task_planner = TaskPlanner(plan_model, titan.tool_registry)
                    dag_exec = DAGExecutor()
                    # Wire ledger + distiller into DAG executor (if available later)
                    titan._dag_executor_ref = dag_exec
                    titan.react_agent._dag_executor = dag_exec
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("DAG executor init failed: %s", exc)

    # ---------------------------------------------------------------
    # UI Automation Tools (Phase 6)
    # ---------------------------------------------------------------
    if settings.TITAN_UI_AUTOMATION:
        try:
            from sovereign_titan.tools.ui_inspect import UIInspectTool
            from sovereign_titan.tools.verify_screen import VerifyScreenTool

            ui_tool = UIInspectTool()
            titan.tool_registry.register(ui_tool)

            verify_tool = VerifyScreenTool()
            # Wire desktop controller and vision engine
            if hasattr(titan, 'computer') and titan.computer:
                desktop_ctrl = getattr(titan.computer, 'desktop', None)
                if desktop_ctrl:
                    verify_tool.set_desktop_controller(desktop_ctrl)
            verify_tool.set_vision_engine(titan.vision)
            titan.tool_registry.register(verify_tool)
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("UI automation tools init failed: %s", exc)

    # ---------------------------------------------------------------
    # Context Ledger + Hierarchical Workspace
    # ---------------------------------------------------------------
    try:
        from sovereign_titan.memory.ledger import ContextLedger
        from sovereign_titan.memory.ledger_workspace import LedgerWorkspace
        from sovereign_titan.tools.ledger_tool import LedgerReadTocTool, LedgerReadSectionTool, LedgerWriteTool

        # Create hierarchical workspace manager
        workspace = LedgerWorkspace(
            root_dir=settings.TITAN_WORKSPACE_ROOT,
            disk_budget_gb=settings.TITAN_WORKSPACE_DISK_BUDGET_GB,
            max_section_size=settings.TITAN_WORKSPACE_MAX_SECTION_SIZE,
        )
        titan.workspace = workspace

        # Active ledger lives at workspace root (backwards-compatible)
        ledger = ContextLedger(
            filepath=os.path.join(settings.TITAN_WORKSPACE_ROOT, "active_ledger.md"),
            max_section_size=settings.TITAN_WORKSPACE_MAX_SECTION_SIZE,
        )
        titan.context_ledger = ledger

        toc_tool = LedgerReadTocTool(ledger)
        section_tool = LedgerReadSectionTool(ledger)
        write_tool = LedgerWriteTool(ledger)
        titan.tool_registry.register(toc_tool)
        titan.tool_registry.register(section_tool)
        titan.tool_registry.register(write_tool)
        import logging as _log
        _log.getLogger("entry").info(
            "Context ledger + workspace initialized: %s (budget: %.0fGB)",
            settings.TITAN_WORKSPACE_ROOT,
            settings.TITAN_WORKSPACE_DISK_BUDGET_GB,
        )

        # Wire into react agent, deep analysis, and DAG executor
        if hasattr(titan, 'react_agent') and titan.react_agent:
            titan.react_agent._context_ledger = ledger
            titan.react_agent._workspace = workspace
        if hasattr(titan, 'deep_analysis') and titan.deep_analysis:
            titan.deep_analysis._context_ledger = ledger
            titan.deep_analysis._workspace = workspace
        dag_ref = getattr(titan, '_dag_executor_ref', None)
        if dag_ref:
            dag_ref.set_ledger(ledger)
            # Also wire distiller into DAG executor
            distiller = getattr(titan.react_agent, 'distiller', None) if hasattr(titan, 'react_agent') else None
            if distiller:
                dag_ref.set_distiller(distiller)

        # Consciousness ledger for InnerMonologue (wired later in wire_subsystems)
        titan._consciousness_ledger = workspace.get_consciousness_env()

        # Consciousness dialogue (persistent user<->consciousness thread)
        try:
            from sovereign_titan.cognitive.consciousness_dialogue import ConsciousnessDialogue
            dialogue_ledger = workspace.get_consciousness_dialogue()
            titan.consciousness_dialogue = ConsciousnessDialogue(dialogue_ledger)
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("ConsciousnessDialogue init failed: %s", exc)
            titan.consciousness_dialogue = None

    except Exception as exc:
        import logging
        logging.getLogger("entry").warning("Context ledger init failed: %s", exc)
        titan.context_ledger = None
        titan.workspace = None
        titan._consciousness_ledger = None

    # User Profile Manager — encrypted credential store
    titan.user_profile = None
    admin_key = getattr(settings, 'TITAN_ADMIN_KEY', None) or os.environ.get("TITAN_ADMIN_KEY")
    if admin_key:
        try:
            from sovereign_titan.user.profile import UserProfileManager
            titan.user_profile = UserProfileManager(settings.TITAN_USER_PROFILE_PATH, admin_key)
            # Wire into credentials tool
            creds_tool = titan.tool_registry.get("user_credentials")
            if creds_tool and titan.user_profile:
                creds_tool.set_profile_manager(titan.user_profile)
            # Wire into ReAct agent
            if hasattr(titan, 'react_agent') and titan.react_agent:
                titan.react_agent.user_profile = titan.user_profile
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("UserProfileManager init failed: %s", exc)
    else:
        import logging
        logging.getLogger("entry").debug("No TITAN_ADMIN_KEY — user profile disabled")

    # Automation engine — deterministic browser automation
    titan.automation_engine = None
    try:
        from sovereign_titan.automation.engine import AutomationEngine
        titan.automation_engine = AutomationEngine(
            tool_registry=titan.tool_registry,
            user_profile=titan.user_profile,
            model_nexus=getattr(titan, 'model_nexus',
                        getattr(getattr(titan, 'cognitive_core', None), 'model_nexus', None)),
        )
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("AutomationEngine init failed: %s", exc)

    # API server
    titan.api_server = TitanAPIServer(titan)

    # Web UI
    if FASTAPI_AVAILABLE and titan.api_server.app:
        titan.web_ui = WebUIServer(titan.api_server)
        titan.web_ui.register_routes(titan.api_server.app)

    # Knowledge Graph (with persistence)
    titan.knowledge_graph = KnowledgeGraph(persist_path=settings.TITAN_KNOWLEDGE_PERSIST_PATH)

    # Workflow Engine
    titan.workflows = WorkflowEngine(titan)

    # Database Manager
    if titan.cognitive_core:
        titan.database = DatabaseManager(titan.cognitive_core.model_nexus)
    else:
        titan.database = DatabaseManager()

    # Fine-tuning Pipeline
    titan.finetuning = FineTuningPipeline()

    # Email/Calendar Assistant
    if titan.cognitive_core:
        titan.assistant = EmailCalendarAssistant(titan.cognitive_core.model_nexus)
    else:
        titan.assistant = EmailCalendarAssistant()

    # Model Router already created above

    # Image Generator
    titan.image_gen = ImageGenerator()

    # Self-Improvement Engine
    titan.self_improve = SelfImprovementEngine(
        titan.cognitive_core.model_nexus if titan.cognitive_core else None,
        titan.vector_store
    )

    # Wire self-improvement into ReAct agent
    if hasattr(titan, 'react_agent') and titan.react_agent:
        titan.react_agent.self_improvement = titan.self_improve

    # Hardware Map
    try:
        hw_mapper = HardwareMapper()
        titan.hardware_map = hw_mapper.build_map()
    except Exception:
        titan.hardware_map = {}

    # App Discovery — dynamic program resolution
    try:
        titan.app_discovery = AppDiscovery()
        titan.app_discovery.scan()

        # Wire into system_control tool
        sysctl_tool = titan.tool_registry.get("system_control")
        if sysctl_tool:
            sysctl_tool.set_app_discovery(titan.app_discovery)

        # Wire into ReAct agent for prompt context
        if hasattr(titan, 'react_agent') and titan.react_agent:
            titan.react_agent.app_discovery = titan.app_discovery
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("AppDiscovery init failed: %s", exc)
        titan.app_discovery = None

    # Execution Path Router — deterministic multi-step workflows
    try:
        from sovereign_titan.agents.execution_paths import ExecutionPathRouter
        persist_dir = os.path.dirname(settings.TITAN_KNOWLEDGE_PERSIST_PATH or ".")
        path_router = ExecutionPathRouter(
            tool_registry=titan.tool_registry,
            model_nexus=getattr(titan, 'model_nexus', None),
            app_discovery=getattr(titan, 'app_discovery', None),
            persist_dir=persist_dir or ".",
        )
        if hasattr(titan, 'react_agent') and titan.react_agent:
            titan.react_agent.execution_path_router = path_router
        titan.execution_path_router = path_router
        # Wire tool_memory into execution path router for per-tool outcome tracking
        if hasattr(titan, 'tool_memory') and titan.tool_memory:
            path_router._tool_memory = titan.tool_memory

        # Wire SkillRegistry into the execution path router so document
        # generation can use skill content for professional formatting.
        _skill_reg = getattr(
            getattr(titan, 'react_agent', None), '_skill_registry', None
        )
        if _skill_reg:
            path_router._skill_registry = _skill_reg

        # Wire the semantic embedding model into the path router so it
        # can match semantic_intents on execution paths.  The matcher is
        # initialised earlier (Semantic Routing section) but the path
        # router only exists now — deferred wiring avoids a timing gap.
        _matcher = getattr(
            getattr(titan, 'react_agent', None), '_semantic_matcher', None
        )
        if _matcher and getattr(_matcher, '_model', None):
            path_router.set_semantic_model(_matcher._model)
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("ExecutionPathRouter init failed: %s", exc)
        titan.execution_path_router = None

    # Autonomy Engine
    from sovereign_titan.cognitive.autonomy import AutonomyEngine
    if titan.cognitive_core and hasattr(titan.cognitive_core, 'metabolism'):
        titan.autonomy = AutonomyEngine(
            config={"max_depth": 5, "rate_limit": 30,
                    "max_active_goals": settings.TITAN_MAX_ACTIVE_GOALS,
                    "goal_stale_seconds": settings.TITAN_GOAL_STALE_SECONDS,
                    "goal_similarity_threshold": settings.TITAN_GOAL_SIMILARITY_THRESHOLD},
            metabolism=titan.cognitive_core.metabolism,
            persist_path=settings.TITAN_GOALS_PERSIST_PATH,
            vector_store=titan.vector_store,
        )
    else:
        titan.autonomy = None

    # Consciousness Engine (global workspace)
    from sovereign_titan.cognitive.consciousness import ConsciousnessEngine
    titan.consciousness_engine = ConsciousnessEngine(config={
        "workspace_size": 7,
        "broadcast_threshold": 0.6,
    })

    # Register default workflows
    from sovereign_titan.workflows.triggers import ScheduleTrigger, EventTrigger
    from sovereign_titan.workflows.actions import NotifyAction
    try:
        kg_wf = titan.workflows.create_workflow("kg_autosave", "Auto-save knowledge graph")
        kg_wf.add_trigger(ScheduleTrigger("every 30 minutes"))
        kg_wf.add_action(NotifyAction("log", "Knowledge graph auto-saved"))

        learn_wf = titan.workflows.create_workflow("conversation_learning", "Queue learning after conversation")
        learn_wf.add_trigger(EventTrigger("conversation_end"))
        learn_wf.add_action(NotifyAction("log", "Conversation ended — learning queued"))
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("Workflow registration error: %s", exc)

    # Wire KnowledgeGraph into agents for entity extraction
    kg = getattr(titan, 'knowledge_graph', None)
    if kg:
        if hasattr(titan, 'react_agent') and titan.react_agent:
            titan.react_agent._knowledge_graph = kg
        if hasattr(titan, 'deep_analysis') and titan.deep_analysis:
            titan.deep_analysis._knowledge_graph = kg
        if hasattr(titan, 'research_dag') and titan.research_dag:
            titan.research_dag._knowledge_graph = kg
            # Also wire ledger/workspace into research DAG
            ledger = getattr(titan, 'context_ledger', None)
            if ledger:
                titan.research_dag._context_ledger = ledger
            ws = getattr(titan, 'workspace', None)
            if ws:
                titan.research_dag._workspace = ws

    # ---------------------------------------------------------------
    # Consciousness Growth Engine (Systems A/B/C)
    # ---------------------------------------------------------------
    titan._thought_quality = None
    titan._thread_manager = None
    titan._ndr_baseline = None

    if settings.TITAN_THOUGHT_QUALITY_ENABLED:
        try:
            from sovereign_titan.cognitive.thought_quality import ThoughtQualityScorer
            titan._thought_quality = ThoughtQualityScorer(
                threshold=settings.TITAN_THOUGHT_QUALITY_THRESHOLD,
                persist_path=settings.TITAN_THOUGHT_QUALITY_PERSIST_PATH,
            )
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("ThoughtQualityScorer init failed: %s", exc)

    if settings.TITAN_COGNITIVE_THREADING_ENABLED:
        try:
            from sovereign_titan.cognitive.cognitive_threading import CognitiveThreadManager
            titan._thread_manager = CognitiveThreadManager(
                max_active=settings.TITAN_COGNITIVE_THREAD_MAX_ACTIVE,
                max_depth=settings.TITAN_COGNITIVE_THREAD_MAX_DEPTH,
                persist_path=settings.TITAN_COGNITIVE_THREADS_PERSIST_PATH,
            )
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("CognitiveThreadManager init failed: %s", exc)

    if settings.TITAN_NDR_STRUCTURED_ENABLED:
        try:
            from sovereign_titan.cognitive.ndr_baseline import NDRBaseline
            titan._ndr_baseline = NDRBaseline(
                persist_path=settings.TITAN_NDR_BASELINE_PERSIST_PATH,
            )
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("NDRBaseline init failed: %s", exc)

    # ---------------------------------------------------------------
    # Consciousness Overhaul Subsystems
    # ---------------------------------------------------------------
    titan._security_event_log = None
    titan._security_response = None
    titan._thompson_sampler = None
    titan._working_memory = None
    titan._metacognitive = None
    titan._temporal_patterns = None

    if settings.TITAN_SECURITY_RESPONSE_ENABLED:
        try:
            from sovereign_titan.cognitive.security_events import SecurityEventLog
            from sovereign_titan.cognitive.security_response import SecurityResponseEngine
            titan._security_event_log = SecurityEventLog(
                persist_path=settings.TITAN_SECURITY_EVENT_LOG_PATH,
            )
            titan._security_response = SecurityResponseEngine(
                event_log=titan._security_event_log,
            )
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("SecurityResponse init failed: %s", exc)

    if settings.TITAN_THOMPSON_SAMPLING_ENABLED:
        try:
            from sovereign_titan.cognitive.thompson_sampling import ThompsonSampler
            titan._thompson_sampler = ThompsonSampler(
                persist_path=settings.TITAN_THOMPSON_PERSIST_PATH,
            )
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("ThompsonSampler init failed: %s", exc)

    if settings.TITAN_WORKING_MEMORY_ENABLED:
        try:
            from sovereign_titan.cognitive.working_memory import WorkingMemory
            titan._working_memory = WorkingMemory()
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("WorkingMemory init failed: %s", exc)

    if settings.TITAN_METACOGNITIVE_ENABLED:
        try:
            from sovereign_titan.cognitive.metacognitive import MetacognitiveMonitor
            titan._metacognitive = MetacognitiveMonitor()
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("MetacognitiveMonitor init failed: %s", exc)

    if settings.TITAN_TEMPORAL_PATTERNS_ENABLED:
        try:
            from sovereign_titan.cognitive.temporal_patterns import TemporalPatternStore
            titan._temporal_patterns = TemporalPatternStore(
                persist_path=settings.TITAN_TEMPORAL_PERSIST_PATH,
            )
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("TemporalPatternStore init failed: %s", exc)

    # Self-improvement change log
    try:
        from sovereign_titan.self_improvement.change_log import SelfImprovementLog
        titan._self_improve_log = SelfImprovementLog()
    except Exception as exc:
        import logging
        logging.getLogger("entry").debug("SelfImprovementLog init failed: %s", exc)
        titan._self_improve_log = None

    # ---------------------------------------------------------------
    # Quantum Entanglement Layer
    # ---------------------------------------------------------------
    import logging as _logging_mod
    _entry_log = _logging_mod.getLogger("entry")
    titan._quantum_layer = None

    if settings.TITAN_QUANTUM_ENABLED:
        try:
            from sovereign_titan.cognitive.quantum_layer import QuantumConceptLayer
            titan._quantum_layer = QuantumConceptLayer(
                decoherence_rate=settings.TITAN_QUANTUM_DECOHERENCE_RATE,
                entanglement_strength=settings.TITAN_QUANTUM_ENTANGLEMENT_STRENGTH,
                learning_rate=settings.TITAN_QUANTUM_LEARNING_RATE,
                persist_path=settings.TITAN_QUANTUM_PERSIST_PATH,
            )
            titan._quantum_layer.load()
            _entry_log.info("Quantum entanglement layer initialized (27 concepts)")

            # Attach PennyLane quantum circuit if enabled
            if settings.TITAN_QUANTUM_CIRCUIT_ENABLED:
                try:
                    from sovereign_titan.cognitive.quantum_circuit import QuantumCircuitLayer
                    circuit = QuantumCircuitLayer(
                        n_qubits=settings.TITAN_QUANTUM_NUM_QUBITS,
                        n_layers=settings.TITAN_QUANTUM_CIRCUIT_LAYERS,
                        persist_path=settings.TITAN_QUANTUM_CIRCUIT_PERSIST_PATH,
                        learning_rate=settings.TITAN_QUANTUM_LEARNING_RATE,
                    )
                    circuit.load()
                    titan._quantum_layer.attach_circuit(circuit)
                    _entry_log.info(
                        "PennyLane quantum circuit attached: %d qubits, %d layers, "
                        "2^%d = %s amplitudes",
                        circuit.n_qubits, circuit.n_layers,
                        circuit.n_qubits, f"{2**circuit.n_qubits:,}",
                    )
                except ImportError:
                    _entry_log.warning("PennyLane not installed — quantum circuit disabled (pip install pennylane)")
                except Exception as exc:
                    _entry_log.warning("QuantumCircuitLayer init failed: %s", exc)

            # Register QuantumStateTool into the tool registry
            from sovereign_titan.tools.quantum_state import QuantumStateTool
            if titan.tool_registry:
                titan.tool_registry.register(QuantumStateTool(quantum_layer=titan._quantum_layer))
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("QuantumConceptLayer init failed: %s", exc)

    # ---------------------------------------------------------------
    # Advanced Security Abilities (Phase 7)
    # ---------------------------------------------------------------
    titan._network_monitor = None
    titan._encrypted_traffic_analyzer = None
    titan._dns_intel_engine = None
    titan._ids_engine = None

    if settings.TITAN_SECURITY_NETWORK_MONITOR_ENABLED:
        try:
            from sovereign_titan.security.network_monitor import NetworkMonitor
            titan._network_monitor = NetworkMonitor(
                geoip_cache_ttl=settings.TITAN_SECURITY_GEOIP_CACHE_TTL,
            )
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("NetworkMonitor init failed: %s", exc)

    if settings.TITAN_SECURITY_ENCRYPTED_TRAFFIC_ENABLED:
        try:
            from sovereign_titan.security.encrypted_traffic import EncryptedTrafficAnalyzer
            titan._encrypted_traffic_analyzer = EncryptedTrafficAnalyzer(
                cert_check_timeout=settings.TITAN_SECURITY_CERT_CHECK_TIMEOUT,
            )
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("EncryptedTrafficAnalyzer init failed: %s", exc)

    if settings.TITAN_SECURITY_DNS_INTEL_ENABLED:
        try:
            from sovereign_titan.security.dns_intel import DNSIntelligenceEngine
            titan._dns_intel_engine = DNSIntelligenceEngine(
                threat_feed_path=settings.TITAN_SECURITY_THREAT_FEED_PATH,
            )
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("DNSIntelligenceEngine init failed: %s", exc)

    if settings.TITAN_SECURITY_IDS_ENABLED:
        try:
            from sovereign_titan.security.ids_engine import IDSEngine
            titan._ids_engine = IDSEngine()
        except Exception as exc:
            import logging
            logging.getLogger("entry").debug("IDSEngine init failed: %s", exc)

    # Wire security subsystem instances into tools (for shared state)
    import logging as _logging_mod
    _entry_log = _logging_mod.getLogger("entry")
    try:
        if titan.tool_registry:
            nm_tool = titan.tool_registry.get("network_monitor")
            if nm_tool and titan._network_monitor:
                nm_tool._monitor = titan._network_monitor

            et_tool = titan.tool_registry.get("encrypted_traffic")
            if et_tool:
                if titan._encrypted_traffic_analyzer:
                    et_tool._analyzer = titan._encrypted_traffic_analyzer
                if titan._network_monitor:
                    et_tool._network_monitor = titan._network_monitor

            dns_tool = titan.tool_registry.get("dns_intel")
            if dns_tool:
                if titan._dns_intel_engine:
                    dns_tool._engine = titan._dns_intel_engine
                if titan._network_monitor:
                    dns_tool._network_monitor = titan._network_monitor

            ps_tool = titan.tool_registry.get("port_scanner")
            if ps_tool and settings.TITAN_SECURITY_PORT_SCANNER_ENABLED:
                try:
                    from sovereign_titan.security.port_scanner import PortScanner
                    ps_tool._scanner = PortScanner(
                        max_threads=settings.TITAN_SECURITY_PORT_SCANNER_MAX_THREADS,
                        connect_timeout=settings.TITAN_SECURITY_PORT_SCANNER_TIMEOUT,
                        baseline_path=settings.TITAN_SECURITY_PORT_BASELINE_PATH,
                    )
                except Exception as exc:
                    _entry_log.debug("PortScanner init failed: %s", exc)

            ids_tool = titan.tool_registry.get("ids_scan")
            if ids_tool:
                if titan._ids_engine:
                    ids_tool._engine = titan._ids_engine
                if titan._network_monitor:
                    ids_tool._network_monitor = titan._network_monitor
                if titan._dns_intel_engine:
                    ids_tool._dns_engine = titan._dns_intel_engine
    except Exception as exc:
        _entry_log.debug("Security tool wiring failed: %s", exc)

    # Create ProposalManager for rollback detection
    try:
        from sovereign_titan.self_improvement.proposals import ProposalManager
        _proposal_manager = ProposalManager()
    except Exception:
        _proposal_manager = None

    # Wire subsystems into consciousness
    if titan.inner_monologue:
        titan.inner_monologue.wire_subsystems(
            knowledge_graph=getattr(titan, 'knowledge_graph', None),
            self_improve=getattr(titan, 'self_improve', None),
            bg_manager=getattr(titan, 'bg_manager', None),
            autonomy=getattr(titan, 'autonomy', None),
            consciousness_engine=getattr(titan, 'consciousness_engine', None),
            consciousness_ledger=getattr(titan, '_consciousness_ledger', None),
            ledger_workspace=getattr(titan, 'workspace', None),
            thought_quality=titan._thought_quality,
            thread_manager=titan._thread_manager,
            ndr_baseline=titan._ndr_baseline,
            security_event_log=titan._security_event_log,
            security_response=titan._security_response,
            thompson_sampler=titan._thompson_sampler,
            working_memory=titan._working_memory,
            metacognitive=titan._metacognitive,
            temporal_patterns=titan._temporal_patterns,
            self_improve_log=getattr(titan, '_self_improve_log', None),
            proposal_manager=_proposal_manager,
            network_monitor=titan._network_monitor,
            encrypted_traffic_analyzer=titan._encrypted_traffic_analyzer,
            dns_intel_engine=titan._dns_intel_engine,
            ids_engine=titan._ids_engine,
            quantum_layer=titan._quantum_layer,
            consciousness_dialogue=getattr(titan, 'consciousness_dialogue', None),
            novelty_gate=titan._novelty_gate,
        )

    # Boot-time KV cache warm-up — pre-evaluate the static system prompt
    # prefix on the GPU so the first user request hits a warm cache.
    if hasattr(titan, 'react_agent') and titan.react_agent:
        import threading
        threading.Thread(
            target=titan.react_agent.warmup_cache,
            name="kv-cache-warmup",
            daemon=True,
        ).start()

    return titan


def main() -> int:
    """Main CLI entry point."""
    from sovereign_titan.cli.banners import print_banner
    from sovereign_titan.cli.shell import enhanced_interactive_shell

    args = sys.argv[1:]
    admin_key = None
    single_query = None
    api_mode = False
    api_port = 8000
    voice_mode = False
    ingest_path = None

    i = 0
    while i < len(args):
        if args[i] == '--admin-key' and i + 1 < len(args):
            admin_key = args[i + 1]
            i += 2
        elif args[i] == '--demo':
            admin_key = secrets.token_urlsafe(32)
            i += 1
        elif args[i] == '--api':
            api_mode = True
            i += 1
        elif args[i] == '--port' and i + 1 < len(args):
            api_port = int(args[i + 1])
            i += 2
        elif args[i] == '--voice':
            voice_mode = True
            i += 1
        elif args[i] == '--ingest' and i + 1 < len(args):
            ingest_path = args[i + 1]
            i += 2
        elif args[i] in ['--help', '-h']:
            help_text = """
==============================================================================
  SOVEREIGN TITAN v101 - UNIFIED AUTONOMOUS OPERATING SYSTEM
==============================================================================

Usage:
  sovereign-titan [options] [query]

Options:
  --admin-key KEY    Set admin authentication key
  --demo             Use demo mode with example key
  --api              Start REST API server with Web UI
  --port PORT        API server port (default: 8000)
  --voice            Start voice conversation mode
  --ingest PATH      Ingest documents from directory into memory
  --help, -h         Show this help

Examples:
  sovereign-titan                        # Interactive mode
  sovereign-titan --api                  # API server + Web UI
  sovereign-titan --api --port 3000      # Custom port
  sovereign-titan --voice                # Voice mode
  sovereign-titan --ingest ./docs        # Ingest documents
  sovereign-titan "your question"        # Single query
"""
            print(help_text)
            return 0
        elif not args[i].startswith('--'):
            single_query = ' '.join(args[i:])
            break
        else:
            i += 1

    # Create enhanced titan with all capabilities
    titan = create_enhanced_titan()

    # Print deployment info
    print_banner("unified")
    status = titan.get_status()
    print(f"[DEPLOY] Version: {status['version']}")
    print(f"[DEPLOY] Core Components: {sum(status['components'].values())}/4 active")
    print(f"[DEPLOY] Tools: {len(titan.tool_registry.list_tools())} registered")
    print(f"[DEPLOY] Agents: {len(titan.orchestrator.agents) if hasattr(titan, 'orchestrator') and titan.orchestrator else 0}")
    print(f"[DEPLOY] Vector Memory: {'ChromaDB' if titan.vector_store.get_stats()['chromadb_available'] else 'In-Memory'}")
    print(f"[DEPLOY] Vision: {'Available' if titan.vision.ocr_available else 'Limited'}")
    print(f"[DEPLOY] Voice: {'Available' if titan.voice.available else 'Unavailable'}")
    print(f"[DEPLOY] Computer Use: Desktop={'Yes' if titan.computer.desktop.available else 'No'}, Browser={'Yes' if titan.computer.browser.available else 'No'}")
    print(f"[DEPLOY] API Server: {'Ready' if FASTAPI_AVAILABLE else 'Unavailable'}")

    # Hardware map info
    hw_map = getattr(titan, 'hardware_map', {})
    displays = hw_map.get('displays', {})
    monitors = hw_map.get('monitors', {})
    audio = hw_map.get('audio', {})
    cameras = hw_map.get('cameras', {})
    bt = hw_map.get('bluetooth', {})
    printers = hw_map.get('printers', {})
    docker = hw_map.get('docker', {})
    wsl = hw_map.get('wsl', {})
    if displays.get('available'):
        mon_names = [m.get('name', '') for m in monitors.get('devices', [])] if monitors.get('available') else []
        mon_str = f" ({', '.join(n for n in mon_names if n)})" if mon_names else ""
        print(f"[DEPLOY] Displays: {displays.get('count', 0)} detected{mon_str}")
    if audio.get('available'):
        print(f"[DEPLOY] Audio Devices: {audio.get('count', 0)} detected")
    if cameras.get('available'):
        print(f"[DEPLOY] Cameras: {cameras.get('count', 0)} detected")
    if bt.get('available'):
        print(f"[DEPLOY] Bluetooth: {bt.get('count', 0)} devices")
    if printers.get('available'):
        print(f"[DEPLOY] Printers: {printers.get('count', 0)} installed")
    if docker.get('available'):
        print(f"[DEPLOY] Docker: {docker.get('count', 0)} containers")
    if wsl.get('available'):
        print(f"[DEPLOY] WSL: {wsl.get('count', 0)} distros")
    mb = hw_map.get('motherboard', {})
    if mb.get('available'):
        print(f"[DEPLOY] Board: {mb.get('manufacturer', '?')} {mb.get('product', '?')}")
    fleet = getattr(titan, 'model_fleet', None)
    if fleet:
        fleet_stats = fleet.get_stats()
        print(f"[DEPLOY] Fleet: {fleet_stats['specialists_loaded']} specialists loaded")
        for role, info in fleet_stats.get('specialists', {}).items():
            print(f"[DEPLOY]   {role}: {info['model']}")
    else:
        print(f"[DEPLOY] Fleet: Disabled (single-model mode)")
    print(f"[DEPLOY] Deep Analysis: Available")
    print(f"[DEPLOY] Consciousness: {'Enabled' if getattr(titan, 'inner_monologue', None) else 'Disabled'}")
    print(f"[DEPLOY] Background Tasks: Available")
    print(f"[DEPLOY] Autonomy: {'Available' if getattr(titan, 'autonomy', None) else 'Unavailable'}")
    print(f"[DEPLOY] Knowledge Graph: Persistent ({settings.TITAN_KNOWLEDGE_PERSIST_PATH})")
    print(f"[DEPLOY] Workflows: {len(getattr(titan, 'workflows', None).workflows) if getattr(titan, 'workflows', None) and hasattr(titan.workflows, 'workflows') else 0} registered")

    if 'training' in status:
        print(f"[DEPLOY] Training: {status['training'].get('loaded_count', 0)} examples")

    # Handle document ingestion
    if ingest_path:
        print(f"\n[INGEST] Ingesting documents from: {ingest_path}")
        result = titan.ingestion.ingest_directory(
            ingest_path,
            progress_callback=lambda p: print(f"  [{p['current']}/{p['total']}] {p['file']}")
        )
        print(f"[INGEST] Complete: {result['files_processed']} files, {result['total_chunks']} chunks")
        if not api_mode and not single_query and not voice_mode:
            return 0

    # Authenticate
    if admin_key:
        titan.authenticate(admin_key)
    else:
        configured_key = settings.TITAN_ADMIN_KEY
        if configured_key:
            titan.authenticate(configured_key)
        else:
            print("\n[AUTH] Enter admin key (or press Enter to generate ephemeral key):")
            try:
                key = input("Admin Key: ").strip()
                if not key:
                    key = secrets.token_urlsafe(32)
                    print(f"[AUTH] Generated ephemeral key: {key[:8]}...")
                titan.authenticate(key)
            except Exception:
                ephemeral = secrets.token_urlsafe(32)
                titan.authenticate(ephemeral)

    # Handle modes
    if api_mode:
        if not FASTAPI_AVAILABLE:
            print("\n[ERROR] FastAPI not available. Install with: pip install fastapi uvicorn")
            return 1

        print(f"\n[API] Starting server on port {api_port}...")
        print(f"[API] Web UI: http://localhost:{api_port}/")
        print(f"[API] OpenAI Endpoint: http://localhost:{api_port}/v1/chat/completions")
        print(f"[API] API Docs: http://localhost:{api_port}/docs")
        titan.api_server.run(port=api_port)

    elif voice_mode:
        if not titan.voice.available:
            print("\n[ERROR] Voice not available. Install: pip install openai-whisper sounddevice soundfile")
            return 1

        print("\n[VOICE] Starting voice conversation mode...")
        print("[VOICE] Speak after the prompt. Say 'goodbye' to exit.")

        def process_voice(text):
            result = titan.process(text)
            return result.get('response', 'I could not process that.')

        asyncio.run(titan.voice.conversation_loop(process_voice))

    elif single_query:
        if titan.react_agent and any(kw in single_query.lower() for kw in ['search', 'find', 'calculate', 'run', 'execute', 'fetch', 'read']):
            print("\n[Using ReAct Agent with Tools]\n")
            result = titan.react_agent.run(single_query)
            print(f"Answer: {result['answer']}")
            print(f"\nTools used: {[t['tool'] for t in result['tools_used']]}")
        else:
            result = titan.process(single_query)
            print(f"\n{result.get('response', 'No response')}")

    else:
        # Interactive mode with all features
        with titan:
            enhanced_interactive_shell(titan)

    return 0


if __name__ == "__main__":
    sys.exit(main())

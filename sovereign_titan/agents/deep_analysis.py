"""Deep Analysis Pipeline for multi-step, multi-prompt reasoning.

Three-tier prompt plan architecture:
  1. PROMPT PLAN   — overall task decomposition into research + synthesis
  2. RESEARCH PLAN — per-phase research objectives with tool strategies
  3. SYNTHESIS PLAN — multi-step synthesis with strict build order

Each research phase runs in a fresh ReActAgent with ledger access.
Synthesis reads the research ledger to build a professional document
across multiple passes (outline → sections → polish).
"""
from __future__ import annotations

import json
import logging
import os
import re
import uuid
from typing import TYPE_CHECKING, Any, Dict, Generator, List, Optional, Tuple

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus
    from sovereign_titan.tools.registry import ToolRegistry
    from sovereign_titan.memory.vector_store import VectorMemoryStore


class DeepAnalysisPipeline:
    """
    Multi-step reasoning pipeline that breaks complex tasks into phases.

    Each phase runs in a fresh context window with its own ReActAgent,
    stores findings in vector memory and the context ledger, and a
    multi-step synthesis pipeline combines all findings into a
    comprehensive, professional document.

    For factual research tasks, delegates to MapReduceResearchDAG
    (parallel search + distill + synthesize) instead of sequential phases.
    """

    def __init__(
        self,
        model_nexus: "ModelNexus",
        tool_registry: "ToolRegistry",
        vector_store: "VectorMemoryStore",
        tool_memory=None,
        inner_monologue=None,
        distiller=None,
    ):
        self.model = model_nexus
        self.tools = tool_registry
        self.vector_store = vector_store
        self.tool_memory = tool_memory
        self.inner_monologue = inner_monologue
        self.distiller = distiller
        self.logger = logging.getLogger("DeepAnalysis")

    # Pre-screening patterns to reject tasks that shouldn't use deep analysis
    _OPINION_RE = re.compile(
        r'\b(?:what do you think|your (?:opinion|thoughts?|view)|'
        r'how do you feel|do you (?:think|believe|agree))\b',
        re.IGNORECASE,
    )

    _CREATIVE_RE = re.compile(
        r'\b(?:write|compose|create|draft|tell)\b.*'
        r'\b(?:story|poem|haiku|song|essay|letter|narrative)\b',
        re.IGNORECASE,
    )

    _STOCK_RE = re.compile(
        r'\b(?:stock|share|ticker|price|market cap)\b.*\b(?:of|for)\b',
        re.IGNORECASE,
    )

    _FACTUAL_RESEARCH_RE = re.compile(
        r'\b(?:research|compare|analyze|investigate|survey|review|study)\b.*'
        r'\b(?:trends?|market|industry|technology|history|impact|statistics|data)\b|'
        r'\b(?:what\s+are|how\s+does?|explain|overview\s+of|summary\s+of)\b.*'
        r'\b(?:trends?|effects?|differences?|advantages?|features?)\b',
        re.IGNORECASE,
    )

    # ------------------------------------------------------------------
    # Pre-screening
    # ------------------------------------------------------------------

    def _should_use_deep_analysis(self, task: str) -> Tuple[bool, Optional[str]]:
        if self._OPINION_RE.search(task):
            return False, None
        if self._CREATIVE_RE.search(task):
            return False, None
        return True, None

    def _is_factual_research(self, task: str) -> bool:
        if self._OPINION_RE.search(task):
            return False
        if self._CREATIVE_RE.search(task):
            return False
        return bool(self._FACTUAL_RESEARCH_RE.search(task))

    def _try_quick_answer(self, task: str) -> Optional[str]:
        if self._STOCK_RE.search(task):
            try:
                result = self.tools.execute("web_search", query=task)
                if result.success and result.output:
                    return str(result.output)
            except Exception:
                pass
        return None

    # ------------------------------------------------------------------
    # Main entry point
    # ------------------------------------------------------------------

    def run_streaming(
        self,
        task: str,
        system_prompt_override: Optional[str] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        """
        Run a deep analysis, yielding typed dicts for each event.

        Yields:
            {"type": "phase_start", "phase": N, "name": "...", "description": "..."}
            {"type": "thought", "content": "...", "phase": N}
            {"type": "tool_call", "tool": "...", "input": {...}, "phase": N}
            {"type": "tool_result", "tool": "...", "output": "...", "success": bool, "phase": N}
            {"type": "phase_complete", "phase": N, "findings": "..."}
            {"type": "synthesis_start"}
            {"type": "synthesis_step", "step": N, "name": "..."}
            {"type": "answer", "content": "..."}
        """
        # Pre-screening: reject tasks not suited for deep analysis
        should_deep, direct = self._should_use_deep_analysis(task)
        if not should_deep:
            self.logger.info("Task rejected by deep analysis pre-screen: %s", task[:80])
            response = self.model.generate(
                prompt=task,
                system="You are Sovereign Titan, a helpful AI assistant. Answer directly and naturally.",
                temperature=0.5,
                max_tokens=1024,
            )
            yield {"type": "answer", "content": response}
            return

        # Quick answer for factual queries (e.g. stock prices)
        quick = self._try_quick_answer(task)
        if quick:
            self.logger.info("Quick answer found for: %s", task[:80])
            yield {"type": "answer", "content": quick}
            return

        # Delegate factual research to MapReduceResearchDAG (Phase 4)
        if self._is_factual_research(task):
            try:
                from sovereign_titan.agents.research_dag import MapReduceResearchDAG
                dag = MapReduceResearchDAG(
                    model_nexus=self.model,
                    tool_registry=self.tools,
                    distiller=self.distiller,
                )
                self.logger.info("Delegating to MapReduceResearchDAG: %s", task[:80])
                yield from dag.run_streaming(task, system_prompt_override)
                return
            except Exception as exc:
                self.logger.warning(
                    "MapReduceResearchDAG failed, falling back to phases: %s", exc,
                )

        task_id = uuid.uuid4().hex[:8]
        collection = f"deep_task_{task_id}"

        # Clear and initialize the context ledger for this analysis
        ledger = getattr(self, '_context_ledger', None)
        if ledger:
            ledger.clear()
            ledger.append_filtered_data("Task", task)
            ledger.set_status(f"Starting deep analysis ({task_id})")

        # Get synthesis ledger from workspace (if available)
        workspace = getattr(self, '_workspace', None)
        synthesis_ledger = None
        if workspace:
            try:
                synthesis_ledger = workspace.get_task_env(f"synthesis_{task_id}")
            except Exception:
                pass

        try:
            # ============================================================
            # TIER 1: PROMPT PLAN — overall task decomposition
            # ============================================================
            prompt_plan = self._build_prompt_plan(task)
            self.logger.info(
                "Prompt plan: %d research phases, %d synthesis steps for: %s",
                len(prompt_plan["research_phases"]),
                len(prompt_plan["synthesis_steps"]),
                task[:80],
            )

            if ledger:
                ledger.append_filtered_data(
                    "Prompt Plan",
                    json.dumps(prompt_plan, indent=2)[:4000],
                )

            # ============================================================
            # TIER 2: RESEARCH PLAN — execute each research phase
            # ============================================================
            research_phases = prompt_plan["research_phases"]
            for i, phase_info in enumerate(research_phases):
                if ledger:
                    ledger.set_status(
                        f"Research Phase {i + 1} of {len(research_phases)}: "
                        f"{phase_info.get('phase_name', 'Research')}"
                    )
                yield from self._run_phase(
                    i + 1, phase_info, task_id, collection, task,
                    system_prompt_override,
                    total_phases=len(research_phases),
                )

            # ============================================================
            # TIER 3: SYNTHESIS PLAN — multi-step document building
            # ============================================================
            if ledger:
                ledger.set_status("Synthesizing final document...")

            synthesis_steps = prompt_plan.get("synthesis_steps", [])
            yield from self._synthesize_multi_step(
                task, collection, len(research_phases),
                synthesis_steps, synthesis_ledger,
            )

        except Exception as exc:
            self.logger.error("Deep analysis error: %s", exc)
            yield {
                "type": "answer",
                "content": f"Deep analysis encountered an error: {exc}",
            }
        finally:
            # Clean up the temporary collection
            try:
                self.vector_store.clear_collection(collection)
            except Exception:
                pass
            # Clear ledger after analysis completes
            if ledger:
                try:
                    ledger.clear()
                except Exception:
                    pass

    # ------------------------------------------------------------------
    # TIER 1: Prompt Plan — task decomposition
    # ------------------------------------------------------------------

    def _build_prompt_plan(self, task: str) -> Dict[str, Any]:
        """Build a 3-tier prompt plan: overall → research → synthesis.

        Returns a dict with:
          - research_phases: List of phase dicts (5-8 phases)
          - synthesis_steps: List of synthesis step dicts
          - document_style: str describing expected output format
        """
        tool_names = ", ".join(self.tools.list_tools()[:12])

        # Detect if skill docs should shape the output
        skill_guidance = self._get_skill_guidance(task)

        plan_prompt = (
            f"You are a research planner. Design a comprehensive investigation plan.\n\n"
            f"TASK: {task}\n\n"
            f"AVAILABLE RESEARCH TOOLS: web_search, web_fetch, academic_search, "
            f"calculator, ledger_write, ledger_read, code_execute\n"
            f"(academic_search queries Semantic Scholar, arXiv, PubMed, DOAJ, "
            f"Hacker News, PLOS for scholarly papers and preprints)\n\n"
        )
        if skill_guidance:
            plan_prompt += (
                f"DOCUMENT FORMAT GUIDANCE:\n{skill_guidance[:1500]}\n\n"
            )
        plan_prompt += (
            "REQUIREMENTS — you MUST follow these exactly:\n\n"
            "1. RESEARCH PHASES: Create EXACTLY 6 phases (minimum 5, maximum 8).\n"
            "   - Phase 1: Background & Context (broad overview)\n"
            "   - Phase 2: Key Data Collection (specific statistics & numbers)\n"
            "   - Phase 3: Expert Perspectives (authoritative sources)\n"
            "   - Phase 4: Comparative Analysis (alternatives, trade-offs)\n"
            "   - Phase 5: Recent Developments (latest news, 2024-2026)\n"
            "   - Phase 6: Gap Analysis & Verification (fact-check earlier findings)\n"
            "   Add 1-2 more phases if the topic needs deeper coverage.\n\n"
            "2. SYNTHESIS STEPS: Always include exactly these 4 steps:\n"
            "   - Outline & Structure\n"
            "   - Body Sections\n"
            "   - Introduction & Conclusion\n"
            "   - Polish & Fact-Check\n\n"
            "3. DOCUMENT STYLE: Brief description of expected format.\n\n"
            "Return a JSON object with this EXACT structure (6+ research_phases):\n"
            '{\n'
            '  "research_phases": [\n'
            '    {"phase_name": "Background & Context", "description": "Search for foundational info about...",\n'
            '     "tools_to_use": "web_search, web_fetch", "data_targets": "definitions, history, key concepts"},\n'
            '    {"phase_name": "Key Data Collection", "description": "Gather specific statistics...",\n'
            '     "tools_to_use": "web_search, web_fetch", "data_targets": "statistics, percentages, dates"},\n'
            '    {"phase_name": "Expert Perspectives", "description": "Find authoritative analysis...",\n'
            '     "tools_to_use": "web_search, web_fetch", "data_targets": "expert quotes, reports"},\n'
            '    {"phase_name": "Comparative Analysis", "description": "Gather comparison data...",\n'
            '     "tools_to_use": "web_search, web_fetch", "data_targets": "comparisons, pros/cons"},\n'
            '    {"phase_name": "Recent Developments", "description": "Find latest news and trends...",\n'
            '     "tools_to_use": "web_search, web_fetch", "data_targets": "2024-2026 developments"},\n'
            '    {"phase_name": "Gap Analysis & Verification", "description": "Verify key claims...",\n'
            '     "tools_to_use": "web_search, web_fetch, calculator", "data_targets": "fact-check findings"}\n'
            '  ],\n'
            '  "synthesis_steps": [\n'
            '    {"step_name": "Outline & Structure", "description": "Create document outline"},\n'
            '    {"step_name": "Body Sections", "description": "Write detailed body using research data"},\n'
            '    {"step_name": "Introduction & Conclusion", "description": "Write intro and conclusion"},\n'
            '    {"step_name": "Polish & Fact-Check", "description": "Final review and formatting"}\n'
            '  ],\n'
            '  "document_style": "professional research report with citations"\n'
            '}\n\n'
            "Customize the phase descriptions and data_targets for the specific task. "
            "Return ONLY the JSON object, no other text."
        )

        response = self.model.generate(
            prompt=plan_prompt,
            system="You are a research planner. Return only a valid JSON object.",
            temperature=0.3,
            max_tokens=1024,
        )

        return self._parse_prompt_plan(response, task)

    def _parse_prompt_plan(self, response: str, task: str) -> Dict[str, Any]:
        """Parse the 3-tier prompt plan from LLM response."""
        self.logger.info("Raw plan response (%d chars): %s", len(response), response[:500])
        cleaned = re.sub(r"```(?:json)?\s*", "", response)
        cleaned = cleaned.strip().rstrip("`")
        cleaned = self._sanitize_json(cleaned)

        parsed = None
        # Try parsing as a JSON object
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start >= 0 and end > start:
            json_str = cleaned[start:end + 1]
            try:
                parsed = json.loads(json_str)
            except json.JSONDecodeError:
                # Fix common issues
                fixed = json_str.replace("'", '"')
                fixed = re.sub(r'(?<=[{\[,])\s*(\w+)\s*:', r' "\1":', fixed)
                try:
                    parsed = json.loads(fixed)
                except json.JSONDecodeError:
                    pass

        # Extract and validate
        if isinstance(parsed, dict):
            research = parsed.get("research_phases", [])
            synthesis = parsed.get("synthesis_steps", [])
            doc_style = parsed.get("document_style", "")

            # Validate research phases
            valid_research = []
            for p in research:
                if isinstance(p, dict) and "phase_name" in p and "description" in p:
                    valid_research.append({
                        "phase_name": str(p["phase_name"]),
                        "description": str(p["description"]),
                        "tools_to_use": str(p.get("tools_to_use", "web_search, web_fetch")),
                        "data_targets": str(p.get("data_targets", "")),
                    })

            # Validate synthesis steps
            valid_synthesis = []
            for s in synthesis:
                if isinstance(s, dict) and "step_name" in s:
                    valid_synthesis.append({
                        "step_name": str(s["step_name"]),
                        "description": str(s.get("description", "")),
                    })

            if valid_research:
                # Enforce minimum 5 phases — pad with defaults if model returned fewer
                if len(valid_research) < 5:
                    defaults = self._default_research_phases(task)
                    existing_names = {p["phase_name"].lower() for p in valid_research}
                    for dflt in defaults:
                        if dflt["phase_name"].lower() not in existing_names:
                            valid_research.append(dflt)
                        if len(valid_research) >= 6:
                            break
                    self.logger.info(
                        "Padded plan from %d to %d phases",
                        len(valid_research) - (len(valid_research) - len(valid_research)),
                        len(valid_research),
                    )
                return {
                    "research_phases": valid_research,
                    "synthesis_steps": valid_synthesis or self._default_synthesis_steps(),
                    "document_style": str(doc_style) if doc_style else "comprehensive research document",
                }

        # Fallback: try to parse as a plain array (old format)
        old_phases = self._parse_plan_array(response, task)
        if old_phases:
            # Enforce minimum 5 phases on old-format plans too
            if len(old_phases) < 5:
                defaults = self._default_research_phases(task)
                existing_names = {p["phase_name"].lower() for p in old_phases}
                for dflt in defaults:
                    if dflt["phase_name"].lower() not in existing_names:
                        old_phases.append(dflt)
                    if len(old_phases) >= 6:
                        break
                self.logger.info("Padded old-format plan to %d phases", len(old_phases))
            return {
                "research_phases": old_phases,
                "synthesis_steps": self._default_synthesis_steps(),
                "document_style": "comprehensive research document",
            }

        # Last resort: default 6-phase plan
        self.logger.warning("Could not parse prompt plan, using default 6-phase plan")
        return {
            "research_phases": self._default_research_phases(task),
            "synthesis_steps": self._default_synthesis_steps(),
            "document_style": "comprehensive research document",
        }

    def _default_research_phases(self, task: str) -> List[Dict[str, str]]:
        """Task-aware 6-phase default research plan."""
        return [
            {
                "phase_name": "Background & Context",
                "description": f"Search for foundational background information about: {task}",
                "tools_to_use": "web_search, web_fetch",
                "data_targets": "definitions, history, key concepts",
            },
            {
                "phase_name": "Key Data Collection",
                "description": f"Gather specific statistics, numbers, and factual data about: {task}",
                "tools_to_use": "web_search, web_fetch",
                "data_targets": "statistics, percentages, financial data, dates",
            },
            {
                "phase_name": "Expert Perspectives",
                "description": f"Find expert opinions, analysis, and authoritative sources about: {task}",
                "tools_to_use": "web_search, web_fetch",
                "data_targets": "expert quotes, institutional reports, academic findings",
            },
            {
                "phase_name": "Comparative Analysis",
                "description": f"Gather comparison data, alternatives, and competing viewpoints about: {task}",
                "tools_to_use": "web_search, web_fetch",
                "data_targets": "comparisons, pros/cons, trade-offs",
            },
            {
                "phase_name": "Recent Developments",
                "description": f"Find the most recent news, updates, and emerging trends about: {task}",
                "tools_to_use": "web_search, web_fetch",
                "data_targets": "2024-2025 developments, breaking news, upcoming changes",
            },
            {
                "phase_name": "Gap Analysis & Verification",
                "description": f"Verify key claims from earlier phases and fill information gaps about: {task}",
                "tools_to_use": "web_search, web_fetch, calculator",
                "data_targets": "fact-check earlier findings, missing data points",
            },
        ]

    @staticmethod
    def _default_synthesis_steps() -> List[Dict[str, str]]:
        """Default 4-step synthesis plan."""
        return [
            {
                "step_name": "Outline & Structure",
                "description": "Create a detailed document outline with section headings based on all research data",
            },
            {
                "step_name": "Body Sections",
                "description": "Write each body section using specific facts, statistics, and quotes from the research",
            },
            {
                "step_name": "Introduction & Conclusion",
                "description": "Write a compelling introduction and data-supported conclusion",
            },
            {
                "step_name": "Polish & Fact-Check",
                "description": "Final review for accuracy, flow, and professional formatting",
            },
        ]

    def _parse_plan_array(self, response: str, task: str) -> Optional[List[Dict[str, str]]]:
        """Try to parse response as a JSON array of phases (legacy format)."""
        cleaned = re.sub(r"```(?:json)?\s*", "", response)
        cleaned = cleaned.strip().rstrip("`")
        cleaned = self._sanitize_json(cleaned)

        start = cleaned.find("[")
        end = cleaned.rfind("]")
        if start < 0 or end <= start:
            return None

        json_str = cleaned[start:end + 1]
        phases = None
        try:
            phases = json.loads(json_str)
        except json.JSONDecodeError:
            fixed = json_str.replace("'", '"')
            fixed = re.sub(r'(?<=[{\[,])\s*(\w+)\s*:', r' "\1":', fixed)
            fixed = re.sub(r'(?<=": ")([^"]*)\n([^"]*")', r'\1 \2', fixed)
            try:
                phases = json.loads(fixed)
            except json.JSONDecodeError:
                pass

        if not isinstance(phases, list) or not phases:
            # Try regex extraction
            obj_pattern = re.compile(
                r'\{\s*"phase_name"\s*:\s*"([^"]+)"\s*,\s*'
                r'"description"\s*:\s*"([^"]+)"'
                r'(?:\s*,\s*"tools_to_use"\s*:\s*"([^"]*)")?\s*\}',
            )
            matches = obj_pattern.findall(cleaned)
            if matches:
                phases = [
                    {"phase_name": m[0], "description": m[1],
                     "tools_to_use": m[2] if m[2] else "web_search, web_fetch"}
                    for m in matches
                ]

        if isinstance(phases, list) and phases:
            valid = []
            for p in phases:
                if isinstance(p, dict) and "phase_name" in p and "description" in p:
                    valid.append({
                        "phase_name": str(p["phase_name"]),
                        "description": str(p["description"]),
                        "tools_to_use": str(p.get("tools_to_use", "web_search, web_fetch")),
                        "data_targets": str(p.get("data_targets", "")),
                    })
            return valid if valid else None
        return None

    # ------------------------------------------------------------------
    # Research-phase tool whitelist.  Only these tools are available to
    # per-phase agents — this prevents the model from hallucinating UI
    # actions (system_control click, screen_interact, etc.) during a
    # research phase.
    # ------------------------------------------------------------------
    _RESEARCH_TOOL_WHITELIST = frozenset({
        "web_search", "web_fetch", "calculator", "code_execute",
        "ledger_write", "ledger_read", "ledger_read_toc",
        "memory_search", "rag_query", "file_read", "file_write",
        "clock", "external_ai", "academic_search",
    })

    # ------------------------------------------------------------------
    # TIER 2: Research Phase Execution
    # ------------------------------------------------------------------

    def _run_phase(
        self,
        phase_num: int,
        phase_info: Dict[str, str],
        task_id: str,
        collection: str,
        original_task: str,
        system_prompt_override: Optional[str] = None,
        total_phases: int = 6,
    ) -> Generator[Dict[str, Any], None, None]:
        """Run a single research phase with a fresh ReActAgent."""
        from sovereign_titan.agents.react import ReActAgent

        phase_name = phase_info["phase_name"]
        description = phase_info["description"]
        data_targets = phase_info.get("data_targets", "")

        yield {
            "type": "phase_start",
            "phase": phase_num,
            "name": phase_name,
            "description": description,
        }

        # Retrieve prior findings from vector memory
        memory_context = ""
        if phase_num > 1:
            try:
                prior = self.vector_store.search(
                    original_task, n_results=10, collection=collection,
                )
                if prior:
                    findings_parts = []
                    for r in prior:
                        pname = r.get("metadata", {}).get("phase_name", "Unknown")
                        findings_parts.append(f"[{pname}]: {r.get('text', 'No findings')}")
                    memory_context = "\n\n".join(findings_parts)
            except Exception as exc:
                self.logger.warning("Failed to retrieve prior findings: %s", exc)

        # Build focused prompt for this phase
        phase_prompt = self._build_phase_prompt(
            phase_num, total_phases, phase_name, description,
            data_targets, memory_context, original_task,
        )

        # Build a research-only tool registry so the agent can't hallucinate
        # UI actions like system_control(click) or screen_interact(look).
        research_tools = self._build_research_tool_registry()

        # Enable academic blending on web_search for research phases
        web_tool = research_tools.get("web_search")
        if web_tool and hasattr(web_tool, "_research_context"):
            web_tool._research_context = True

        # Create a fresh agent for this phase — increased iterations for depth
        agent = ReActAgent(
            self.model, research_tools, max_iterations=15,
            tool_memory=self.tool_memory,
            inner_monologue=self.inner_monologue,
        )
        # Wire subsystems from the parent agent (if available via entry.py)
        for attr in (
            '_skill_registry', '_prompt_compiler', '_prompt_registry',
            '_context_ledger', '_workspace',
        ):
            val = getattr(self, attr, None)
            if val:
                setattr(agent, attr, val)

        # Run the agent and yield its events with phase annotation.
        # Accumulate raw tool results as reference data.
        findings = ""
        raw_research_parts: List[str] = []
        _RESEARCH_TOOLS = {"web_search", "web_fetch", "academic_search"}

        for event in agent.run_streaming(
            phase_prompt, system_prompt_override=system_prompt_override,
        ):
            if event["type"] == "answer":
                findings = event["content"]
            elif event["type"] == "tool_result":
                if event.get("success") and event.get("tool") in _RESEARCH_TOOLS:
                    output = event.get("output", "")
                    if output and len(output) > 20:
                        label = event["tool"].upper()
                        raw_research_parts.append(
                            f"[{label}]:\n{output[:3000]}"
                        )
                event["phase"] = phase_num
                yield event
            else:
                event["phase"] = phase_num
                yield event

        # Build raw research document from tool outputs
        raw_research = "\n\n".join(raw_research_parts)
        if raw_research:
            self.logger.info(
                "Phase %d accumulated %d chars of raw research from %d tool results",
                phase_num, len(raw_research), len(raw_research_parts),
            )

        # Compress findings through distiller if available and large
        if findings and self.distiller and len(findings) > 3000:
            distilled = self.distiller.distill(
                findings, tool_name="deep_analysis_phase",
                task=original_task,
            )
            if distilled is None:
                self.logger.info(
                    "Phase %d findings dropped by distiller (no relevant data)",
                    phase_num,
                )
                findings = ""
            else:
                self.logger.info(
                    "Phase %d findings distilled: %d -> %d chars",
                    phase_num, len(findings), len(distilled),
                )
                findings = distilled

        # Combine agent answer with raw research data
        combined = ""
        if findings:
            combined += f"Agent summary:\n{findings}\n\n"
        if raw_research:
            combined += f"Raw research data:\n{raw_research}"
        if len(combined) > 10000:
            combined = combined[:10000] + "\n[...truncated]"

        # Store in vector memory
        if combined.strip():
            try:
                doc_id = self.vector_store.add(
                    combined,
                    metadata={"phase": phase_num, "phase_name": phase_name},
                    collection=collection,
                )
                self.logger.info(
                    "Phase %d stored %d chars in collection '%s' (doc: %s)",
                    phase_num, len(combined), collection, doc_id,
                )
            except Exception as exc:
                self.logger.warning("Failed to store phase findings: %s", exc)

            # Write to Context Ledger for subsequent phase agents
            ledger = getattr(self, '_context_ledger', None)
            if ledger:
                try:
                    ledger.append_filtered_data(
                        f"Phase {phase_num}: {phase_name}",
                        combined[:6000],
                    )
                except Exception as exc:
                    self.logger.debug("Ledger write failed for phase %d: %s", phase_num, exc)

            # Extract entities/relations to KnowledgeGraph
            kg = getattr(self, '_knowledge_graph', None)
            if kg and findings:
                try:
                    kg.extract_from_text(findings[:3000], self.model)
                    self.logger.debug("KG entities extracted from phase %d", phase_num)
                except Exception as exc:
                    self.logger.debug("KG extraction failed for phase %d: %s", phase_num, exc)
        else:
            self.logger.warning("Phase %d produced no findings or research data", phase_num)

        yield {
            "type": "phase_complete",
            "phase": phase_num,
            "findings": combined.strip() or "(No findings produced)",
        }

    # ------------------------------------------------------------------
    # Phase Prompt Builder + Tool Registry
    # ------------------------------------------------------------------

    def _build_phase_prompt(
        self,
        phase_num: int,
        total_phases: int,
        phase_name: str,
        description: str,
        data_targets: str,
        memory_context: str,
        original_task: str,
    ) -> str:
        """Build a comprehensive research phase prompt with anti-hallucination guidance."""
        prompt = (
            f"You are conducting Research Phase {phase_num} of {total_phases} "
            f"in a deep analysis.\n"
            f"Original task: {original_task}\n\n"
            f"Phase: {phase_name}\n"
            f"Objective: {description}\n"
        )
        if data_targets:
            prompt += f"DATA TARGETS: Find specifically: {data_targets}\n"
        if memory_context:
            prompt += (
                f"\nPrior findings from earlier phases:\n"
                f"{memory_context[:4000]}\n"
            )

        # Inject academic source guidance
        source_guidance = self._get_source_guidance(original_task)
        if source_guidance:
            prompt += f"\n{source_guidance}\n"

        # Core research instructions
        prompt += (
            f"\n--- RESEARCH INSTRUCTIONS ---\n"
            f"Use the available tools to thoroughly investigate this phase. "
            f"Gather concrete facts, data, and evidence.\n\n"
            f"WORKFLOW (repeat for each search):\n"
            f"  1. web_search — find relevant sources\n"
            f"  2. academic_search — find scholarly/peer-reviewed papers\n"
            f"  3. web_fetch — read the best URL from search results\n"
            f"  4. ledger_write — save extracted facts immediately\n\n"
            f"TOOL RULES:\n"
            f"- web_search: Use clear, specific search queries. "
            f"The 'query' field must be a search string, NOT a URL.\n"
            f"- web_fetch: The 'url' field MUST be an actual URL starting with "
            f"https:// — copy it exactly from web_search results. "
            f"NEVER pass article titles, descriptions, or made-up URLs. "
            f"If you don't have a real URL, use web_search first.\n"
            f"- ledger_write: BOTH 'heading' and 'content' fields are required. "
            f"The content MUST contain the actual data — copy facts, numbers, "
            f"quotes, and source URLs from the tool results. "
            f"Example: {{\"heading\": \"{phase_name} — Key Stats\", "
            f"\"content\": \"GDP growth: 3.2% (source: BLS.gov)...\"}}\n"
            f"- ledger_read: Requires a 'heading' parameter. Use ledger_read_toc "
            f"first to see available headings.\n\n"
            f"FORBIDDEN ACTIONS:\n"
            f"- Do NOT use system_control, screen_interact, window_control, "
            f"or any UI/desktop tools — this is a background research task.\n"
            f"- Do NOT fabricate URLs or pass article titles to web_fetch.\n"
            f"- Do NOT call ledger_write with empty content.\n"
            f"- Do NOT call web_search with a URL as the query.\n\n"
            f"After gathering enough data (aim for 3-5 searches with web_fetch), "
            f"provide a brief summary of what you found."
        )

        # Inject deep-pipeline skill guidance if available
        pipeline_guidance = self._get_pipeline_guidance()
        if pipeline_guidance:
            # Extract just the tool rules and hallucination avoidance sections
            # to keep the prompt focused (not the full skill doc)
            prompt += f"\n\n--- ADDITIONAL GUIDANCE ---\n{pipeline_guidance[:3000]}"

        return prompt

    def _build_research_tool_registry(self):
        """Create a filtered ToolRegistry with only research-safe tools.

        This prevents the model from hallucinating UI actions (system_control click,
        screen_interact look, etc.) during research phases.
        """
        from sovereign_titan.tools.registry import ToolRegistry

        research_registry = ToolRegistry()
        # Clear default tools and only add whitelisted ones
        research_registry.tools.clear()

        for tool_name in self._RESEARCH_TOOL_WHITELIST:
            tool = self.tools.get(tool_name)
            if tool:
                research_registry.tools[tool_name] = tool

        self.logger.info(
            "Research tool registry: %d tools (%s)",
            len(research_registry.tools),
            list(research_registry.tools.keys()),
        )
        return research_registry

    # ------------------------------------------------------------------
    # TIER 3: Multi-Step Synthesis
    # ------------------------------------------------------------------

    def _synthesize_multi_step(
        self,
        task: str,
        collection: str,
        phase_count: int,
        synthesis_steps: List[Dict[str, str]],
        synthesis_ledger=None,
    ) -> Generator[Dict[str, Any], None, None]:
        """Multi-step synthesis: outline → body → intro/conclusion → polish.

        Uses a dedicated synthesis ledger to build the document incrementally
        across multiple LLM passes, each with a strict purpose.
        """
        yield {"type": "synthesis_start"}

        # Gather all research data
        all_findings = self._gather_all_findings(task, collection)
        if not all_findings:
            yield {
                "type": "answer",
                "content": "Unable to synthesize — no findings were produced during research phases.",
            }
            return

        # Get skill guidance for professional formatting
        skill_guidance = self._get_skill_guidance(task)

        if not synthesis_steps:
            synthesis_steps = self._default_synthesis_steps()

        # Cap research data to leave room for synthesis output
        if len(all_findings) > 16000:
            all_findings = all_findings[:16000] + "\n[...additional data truncated]"

        self.logger.info(
            "Synthesis starting: %d chars of research data, %d steps",
            len(all_findings), len(synthesis_steps),
        )

        # ---- Step 1: Outline & Structure ----
        step_name = synthesis_steps[0].get("step_name", "Outline") if synthesis_steps else "Outline"
        yield {"type": "synthesis_step", "step": 1, "name": step_name}

        outline_prompt = (
            f"Create a detailed OUTLINE for a professional research document.\n\n"
            f"Topic: {task}\n\n"
            f"Research data available:\n{all_findings[:8000]}\n\n"
        )
        if skill_guidance:
            outline_prompt += f"FORMAT GUIDANCE:\n{skill_guidance[:1500]}\n\n"
        outline_prompt += (
            "Create a hierarchical outline with:\n"
            "- Document title\n"
            "- Section headings (## level) with brief descriptions of what each covers\n"
            "- Sub-sections where appropriate\n"
            "- Notes on which research data maps to which section\n\n"
            "Output the outline in markdown format."
        )

        outline = self.model.generate(
            prompt=outline_prompt,
            system=(
                "You are a document architect. Create detailed, well-structured "
                "outlines that map research data to document sections."
            ),
            temperature=0.3,
            max_tokens=1500,
            repeat_penalty=1.3,
        )

        if synthesis_ledger:
            try:
                synthesis_ledger.append_filtered_data("Document Outline", outline)
            except Exception:
                pass

        # ---- Step 2: Body Sections ----
        step_name = synthesis_steps[1].get("step_name", "Body") if len(synthesis_steps) > 1 else "Body"
        yield {"type": "synthesis_step", "step": 2, "name": step_name}

        body_prompt = (
            f"Write the BODY SECTIONS of a professional research document.\n\n"
            f"Topic: {task}\n\n"
            f"DOCUMENT OUTLINE:\n{outline}\n\n"
            f"RESEARCH DATA:\n{all_findings}\n\n"
        )
        if skill_guidance:
            body_prompt += f"FORMAT GUIDANCE:\n{skill_guidance[:1500]}\n\n"
        body_prompt += (
            "INSTRUCTIONS:\n"
            "1. Follow the outline structure exactly\n"
            "2. Use SPECIFIC facts, statistics, numbers, and quotes from the research data\n"
            "3. NEVER fabricate data — only use information from the research above\n"
            "4. Use markdown headings (## Section Name)\n"
            "5. Include specific data points: numbers, percentages, dates, names\n"
            "6. Each section MUST be at least 3 substantial paragraphs (4-6 sentences each)\n"
            "7. Provide analysis and explanation, not just listing facts — explain WHY data matters\n"
            "8. Include cause-and-effect reasoning, comparisons, and real-world implications\n"
            "9. Write at least 1500 words of body content across all sections\n"
            "10. Do NOT write the introduction or conclusion yet\n\n"
            "Write the body sections now. Make each section thorough and substantive."
        )

        body = self.model.generate(
            prompt=body_prompt,
            system=(
                "You are an expert research writer producing publication-quality content. "
                "Write detailed, analytical body sections with rich explanations, not just "
                "surface-level summaries. Every section needs depth: explain significance, "
                "draw connections between data points, and analyze implications. "
                "Use only the provided research data. Never fabricate information."
            ),
            temperature=0.4,
            max_tokens=6144,
            repeat_penalty=1.3,
        )
        body = self._truncate_repetition(body)

        if synthesis_ledger:
            try:
                synthesis_ledger.append_filtered_data("Body Sections", body)
            except Exception:
                pass

        # ---- Step 3: Introduction & Conclusion ----
        step_name = synthesis_steps[2].get("step_name", "Intro & Conclusion") if len(synthesis_steps) > 2 else "Intro & Conclusion"
        yield {"type": "synthesis_step", "step": 3, "name": step_name}

        intro_conclusion_prompt = (
            f"Write the INTRODUCTION and CONCLUSION for this research document.\n\n"
            f"Topic: {task}\n\n"
            f"DOCUMENT BODY (already written):\n{body[:8000]}\n\n"
            f"KEY RESEARCH FINDINGS:\n{all_findings[:4000]}\n\n"
            "INSTRUCTIONS:\n"
            "1. Write a compelling introduction (3-4 paragraphs) that:\n"
            "   - Opens with a powerful hook: a striking statistic, provocative question, or real-world scenario\n"
            "   - Provides thorough context for why this topic matters NOW\n"
            "   - Defines scope and key terms the reader needs\n"
            "   - Previews the document structure and what the reader will learn\n"
            "2. Write a thorough conclusion (3-4 paragraphs) that:\n"
            "   - Synthesizes (not just summarizes) key findings with specific data points\n"
            "   - Draws meaningful, non-obvious conclusions from the research\n"
            "   - Discusses broader implications and potential future developments\n"
            "   - Ends with a strong closing statement or call to action\n\n"
            "Format as:\n"
            "## Introduction\n[text]\n\n## Conclusion\n[text]"
        )

        intro_conclusion = self.model.generate(
            prompt=intro_conclusion_prompt,
            system=(
                "You are an expert research writer. Write compelling, substantive "
                "introductions and data-supported conclusions that demonstrate deep "
                "understanding of the material."
            ),
            temperature=0.4,
            max_tokens=3072,
            repeat_penalty=1.3,
        )
        intro_conclusion = self._truncate_repetition(intro_conclusion)

        if synthesis_ledger:
            try:
                synthesis_ledger.append_filtered_data("Introduction & Conclusion", intro_conclusion)
            except Exception:
                pass

        # ---- Step 4: Final Assembly & Polish ----
        step_name = synthesis_steps[3].get("step_name", "Polish") if len(synthesis_steps) > 3 else "Polish"
        yield {"type": "synthesis_step", "step": 4, "name": step_name}

        # Parse intro and conclusion from the combined output
        intro_text = ""
        conclusion_text = ""
        intro_match = re.search(
            r'##\s*Introduction\s*\n(.*?)(?=##\s*Conclusion|\Z)',
            intro_conclusion, re.DOTALL | re.IGNORECASE,
        )
        conclusion_match = re.search(
            r'##\s*Conclusion\s*\n(.*)',
            intro_conclusion, re.DOTALL | re.IGNORECASE,
        )
        if intro_match:
            intro_text = intro_match.group(1).strip()
        if conclusion_match:
            conclusion_text = conclusion_match.group(1).strip()

        # If we couldn't parse sections, use the whole thing as intro
        if not intro_text and not conclusion_text:
            intro_text = intro_conclusion

        # Assemble final document
        title_match = re.search(r'^#\s+(.+)', outline)
        title = title_match.group(1).strip() if title_match else task

        final_doc = f"# {title}\n\n"
        if intro_text:
            final_doc += f"## Introduction\n\n{intro_text}\n\n"
        final_doc += body
        if conclusion_text:
            final_doc += f"\n\n## Conclusion\n\n{conclusion_text}\n"

        # Final polish pass — clean up formatting issues
        polish_prompt = (
            f"Review and polish this research document. Fix any:\n"
            f"- Formatting inconsistencies\n"
            f"- Duplicate headings\n"
            f"- Incomplete sentences\n"
            f"- Missing transitions between sections\n\n"
            f"DOCUMENT:\n{final_doc[:14000]}\n\n"
            f"Return the COMPLETE polished document. Preserve ALL factual content — "
            f"do not remove data or shorten sections. Only improve flow, "
            f"fix formatting, and add transitions where needed. "
            f"Do NOT add meta-commentary about your edits — just return the document."
        )

        polished = self.model.generate(
            prompt=polish_prompt,
            system=(
                "You are a document editor. Return the polished document and nothing else. "
                "Do not add commentary, notes, or explanations about your changes. "
                "Preserve ALL factual content. Only improve flow and fix formatting."
            ),
            temperature=0.3,
            max_tokens=6144,
            repeat_penalty=1.4,
        )
        polished = self._truncate_repetition(polished)

        # Use polished if it's substantial, otherwise use assembled
        if polished and len(polished) > len(final_doc) * 0.5:
            result = polished
        else:
            result = final_doc

        if synthesis_ledger:
            try:
                synthesis_ledger.append_filtered_data("Final Document", result[:8000])
            except Exception:
                pass

        # --- Auto-generate Word document (.docx) ---
        doc_path = None
        try:
            doc_tool = self.tools.get("document_create") if self.tools else None
            if doc_tool:
                import re as _re
                # Build a safe filename from the task
                safe_title = _re.sub(r'[<>:"/\\|?*]', '', task[:60]).strip() or "Deep_Analysis"
                safe_title = safe_title.replace(' ', '_')
                filename = f"{safe_title}.docx"

                # Prefer Desktop, fallback to Documents
                desktop = os.path.join(os.path.expanduser("~"), "Desktop")
                if not os.path.isdir(desktop):
                    desktop = os.path.join(os.path.expanduser("~"), "Documents")
                out_path = os.path.join(desktop, filename)

                doc_result = doc_tool.execute(
                    action="word", path=out_path, title=task[:120], content=result
                )
                if doc_result and doc_result.success:
                    doc_path = out_path
                    self.logger.info("Document saved: %s", doc_path)
                else:
                    self.logger.warning("Document generation failed: %s",
                                        getattr(doc_result, 'error', 'unknown'))
        except Exception as exc:
            self.logger.warning("Auto-doc generation failed: %s", exc)

        final_content = result
        if doc_path:
            final_content += f"\n\n---\n**Document saved:** {doc_path}"

        yield {"type": "answer", "content": final_content}

    # ------------------------------------------------------------------
    # Repetition Detection
    # ------------------------------------------------------------------

    @staticmethod
    def _truncate_repetition(text: str, window: int = 80, threshold: int = 3) -> str:
        """Detect and truncate repetitive loops in model output.

        Scans the text for any line-level chunk of *window* characters that
        repeats *threshold* or more times consecutively.  When found, the
        text is truncated just before the first repeated occurrence.
        """
        if not text or len(text) < window * threshold:
            return text

        lines = text.split('\n')
        seen_lines: dict[str, int] = {}
        repeat_start = -1
        consecutive = 0
        prev_key = None

        for i, line in enumerate(lines):
            key = line.strip()
            if not key:
                continue
            if key == prev_key:
                consecutive += 1
                if consecutive >= threshold and repeat_start == -1:
                    repeat_start = i - threshold + 1
            else:
                consecutive = 1
            prev_key = key

        # Also check for multi-line block repetition
        if repeat_start == -1:
            block_size = 4  # check 4-line blocks
            for i in range(len(lines) - block_size * threshold):
                block = '\n'.join(lines[i:i + block_size]).strip()
                if len(block) < 40:
                    continue
                count = 0
                j = i
                while j + block_size <= len(lines):
                    candidate = '\n'.join(lines[j:j + block_size]).strip()
                    if candidate == block:
                        count += 1
                        j += block_size
                    else:
                        break
                if count >= threshold:
                    repeat_start = i + block_size
                    break

        if repeat_start > 0:
            truncated = '\n'.join(lines[:repeat_start]).rstrip()
            return truncated

        return text

    # ------------------------------------------------------------------
    # Research Data Gathering
    # ------------------------------------------------------------------

    def _gather_all_findings(self, task: str, collection: str) -> str:
        """Gather all research findings from ledger and vector memory."""
        all_findings = ""
        ledger = getattr(self, '_context_ledger', None)
        ledger_sections = 0

        # PRIMARY: Read from Context Ledger
        if ledger:
            try:
                for heading in list(ledger.sections.keys()):
                    if heading in ("Task", "Prompt Plan"):
                        continue
                    section_text = ledger.read_section(heading)
                    if section_text:
                        all_findings += f"\n\n## {heading}\n{section_text}"
                        ledger_sections += 1
            except Exception as exc:
                self.logger.warning("Ledger read failed during synthesis: %s", exc)

        # FALLBACK: Vector memory if ledger is empty
        results = None
        if not all_findings:
            try:
                if hasattr(self.vector_store, '_memory_store'):
                    docs = self.vector_store._memory_store.get(collection, [])
                    if docs:
                        parts = []
                        for doc in docs:
                            meta = doc.get("metadata", {})
                            phase = meta.get("phase", "?")
                            pname = meta.get("phase_name", "Unknown")
                            parts.append(
                                f"## Phase {phase}: {pname}\n"
                                f"{doc.get('text', 'No findings')}"
                            )
                        all_findings = "\n\n".join(parts)
                        results = docs

                if not all_findings:
                    results = self.vector_store.search(
                        task, n_results=20, collection=collection,
                    )
                    if results:
                        parts = []
                        for r in results:
                            meta = r.get("metadata", {})
                            phase = meta.get("phase", "?")
                            pname = meta.get("phase_name", "Unknown")
                            parts.append(
                                f"## Phase {phase}: {pname}\n"
                                f"{r.get('text', 'No findings')}"
                            )
                        all_findings = "\n\n".join(parts)
            except Exception as exc:
                self.logger.warning("Failed to retrieve findings: %s", exc)

        self.logger.info(
            "Gathered %d chars from %d ledger sections + %d vector results",
            len(all_findings), ledger_sections,
            len(results) if results else 0,
        )
        return all_findings

    # ------------------------------------------------------------------
    # Skill / Document Guidance Integration
    # ------------------------------------------------------------------

    def _get_skill_guidance(self, task: str) -> str:
        """Get matched skill content for professional document formatting."""
        skill_reg = getattr(self, '_skill_registry', None)
        if not skill_reg:
            return ""
        try:
            content = skill_reg.get_matched_content(task)
            return content or ""
        except Exception:
            return ""

    def _get_source_guidance(self, task: str) -> str:
        """Get academic source guidance for research phase prompts.

        Uses the topic detector and source registry to recommend relevant
        academic databases for the given task.
        """
        try:
            from sovereign_titan.sources.topic_detector import detect_domains
            from sovereign_titan.sources.registry import get_sources_for_topic
        except ImportError:
            return ""

        try:
            domains = detect_domains(task)
            sources = get_sources_for_topic(domains)
            if not sources:
                return ""

            lines = ["--- RECOMMENDED ACADEMIC SOURCES ---"]
            for src in sources[:6]:
                api_tag = " [has API — use academic_search]" if src.has_api else f" [use site:{src.base_url.split('//')[1]}]"
                lines.append(f"  - {src.display_name}: {src.base_url}{api_tag}")
            lines.append(
                "Use academic_search for scholarly/peer-reviewed results alongside web_search."
            )
            return "\n".join(lines)
        except Exception:
            return ""

    def _get_pipeline_guidance(self) -> str:
        """Get the deep-pipeline skill content for research phase agents.

        Always loads the deep-pipeline skill, regardless of task text matching.
        This ensures every research phase agent gets anti-hallucination guidance.
        """
        skill_reg = getattr(self, '_skill_registry', None)
        if not skill_reg:
            return ""
        try:
            return skill_reg.get_content("deep-pipeline")
        except Exception:
            return ""

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _sanitize_json(text: str) -> str:
        """Clean common LLM JSON mistakes before parsing."""
        text = re.sub(r'<think>.*?</think>\s*', '', text, flags=re.DOTALL)
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
        text = re.sub(r',\s*([}\]])', r'\1', text)
        return text

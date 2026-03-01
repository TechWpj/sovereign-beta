"""Deep Analysis Pipeline for multi-step, multi-prompt reasoning."""
from __future__ import annotations

import json
import logging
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
    stores findings in vector memory, and a final synthesis step
    combines all findings into a comprehensive result.

    For factual research tasks, delegates to MapReduceResearchDAG
    (parallel search + distill + synthesize) instead of sequential phases.
    """

    def __init__(
        self,
        model_nexus: ModelNexus,
        tool_registry: ToolRegistry,
        vector_store: VectorMemoryStore,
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

    def _should_use_deep_analysis(self, task: str) -> Tuple[bool, Optional[str]]:
        """Check if the task is appropriate for deep analysis.

        Returns (True, None) if appropriate, or (False, None) if not.
        Opinion and creative tasks should bypass deep analysis entirely.
        """
        if self._OPINION_RE.search(task):
            return False, None
        if self._CREATIVE_RE.search(task):
            return False, None
        return True, None

    def _is_factual_research(self, task: str) -> bool:
        """Check if the task is factual research suitable for Map-Reduce DAG."""
        if self._OPINION_RE.search(task):
            return False
        if self._CREATIVE_RE.search(task):
            return False
        return bool(self._FACTUAL_RESEARCH_RE.search(task))

    def _try_quick_answer(self, task: str) -> Optional[str]:
        """Quick web search for factual queries before launching full pipeline."""
        if self._STOCK_RE.search(task):
            try:
                result = self.tools.execute("web_search", query=task)
                if result.success and result.output:
                    return str(result.output)
            except Exception:
                pass
        return None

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

        try:
            # Plan phases
            phases = self._plan_phases(task)
            self.logger.info("Planned %d phases for task: %s", len(phases), task[:80])

            # Execute each phase
            for i, phase_info in enumerate(phases):
                if ledger:
                    ledger.set_status(
                        f"Phase {i + 1} of {len(phases)}: {phase_info['phase_name']}"
                    )
                yield from self._run_phase(
                    i + 1, phase_info, task_id, collection, task,
                    system_prompt_override,
                )

            # Synthesis
            if ledger:
                ledger.set_status("Synthesizing final document...")
            yield from self._synthesize(task, collection, len(phases))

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

    def _plan_phases(self, task: str) -> List[Dict[str, str]]:
        """Use the LLM to break the task into research phases."""
        tool_names = ", ".join(self.tools.list_tools()[:10])

        plan_prompt = (
            f"Break this research task into 3-5 phases.\n\n"
            f"Task: {task}\n\n"
            f"Tools available: {tool_names}\n\n"
            f'Return a JSON array. Example:\n'
            f'[{{"phase_name": "Background Research", "description": "Search for background information on the topic", "tools_to_use": "web_search, web_fetch"}},\n'
            f' {{"phase_name": "Data Collection", "description": "Gather specific statistics and data points", "tools_to_use": "web_search, web_fetch"}},\n'
            f' {{"phase_name": "Analysis", "description": "Analyze and verify the collected data", "tools_to_use": "calculator, code_execute"}}]\n\n'
            f"Return ONLY the JSON array."
        )

        response = self.model.generate(
            prompt=plan_prompt,
            system="You are a research planner. Return only a valid JSON array.",
            temperature=0.3,
            max_tokens=512,
        )

        return self._parse_plan(response, task)

    @staticmethod
    def _sanitize_json(text: str) -> str:
        """Clean common LLM JSON mistakes before parsing."""
        # Strip <think>...</think> blocks
        text = re.sub(r'<think>.*?</think>\s*', '', text, flags=re.DOTALL)
        # Remove control characters except \n \r \t
        text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
        # Remove trailing commas before } or ]
        text = re.sub(r',\s*([}\]])', r'\1', text)
        return text

    def _parse_plan(self, response: str, task: str = "") -> List[Dict[str, str]]:
        """Parse the LLM's phase plan from JSON."""
        # Strip markdown code fences if present
        cleaned = re.sub(r"```(?:json)?\s*", "", response)
        cleaned = cleaned.strip().rstrip("`")
        cleaned = self._sanitize_json(cleaned)

        # Find the array bounds
        start = cleaned.find("[")
        end = cleaned.rfind("]")

        phases = None
        if start >= 0 and end > start:
            json_str = cleaned[start : end + 1]
            for attempt_str in (json_str,):
                try:
                    phases = json.loads(attempt_str)
                    break
                except json.JSONDecodeError:
                    pass

            if phases is None:
                # Fix single quotes, unquoted keys, and newlines inside strings
                fixed = json_str.replace("'", '"')
                fixed = re.sub(r'(?<=[{\[,])\s*(\w+)\s*:', r' "\1":', fixed)
                # Collapse stray newlines inside string values
                fixed = re.sub(r'(?<=": ")([^"]*)\n([^"]*")', r'\1 \2', fixed)
                try:
                    phases = json.loads(fixed)
                except json.JSONDecodeError:
                    pass

        # Third attempt: extract individual JSON objects if array parse failed
        if not isinstance(phases, list) or len(phases) == 0:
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

        if isinstance(phases, list) and len(phases) > 0:
            # Validate each phase has required fields
            valid = []
            for p in phases:
                if isinstance(p, dict) and "phase_name" in p and "description" in p:
                    valid.append({
                        "phase_name": str(p["phase_name"]),
                        "description": str(p["description"]),
                        "tools_to_use": str(p.get("tools_to_use", "")),
                    })
            if valid:
                return valid

        # Fallback: create a task-aware 3-phase plan
        self.logger.warning("Could not parse phase plan, using default 3-phase plan")
        return [
            {
                "phase_name": "Initial Research",
                "description": f"Search for key facts and current information about: {task}",
                "tools_to_use": "web_search, web_fetch",
            },
            {
                "phase_name": "Deep Investigation",
                "description": f"Fetch detailed articles and gather specific data about: {task}",
                "tools_to_use": "web_search, web_fetch",
            },
            {
                "phase_name": "Analysis & Verification",
                "description": f"Cross-check findings, verify data accuracy, and identify key conclusions about: {task}",
                "tools_to_use": "web_search, web_fetch, calculator",
            },
        ]

    def _run_phase(
        self,
        phase_num: int,
        phase_info: Dict[str, str],
        task_id: str,
        collection: str,
        original_task: str,
        system_prompt_override: Optional[str] = None,
    ) -> Generator[Dict[str, Any], None, None]:
        """Run a single research phase with a fresh ReActAgent."""
        from sovereign_titan.agents.react import ReActAgent

        phase_name = phase_info["phase_name"]
        description = phase_info["description"]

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
        phase_prompt = (
            f"You are conducting Phase {phase_num} of a deep analysis.\n"
            f"Original task: {original_task}\n\n"
            f"Phase: {phase_name}\n"
            f"Objective: {description}\n"
        )
        if memory_context:
            phase_prompt += (
                f"\nPrior findings from earlier phases:\n{memory_context}\n"
            )
        phase_prompt += (
            f"\nUse the available tools to thoroughly investigate this phase. "
            f"Gather concrete facts, data, and evidence. "
            f"CRITICAL: After each successful web_search or web_fetch, use the "
            f"ledger_write tool to save the key facts, statistics, names, dates, "
            f"and data points you found. Use descriptive headings like "
            f"'Nuclear Plants in Illinois' or 'Economic Impact Data'. "
            f"This saved data will be used to write the final document."
        )

        # Create a fresh agent for this phase, wiring in skill registry
        # and prompt infrastructure so skill content injects into phases.
        agent = ReActAgent(
            self.model, self.tools, max_iterations=10,
            tool_memory=self.tool_memory,
            inner_monologue=self.inner_monologue,
        )
        # Wire subsystems from the parent agent (if available via entry.py)
        if hasattr(self, '_skill_registry') and self._skill_registry:
            agent._skill_registry = self._skill_registry
        if hasattr(self, '_prompt_compiler') and self._prompt_compiler:
            agent._prompt_compiler = self._prompt_compiler
        if hasattr(self, '_prompt_registry') and self._prompt_registry:
            agent._prompt_registry = self._prompt_registry
        # Wire context ledger so phase agents can read accumulated research
        if hasattr(self, '_context_ledger') and self._context_ledger:
            agent._context_ledger = self._context_ledger

        # Run the agent and yield its events with phase annotation.
        # CRITICAL: Accumulate raw tool results (web_search, web_fetch)
        # as a reference document so synthesis has actual data to work with.
        findings = ""
        raw_research_parts: List[str] = []
        _RESEARCH_TOOLS = {"web_search", "web_fetch"}

        for event in agent.run_streaming(
            phase_prompt, system_prompt_override=system_prompt_override,
        ):
            if event["type"] == "answer":
                findings = event["content"]
            elif event["type"] == "tool_result":
                # Capture successful research tool outputs as raw reference data
                if event.get("success") and event.get("tool") in _RESEARCH_TOOLS:
                    output = event.get("output", "")
                    if output and len(output) > 20:
                        label = event["tool"].upper()
                        # Truncate individual results to keep memory manageable
                        raw_research_parts.append(
                            f"[{label}]:\n{output[:3000]}"
                        )
                # Pass through inner events with phase number
                event["phase"] = phase_num
                yield event
            else:
                # Pass through inner events with phase number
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
                # Null-state: distiller found no relevant data — drop this chunk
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

        # Combine agent answer with raw research data.
        # The raw research ensures actual facts survive even if the
        # agent's answer was vague.
        combined = ""
        if findings:
            combined += f"Agent summary:\n{findings}\n\n"
        if raw_research:
            combined += f"Raw research data:\n{raw_research}"
        # Truncate to avoid overwhelming vector memory (keep first 8000 chars)
        if len(combined) > 8000:
            combined = combined[:8000] + "\n[...truncated]"

        # Store combined findings + raw research in vector memory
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

            # Also write to Context Ledger so subsequent phase agents can
            # read accumulated research via ledger_read_toc / ledger_read
            ledger = getattr(self, '_context_ledger', None)
            if ledger:
                try:
                    ledger.append_filtered_data(
                        f"Phase {phase_num}: {phase_name}",
                        combined[:4000],
                    )
                except Exception as exc:
                    self.logger.debug("Ledger write failed for phase %d: %s", phase_num, exc)
        else:
            self.logger.warning("Phase %d produced no findings or research data", phase_num)

        yield {
            "type": "phase_complete",
            "phase": phase_num,
            "findings": combined.strip() or "(No findings produced)",
        }

    def _synthesize(
        self,
        task: str,
        collection: str,
        phase_count: int,
    ) -> Generator[Dict[str, Any], None, None]:
        """Retrieve all findings and produce a comprehensive synthesis."""
        yield {"type": "synthesis_start"}

        # PRIMARY: Read from Context Ledger — this has structured data
        # that agents wrote during research phases via ledger_write tool,
        # plus the raw research data we stored after each phase.
        all_findings = ""
        ledger = getattr(self, '_context_ledger', None)
        ledger_sections = 0
        if ledger:
            try:
                for heading in list(ledger.sections.keys()):
                    if heading == "Task":
                        continue
                    section_text = ledger.read_section(heading)
                    if section_text:
                        all_findings += f"\n\n## {heading}\n{section_text}"
                        ledger_sections += 1
            except Exception as exc:
                self.logger.warning("Ledger read failed during synthesis: %s", exc)

        # FALLBACK: If ledger is empty, read directly from vector memory
        # (bypasses similarity floor and token budget)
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
                            parts.append(f"## Phase {phase}: {pname}\n{doc.get('text', 'No findings')}")
                        all_findings = "\n\n".join(parts)
                        results = docs

                # Secondary fallback: semantic search (ChromaDB)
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
                            parts.append(f"## Phase {phase}: {pname}\n{r.get('text', 'No findings')}")
                        all_findings = "\n\n".join(parts)
            except Exception as exc:
                self.logger.warning("Failed to retrieve findings for synthesis: %s", exc)

        self.logger.info(
            "Synthesis: %d chars from %d ledger sections + %d vector results",
            len(all_findings), ledger_sections,
            len(results) if results else 0,
        )

        if not all_findings:
            yield {
                "type": "answer",
                "content": "Unable to synthesize — no findings were produced during research phases.",
            }
            return

        # Cap findings to ~12000 chars (~3000 tokens) to leave room for
        # the synthesis output (4096 tokens) within the model's context
        if len(all_findings) > 12000:
            all_findings = all_findings[:12000] + "\n[...additional data truncated]"

        synthesis_prompt = (
            f"Write a detailed research document based on the following data.\n\n"
            f"Topic: {task}\n\n"
            f"Research data:\n{all_findings}\n\n"
            f"INSTRUCTIONS: Write a well-structured document with:\n"
            f"1. An introduction section\n"
            f"2. Multiple body sections with specific facts and data from the research above\n"
            f"3. A conclusion section\n"
            f"Use ONLY facts from the research data. Do not invent information.\n"
            f"Write at least 800 words. Use markdown headings (## Section Name)."
        )

        response = self.model.generate(
            prompt=synthesis_prompt,
            system=(
                "You are an expert research writer. Your job is to synthesize raw research data "
                "into a comprehensive, well-structured document. Use specific facts and data points "
                "from the provided research. Never fabricate information — only use what was found."
            ),
            temperature=0.4,
            max_tokens=4096,
        )

        yield {"type": "answer", "content": response}

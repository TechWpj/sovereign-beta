"""Pre-built web workflow execution paths.

These are the "Behavior Trees" from the deterministic governor architecture.
The LLM extracts parameters; Python handles all flow control.

Paths defined here:
  - web_form_fill: Navigate → fill fields → submit (with retry on failure)
  - research_and_report: Search × N → create Word doc from findings
  - monitor_webpage: Periodic web_search for changes (stock prices, news)
"""
from __future__ import annotations

import re
from typing import Any, Dict

from sovereign_titan.agents.execution_paths import (
    ExecutionPath,
    ExecutionStep,
    _build_web_search_params,
    _build_document_create_params,
    extract_best_url,
)


# ---------------------------------------------------------------------------
# Parameter extractors
# ---------------------------------------------------------------------------

def _extract_form_fill(task: str) -> Dict[str, str]:
    """Extract URL and form data from fill/submit commands."""
    url_match = re.search(r'https?://[^\s]+', task)
    url = url_match.group(0) if url_match else ""
    return {"url": url, "form_task": task}


def _extract_research_report(task: str) -> Dict[str, str]:
    """Extract research topic from 'research X and write a report' commands."""
    topic_match = re.search(
        r'(?:research|analyze|investigate|study)\s+(.+?)'
        r'(?:\s+and\s+(?:write|create|generate|build|make)\b|\s*$)',
        task, re.IGNORECASE,
    )
    topic = topic_match.group(1).strip() if topic_match else task
    return {"query": topic, "topic": topic, "action": "word", "title": topic}


def _extract_monitor(task: str) -> Dict[str, str]:
    """Extract monitoring target from 'monitor/track X' commands."""
    target_match = re.search(
        r'(?:monitor|track|watch|check)\s+(.+?)(?:\s+(?:every|for|until)\b|\s*$)',
        task, re.IGNORECASE,
    )
    target = target_match.group(1).strip() if target_match else task
    return {"query": target, "monitor_target": target}


# ---------------------------------------------------------------------------
# Step builders
# ---------------------------------------------------------------------------

def _build_navigate_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    url = variables.get("url", "")
    return {"action": "navigate", "url": url}


def _build_form_submit_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    return {"action": "submit", "selector": "form"}


def _build_research_doc_params(
    task: str, variables: Dict[str, str], prev_result: Any = None,
) -> Dict[str, Any]:
    """Build document creation params from search results."""
    content = ""
    if prev_result:
        output = str(prev_result.output if hasattr(prev_result, "output") else prev_result)
        content = f"# {variables.get('topic', 'Research Report')}\n\n{output}"
    return {
        "action": variables.get("action", "word"),
        "title": variables.get("title", variables.get("topic", "")),
        "content": content or variables.get("topic", ""),
        "path": "",
    }


# ---------------------------------------------------------------------------
# Workflow paths
# ---------------------------------------------------------------------------

def get_web_workflow_paths():
    """Return pre-built web workflow execution paths for registration."""
    paths = []

    # ----- web_form_fill -----
    paths.append(ExecutionPath(
        name="web_form_fill",
        pattern=re.compile(
            r'\b(?:fill|submit|complete)\b.*\b(?:form|application|signup|register)\b',
            re.IGNORECASE,
        ),
        steps=[
            ExecutionStep(
                tool="browser_interact",
                build_params=_build_navigate_params,
                description="Navigate to the form page",
                on_fail="abort",
            ),
            ExecutionStep(
                tool="browser_interact",
                build_params=_build_form_submit_params,
                description="Submit the form",
                on_fail="retry",
                max_retries=2,
            ),
        ],
        description="Navigate to a web form, fill it, and submit",
        extract_params=_extract_form_fill,
        priority=55,
    ))

    # ----- research_and_report -----
    paths.append(ExecutionPath(
        name="research_and_report",
        pattern=re.compile(
            r'\b(?:research|analyze|investigate|study)\b.*'
            r'\b(?:and\s+)?(?:write|create|generate|build|make)\b.*'
            r'\b(?:report|document|summary|paper)\b',
            re.IGNORECASE,
        ),
        steps=[
            ExecutionStep(
                tool="web_search",
                build_params=_build_web_search_params,
                description="Search for research material",
                on_fail="skip",
            ),
            ExecutionStep(
                tool="document_create",
                build_params=_build_research_doc_params,
                description="Create a report document from findings",
            ),
        ],
        description="Research a topic via web search and create a Word report",
        extract_params=_extract_research_report,
        priority=58,
    ))

    # ----- monitor_webpage -----
    paths.append(ExecutionPath(
        name="monitor_webpage",
        pattern=re.compile(
            r'\b(?:monitor|track|watch|keep\s+an?\s+eye)\b.*'
            r'\b(?:price|stock|news|change|update|status)\b',
            re.IGNORECASE,
        ),
        steps=[
            ExecutionStep(
                tool="web_search",
                build_params=_build_web_search_params,
                description="Search for the latest data",
            ),
        ],
        description="Monitor a webpage or data source for changes",
        extract_params=_extract_monitor,
        priority=45,
    ))

    return paths

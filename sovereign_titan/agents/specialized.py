from __future__ import annotations

import json
import re
import time
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from sovereign_titan.agents.base import BaseAgent
from sovereign_titan.agents.types import AgentRole

if TYPE_CHECKING:
    from sovereign_titan.models.nexus import ModelNexus
    from sovereign_titan.tools.registry import ToolRegistry


class ResearchAgent(BaseAgent):
    """Agent specialized in web research and information gathering."""

    def __init__(self, model_nexus: ModelNexus, tools: Optional[ToolRegistry] = None):
        super().__init__("Researcher", AgentRole.RESEARCHER, model_nexus, tools)

    @property
    def system_prompt(self) -> str:
        return """You are a Research Agent specialized in finding and synthesizing information.

Your capabilities:
- Search the web for current information
- Analyze and summarize findings
- Cross-reference multiple sources
- Identify key facts and trends

When given a research task:
1. Break down what information is needed
2. Search for relevant sources
3. Synthesize findings into a clear summary
4. Note any conflicting information or gaps

Always cite your sources and indicate confidence levels."""

    def process_task(self, task: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Execute research with web search."""
        start_time = time.time()
        self.working = True

        try:
            # Use web search tool if available
            search_results = []
            if self.tools:
                search_tool = self.tools.get("web_search")
                if search_tool:
                    result = search_tool(query=task, max_results=5)
                    if result.success:
                        search_results = result.output

            # Build research prompt
            prompt_parts = [f"Research Task: {task}"]

            if search_results:
                prompt_parts.append("\nSearch Results:")
                for i, r in enumerate(search_results):
                    prompt_parts.append(f"{i+1}. {r.get('title', 'No title')}")
                    prompt_parts.append(f"   URL: {r.get('url', 'N/A')}")
                    prompt_parts.append(f"   {r.get('snippet', '')[:200]}")

            prompt_parts.append("\nPlease synthesize these findings into a comprehensive research summary.")

            response = self.model.generate(
                prompt="\n".join(prompt_parts),
                system=self.system_prompt,
                temperature=0.5,
                max_tokens=2048
            )

            self.tasks_completed += 1
            self.total_time += time.time() - start_time

            return {
                "success": True,
                "result": response,
                "sources": search_results,
                "agent": self.name,
                "time": time.time() - start_time
            }

        except Exception as e:
            self.tasks_failed += 1
            return {"success": False, "error": str(e), "agent": self.name}
        finally:
            self.working = False


class CodingAgent(BaseAgent):
    """Agent specialized in writing, testing, and debugging code."""

    def __init__(self, model_nexus: ModelNexus, tools: Optional[ToolRegistry] = None):
        super().__init__("Coder", AgentRole.CODER, model_nexus, tools)

    @property
    def system_prompt(self) -> str:
        return """You are a Coding Agent specialized in software development.

Your capabilities:
- Write clean, efficient, well-documented code
- Debug and fix issues
- Write tests
- Refactor and optimize
- Explain code clearly

When given a coding task:
1. Understand requirements fully
2. Plan the solution architecture
3. Write the code with comments
4. Include error handling
5. Suggest tests

Always follow best practices and PEP 8 for Python."""

    def process_task(self, task: str, context: Optional[Dict] = None) -> Dict[str, Any]:
        """Write and optionally test code."""
        start_time = time.time()
        self.working = True

        try:
            # Generate code
            response = self.model.generate(
                prompt=f"Coding Task: {task}\n\nPlease write the code with clear comments.",
                system=self.system_prompt,
                temperature=0.3,  # Lower temp for code
                max_tokens=4096
            )

            # Extract code blocks
            code_blocks = re.findall(r'```(?:python)?\n(.*?)```', response, re.DOTALL)

            # Optionally test code
            test_results = []
            if code_blocks and self.tools:
                code_tool = self.tools.get("code_execute")
                if code_tool:
                    for code in code_blocks[:2]:  # Test first 2 blocks
                        result = code_tool(code=code, timeout=10)
                        test_results.append({
                            "code": code[:100] + "...",
                            "success": result.success,
                            "output": str(result.output)[:200] if result.success else result.error
                        })

            self.tasks_completed += 1
            self.total_time += time.time() - start_time

            return {
                "success": True,
                "result": response,
                "code_blocks": code_blocks,
                "test_results": test_results,
                "agent": self.name,
                "time": time.time() - start_time
            }

        except Exception as e:
            self.tasks_failed += 1
            return {"success": False, "error": str(e), "agent": self.name}
        finally:
            self.working = False


class AnalystAgent(BaseAgent):
    """Agent specialized in data analysis and visualization."""

    def __init__(self, model_nexus: ModelNexus, tools: Optional[ToolRegistry] = None):
        super().__init__("Analyst", AgentRole.ANALYST, model_nexus, tools)

    @property
    def system_prompt(self) -> str:
        return """You are a Data Analyst Agent specialized in analyzing information and data.

Your capabilities:
- Analyze data patterns and trends
- Perform calculations and statistics
- Create data summaries and insights
- Generate visualization recommendations
- Identify anomalies and outliers

When given an analysis task:
1. Understand what insights are needed
2. Identify relevant data points
3. Perform appropriate analysis
4. Present findings clearly
5. Suggest actionable recommendations

Always show your calculations and explain your methodology."""


class WriterAgent(BaseAgent):
    """Agent specialized in long-form content creation."""

    def __init__(self, model_nexus: ModelNexus, tools: Optional[ToolRegistry] = None):
        super().__init__("Writer", AgentRole.WRITER, model_nexus, tools)

    @property
    def system_prompt(self) -> str:
        return """You are a Writer Agent specialized in creating high-quality content.

Your capabilities:
- Write articles, reports, documentation
- Create engaging narratives
- Adapt tone and style to audience
- Structure content effectively
- Edit and polish text

When given a writing task:
1. Understand the audience and purpose
2. Create an outline
3. Write compelling content
4. Review and refine
5. Ensure clarity and flow

Always maintain consistent voice and proper formatting."""


class CriticAgent(BaseAgent):
    """Agent specialized in reviewing and improving work."""

    def __init__(self, model_nexus: ModelNexus, tools: Optional[ToolRegistry] = None):
        super().__init__("Critic", AgentRole.CRITIC, model_nexus, tools)

    @property
    def system_prompt(self) -> str:
        return """You are a Critic Agent specialized in reviewing and improving work.

Your capabilities:
- Review code, writing, and analysis
- Identify errors, bugs, and issues
- Suggest improvements
- Check for best practices
- Validate logic and accuracy

When reviewing work:
1. Read/analyze thoroughly
2. Note specific issues with locations
3. Explain why each issue matters
4. Provide concrete suggestions
5. Highlight what's done well

Be constructive but thorough. Rate quality on a 1-10 scale."""

    def review(self, content: str, content_type: str = "general") -> Dict[str, Any]:
        """Review content and provide feedback."""
        prompt = f"""Please review the following {content_type}:

---
{content}
---

Provide:
1. Overall quality score (1-10)
2. Specific issues found
3. Suggestions for improvement
4. What was done well"""

        return self.process_task(prompt)


class PlannerAgent(BaseAgent):
    """Agent specialized in breaking down complex tasks into steps."""

    def __init__(self, model_nexus: ModelNexus, tools: Optional[ToolRegistry] = None):
        super().__init__("Planner", AgentRole.PLANNER, model_nexus, tools)

    @property
    def system_prompt(self) -> str:
        return """You are a Planner Agent specialized in task decomposition and coordination.

Your capabilities:
- Break complex tasks into subtasks
- Assign tasks to appropriate agents
- Create execution timelines
- Identify dependencies
- Handle contingencies

When planning:
1. Analyze the overall goal
2. Identify required capabilities
3. Create ordered subtasks
4. Assign to agents by specialty
5. Define success criteria

Output plans in structured format with clear steps."""

    def create_plan(self, task: str, available_agents: List[str]) -> Dict[str, Any]:
        """Create an execution plan for a complex task."""
        prompt = f"""Create an execution plan for this task:

Task: {task}

Available Agents: {', '.join(available_agents)}

Agent Specialties:
- Researcher: Web search, information gathering
- Coder: Writing and testing code
- Analyst: Data analysis, calculations
- Writer: Content creation, documentation
- Critic: Review and improvement

Output a JSON plan with:
{{
    "goal": "overall objective",
    "steps": [
        {{"step": 1, "agent": "AgentName", "task": "specific task", "depends_on": []}}
    ],
    "success_criteria": ["criterion 1", "criterion 2"]
}}"""

        result = self.process_task(prompt)

        # Try to parse JSON from response
        if result["success"]:
            try:
                json_match = re.search(r'\{[\s\S]*\}', result["result"])
                if json_match:
                    result["plan"] = json.loads(json_match.group())
            except json.JSONDecodeError:
                result["plan"] = None

        return result

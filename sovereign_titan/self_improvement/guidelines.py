"""Self-improvement guidelines for Sovereign Titan.

Two guideline sets:

1. REFINEMENT_GUIDELINES — injected into the local model's prompt so it knows
   how to structure a good self-improvement request for Claude Code.

2. EXECUTION_GUIDELINES — appended to the prompt sent to Claude Code so it
   knows project-specific dos/don'ts when implementing self-improvement changes.
"""

# ---------------------------------------------------------------------------
# Guidelines for the LOCAL model that refines ideas into coding prompts
# ---------------------------------------------------------------------------

REFINEMENT_GUIDELINES = """
## How to Write a Self-Improvement Prompt

You are generating a coding prompt that Claude Code will execute autonomously.
The quality of your prompt directly determines whether the improvement succeeds
or gets rejected. Follow these rules exactly.

### Required Sections (include ALL of these)

1. **WHAT**: One sentence describing the improvement.
2. **WHY**: What problem does it solve? What symptom triggered this idea?
3. **WHERE**: Exact file path(s) to modify (e.g., `sovereign_titan/agents/react.py`).
   Name the specific function or class if known.
4. **HOW**: Step-by-step description of the code changes. Be explicit:
   - "Add a parameter `timeout` to `_execute_step()` with default 30"
   - "Replace the `for` loop at line ~X with a list comprehension"
   - "Add an `if settings.TITAN_NEW_FLAG:` guard around the new behavior"
5. **TESTS**: What test file to create or update, and what cases to cover.
   Name at least 2 specific test scenarios.
6. **SAFETY**: Any risks or things to watch out for (imports, side effects,
   performance, backward compatibility).

### DOs
- Be specific — name files, functions, classes, parameters
- Keep changes to ONE logical unit (one feature, one fix, one refactor)
- Include the exact settings flag name if adding new behavior (TITAN_*)
- Reference existing patterns: "follow the same pattern as X in Y.py"
- Mention which existing tests must still pass
- Scope changes to 1-3 files maximum

### DON'Ts
- Don't be vague ("improve performance", "make it better", "refactor things")
- Don't propose changes to protected files:
  * kernel/v100.py, kernel/v101.py (core kernel — audited, frozen)
  * settings.py DEFAULT VALUES (add NEW settings, don't change existing defaults)
  * REACT_SYSTEM_PROMPT in agents/react.py (carefully tuned)
  * The 3-specialist model architecture (no MoE, no model merging)
- Don't bundle unrelated changes in one prompt
- Don't propose removing existing features or tests
- Don't add dependencies that aren't already in the project
- Don't propose changes that require GPU rebuilds or model retraining

### Example of a GOOD prompt:

```
WHAT: Add retry logic to web_search tool when DuckDuckGo returns empty results.

WHY: During RESEARCH mode, web searches occasionally return empty results due
to rate limiting. The consciousness loop treats this as "no results found" and
moves on, losing potential knowledge.

WHERE: sovereign_titan/tools/web_search.py, function `_search_duckduckgo()`

HOW:
1. Add a `max_retries` parameter to `_search_duckduckgo()` with default 2.
2. Wrap the HTTP call in a retry loop with 1-second backoff between attempts.
3. Only retry on empty results, not on HTTP errors (those should fail fast).
4. Add `TITAN_WEB_SEARCH_MAX_RETRIES` setting to settings.py (default: 2).
5. Guard the retry behavior with the new setting.

TESTS: Update tests/test_web_search.py:
- test_retry_on_empty_results: Mock empty response then success, verify retry.
- test_no_retry_on_http_error: Mock 500 error, verify no retry.
- test_respects_max_retries_setting: Set to 0, verify no retry.

SAFETY: The 1-second backoff prevents hammering the API. Max 2 retries caps
the delay at 2 extra seconds per search. No impact on other tools.
```

### Example of a BAD prompt:

```
Make the web search better. It sometimes doesn't work. Fix it.
```
""".strip()


# ---------------------------------------------------------------------------
# Guidelines for CLAUDE CODE when executing self-improvement changes
# ---------------------------------------------------------------------------

EXECUTION_GUIDELINES = """
--- SELF-IMPROVEMENT EXECUTION RULES ---

You are implementing an autonomous self-improvement for Sovereign Titan.
These changes will be reviewed by a human before merging. Follow these rules.

## Before You Start
1. Read `sovereign_titan/ARCHITECTURE.md` — this is the single source of truth
   for the entire project. Understand the real architecture BEFORE touching code.
2. Read the specific file(s) mentioned in the prompt BEFORE editing.
3. Understand the existing code patterns before adding new code.
4. Check the GitHub repo (`https://github.com/TechWpj/sovereign`) for recent
   commits and open issues using `gh` CLI or `git log`.
5. Do NOT use web search to learn about this project — all information is in
   the local codebase and ARCHITECTURE.md.

## Change Rules
1. MINIMAL changes only — touch only what the prompt asks for.
2. Every new behavior MUST be behind a settings flag (TITAN_*).
3. Every change MUST have tests. Aim for 3+ test cases per new function.
4. Run `pytest tests/ -x -q` and ensure ALL tests pass (1055+ currently).
5. Follow existing import style: `from sovereign_titan import settings`.
6. Follow existing class patterns: tools inherit BaseTool, etc.
7. Handle errors gracefully — try/except with logging, never crash the server.
8. Add type annotations and a docstring to every new public function/class.

## Protected Files — DO NOT MODIFY
- `kernel/v100.py`, `kernel/v101.py` — frozen core kernel
- `settings.py` existing default values — ADD new settings, don't change old ones
- `REACT_SYSTEM_PROMPT` in `agents/react.py` — carefully tuned
- The 3-specialist model architecture — no MoE layers, no routing changes

## Testing Requirements
- New tests go in `tests/test_<feature>.py` or update the existing test file.
- Use `monkeypatch` for settings overrides, not direct assignment.
- Use `pytest.fixture` for shared setup.
- Mock external dependencies (network, GPU, filesystem) — tests must run offline.
- Test both the happy path AND at least one error/edge case.
- Never reduce the existing test count.

## Common Mistakes to Avoid
- Adding `import torch` or `import transformers` — we use llama-cpp-python only.
- Calling `asyncio.run()` inside async code — use `await` instead.
- Using global mutable state — use instance variables on the appropriate class.
- Hardcoding file paths — use `settings.*` or `os.path.join()`.
- Breaking the feature flag pattern — new behavior must be disable-able.
- Forgetting to wire new components in `cli/entry.py`.

## Architecture Documentation (MANDATORY)
After making code changes, you MUST update `sovereign_titan/ARCHITECTURE.md`:
- New module → add a subsection with: file path, purpose, public API, depends on,
  depended on by, feature flag, and future integration notes.
- Modified module → update its description.
- New settings → add to Section 11.
- Append to the Changelog at the bottom with date, description, and files changed.

## Change Tracking
All self-improvement changes are tracked in `workspace/self_improvement_log.json`
with SI-XXXX tracking codes. When making changes:
- Include `[SI-XXXX]` in commit messages if a tracking code was provided
- Add a comment at the top of new files: `# Created by self-improvement [SI-XXXX]`
- When modifying existing files, add a comment near the change:
  `# Modified by self-improvement [SI-XXXX]: <brief reason>`

## Output Format
After completing the task, output:
SUMMARY: <one-line summary>
ANALYSIS: <brief explanation of approach and trade-offs>
TESTS: <list of new/modified test files and what they cover>
""".strip()

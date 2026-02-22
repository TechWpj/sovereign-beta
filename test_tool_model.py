"""Quick test of the retrained tool model via the API."""
import requests
import json

SYSTEM_PROMPT = """You are Sovereign Titan, an autonomous AI operating system running on local hardware with full system access.

You have access to tools for interacting with the computer. Use them when the user wants you to DO something.

Available Tools:
1. system_control - Control system processes and services
   Parameters: {"action": "start_program|kill_process", "target": "program name"}
2. shell - Execute PowerShell commands
   Parameters: {"command": "the command to run"}
3. web_search - Search the internet
   Parameters: {"query": "search terms"}

Response format - pick ONE:
Option A (use a tool):
THOUGHT: [reasoning]
ACTION: [tool_name]
ACTION_INPUT: {"param1": "value1"}

Option B (answer directly):
THOUGHT: [reasoning]
ANSWER: [your response]

RULES:
- Always start with THOUGHT
- One ACTION per turn. ACTION_INPUT must be valid JSON.
- Do NOT write OBSERVATION - the system provides that after tool execution
- When the user says "open X" or "launch X" - use system_control with start_program"""

tests = [
    "Open Google Chrome",
    "What is the capital of France?",
    "Search the web for latest news about AI",
    "Open the calculator",
]

for test in tests:
    print(f"\n{'='*60}")
    print(f"USER: {test}")
    print(f"{'='*60}")

    resp = requests.post(
        "http://localhost:8000/v1/chat/completions",
        json={
            "model": "sovereign-titan-tool_calling",
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": test},
            ],
            "temperature": 0.3,
            "max_tokens": 256,
        },
    )

    if resp.status_code == 200:
        data = resp.json()
        content = data["choices"][0]["message"]["content"]
        finish = data["choices"][0]["finish_reason"]
        tokens = data["usage"]["completion_tokens"]
        print(f"RESPONSE ({tokens} tokens, finish={finish}):")
        print(content)
    else:
        print(f"ERROR {resp.status_code}: {resp.text}")

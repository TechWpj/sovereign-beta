"""Parse newtrainingregime.txt into JSONL training data for Sovereign Titan.

Reads 270 execution traces across 19 categories, classifies each by role,
prepends the appropriate system prompt, and outputs training-ready JSONL files.

Usage:
    python parse_training_regime.py
    python parse_training_regime.py --input path/to/file.txt
    python parse_training_regime.py --stats-only   # just print stats, no output
"""
import argparse
import json
import os
import re
import sys
import time

# ---------------------------------------------------------------------------
# Category → role mapping
# ---------------------------------------------------------------------------
CATEGORY_ROLES = {
    1: "coding",        # Coding Specialist & Data Processing
    2: "reasoning",     # High-Level Reasoning Specialist
    3: "tool_calling",  # Multi-Step System Automation
    4: "tool_calling",  # Computer Control & UI Automation
    5: "tool_calling",  # Contextual Memory & Long-Term Recall
    6: "tool_calling",  # User Credentials & Profile Management
    7: "tool_calling",  # Claude CLI Integrations
    8: "tool_calling",  # Advanced Security & Network Defense
    9: "tool_calling",  # Quantum Entanglement & Cognitive State
    10: "tool_calling", # Document Analysis & RAG
    11: "tool_calling", # Autonomous Consciousness & Proactive Actions
    12: "tool_calling", # High-Level Automation (DevOps, Data, HR, Marketing)
    13: "tool_calling", # Complex High-Level Automation
    14: "tool_calling", # Unexplored Native Tools (1-14)
    15: "tool_calling", # Advanced Agent & Routing Execution Paths
    16: "tool_calling", # Memory, Metacognition, and Monitoring
    17: "tool_calling", # Database, Integration, and Data Engines
    18: "tool_calling", # AI Kernel Logic, Quantum, and UI
    19: "tool_calling", # Missing Subsystems (Skills, Finetuning, etc.)
}


def get_role_prompt(role: str) -> str:
    """Import and return the system prompt for the given role."""
    try:
        from sovereign_titan.agents.prompts import get_role_prompt as _get
        return _get(role)
    except ImportError:
        # Fallback: add project to path
        project_root = os.path.dirname(os.path.abspath(__file__))
        if project_root not in sys.path:
            sys.path.insert(0, project_root)
        from sovereign_titan.agents.prompts import get_role_prompt as _get
        return _get(role)


# ---------------------------------------------------------------------------
# Trace line parsing
# ---------------------------------------------------------------------------

def parse_trace_lines(trace_text: str) -> list[dict]:
    """Parse execution trace text into a list of message dicts.

    Returns list of {"role": "user"|"assistant", "content": str}.
    System prompt is prepended separately.
    """
    messages = []
    lines = trace_text.strip().split("\n")

    current_role = None
    current_content = []

    def flush():
        nonlocal current_role, current_content
        if current_role and current_content:
            text = "\n".join(current_content).strip()
            if text:
                messages.append({"role": current_role, "content": text})
        current_role = None
        current_content = []

    i = 0
    while i < len(lines):
        line = lines[i].rstrip()

        # --- User message ---
        if line.startswith("User:"):
            flush()
            current_role = "user"
            content = line[len("User:"):].strip()
            # Remove surrounding quotes if present
            if content.startswith('"') and content.endswith('"'):
                content = content[1:-1]
            current_content = [content]
            i += 1
            continue

        # --- SYSTEM TRACE: skip but maybe synthesize a user message ---
        if line.startswith("SYSTEM TRACE:"):
            flush()
            # Don't add system traces as messages directly.
            # If no user message exists yet, create a synthetic one later.
            i += 1
            continue

        # --- THOUGHT: starts or continues assistant content ---
        if line.startswith("THOUGHT:"):
            # If we were building a user message (OBSERVATION), flush it
            if current_role == "user":
                flush()
            if current_role != "assistant":
                flush()
                current_role = "assistant"
                current_content = []
            current_content.append(line)
            i += 1
            continue

        # --- ACTION: part of assistant content ---
        if line.startswith("ACTION:"):
            if current_role != "assistant":
                flush()
                current_role = "assistant"
                current_content = []
            current_content.append(line)
            i += 1
            continue

        # --- ACTION_INPUT: part of assistant content ---
        if line.startswith("ACTION_INPUT:"):
            if current_role != "assistant":
                flush()
                current_role = "assistant"
                current_content = []
            current_content.append(line)
            i += 1
            continue

        # --- OBSERVATION: becomes a user message (tool result) ---
        if line.startswith("OBSERVATION:"):
            flush()
            current_role = "user"
            current_content = [line]
            i += 1
            continue

        # --- ANSWER: part of assistant content ---
        if line.startswith("ANSWER:"):
            if current_role == "user":
                flush()
            if current_role != "assistant":
                flush()
                current_role = "assistant"
                current_content = []
            current_content.append(line)
            i += 1
            continue

        # --- Assistant: (some examples use this directly) ---
        if line.startswith("Assistant:"):
            flush()
            current_role = "assistant"
            content = line[len("Assistant:"):].strip()
            if content.startswith('"') and content.endswith('"'):
                content = content[1:-1]
            current_content = ["ANSWER: " + content]
            i += 1
            continue

        # --- Continuation line (belongs to current block) ---
        if current_role is not None:
            current_content.append(line)

        i += 1

    flush()
    return messages


def is_system_triggered(trace_text: str) -> bool:
    """Check if this trace is system-triggered (no User: line)."""
    for line in trace_text.strip().split("\n"):
        stripped = line.strip()
        if stripped.startswith("User:"):
            return False
        if stripped.startswith("SYSTEM TRACE:"):
            return True
    return False


def extract_system_context(trace_text: str) -> str:
    """Extract a synthetic user message from a SYSTEM TRACE line."""
    for line in trace_text.strip().split("\n"):
        stripped = line.strip()
        if stripped.startswith("SYSTEM TRACE:"):
            context = stripped[len("SYSTEM TRACE:"):].strip()
            return f"[System Event] {context}"
    return "[System Event] Background consciousness trigger"


# ---------------------------------------------------------------------------
# Document parser
# ---------------------------------------------------------------------------

class RegimeParser:
    """Parse newtrainingregime.txt into structured training examples."""

    def __init__(self, input_path: str):
        self.input_path = input_path
        self.raw_text = ""
        self.examples = []
        self.stats = {
            "total_parsed": 0,
            "total_skipped": 0,
            "per_category": {},
            "per_role": {"tool_calling": 0, "reasoning": 0, "coding": 0},
            "system_triggered": 0,
            "multi_turn": 0,
            "direct_answer": 0,
            "abbreviated": 0,
            "parse_errors": [],
        }

    def parse(self) -> dict:
        """Parse the file and return {role: [examples], stats: {...}}."""
        with open(self.input_path, "r", encoding="utf-8") as f:
            self.raw_text = f.read()

        # Split into category blocks
        category_blocks = self._split_categories()

        # Parse each category
        for cat_num, cat_title, cat_text in category_blocks:
            role = CATEGORY_ROLES.get(cat_num, "tool_calling")
            self._parse_category(cat_num, cat_title, role, cat_text)

        # Organize by role
        by_role = {"tool_calling": [], "reasoning": [], "coding": []}
        for ex in self.examples:
            by_role[ex["role"]].append(ex["messages"])

        return {
            "by_role": by_role,
            "all": [ex["messages"] for ex in self.examples],
            "stats": self.stats,
        }

    def _split_categories(self) -> list[tuple[int, str, str]]:
        """Split document by ## Category headers."""
        pattern = r"^## Category (\d+):\s*(.+)$"
        blocks = []
        lines = self.raw_text.split("\n")

        cat_starts = []
        for i, line in enumerate(lines):
            m = re.match(pattern, line)
            if m:
                cat_starts.append((i, int(m.group(1)), m.group(2).strip()))

        for idx, (start_line, cat_num, cat_title) in enumerate(cat_starts):
            if idx + 1 < len(cat_starts):
                end_line = cat_starts[idx + 1][0]
            else:
                end_line = len(lines)
            cat_text = "\n".join(lines[start_line:end_line])
            blocks.append((cat_num, cat_title, cat_text))

        return blocks

    def _parse_category(self, cat_num: int, cat_title: str, role: str,
                         cat_text: str) -> None:
        """Parse all examples within a category block."""
        # Split by #### N. headers
        # Match both "#### 123. Title" patterns
        example_pattern = r"^####\s+(\d+)\.\s+(.+)$"
        lines = cat_text.split("\n")

        example_starts = []
        for i, line in enumerate(lines):
            m = re.match(example_pattern, line)
            if m:
                example_starts.append((i, int(m.group(1)), m.group(2).strip()))

        if cat_num not in self.stats["per_category"]:
            self.stats["per_category"][cat_num] = {
                "title": cat_title,
                "count": 0,
                "role": role,
            }

        for idx, (start_line, ex_num, ex_title) in enumerate(example_starts):
            if idx + 1 < len(example_starts):
                end_line = example_starts[idx + 1][0]
            else:
                end_line = len(lines)

            ex_text = "\n".join(lines[start_line:end_line])
            self._parse_example(cat_num, ex_num, ex_title, role, ex_text)

    def _parse_example(self, cat_num: int, ex_num: int, ex_title: str,
                        role: str, ex_text: str) -> None:
        """Parse a single example block into messages."""
        # Extract trace from ```text ... ``` fence
        trace_match = re.search(r"```text\s*\n(.*?)```", ex_text, re.DOTALL)
        if not trace_match:
            # Some examples may not have a fenced trace block
            self.stats["total_skipped"] += 1
            self.stats["parse_errors"].append(
                f"Example {ex_num} ({ex_title}): No ```text block found"
            )
            return

        trace_text = trace_match.group(1)

        # Check for abbreviated examples
        if "[...]" in trace_text or "[Agent loops" in trace_text:
            self.stats["abbreviated"] += 1

        # Check if system-triggered
        sys_triggered = is_system_triggered(trace_text)
        if sys_triggered:
            self.stats["system_triggered"] += 1

        # Parse trace into messages
        messages = parse_trace_lines(trace_text)

        if not messages:
            self.stats["total_skipped"] += 1
            self.stats["parse_errors"].append(
                f"Example {ex_num} ({ex_title}): No messages parsed from trace"
            )
            return

        # If system-triggered and no user message at start, add synthetic one
        if messages and messages[0]["role"] != "user":
            if sys_triggered:
                synthetic_user = extract_system_context(trace_text)
                messages.insert(0, {"role": "user", "content": synthetic_user})
            else:
                # Edge case: trace starts with THOUGHT but no User line
                messages.insert(0, {"role": "user", "content": ex_title})

        # Ensure alternating user/assistant (merge consecutive same-role)
        messages = self._fix_turn_order(messages)

        # Skip if we don't have at least user + assistant
        if len(messages) < 2:
            self.stats["total_skipped"] += 1
            self.stats["parse_errors"].append(
                f"Example {ex_num} ({ex_title}): Too few messages ({len(messages)})"
            )
            return

        # Ensure last message is from assistant
        if messages[-1]["role"] != "assistant":
            self.stats["total_skipped"] += 1
            self.stats["parse_errors"].append(
                f"Example {ex_num} ({ex_title}): Last message not assistant"
            )
            return

        # Prepend system prompt
        system_prompt = get_role_prompt(role)
        full_messages = [{"role": "system", "content": system_prompt}] + messages

        # Track stats
        self.stats["total_parsed"] += 1
        self.stats["per_role"][role] += 1
        self.stats["per_category"][cat_num]["count"] += 1

        # Count multi-turn vs direct answer
        observation_count = sum(
            1 for m in messages if m["role"] == "user" and
            m["content"].startswith("OBSERVATION:")
        )
        if observation_count > 0:
            self.stats["multi_turn"] += 1
        else:
            self.stats["direct_answer"] += 1

        self.examples.append({
            "messages": full_messages,
            "role": role,
            "category": cat_num,
            "example_num": ex_num,
            "title": ex_title,
        })

    def _fix_turn_order(self, messages: list[dict]) -> list[dict]:
        """Merge consecutive messages from the same role."""
        if not messages:
            return messages

        fixed = [messages[0]]
        for msg in messages[1:]:
            if msg["role"] == fixed[-1]["role"]:
                # Merge with previous
                fixed[-1]["content"] += "\n" + msg["content"]
            else:
                fixed.append(msg)
        return fixed


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------

def write_jsonl(examples: list[list[dict]], output_path: str) -> int:
    """Write examples as JSONL. Returns count written."""
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    count = 0
    with open(output_path, "w", encoding="utf-8") as f:
        for msgs in examples:
            f.write(json.dumps({"messages": msgs}, ensure_ascii=False) + "\n")
            count += 1
    return count


def print_stats(stats: dict) -> None:
    """Print parse statistics."""
    print("\n" + "=" * 60)
    print("  PARSE STATISTICS")
    print("=" * 60)
    print(f"  Total parsed:    {stats['total_parsed']}")
    print(f"  Total skipped:   {stats['total_skipped']}")
    print(f"  System-triggered: {stats['system_triggered']}")
    print(f"  Multi-turn:      {stats['multi_turn']}")
    print(f"  Direct answer:   {stats['direct_answer']}")
    print(f"  Abbreviated:     {stats['abbreviated']}")

    print("\n  Per-role:")
    for role, count in stats["per_role"].items():
        pct = count / max(stats["total_parsed"], 1) * 100
        print(f"    {role:15s}: {count:3d} ({pct:.1f}%)")

    print("\n  Per-category:")
    for cat_num in sorted(stats["per_category"].keys()):
        info = stats["per_category"][cat_num]
        print(f"    Cat {cat_num:2d}: {info['count']:3d} examples "
              f"({info['role']:13s}) — {info['title']}")

    if stats["parse_errors"]:
        print(f"\n  Parse errors ({len(stats['parse_errors'])}):")
        for err in stats["parse_errors"][:20]:
            print(f"    - {err}")
        if len(stats["parse_errors"]) > 20:
            print(f"    ... and {len(stats['parse_errors']) - 20} more")

    print("=" * 60)


def spot_check(examples: list[dict], n: int = 3) -> None:
    """Print a few random examples for manual verification."""
    import random as rng
    print("\n" + "-" * 60)
    print(f"  SPOT CHECK ({n} random examples)")
    print("-" * 60)

    sample = rng.sample(examples, min(n, len(examples)))
    for ex in sample:
        msgs = ex["messages"]
        print(f"\n  Example #{ex['example_num']}: {ex['title']}")
        print(f"  Role: {ex['role']} | Category: {ex['category']}")
        print(f"  Messages: {len(msgs)} turns")
        for m in msgs:
            role = m["role"]
            content = m["content"]
            preview = content[:120].replace("\n", " ")
            if len(content) > 120:
                preview += "..."
            print(f"    [{role:9s}] {preview}")
        print()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(
        description="Parse newtrainingregime.txt into JSONL training data",
    )
    parser.add_argument(
        "--input", "-i",
        default=None,
        help="Path to input text file (auto-detected if not provided)",
    )
    parser.add_argument(
        "--output-dir", "-o",
        default="training_data/regime",
        help="Output directory for JSONL files",
    )
    parser.add_argument(
        "--stats-only",
        action="store_true",
        help="Only print stats, don't write output files",
    )
    parser.add_argument(
        "--spot-check",
        type=int, default=5,
        help="Number of random examples to display for verification",
    )
    args = parser.parse_args()

    # Auto-detect input file
    input_path = args.input
    if input_path is None:
        candidates = [
            os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "newtrainingregime.txt"),
            r"C:\Users\treyd\OneDrive\Desktop\New folder (10)\newtrainingregime.txt",
        ]
        for c in candidates:
            if os.path.exists(c):
                input_path = c
                break
        if input_path is None:
            print("ERROR: Could not find newtrainingregime.txt")
            print("Provide path with --input")
            sys.exit(1)

    print(f"[*] Parsing: {input_path}")
    start = time.time()

    regime = RegimeParser(input_path)
    result = regime.parse()

    elapsed = time.time() - start
    print(f"[*] Parsed in {elapsed:.2f}s")

    # Print stats
    print_stats(result["stats"])

    # Spot check
    if args.spot_check > 0 and regime.examples:
        spot_check(regime.examples, args.spot_check)

    if args.stats_only:
        return

    # Write output files
    out_dir = args.output_dir
    print(f"\n[*] Writing output to {out_dir}/")

    n_all = write_jsonl(result["all"], os.path.join(out_dir, "regime_all.jsonl"))
    print(f"  regime_all.jsonl          : {n_all} examples")

    for role_name in ["tool_calling", "reasoning", "coding"]:
        role_examples = result["by_role"][role_name]
        if role_examples:
            path = os.path.join(out_dir, f"regime_{role_name}.jsonl")
            n = write_jsonl(role_examples, path)
            print(f"  regime_{role_name}.jsonl : {n} examples")

    # Write stats JSON
    stats_path = os.path.join(out_dir, "regime_stats.json")
    with open(stats_path, "w", encoding="utf-8") as f:
        json.dump(result["stats"], f, indent=2, ensure_ascii=False)
    print(f"  regime_stats.json         : saved")

    print(f"\n[*] Done! {n_all} training examples ready.")


if __name__ == "__main__":
    main()

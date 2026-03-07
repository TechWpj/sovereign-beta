"""Build training JSONL files from all r4_*.py modules.

Produces:
  training_data/r4_sft_tool_calling.jsonl  — SFT examples for tool_calling role
  training_data/r4_sft_reasoning.jsonl     — SFT examples for reasoning role
  training_data/r4_sft_coding.jsonl        — SFT examples for coding role
  training_data/r4_sft_combined.jsonl      — All SFT examples merged
  training_data/r4_dpo.jsonl               — DPO preference pairs

Usage:
    python build_training_data.py              # build all
    python build_training_data.py --sft-only   # SFT only
    python build_training_data.py --dpo-only   # DPO only
    python build_training_data.py --stats      # print stats, don't write
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "training_data")


# ======================================================================
# SFT collection
# ======================================================================

# Map: module_name → (export_variable, default_role)
# default_role is used when auto-detection fails.
SFT_MODULES = {
    "r4_framework":         ("FRAMEWORK_EXAMPLES",         "tool_calling"),
    "r4_multiturn":         ("MULTITURN_EXAMPLES",         "tool_calling"),
    "r4_error_recovery":    ("ERROR_RECOVERY_EXAMPLES",    "tool_calling"),
    "r4_app_launch":        ("APP_LAUNCH_EXAMPLES",        "tool_calling"),
    "r4_api_search":        ("API_SEARCH_EXAMPLES",        "tool_calling"),
    "r4_tool_coverage":     ("TOOL_COVERAGE_EXAMPLES",     "tool_calling"),
    "r4_security_advanced": ("SECURITY_ADVANCED_EXAMPLES", "tool_calling"),
    "r4_reasoning":         ("REASONING_EXAMPLES",         "reasoning"),
    "r4_personality":       ("PERSONALITY_EXAMPLES",        "reasoning"),
    "r4_conversation":      ("CONVERSATION_EXAMPLES",      "reasoning"),
    "r4_consciousness":     ("CONSCIOUSNESS_EXAMPLES",     "reasoning"),
    "r4_coding":            ("CODING_EXAMPLES",            "coding"),
}


def detect_role(trace: str) -> str:
    """Auto-detect role from system prompt content in a ChatML trace."""
    # Extract system prompt
    m = re.search(r"<\|im_start\|>system\n(.*?)<\|im_end\|>", trace, re.DOTALL)
    if not m:
        return "tool_calling"  # default
    sys_text = m.group(1).lower()

    if "coding mode" in sys_text or "code_execute" in sys_text[:200]:
        return "coding"
    if "reasoning mode" in sys_text:
        return "reasoning"
    return "tool_calling"


def collect_sft() -> dict[str, list[dict]]:
    """Import all SFT r4 modules and collect examples by role.

    Returns {"tool_calling": [...], "reasoning": [...], "coding": [...]}.
    """
    by_role: dict[str, list[dict]] = {
        "tool_calling": [],
        "reasoning": [],
        "coding": [],
    }

    for module_name, (var_name, default_role) in SFT_MODULES.items():
        try:
            mod = __import__(module_name)
            examples = getattr(mod, var_name, [])
        except Exception as e:
            print(f"  WARN: Could not import {module_name}: {e}")
            continue

        count = 0
        for ex in examples:
            trace = ex.get("trace", "")
            if not trace:
                continue

            role = detect_role(trace)
            # Fall back to module default if detection uncertain
            if role == "tool_calling" and default_role != "tool_calling":
                role = default_role

            by_role[role].append({
                "text": trace,
                "source": module_name,
                "num": ex.get("num", 0),
            })
            count += 1

        print(f"  {module_name}: {count} examples loaded")

    return by_role


# ======================================================================
# DPO collection
# ======================================================================

def collect_dpo() -> list[dict]:
    """Import r4_dpo and convert to TRL-compatible DPO format.

    TRL DPOTrainer expects: {"prompt": ..., "chosen": ..., "rejected": ...}
    Our r4_dpo has full ChatML traces in "chosen" and "rejected" where both
    include the same system+user prefix.  We split into prompt vs response.

    Returns list of {"prompt": str, "chosen": str, "rejected": str, "num": int}.
    """
    try:
        from r4_dpo import DPO_EXAMPLES
    except Exception as e:
        print(f"  ERROR: Could not import r4_dpo: {e}")
        return []

    results = []
    # The split marker is "<|im_start|>assistant\n" — everything before it
    # is the prompt, everything after (including <|im_end|>) is the response.
    marker = "<|im_start|>assistant\n"

    for ex in DPO_EXAMPLES:
        chosen_full = ex.get("chosen", "")
        rejected_full = ex.get("rejected", "")

        if marker not in chosen_full or marker not in rejected_full:
            print(f"  WARN: Pair {ex.get('num')} missing assistant marker, skipping")
            continue

        # Split: prompt = system+user turns, response = assistant content
        prompt_from_chosen, chosen_resp = chosen_full.rsplit(marker, 1)
        prompt_from_rejected, rejected_resp = rejected_full.rsplit(marker, 1)

        # Prompts should be identical — use chosen's
        prompt = prompt_from_chosen + marker.rstrip("\n")

        # Strip trailing <|im_end|> from responses — TRL handles termination
        chosen_resp = chosen_resp.removesuffix("<|im_end|>").strip()
        rejected_resp = rejected_resp.removesuffix("<|im_end|>").strip()

        results.append({
            "prompt": prompt,
            "chosen": chosen_resp,
            "rejected": rejected_resp,
            "num": ex.get("num", 0),
        })

    print(f"  r4_dpo: {len(results)} preference pairs loaded")
    return results


# ======================================================================
# Writers
# ======================================================================

def write_jsonl(path: str, data: list[dict]) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for item in data:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    print(f"  Wrote {len(data)} entries -> {path}")


# ======================================================================
# Main
# ======================================================================

def main():
    parser = argparse.ArgumentParser(description="Build training JSONL from r4_*.py")
    parser.add_argument("--sft-only", action="store_true", help="Build SFT data only")
    parser.add_argument("--dpo-only", action="store_true", help="Build DPO data only")
    parser.add_argument("--stats", action="store_true", help="Print stats without writing")
    args = parser.parse_args()

    build_sft = not args.dpo_only
    build_dpo = not args.sft_only

    print(f"=== Building Training Data ===")
    print(f"Output: {OUTPUT_DIR}")
    start = time.time()

    if build_sft:
        print("\n--- SFT Examples ---")
        by_role = collect_sft()

        if args.stats:
            for role, examples in by_role.items():
                print(f"  {role}: {len(examples)} examples")
            print(f"  TOTAL: {sum(len(v) for v in by_role.values())}")
        else:
            combined = []
            for role, examples in by_role.items():
                path = os.path.join(OUTPUT_DIR, f"r4_sft_{role}.jsonl")
                write_jsonl(path, examples)
                combined.extend(examples)

            path = os.path.join(OUTPUT_DIR, "r4_sft_combined.jsonl")
            write_jsonl(path, combined)

    if build_dpo:
        print("\n--- DPO Preference Pairs ---")
        dpo_data = collect_dpo()

        if args.stats:
            print(f"  DPO pairs: {len(dpo_data)}")
        else:
            path = os.path.join(OUTPUT_DIR, "r4_dpo.jsonl")
            write_jsonl(path, dpo_data)

    elapsed = time.time() - start
    print(f"\nDone in {elapsed:.1f}s")


if __name__ == "__main__":
    main()

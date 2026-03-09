"""Build training JSONL files from all r4_*.py, r5_*.py, and v3_legacy modules.

Produces:
  training_data/r4_sft_tool_calling.jsonl  — R4 SFT examples for tool_calling role
  training_data/r4_sft_reasoning.jsonl     — R4 SFT examples for reasoning role
  training_data/r4_sft_coding.jsonl        — R4 SFT examples for coding role
  training_data/r4_sft_combined.jsonl      — All R4 SFT examples merged
  training_data/r4_dpo.jsonl               — R4 DPO preference pairs
  training_data/r5_sft_tool_calling.jsonl  — R5 SFT examples for tool_calling role
  training_data/r5_sft_reasoning.jsonl     — R5 SFT examples for reasoning role
  training_data/r5_sft_combined.jsonl      — All R5 SFT examples merged
  training_data/v3_sft_combined.jsonl      — V3 legacy SFT examples
  training_data/combined_sft.jsonl         — R4 + R5 + V3 SFT merged

Usage:
    python build_training_data.py              # build all
    python build_training_data.py --sft-only   # SFT only
    python build_training_data.py --dpo-only   # DPO only
    python build_training_data.py --stats      # print stats, don't write
    python build_training_data.py --r5-only    # R5 SFT only
"""
from __future__ import annotations

import argparse
import glob
import importlib
import json
import os
import re
import sys
import time

OUTPUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "training_data")


# ======================================================================
# R4 SFT collection (hardcoded modules)
# ======================================================================

# Map: module_name -> (export_variable, default_role)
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

# V3 legacy modules (in r5_training_data/v3_legacy/)
V3_MODULES = {
    "extra_training_examples":   ("EXTRA_EXAMPLES",   "tool_calling"),
    "round3_training_examples":  ("ROUND3_EXAMPLES",  "reasoning"),
}

# R5 filename pattern -> default role mapping
_R5_ROLE_MAP = {
    "tool_calling":    "tool_calling",
    "error_recovery":  "tool_calling",
    "refusal_safety":  "tool_calling",
    "proactive":       "tool_calling",
    "reasoning":       "reasoning",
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
    if "reasoning mode" in sys_text or "excel at analysis, reasoning" in sys_text:
        return "reasoning"
    return "tool_calling"


def _r5_role_from_filename(filename: str) -> str:
    """Infer role from R5 filename pattern like r5_tool_calling_01.py."""
    base = os.path.basename(filename).removeprefix("r5_").removesuffix(".py")
    # Strip trailing _NN number suffix
    base = re.sub(r"_\d+$", "", base)
    return _R5_ROLE_MAP.get(base, "tool_calling")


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


def discover_r5_modules() -> list[tuple[str, str]]:
    """Auto-discover all r5_*.py files (excluding r5_common.py).

    Returns list of (module_name, default_role) tuples.
    """
    script_dir = os.path.dirname(os.path.abspath(__file__))
    pattern = os.path.join(script_dir, "r5_*.py")
    results = []
    for filepath in sorted(glob.glob(pattern)):
        basename = os.path.basename(filepath)
        if basename == "r5_common.py":
            continue
        module_name = basename.removesuffix(".py")
        role = _r5_role_from_filename(basename)
        results.append((module_name, role))
    return results


def collect_r5_sft() -> dict[str, list[dict]]:
    """Import all R5 modules and collect examples by role.

    R5 files export EXAMPLES (list of dicts with 'trace', 'num', 'cat').
    """
    by_role: dict[str, list[dict]] = {
        "tool_calling": [],
        "reasoning": [],
        "coding": [],
    }

    r5_modules = discover_r5_modules()
    if not r5_modules:
        print("  No R5 modules found.")
        return by_role

    for module_name, default_role in r5_modules:
        try:
            mod = importlib.import_module(module_name)
            examples = getattr(mod, "EXAMPLES", [])
        except Exception as e:
            print(f"  WARN: Could not import {module_name}: {e}")
            continue

        count = 0
        for ex in examples:
            trace = ex.get("trace", "")
            if not trace:
                continue

            # Use cat field to distinguish: cat=2 -> reasoning, cat=1 -> tool_calling
            cat = ex.get("cat", 1)
            if cat == 2:
                role = "reasoning"
            else:
                role = default_role

            by_role[role].append({
                "text": trace,
                "source": module_name,
                "num": ex.get("num", 0),
            })
            count += 1

        print(f"  {module_name}: {count} examples loaded")

    return by_role


def collect_v3_sft() -> dict[str, list[dict]]:
    """Import V3 legacy modules and collect examples by role.

    V3 files live in r5_training_data/v3_legacy/ and export EXTRA_EXAMPLES
    or ROUND3_EXAMPLES (lists of dicts with 'trace', 'num', 'cat').
    """
    by_role: dict[str, list[dict]] = {
        "tool_calling": [],
        "reasoning": [],
        "coding": [],
    }

    script_dir = os.path.dirname(os.path.abspath(__file__))
    v3_dir = os.path.join(script_dir, "r5_training_data", "v3_legacy")
    if not os.path.isdir(v3_dir):
        print("  V3 legacy directory not found, skipping.")
        return by_role

    # Temporarily add v3_dir to sys.path for imports
    if v3_dir not in sys.path:
        sys.path.insert(0, v3_dir)

    for module_name, (var_name, default_role) in V3_MODULES.items():
        try:
            mod = importlib.import_module(module_name)
            examples = getattr(mod, var_name, [])
        except Exception as e:
            print(f"  WARN: Could not import {module_name}: {e}")
            continue

        count = 0
        for ex in examples:
            trace = ex.get("trace", "")
            if not trace:
                continue

            # Use detect_role if ChatML present, else fall back to default
            role = detect_role(trace)
            if role == "tool_calling" and default_role != "tool_calling":
                role = default_role

            by_role[role].append({
                "text": trace,
                "source": f"v3_{module_name}",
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
    parser = argparse.ArgumentParser(
        description="Build training JSONL from r4_*.py and r5_*.py"
    )
    parser.add_argument("--sft-only", action="store_true", help="Build SFT data only")
    parser.add_argument("--dpo-only", action="store_true", help="Build DPO data only")
    parser.add_argument("--r5-only", action="store_true", help="Build R5 SFT only")
    parser.add_argument("--stats", action="store_true", help="Print stats without writing")
    args = parser.parse_args()

    build_r4_sft = not args.dpo_only and not args.r5_only
    build_r5_sft = not args.dpo_only
    build_dpo = not args.sft_only and not args.r5_only

    print("=== Building Training Data ===")
    print(f"Output: {OUTPUT_DIR}")
    start = time.time()

    all_combined = []

    # --- R4 SFT ---
    if build_r4_sft:
        print("\n--- R4 SFT Examples ---")
        r4_by_role = collect_sft()

        if args.stats:
            for role, examples in r4_by_role.items():
                print(f"  {role}: {len(examples)} examples")
            print(f"  R4 TOTAL: {sum(len(v) for v in r4_by_role.values())}")
        else:
            for role, examples in r4_by_role.items():
                if examples:
                    path = os.path.join(OUTPUT_DIR, f"r4_sft_{role}.jsonl")
                    write_jsonl(path, examples)
                    all_combined.extend(examples)

            path = os.path.join(OUTPUT_DIR, "r4_sft_combined.jsonl")
            write_jsonl(path, list(all_combined))

    # --- R5 SFT ---
    if build_r5_sft:
        print("\n--- R5 SFT Examples ---")
        r5_by_role = collect_r5_sft()

        if args.stats:
            for role, examples in r5_by_role.items():
                print(f"  {role}: {len(examples)} examples")
            print(f"  R5 TOTAL: {sum(len(v) for v in r5_by_role.values())}")
        else:
            for role, examples in r5_by_role.items():
                if examples:
                    path = os.path.join(OUTPUT_DIR, f"r5_sft_{role}.jsonl")
                    write_jsonl(path, examples)
                    all_combined.extend(examples)

            path = os.path.join(OUTPUT_DIR, "r5_sft_combined.jsonl")
            r5_combined = []
            for examples in r5_by_role.values():
                r5_combined.extend(examples)
            write_jsonl(path, r5_combined)

    # --- V3 Legacy SFT ---
    if build_r4_sft:  # V3 files are part of the R4-era data
        print("\n--- V3 Legacy SFT Examples ---")
        v3_by_role = collect_v3_sft()

        if args.stats:
            for role, examples in v3_by_role.items():
                if examples:
                    print(f"  {role}: {len(examples)} examples")
            print(f"  V3 TOTAL: {sum(len(v) for v in v3_by_role.values())}")
        else:
            v3_combined = []
            for examples in v3_by_role.values():
                v3_combined.extend(examples)
                all_combined.extend(examples)
            if v3_combined:
                path = os.path.join(OUTPUT_DIR, "v3_sft_combined.jsonl")
                write_jsonl(path, v3_combined)

    # --- Combined R4 + R5 + V3 ---
    if all_combined and not args.stats:
        path = os.path.join(OUTPUT_DIR, "combined_sft.jsonl")
        write_jsonl(path, all_combined)

    # --- DPO ---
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

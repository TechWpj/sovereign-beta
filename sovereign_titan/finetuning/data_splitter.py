"""Stratified train/validation split for fine-tuning datasets.

Produces a 90/10 split with stratification by role-specific criteria:
- tool_calling: stratify by tool name
- reasoning:    stratify by response type (ANSWER-only vs tool-assisted)
- coding:       stratify by complexity (simple vs multi-step)
"""
from __future__ import annotations

import json
import logging
import os
import random
import re
from collections import defaultdict
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class DataSplitter:
    """Stratified train/validation splitter for training data."""

    def __init__(self, val_ratio: float = 0.10, seed: int = 42):
        self.val_ratio = val_ratio
        self.seed = seed
        random.seed(seed)

    def split_file(self, input_path: str, role: str,
                   output_dir: Optional[str] = None) -> Tuple[str, str]:
        """Split a JSONL file into train/val sets.

        Returns (train_path, val_path).
        """
        if output_dir is None:
            output_dir = os.path.dirname(input_path)

        examples = self._load_jsonl(input_path)
        if not examples:
            raise ValueError(f"No examples loaded from {input_path}")

        train, val = self.split(examples, role)

        base_name = os.path.splitext(os.path.basename(input_path))[0]
        train_path = os.path.join(output_dir, f"{base_name}_train.jsonl")
        val_path = os.path.join(output_dir, f"{base_name}_val.jsonl")

        self._write_jsonl(train_path, train)
        self._write_jsonl(val_path, val)

        logger.info(
            "Split %s: %d train + %d val (%.1f%% val) for role=%s",
            input_path, len(train), len(val),
            len(val) / len(examples) * 100, role,
        )
        return train_path, val_path

    def split(self, examples: List[Dict[str, Any]],
              role: str) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Split examples into train/val with stratification.

        Returns (train_examples, val_examples).
        """
        # Classify each example into a stratum
        strata: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
        for ex in examples:
            key = self._classify(ex, role)
            strata[key].append(ex)

        train_all: List[Dict[str, Any]] = []
        val_all: List[Dict[str, Any]] = []

        for key, group in strata.items():
            random.shuffle(group)
            n_val = max(1, int(len(group) * self.val_ratio))
            # Ensure at least 1 in train if possible
            if n_val >= len(group):
                n_val = max(0, len(group) - 1)
            val_all.extend(group[:n_val])
            train_all.extend(group[n_val:])

        # Shuffle both sets
        random.shuffle(train_all)
        random.shuffle(val_all)

        # Validate: no identical user messages across sets
        train_msgs = {self._user_fingerprint(ex) for ex in train_all}
        val_msgs = {self._user_fingerprint(ex) for ex in val_all}
        overlap = train_msgs & val_msgs - {""}
        if overlap:
            logger.warning(
                "Found %d overlapping user messages between train/val",
                len(overlap),
            )

        return train_all, val_all

    def validate_split(self, train: List[Dict[str, Any]],
                       val: List[Dict[str, Any]],
                       role: str) -> Dict[str, Any]:
        """Validate that the split has reasonable distributions."""
        train_strata = defaultdict(int)
        val_strata = defaultdict(int)

        for ex in train:
            train_strata[self._classify(ex, role)] += 1
        for ex in val:
            val_strata[self._classify(ex, role)] += 1

        all_keys = set(train_strata) | set(val_strata)
        distribution = {}
        for key in sorted(all_keys):
            t = train_strata.get(key, 0)
            v = val_strata.get(key, 0)
            total = t + v
            distribution[key] = {
                "train": t,
                "val": v,
                "total": total,
                "val_ratio": round(v / total, 3) if total > 0 else 0,
            }

        # Check for missing strata in val
        missing_in_val = [k for k in all_keys if val_strata.get(k, 0) == 0]

        return {
            "train_size": len(train),
            "val_size": len(val),
            "val_ratio": round(len(val) / (len(train) + len(val)), 3),
            "strata": distribution,
            "missing_in_val": missing_in_val,
            "healthy": len(missing_in_val) <= len(all_keys) * 0.2,
        }

    # ------------------------------------------------------------------
    # Stratification classifiers
    # ------------------------------------------------------------------

    def _classify(self, example: Dict[str, Any], role: str) -> str:
        """Classify an example into a stratum based on role."""
        if role == "tool_calling":
            return self._classify_tool_calling(example)
        elif role == "reasoning":
            return self._classify_reasoning(example)
        elif role == "coding":
            return self._classify_coding(example)
        return "unknown"

    @staticmethod
    def _classify_tool_calling(example: Dict[str, Any]) -> str:
        """Stratify by tool name used in the first assistant response."""
        for msg in example.get("messages", []):
            if msg.get("role") == "assistant":
                content = msg.get("content", "")
                action_match = re.search(r'ACTION:\s*(\w+)', content)
                if action_match:
                    return f"tool:{action_match.group(1)}"
                if "ANSWER:" in content:
                    return "direct_answer"
        return "unknown"

    @staticmethod
    def _classify_reasoning(example: Dict[str, Any]) -> str:
        """Stratify by response type: answer-only vs tool-assisted."""
        has_action = False
        has_answer = False
        for msg in example.get("messages", []):
            if msg.get("role") == "assistant":
                content = msg.get("content", "")
                if "ACTION:" in content:
                    has_action = True
                if "ANSWER:" in content:
                    has_answer = True

        if has_action and has_answer:
            return "tool_then_answer"
        elif has_action:
            return "tool_assisted"
        elif has_answer:
            return "answer_only"
        return "unknown"

    @staticmethod
    def _classify_coding(example: Dict[str, Any]) -> str:
        """Stratify by complexity: simple code, multi-step, file ops, direct answer."""
        assistant_msgs = [
            m.get("content", "")
            for m in example.get("messages", [])
            if m.get("role") == "assistant"
        ]
        all_content = " ".join(assistant_msgs)

        if "ANSWER:" in all_content and "ACTION:" not in all_content:
            return "direct_answer"

        # Count observation turns (indicates multi-step)
        obs_count = sum(
            1 for m in example.get("messages", [])
            if m.get("role") == "user" and "OBSERVATION:" in m.get("content", "")
        )
        if obs_count > 1:
            return "multi_step"

        if "file_read" in all_content or "file_write" in all_content:
            return "file_ops"
        if "code_execute" in all_content:
            return "simple_code"
        return "other"

    @staticmethod
    def _user_fingerprint(example: Dict[str, Any]) -> str:
        """Get the first user message as a fingerprint for dedup."""
        for msg in example.get("messages", []):
            if msg.get("role") == "user":
                return msg.get("content", "").strip().lower()
        return ""

    # ------------------------------------------------------------------
    # I/O helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _load_jsonl(path: str) -> List[Dict[str, Any]]:
        data = []
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    data.append(json.loads(line))
        return data

    @staticmethod
    def _write_jsonl(path: str, data: List[Dict[str, Any]]) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            for item in data:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")

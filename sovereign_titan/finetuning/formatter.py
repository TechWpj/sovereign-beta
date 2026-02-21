from __future__ import annotations

import json
from typing import Any, Dict, List


class DatasetFormatter:
    """Format datasets for fine-tuning."""

    @staticmethod
    def format_conversation(messages: List[Dict[str, str]],
                            format_type: str = "chatml") -> str:
        """
        Format conversation for training.

        Supports:
        - chatml: ChatML format
        - alpaca: Alpaca instruction format
        - llama: Llama chat format
        """
        if format_type == "chatml":
            formatted = ""
            for msg in messages:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                formatted += f"<|im_start|>{role}\n{content}<|im_end|>\n"
            return formatted

        elif format_type == "alpaca":
            instruction = ""
            input_text = ""
            output = ""

            for msg in messages:
                if msg["role"] == "system":
                    instruction = msg["content"]
                elif msg["role"] == "user":
                    input_text = msg["content"]
                elif msg["role"] == "assistant":
                    output = msg["content"]

            if input_text:
                return f"### Instruction:\n{instruction}\n\n### Input:\n{input_text}\n\n### Response:\n{output}"
            else:
                return f"### Instruction:\n{instruction}\n\n### Response:\n{output}"

        elif format_type == "llama":
            formatted = "<s>"
            for msg in messages:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                if role == "system":
                    formatted += f"[INST] <<SYS>>\n{content}\n<</SYS>>\n\n"
                elif role == "user":
                    formatted += f"{content} [/INST]"
                elif role == "assistant":
                    formatted += f" {content}</s><s>[INST] "
            return formatted.rstrip("<s>[INST] ")

        return str(messages)

    @staticmethod
    def load_dataset(path: str) -> List[Dict[str, Any]]:
        """Load dataset from file."""
        data: List[Dict[str, Any]] = []

        if path.endswith(".jsonl"):
            with open(path, 'r') as f:
                for line in f:
                    data.append(json.loads(line))
        elif path.endswith(".json"):
            with open(path, 'r') as f:
                loaded = json.load(f)
                if isinstance(loaded, list):
                    data = loaded
                else:
                    data = [loaded]
        elif path.endswith(".csv"):
            import csv
            with open(path, 'r') as f:
                reader = csv.DictReader(f)
                data = list(reader)

        return data

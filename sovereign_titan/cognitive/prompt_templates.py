"""Prompt template formatters for different model families."""
from __future__ import annotations

from typing import Callable, Dict, Optional


def llama3_format(user_prompt: str, system_prompt: Optional[str] = None) -> str:
    """Llama 3.x instruct format.

    Note: llama-cpp-python auto-prepends <|begin_of_text|>, so we omit it.
    """
    if system_prompt:
        return (
            f"<|start_header_id|>system<|end_header_id|>\n\n"
            f"{system_prompt}<|eot_id|>"
            f"<|start_header_id|>user<|end_header_id|>\n\n"
            f"{user_prompt}<|eot_id|>"
            f"<|start_header_id|>assistant<|end_header_id|>\n\n"
        )
    return (
        f"<|start_header_id|>user<|end_header_id|>\n\n"
        f"{user_prompt}<|eot_id|>"
        f"<|start_header_id|>assistant<|end_header_id|>\n\n"
    )


def chatml_format(user_prompt: str, system_prompt: Optional[str] = None) -> str:
    """ChatML format used by Qwen, DeepSeek-Coder, and others."""
    parts = []
    if system_prompt:
        parts.append(f"<|im_start|>system\n{system_prompt}<|im_end|>")
    parts.append(f"<|im_start|>user\n{user_prompt}<|im_end|>")
    parts.append("<|im_start|>assistant\n")
    return "\n".join(parts)


def phi3_format(user_prompt: str, system_prompt: Optional[str] = None) -> str:
    """Phi-3/4 instruct format."""
    parts = []
    if system_prompt:
        parts.append(f"<|system|>\n{system_prompt}<|end|>")
    parts.append(f"<|user|>\n{user_prompt}<|end|>")
    parts.append("<|assistant|>\n")
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Registry
# ---------------------------------------------------------------------------

PromptFormatter = Callable[[str, Optional[str]], str]

_FORMATTERS: Dict[str, PromptFormatter] = {
    "llama3": llama3_format,
    "chatml": chatml_format,
    "phi3": phi3_format,
}


def get_formatter(name: str) -> PromptFormatter:
    """Look up a prompt formatter by name.

    Args:
        name: One of 'llama3', 'chatml', 'phi3'.

    Returns:
        The formatter function.

    Raises:
        KeyError: If the name is not registered.
    """
    if name not in _FORMATTERS:
        raise KeyError(
            f"Unknown prompt template '{name}'. "
            f"Available: {', '.join(_FORMATTERS)}"
        )
    return _FORMATTERS[name]


def register_formatter(name: str, fn: PromptFormatter) -> None:
    """Register a custom formatter."""
    _FORMATTERS[name] = fn

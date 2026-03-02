"""GBNF Grammar Constraints for ReAct output format.

Constrains model output to valid ReAct format:
  THOUGHT: <text>\nACTION: <tool_name>\nACTION_INPUT: <json>
  OR
  THOUGHT: <text>\nANSWER: <text>

This eliminates format parsing errors at the grammar level.
"""
from __future__ import annotations

import logging
from typing import Any, List, Optional

from sovereign_titan import settings

logger = logging.getLogger("GrammarBuilder")

_cached_grammar: Optional[Any] = None
_cached_tool_set: Optional[frozenset] = None


def _build_gbnf(tool_names: List[str]) -> str:
    """Build a GBNF grammar string for the ReAct format.

    The grammar allows exactly two output shapes:
      1. THOUGHT: <text>\\nACTION: <tool_name>\\nACTION_INPUT: <json_object>
      2. THOUGHT: <text>\\nANSWER: <text>
    """
    # Escape tool names for GBNF (replace hyphens/underscores safely)
    tool_alternatives = " | ".join(
        f'"{name}"' for name in sorted(tool_names)
    )

    grammar = f"""\
root ::= thought-action | thought-answer

thought-action ::= "THOUGHT:" sp text nl "ACTION:" sp tool-name nl "ACTION_INPUT:" sp json-object
thought-answer ::= "THOUGHT:" sp text nl "ANSWER:" sp text

tool-name ::= {tool_alternatives}

text ::= [^\\n]+
nl ::= "\\n"
sp ::= " "?

json-object ::= "{{" ws members? ws "}}"
members ::= pair ("," ws pair)*
pair ::= ws json-string ws ":" ws json-value
json-value ::= json-string | json-number | json-object | json-array | json-bool | json-null
json-string ::= "\\"" json-chars "\\""
json-chars ::= json-char*
json-char ::= [^"\\\\\\x00-\\x1f] | "\\\\" json-escape
json-escape ::= ["\\\\/bfnrt] | "u" [0-9a-fA-F] [0-9a-fA-F] [0-9a-fA-F] [0-9a-fA-F]
json-number ::= "-"? json-int json-frac? json-exp?
json-int ::= "0" | [1-9] [0-9]*
json-frac ::= "." [0-9]+
json-exp ::= [eE] [+-]? [0-9]+
json-array ::= "[" ws json-value? ("," ws json-value)* ws "]"
json-bool ::= "true" | "false"
json-null ::= "null"
ws ::= [ \\t\\n]*
"""
    return grammar


def build_react_grammar(tool_names: List[str]) -> Optional[Any]:
    """Build a LlamaGrammar object constraining ReAct output format.

    Returns None if:
      - Grammar is disabled via settings
      - llama_cpp is not available
      - Tool list is empty
      - Grammar compilation fails

    Results are cached and rebuilt only when the tool set changes.
    """
    global _cached_grammar, _cached_tool_set

    if not settings.TITAN_GRAMMAR_ENABLED:
        return None

    if not tool_names:
        return None

    current_set = frozenset(tool_names)
    if _cached_grammar is not None and _cached_tool_set == current_set:
        return _cached_grammar

    try:
        from llama_cpp import LlamaGrammar
    except ImportError:
        logger.debug("llama_cpp not available — grammar constraints disabled")
        return None

    try:
        gbnf_str = _build_gbnf(tool_names)
        grammar = LlamaGrammar.from_string(gbnf_str)
        _cached_grammar = grammar
        _cached_tool_set = current_set
        logger.info(
            "GBNF grammar compiled for %d tools", len(tool_names),
        )
        return grammar
    except Exception as exc:
        logger.warning(
            "GBNF grammar compilation FAILED: %s — model output will be "
            "UNCONSTRAINED", exc,
        )
        return None

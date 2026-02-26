"""External AI provider tool — call Gemini, Claude, or ChatGPT from Titan."""
from __future__ import annotations

import logging
from typing import Any, Dict, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult


class ExternalAITool(BaseTool):
    """Call external AI providers (Gemini, Claude, ChatGPT) for text or image generation."""

    name = "external_ai"
    description = (
        "Send a prompt to an external AI (gemini, claude, chatgpt). "
        "Can also generate images via DALL-E (chatgpt) or Imagen (gemini)."
    )
    parameters: Dict[str, Any] = {
        "provider": {
            "type": "string",
            "enum": ["gemini", "claude", "chatgpt"],
            "description": "AI provider to call",
            "required": True,
        },
        "prompt": {
            "type": "string",
            "description": "Text prompt to send",
            "required": True,
        },
        "model": {
            "type": "string",
            "description": "Model name override (optional)",
        },
        "max_tokens": {
            "type": "integer",
            "description": "Maximum tokens in response (default 1024)",
        },
        "image_prompt": {
            "type": "string",
            "description": "If set, generate an image instead of text",
        },
    }

    # Default models per provider
    _DEFAULTS = {
        "gemini": "gemini-2.0-flash",
        "claude": "claude-sonnet-4-20250514",
        "chatgpt": "gpt-4o-mini",
    }

    def __init__(self):
        super().__init__()
        self._log = logging.getLogger("ExternalAI")

    # ------------------------------------------------------------------
    # Key helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _get_key(provider: str) -> Optional[str]:
        from sovereign_titan import settings
        return {
            "gemini": settings.TITAN_GEMINI_API_KEY,
            "claude": settings.TITAN_CLAUDE_API_KEY,
            "chatgpt": settings.TITAN_OPENAI_API_KEY,
        }.get(provider)

    @staticmethod
    def _env_var_name(provider: str) -> str:
        return {
            "gemini": "TITAN_GEMINI_API_KEY",
            "claude": "TITAN_CLAUDE_API_KEY",
            "chatgpt": "TITAN_OPENAI_API_KEY",
        }.get(provider, "UNKNOWN")

    # ------------------------------------------------------------------
    # Entry point
    # ------------------------------------------------------------------
    def execute(
        self,
        provider: str,
        prompt: str,
        model: Optional[str] = None,
        max_tokens: int = 1024,
        image_prompt: Optional[str] = None,
    ) -> ToolResult:
        if provider not in self._DEFAULTS:
            return ToolResult(
                False, None,
                f"Unknown provider '{provider}'. Choose: gemini, claude, chatgpt",
            )

        key = self._get_key(provider)
        if not key:
            return ToolResult(
                False, None,
                f"No API key for {provider}. Set {self._env_var_name(provider)} in .env or environment.",
            )

        model = model or self._DEFAULTS[provider]

        try:
            import httpx
        except ImportError:
            return ToolResult(False, None, "httpx is not installed. Run: pip install httpx")

        try:
            if image_prompt:
                return self._generate_image(provider, image_prompt, key, model)

            dispatch = {
                "gemini": self._call_gemini,
                "claude": self._call_claude,
                "chatgpt": self._call_chatgpt,
            }
            return dispatch[provider](prompt, key, model, max_tokens)
        except httpx.TimeoutException:
            return ToolResult(False, None, f"{provider} API request timed out")
        except Exception as exc:
            self._log.error("external_ai %s error: %s", provider, exc)
            return ToolResult(False, None, f"{provider} API error: {exc}")

    # ------------------------------------------------------------------
    # Text generation
    # ------------------------------------------------------------------
    def _call_gemini(self, prompt: str, key: str, model: str, max_tokens: int) -> ToolResult:
        import httpx
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        resp = httpx.post(
            url,
            params={"key": key},
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": max_tokens},
            },
            timeout=90,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["candidates"][0]["content"]["parts"][0]["text"]
        return ToolResult(True, text, metadata={"provider": "gemini", "model": model})

    def _call_claude(self, prompt: str, key: str, model: str, max_tokens: int) -> ToolResult:
        import httpx
        resp = httpx.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": model,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=90,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["content"][0]["text"]
        return ToolResult(True, text, metadata={"provider": "claude", "model": model})

    def _call_chatgpt(self, prompt: str, key: str, model: str, max_tokens: int) -> ToolResult:
        import httpx
        resp = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "max_tokens": max_tokens,
                "messages": [{"role": "user", "content": prompt}],
            },
            timeout=90,
        )
        resp.raise_for_status()
        data = resp.json()
        text = data["choices"][0]["message"]["content"]
        return ToolResult(True, text, metadata={"provider": "chatgpt", "model": model})

    # ------------------------------------------------------------------
    # Image generation
    # ------------------------------------------------------------------
    def _generate_image(self, provider: str, image_prompt: str, key: str, model: str) -> ToolResult:
        import httpx
        if provider == "chatgpt":
            resp = httpx.post(
                "https://api.openai.com/v1/images/generations",
                headers={
                    "Authorization": f"Bearer {key}",
                    "Content-Type": "application/json",
                },
                json={"prompt": image_prompt, "n": 1, "size": "1024x1024"},
                timeout=90,
            )
            resp.raise_for_status()
            url = resp.json()["data"][0]["url"]
            return ToolResult(True, f"Image generated: {url}", metadata={"image_url": url})

        elif provider == "gemini":
            resp = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict",
                params={"key": key},
                json={
                    "instances": [{"prompt": image_prompt}],
                    "parameters": {"sampleCount": 1},
                },
                timeout=90,
            )
            resp.raise_for_status()
            b64 = resp.json()["predictions"][0]["bytesBase64Encoded"]
            return ToolResult(
                True,
                f"Image generated (base64, {len(b64)} chars)",
                metadata={"image_base64": b64},
            )

        return ToolResult(False, None, f"Image generation not supported for provider '{provider}'")

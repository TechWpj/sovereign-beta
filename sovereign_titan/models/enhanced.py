from __future__ import annotations

from typing import Any, Dict, Optional

from sovereign_titan.cognitive.model_nexus import ModelNexus
from sovereign_titan.models.speculative import SpeculativeDecoder


class EnhancedModelNexus(ModelNexus):
    """
    Extended ModelNexus with speculative decoding support.
    """

    def __init__(self, config: Optional[Dict] = None):
        super().__init__(config)
        self.speculative_decoder: Optional[SpeculativeDecoder] = None
        self.use_speculative = False

    def enable_speculative_decoding(self,
                                    draft_model: str = "meta-llama/Llama-3.1-8B-Instruct",
                                    num_speculative_tokens: int = 5) -> Dict[str, Any]:
        """Enable speculative decoding for faster inference."""
        if not self.vllm_available:
            return {"success": False, "error": "vLLM not available"}

        self.speculative_decoder = SpeculativeDecoder(
            target_model=self.current_model or self.default_model,
            draft_model=draft_model,
            num_speculative_tokens=num_speculative_tokens,
            target_tp=self.config.get("tensor_parallel_size", 8)
        )

        result = self.speculative_decoder.initialize()

        if result["success"]:
            self.use_speculative = True

        return result

    def generate(self, prompt: str, **kwargs: Any) -> str:
        """Generate with optional speculative decoding."""
        if self.use_speculative and self.speculative_decoder:
            result = self.speculative_decoder.generate(
                prompt,
                max_tokens=kwargs.get("max_tokens", 512),
                temperature=kwargs.get("temperature", 0.7)
            )

            if result["success"]:
                return result["text"]

        # Fall back to standard generation
        return super().generate(prompt, **kwargs)

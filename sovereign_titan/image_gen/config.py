from __future__ import annotations

from typing import Any, Dict


class ImageGenerationConfig:
    """Configuration for image generation."""

    def __init__(self,
                 model: str = "stable-diffusion-xl",
                 width: int = 1024,
                 height: int = 1024,
                 num_inference_steps: int = 30,
                 guidance_scale: float = 7.5,
                 negative_prompt: str = ""):
        self.model = model
        self.width = width
        self.height = height
        self.num_inference_steps = num_inference_steps
        self.guidance_scale = guidance_scale
        self.negative_prompt = negative_prompt

    def to_dict(self) -> Dict[str, Any]:
        return {
            "model": self.model,
            "width": self.width,
            "height": self.height,
            "steps": self.num_inference_steps,
            "guidance_scale": self.guidance_scale
        }

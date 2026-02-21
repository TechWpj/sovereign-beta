from __future__ import annotations

import base64
import logging
import os
import tempfile
from typing import Any, Dict, Optional

try:
    import httpx
    HTTPX_AVAILABLE = True
except ImportError:
    HTTPX_AVAILABLE = False

from .config import ImageGenerationConfig


class ImageGenerator:
    """
    Image generation using Stable Diffusion or API services.

    Supports:
    - Local Stable Diffusion (requires diffusers)
    - OpenAI DALL-E API
    - Stability AI API
    """

    def __init__(self, backend: str = "auto"):
        self.backend = backend
        self.logger = logging.getLogger("ImageGenerator")
        self.pipeline = None
        self.api_key: Optional[str] = None

        self._initialized = False
        self._detect_backend()

    def _detect_backend(self):
        """Detect available backend."""
        if self.backend != "auto":
            return

        # Check for local diffusers
        try:
            import diffusers  # noqa: F401
            self.backend = "diffusers"
            return
        except ImportError:
            pass

        # Check for API keys
        if os.environ.get("OPENAI_API_KEY"):
            self.backend = "openai"
            self.api_key = os.environ["OPENAI_API_KEY"]
            return

        if os.environ.get("STABILITY_API_KEY"):
            self.backend = "stability"
            self.api_key = os.environ["STABILITY_API_KEY"]
            return

        self.backend = "none"

    def initialize(self, model_id: str = "stabilityai/stable-diffusion-xl-base-1.0") -> Dict[str, Any]:
        """Initialize the image generation pipeline."""
        if self.backend == "diffusers":
            try:
                from diffusers import DiffusionPipeline
                import torch

                self.pipeline = DiffusionPipeline.from_pretrained(
                    model_id,
                    torch_dtype=torch.float16,
                    use_safetensors=True,
                    variant="fp16"
                )
                self.pipeline.to("cuda")

                self._initialized = True
                return {"success": True, "backend": "diffusers", "model": model_id}
            except Exception as e:
                return {"success": False, "error": str(e)}

        elif self.backend in ("openai", "stability"):
            self._initialized = True
            return {"success": True, "backend": self.backend}

        return {"success": False, "error": "No backend available"}

    def generate(self, prompt: str,
                 config: Optional[ImageGenerationConfig] = None,
                 output_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Generate an image from a prompt.

        Args:
            prompt: Text description of the image
            config: Generation configuration
            output_path: Path to save the image
        """
        config = config or ImageGenerationConfig()
        output_path = output_path or tempfile.mktemp(suffix=".png")

        if not self._initialized:
            result = self.initialize()
            if not result["success"]:
                return result

        try:
            if self.backend == "diffusers":
                return self._generate_diffusers(prompt, config, output_path)
            elif self.backend == "openai":
                return self._generate_openai(prompt, config, output_path)
            elif self.backend == "stability":
                return self._generate_stability(prompt, config, output_path)
            else:
                return {"success": False, "error": "No backend available"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def _generate_diffusers(self, prompt: str, config: ImageGenerationConfig,
                            output_path: str) -> Dict[str, Any]:
        """Generate using local diffusers."""
        image = self.pipeline(
            prompt=prompt,
            negative_prompt=config.negative_prompt,
            width=config.width,
            height=config.height,
            num_inference_steps=config.num_inference_steps,
            guidance_scale=config.guidance_scale
        ).images[0]

        image.save(output_path)

        return {
            "success": True,
            "path": output_path,
            "backend": "diffusers",
            "prompt": prompt
        }

    def _generate_openai(self, prompt: str, config: ImageGenerationConfig,
                         output_path: str) -> Dict[str, Any]:
        """Generate using OpenAI DALL-E API."""
        if not HTTPX_AVAILABLE:
            return {"success": False, "error": "httpx not available"}

        response = httpx.post(
            "https://api.openai.com/v1/images/generations",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={
                "model": "dall-e-3",
                "prompt": prompt,
                "n": 1,
                "size": f"{config.width}x{config.height}",
                "quality": "standard"
            },
            timeout=60
        )

        if response.status_code != 200:
            return {"success": False, "error": response.text}

        data = response.json()
        image_url = data["data"][0]["url"]

        # Download image
        img_response = httpx.get(image_url)
        with open(output_path, 'wb') as f:
            f.write(img_response.content)

        return {
            "success": True,
            "path": output_path,
            "backend": "openai",
            "prompt": prompt
        }

    def _generate_stability(self, prompt: str, config: ImageGenerationConfig,
                            output_path: str) -> Dict[str, Any]:
        """Generate using Stability AI API."""
        if not HTTPX_AVAILABLE:
            return {"success": False, "error": "httpx not available"}

        response = httpx.post(
            "https://api.stability.ai/v1/generation/stable-diffusion-xl-1024-v1-0/text-to-image",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            },
            json={
                "text_prompts": [{"text": prompt}],
                "cfg_scale": config.guidance_scale,
                "width": config.width,
                "height": config.height,
                "steps": config.num_inference_steps
            },
            timeout=60
        )

        if response.status_code != 200:
            return {"success": False, "error": response.text}

        data = response.json()
        image_data = base64.b64decode(data["artifacts"][0]["base64"])

        with open(output_path, 'wb') as f:
            f.write(image_data)

        return {
            "success": True,
            "path": output_path,
            "backend": "stability",
            "prompt": prompt
        }

    def enhance_prompt(self, simple_prompt: str, model: Any) -> str:
        """Enhance a simple prompt for better image generation."""
        enhancement_prompt = f"""Enhance this image prompt for Stable Diffusion:

Original: {simple_prompt}

Create a detailed prompt that includes:
- Subject description
- Art style
- Lighting
- Composition
- Quality modifiers (4k, detailed, etc.)

Output only the enhanced prompt, nothing else."""

        return model.generate(prompt=enhancement_prompt, temperature=0.7, max_tokens=200)

    def get_status(self) -> Dict[str, Any]:
        return {
            "backend": self.backend,
            "initialized": self._initialized,
            "has_api_key": self.api_key is not None
        }

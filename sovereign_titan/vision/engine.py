from __future__ import annotations

import base64
import logging
import os
from io import BytesIO
from typing import Any, Dict, Optional, Union

try:
    from PIL import Image as PILImage
    VISION_DEPS_AVAILABLE = True
except ImportError:
    VISION_DEPS_AVAILABLE = False
    PILImage = None  # type: ignore[assignment,misc]

try:
    import cv2
    CV2_AVAILABLE = True
except ImportError:
    CV2_AVAILABLE = False
    cv2 = None

try:
    import pytesseract
    TESSERACT_AVAILABLE = True
except ImportError:
    TESSERACT_AVAILABLE = False
    pytesseract = None


class VisionEngine:
    """
    Vision engine for multimodal AI capabilities.

    Supports:
    - Image analysis and description
    - OCR / text extraction
    - Screenshot understanding
    - Document processing
    - Visual QA
    """

    def __init__(self, model_nexus: Optional[Any] = None):
        self.model = model_nexus
        self.logger = logging.getLogger("VisionEngine")

        # Vision model (placeholder - would use LLaVA, Qwen-VL, etc.)
        self.vision_model = None
        self.vision_available = False

        # Try to initialize vision capabilities
        self._initialize_vision()

        # OCR engine
        self.ocr_available = TESSERACT_AVAILABLE

        # Statistics
        self._stats = {
            "images_processed": 0,
            "ocr_requests": 0,
            "errors": 0
        }

    def _initialize_vision(self):
        """Initialize vision capabilities.

        Tries to load a dedicated VLM (Moondream2) when TITAN_VLM_ENABLED=true.
        Falls back to OCR + LLM path when a text model is available.
        """
        from sovereign_titan import settings

        # Try VLM first if enabled
        if settings.TITAN_VLM_ENABLED:
            try:
                self._load_vlm(settings)
                if self.vision_model is not None:
                    self.vision_available = True
                    self.logger.info("Vision engine initialized (VLM: %s)", settings.TITAN_VLM_NAME)
                    return
            except Exception as exc:
                self.logger.warning("VLM load failed: %s — falling back to OCR+LLM", exc)

        if self.model is not None and hasattr(self.model, 'is_ready') and self.model.is_ready():
            self.vision_available = True
            self.logger.info("Vision engine initialized (OCR + LLM path)")
        else:
            self.vision_available = False
            self.logger.info("Vision engine initialized (limited — no model)")

    def _load_vlm(self, settings_mod):
        """Optionally load a Vision Language Model (Moondream2)."""
        try:
            from transformers import AutoModelForCausalLM, AutoTokenizer

            model_name = settings_mod.TITAN_VLM_PATH or settings_mod.TITAN_VLM_NAME
            device = settings_mod.TITAN_VLM_DEVICE

            self.logger.info("Loading VLM: %s on %s", model_name, device)
            self._vlm_tokenizer = AutoTokenizer.from_pretrained(
                model_name, trust_remote_code=True,
            )
            self._vlm_model = AutoModelForCausalLM.from_pretrained(
                model_name, trust_remote_code=True,
            )
            if device != "cpu":
                self._vlm_model = self._vlm_model.to(device)

            self.vision_model = self._vlm_model
            self.logger.info("VLM loaded successfully: %s", model_name)

        except ImportError:
            self.logger.warning("transformers not installed — VLM unavailable")
        except Exception as exc:
            self.logger.warning("VLM initialization failed: %s", exc)

    def analyze_image(self, image_input: Union[str, bytes, 'PILImage'],
                     prompt: str = "Describe this image in detail.") -> Dict[str, Any]:
        """
        Analyze an image and return description.

        Args:
            image_input: File path, base64 string, bytes, or PIL Image
            prompt: Question or instruction about the image

        Returns:
            Dictionary with analysis results
        """
        self._stats["images_processed"] += 1

        try:
            # Load and preprocess image
            image = self._load_image(image_input)
            if image is None:
                return {"success": False, "error": "Failed to load image"}

            # Get image info
            image_info = {
                "width": image.width,
                "height": image.height,
                "mode": image.mode,
                "format": getattr(image, 'format', 'Unknown')
            }

            if self.vision_available and self.vision_model:
                # Use actual vision model
                result = self._vision_model_analyze(image, prompt)
            else:
                # Simulation mode - use OCR + text model
                result = self._simulate_vision_analysis(image, prompt)

            return {
                "success": True,
                "description": result,
                "image_info": image_info,
                "prompt": prompt
            }

        except Exception as e:
            self._stats["errors"] += 1
            self.logger.error(f"Image analysis failed: {e}")
            return {"success": False, "error": str(e)}

    def _load_image(self, image_input: Union[str, bytes, Any]) -> Optional['PILImage']:
        """Load image from various input types."""
        if not VISION_DEPS_AVAILABLE:
            self.logger.error("PIL not available for image processing")
            return None

        try:
            if isinstance(image_input, str):
                if os.path.isfile(image_input):
                    # File path
                    return PILImage.open(image_input)
                elif image_input.startswith('data:image'):
                    # Data URL
                    header, data = image_input.split(',', 1)
                    image_bytes = base64.b64decode(data)
                    return PILImage.open(BytesIO(image_bytes))
                else:
                    # Assume base64
                    image_bytes = base64.b64decode(image_input)
                    return PILImage.open(BytesIO(image_bytes))
            elif isinstance(image_input, bytes):
                return PILImage.open(BytesIO(image_input))
            elif hasattr(image_input, 'mode'):  # PIL Image
                return image_input
            else:
                return None
        except Exception as e:
            self.logger.error(f"Failed to load image: {e}")
            return None

    def _vision_model_analyze(self, image: 'PILImage', prompt: str) -> str:
        """Analyze image using VLM or OCR + LLM path."""
        # Use dedicated VLM if available (Moondream2)
        if self.vision_model is not None and hasattr(self.vision_model, 'answer_question'):
            try:
                enc_image = self.vision_model.encode_image(image)
                answer = self.vision_model.answer_question(
                    enc_image, prompt, self._vlm_tokenizer,
                )
                return answer
            except Exception as exc:
                self.logger.warning("VLM analyze failed: %s — falling back to OCR+LLM", exc)

        # Fallback: OCR + text model
        return self._simulate_vision_analysis(image, prompt)

    def _simulate_vision_analysis(self, image: 'PILImage', prompt: str) -> str:
        """Simulate vision analysis using OCR and text model."""
        # Extract text via OCR
        ocr_text = self.extract_text(image)

        # Use text model to analyze
        if self.model:
            analysis_prompt = f"""I'm analyzing an image with the following properties:
- Size: {image.width}x{image.height}
- Mode: {image.mode}
- Text found via OCR: {ocr_text.get('text', 'No text detected')[:500]}

User prompt: {prompt}

Based on this information, provide a helpful response. Note that without actual vision capabilities,
I can only analyze text content found in the image."""

            return self.model.generate(
                prompt=analysis_prompt,
                temperature=0.7,
                max_tokens=512
            )

        return f"[Simulation] Image size: {image.width}x{image.height}, OCR text: {ocr_text.get('text', 'None')[:200]}"

    def extract_text(self, image_input: Union[str, bytes, 'PILImage']) -> Dict[str, Any]:
        """
        Extract text from image using OCR.

        Args:
            image_input: Image file path, bytes, or PIL Image

        Returns:
            Dictionary with extracted text and confidence
        """
        self._stats["ocr_requests"] += 1

        try:
            image = self._load_image(image_input)
            if image is None:
                return {"success": False, "error": "Failed to load image", "text": ""}

            if not self.ocr_available:
                return {
                    "success": False,
                    "error": "OCR not available (install pytesseract)",
                    "text": ""
                }

            # Run OCR
            import pytesseract
            text = pytesseract.image_to_string(image)

            # Get detailed data
            try:
                data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
                confidences = [c for c in data.get('conf', []) if c > 0]
                avg_confidence = sum(confidences) / len(confidences) if confidences else 0
            except:
                avg_confidence = -1

            return {
                "success": True,
                "text": text.strip(),
                "confidence": avg_confidence,
                "char_count": len(text)
            }

        except Exception as e:
            self._stats["errors"] += 1
            return {"success": False, "error": str(e), "text": ""}

    def describe_screenshot(self, screenshot_path: str) -> Dict[str, Any]:
        """
        Analyze a screenshot for UI understanding.

        Useful for Legacy Bridge visual automation.
        """
        result = self.analyze_image(
            screenshot_path,
            prompt="Describe this screenshot. Identify any buttons, text fields, menus, "
                   "and interactive elements. Note their positions (top, bottom, left, right, center)."
        )

        # Also extract text
        ocr_result = self.extract_text(screenshot_path)
        if ocr_result.get("success"):
            result["ocr_text"] = ocr_result["text"]

        return result

    def process_document(self, document_path: str,
                        extract_tables: bool = False) -> Dict[str, Any]:
        """
        Process a document image (scan, photo of document).

        Args:
            document_path: Path to document image
            extract_tables: Whether to attempt table extraction

        Returns:
            Dictionary with document content
        """
        # Extract text
        text_result = self.extract_text(document_path)

        result = {
            "success": text_result.get("success", False),
            "text": text_result.get("text", ""),
            "confidence": text_result.get("confidence", 0)
        }

        # Analyze document structure
        if self.model and text_result.get("text"):
            structure_prompt = f"""Analyze this document text and identify:
1. Document type (letter, form, receipt, etc.)
2. Key sections or fields
3. Important information

Text:
{text_result['text'][:2000]}"""

            analysis = self.model.generate(prompt=structure_prompt, max_tokens=512)
            result["analysis"] = analysis

        return result

    def visual_qa(self, image_input: Union[str, bytes], question: str) -> Dict[str, Any]:
        """
        Answer a question about an image.

        Args:
            image_input: Image file path or bytes
            question: Question about the image

        Returns:
            Answer and confidence
        """
        return self.analyze_image(image_input, prompt=question)

    def get_stats(self) -> Dict[str, Any]:
        return {
            **self._stats,
            "vision_available": self.vision_available,
            "ocr_available": self.ocr_available
        }

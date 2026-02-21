"""ScreenReader -- vision and OCR subsystem (the "Eyes").

Extracted from sovereign_titan_v101_unified.py lines 7338-7875.
"""
from __future__ import annotations

import logging
import re
import time
from typing import Any, Dict, List, Optional, Tuple

from sovereign_titan.utils import Timer, compute_image_hash, retry_with_backoff
from sovereign_titan.legacy_bridge.types import (
    MatchResult,
    OCRResult,
    ScreenRegion,
    ScreenRegionType,
    ScreenState,
)
from sovereign_titan.legacy_bridge.audit import AuditLogger

# Optional heavy dependencies -- imported lazily inside the class
try:
    import cv2 as _cv2
except ImportError:
    _cv2 = None

try:
    import pyautogui as _pyautogui
except ImportError:
    _pyautogui = None

try:
    import pytesseract as _pytesseract
except ImportError:
    _pytesseract = None

try:
    from PIL import Image as _PILImage
except ImportError:
    _PILImage = None

try:
    import numpy as _numpy
except ImportError:
    _numpy = None


class ScreenReader:
    """
    Screen Reader - Vision and OCR subsystem.

    Handles:
    - Screen capture
    - OCR text extraction (Tesseract/EasyOCR)
    - Image preprocessing for accuracy
    - Template matching for element location
    - Screen state analysis
    """

    def __init__(self, config: Dict[str, Any], audit_logger: AuditLogger):
        self.config = config
        self.audit = audit_logger
        self.logger = logging.getLogger("LegacyBridge.ScreenReader")

        # OCR configuration
        self.ocr_engine = config.get("ocr_engine", "tesseract")
        self.ocr_language = config.get("ocr_language", "eng")
        self.text_confidence = config.get("text_confidence_threshold", 0.7)
        self.number_confidence = config.get("number_confidence_threshold", 0.85)
        self.max_retries = config.get("max_ocr_retries", 3)
        self.ocr_timeout = config.get("ocr_timeout_seconds", 30)
        self.preprocessing = config.get("preprocessing", {})

        # Caching
        self.cache_enabled = config.get("cache_enabled", True)
        self.cache_ttl = config.get("cache_ttl_seconds", 5)
        self._screen_cache: Optional[Tuple[float, ScreenState]] = None

        # Initialize OCR engine
        self._ocr_engine = None
        self._init_ocr_engine()

        # Import dependencies lazily
        self._pyautogui = None
        self._pil_image = None
        self._cv2 = None
        self._numpy = None

    # ------------------------------------------------------------------
    # Lazy loaders
    # ------------------------------------------------------------------

    def _init_ocr_engine(self) -> None:
        """Initialize the OCR engine."""
        if self.ocr_engine == "tesseract":
            try:
                import pytesseract
                self._ocr_engine = pytesseract
                self.logger.info("Initialized Tesseract OCR engine")
            except ImportError:
                self.logger.warning("pytesseract not installed, OCR disabled")
        elif self.ocr_engine == "easyocr":
            try:
                import easyocr
                self._ocr_engine = easyocr.Reader([self.ocr_language])
                self.logger.info("Initialized EasyOCR engine")
            except ImportError:
                self.logger.warning("easyocr not installed, OCR disabled")

    def _get_pyautogui(self):
        """Lazy load PyAutoGUI."""
        if self._pyautogui is None:
            try:
                import pyautogui
                self._pyautogui = pyautogui
            except ImportError:
                raise RuntimeError("PyAutoGUI not installed. Run: pip install pyautogui")
        return self._pyautogui

    def _get_pil(self):
        """Lazy load PIL."""
        if self._pil_image is None:
            try:
                from PIL import Image
                self._pil_image = Image
            except ImportError:
                raise RuntimeError("Pillow not installed. Run: pip install Pillow")
        return self._pil_image

    def _get_cv2(self):
        """Lazy load OpenCV."""
        if self._cv2 is None:
            try:
                import cv2
                self._cv2 = cv2
            except ImportError:
                raise RuntimeError("OpenCV not installed. Run: pip install opencv-python")
        return self._cv2

    def _get_numpy(self):
        """Lazy load NumPy."""
        if self._numpy is None:
            try:
                import numpy
                self._numpy = numpy
            except ImportError:
                raise RuntimeError("NumPy not installed. Run: pip install numpy")
        return self._numpy

    # ------------------------------------------------------------------
    # Screen capture
    # ------------------------------------------------------------------

    def capture_screen(self, region: Optional[ScreenRegion] = None) -> bytes:
        """
        Capture the screen or a specific region.

        Args:
            region: Optional region to capture. If None, captures full screen.

        Returns:
            PNG image data as bytes
        """
        pyautogui = self._get_pyautogui()

        with Timer("screen_capture", logger=self.logger):
            if region:
                screenshot = pyautogui.screenshot(
                    region=(region.x, region.y, region.width, region.height)
                )
            else:
                screenshot = pyautogui.screenshot()

            # Convert to bytes
            from io import BytesIO
            buffer = BytesIO()
            screenshot.save(buffer, format='PNG')
            image_data = buffer.getvalue()

            self.logger.debug(f"Captured screen: {len(image_data)} bytes")
            return image_data

    # ------------------------------------------------------------------
    # Image preprocessing
    # ------------------------------------------------------------------

    def preprocess_image(self, image_data: bytes) -> bytes:
        """
        Preprocess image for better OCR accuracy.

        Applies:
        - Grayscale conversion
        - Denoising
        - Thresholding
        - Scaling
        """
        cv2 = self._get_cv2()
        np = self._get_numpy()
        PIL_Image = self._get_pil()

        # Convert bytes to numpy array
        from io import BytesIO
        pil_image = PIL_Image.open(BytesIO(image_data))
        img = np.array(pil_image)

        # Apply preprocessing based on config
        if self.preprocessing.get("grayscale", True):
            if len(img.shape) == 3:
                img = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)

        if self.preprocessing.get("denoise", True):
            img = cv2.fastNlMeansDenoising(img, None, 10, 7, 21)

        if self.preprocessing.get("threshold", True):
            img = cv2.adaptiveThreshold(
                img, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 11, 2
            )

        scale = self.preprocessing.get("scale_factor", 2.0)
        if scale != 1.0:
            new_size = (int(img.shape[1] * scale), int(img.shape[0] * scale))
            img = cv2.resize(img, new_size, interpolation=cv2.INTER_CUBIC)

        # Convert back to bytes
        success, encoded = cv2.imencode('.png', img)
        if success:
            return encoded.tobytes()

        return image_data

    # ------------------------------------------------------------------
    # OCR extraction
    # ------------------------------------------------------------------

    @retry_with_backoff(max_retries=3, base_delay=0.5)
    def extract_text(self, image_data: bytes,
                     preprocess: bool = True) -> List[OCRResult]:
        """
        Extract text from image using OCR.

        Args:
            image_data: PNG image as bytes
            preprocess: Whether to preprocess the image

        Returns:
            List of OCR results with text, confidence, and regions
        """
        if self._ocr_engine is None:
            self.logger.warning("OCR engine not initialized")
            return []

        with Timer("ocr_extraction", logger=self.logger):
            # Preprocess if requested
            if preprocess:
                image_data = self.preprocess_image(image_data)

            # Convert to PIL Image
            PIL_Image = self._get_pil()
            from io import BytesIO
            pil_image = PIL_Image.open(BytesIO(image_data))

            results: List[OCRResult] = []

            if self.ocr_engine == "tesseract":
                results = self._extract_tesseract(pil_image)
            elif self.ocr_engine == "easyocr":
                results = self._extract_easyocr(pil_image)

            # Filter by confidence
            filtered = [r for r in results if r.confidence >= self.text_confidence]

            self.logger.debug(f"OCR extracted {len(filtered)}/{len(results)} results")
            return filtered

    def _extract_tesseract(self, pil_image) -> List[OCRResult]:
        """Extract text using Tesseract."""
        import pytesseract

        # Get detailed data
        data = pytesseract.image_to_data(
            pil_image,
            lang=self.ocr_language,
            output_type=pytesseract.Output.DICT
        )

        results: List[OCRResult] = []
        n_boxes = len(data['text'])

        for i in range(n_boxes):
            text = data['text'][i].strip()
            if not text:
                continue

            conf = float(data['conf'][i]) / 100.0  # Normalize to 0-1
            if conf < 0:
                conf = 0

            region = ScreenRegion(
                x=int(data['left'][i]),
                y=int(data['top'][i]),
                width=int(data['width'][i]),
                height=int(data['height'][i])
            )

            results.append(OCRResult(
                text=text,
                confidence=conf,
                region=region,
                raw_data={
                    "level": data['level'][i],
                    "block_num": data['block_num'][i],
                    "par_num": data['par_num'][i],
                    "line_num": data['line_num'][i],
                    "word_num": data['word_num'][i],
                }
            ))

        return results

    def _extract_easyocr(self, pil_image) -> List[OCRResult]:
        """Extract text using EasyOCR."""
        np = self._get_numpy()
        img_array = np.array(pil_image)

        raw_results = self._ocr_engine.readtext(img_array)

        results: List[OCRResult] = []
        for bbox, text, conf in raw_results:
            # bbox is [[x1,y1], [x2,y1], [x2,y2], [x1,y2]]
            x1, y1 = int(bbox[0][0]), int(bbox[0][1])
            x2, y2 = int(bbox[2][0]), int(bbox[2][1])

            region = ScreenRegion(
                x=x1,
                y=y1,
                width=x2 - x1,
                height=y2 - y1
            )

            results.append(OCRResult(
                text=text.strip(),
                confidence=float(conf),
                region=region
            ))

        return results

    # ------------------------------------------------------------------
    # Image template matching
    # ------------------------------------------------------------------

    def locate_image(self, template_path: str,
                     confidence: float = 0.8,
                     region: Optional[ScreenRegion] = None,
                     grayscale: bool = True) -> Optional[MatchResult]:
        """
        Locate an image template on screen.

        Args:
            template_path: Path to template image file
            confidence: Minimum confidence threshold (0-1)
            region: Optional region to search within
            grayscale: Whether to match in grayscale

        Returns:
            MatchResult if found, None otherwise
        """
        pyautogui = self._get_pyautogui()

        with Timer("image_locate", logger=self.logger):
            try:
                if region:
                    search_region = (region.x, region.y, region.width, region.height)
                else:
                    search_region = None

                location = pyautogui.locateOnScreen(
                    template_path,
                    confidence=confidence,
                    grayscale=grayscale,
                    region=search_region
                )

                if location:
                    return MatchResult(
                        found=True,
                        x=location.left,
                        y=location.top,
                        width=location.width,
                        height=location.height,
                        confidence=confidence,
                        center_x=location.left + location.width // 2,
                        center_y=location.top + location.height // 2
                    )

                return None

            except Exception as e:
                self.logger.error(f"Image locate failed: {e}")
                return None

    def locate_all_images(self, template_path: str,
                          confidence: float = 0.8,
                          region: Optional[ScreenRegion] = None) -> List[MatchResult]:
        """Locate all occurrences of a template image."""
        pyautogui = self._get_pyautogui()

        results: List[MatchResult] = []
        try:
            if region:
                search_region = (region.x, region.y, region.width, region.height)
            else:
                search_region = None

            locations = pyautogui.locateAllOnScreen(
                template_path,
                confidence=confidence,
                region=search_region
            )

            for loc in locations:
                results.append(MatchResult(
                    found=True,
                    x=loc.left,
                    y=loc.top,
                    width=loc.width,
                    height=loc.height,
                    confidence=confidence,
                    center_x=loc.left + loc.width // 2,
                    center_y=loc.top + loc.height // 2
                ))
        except Exception as e:
            self.logger.error(f"Locate all images failed: {e}")

        return results

    # ------------------------------------------------------------------
    # Screen state
    # ------------------------------------------------------------------

    def get_screen_state(self, force_refresh: bool = False) -> ScreenState:
        """
        Get complete screen state with OCR analysis.

        Uses caching to avoid redundant captures.
        """
        # Check cache
        if not force_refresh and self.cache_enabled and self._screen_cache:
            cache_time, cached_state = self._screen_cache
            if time.time() - cache_time < self.cache_ttl:
                return cached_state

        with Timer("get_screen_state", logger=self.logger):
            # Capture screen
            screenshot_data = self.capture_screen()
            screen_hash = compute_image_hash(screenshot_data)

            # Extract text
            ocr_results = self.extract_text(screenshot_data)

            # Save screenshot for audit
            screenshot_path = self.audit.save_screenshot(screenshot_data, "state")

            # Save OCR data for audit
            if ocr_results:
                self.audit.save_ocr_data(ocr_results, "screen_state")

            # Detect regions
            regions = self._detect_regions(ocr_results)

            state = ScreenState(
                screenshot_path=screenshot_path,
                timestamp=time.time(),
                ocr_results=ocr_results,
                detected_regions=regions,
                screen_hash=screen_hash,
                metadata={
                    "ocr_engine": self.ocr_engine,
                    "text_count": len(ocr_results),
                }
            )

            # Update cache
            if self.cache_enabled:
                self._screen_cache = (time.time(), state)

            return state

    def _detect_regions(self, ocr_results: List[OCRResult]) -> List[ScreenRegion]:
        """Detect UI regions from OCR results."""
        regions: List[ScreenRegion] = []

        for result in ocr_results:
            # Classify region based on text content
            text_lower = result.text.lower()

            if any(kw in text_lower for kw in ["submit", "save", "ok", "cancel", "send", "confirm"]):
                region_type = ScreenRegionType.BUTTON
            elif result.is_numeric:
                region_type = ScreenRegionType.NUMERIC_FIELD
            elif re.match(r'\d{1,2}[/-]\d{1,2}[/-]\d{2,4}', result.text):
                region_type = ScreenRegionType.DATE_FIELD
            elif len(result.text) < 20 and ":" in text_lower:
                region_type = ScreenRegionType.LABEL
            else:
                region_type = ScreenRegionType.TEXT_FIELD

            region = ScreenRegion(
                x=result.region.x,
                y=result.region.y,
                width=result.region.width,
                height=result.region.height,
                region_type=region_type,
                label=result.text
            )
            regions.append(region)

        return regions

    # ------------------------------------------------------------------
    # Wait helpers
    # ------------------------------------------------------------------

    def wait_for_text(self, text_pattern: str,
                      timeout: float = 30.0,
                      poll_interval: float = 0.5) -> Optional[OCRResult]:
        """
        Wait for text to appear on screen.

        Args:
            text_pattern: Regex pattern to match
            timeout: Maximum wait time in seconds
            poll_interval: Time between checks

        Returns:
            OCRResult if found, None if timeout
        """
        start_time = time.time()
        regex = re.compile(text_pattern, re.IGNORECASE)

        while time.time() - start_time < timeout:
            state = self.get_screen_state(force_refresh=True)

            for result in state.ocr_results:
                if regex.search(result.text):
                    return result

            time.sleep(poll_interval)

        self.logger.warning(f"Timeout waiting for text: {text_pattern}")
        return None

    def wait_for_image(self, template_path: str,
                       timeout: float = 30.0,
                       confidence: float = 0.8,
                       poll_interval: float = 0.5) -> Optional[MatchResult]:
        """
        Wait for image to appear on screen.

        Args:
            template_path: Path to template image
            timeout: Maximum wait time
            confidence: Match confidence threshold
            poll_interval: Time between checks

        Returns:
            MatchResult if found, None if timeout
        """
        start_time = time.time()

        while time.time() - start_time < timeout:
            result = self.locate_image(template_path, confidence)
            if result:
                return result

            time.sleep(poll_interval)

        self.logger.warning(f"Timeout waiting for image: {template_path}")
        return None

    # ------------------------------------------------------------------
    # Comparison / stats
    # ------------------------------------------------------------------

    def compare_states(self, state1: ScreenState,
                       state2: ScreenState) -> Dict[str, Any]:
        """Compare two screen states for changes."""
        comparison: Dict[str, Any] = {
            "hash_changed": state1.screen_hash != state2.screen_hash,
            "text_added": [],
            "text_removed": [],
            "text_changed": [],
        }

        texts1 = {r.text: r for r in state1.ocr_results}
        texts2 = {r.text: r for r in state2.ocr_results}

        for text in texts2:
            if text not in texts1:
                comparison["text_added"].append(text)

        for text in texts1:
            if text not in texts2:
                comparison["text_removed"].append(text)

        return comparison

    def get_stats(self) -> Dict[str, Any]:
        """Get screen reader statistics."""
        return {
            "ocr_engine": self.ocr_engine,
            "ocr_language": self.ocr_language,
            "cache_enabled": self.cache_enabled,
            "preprocessing_enabled": bool(self.preprocessing),
        }

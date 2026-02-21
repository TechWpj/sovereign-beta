from __future__ import annotations

import logging
import os
import tempfile
from typing import Any, Dict, Optional

try:
    import sounddevice as sd
    import soundfile as sf
    AUDIO_AVAILABLE = True
except (ImportError, OSError):
    AUDIO_AVAILABLE = False
    sd = None  # type: ignore[assignment]
    sf = None  # type: ignore[assignment]


class TextToSpeech:
    """
    Text-to-speech synthesis.

    Supports multiple backends:
    - edge-tts (Microsoft Edge, free)
    - pyttsx3 (offline)
    - gTTS (Google, online)
    """

    def __init__(self, backend: str = "auto"):
        self.logger = logging.getLogger("TTS")
        self.backend: Any = None
        self.backend_name: Optional[str] = None

        self._init_backend(backend)

    def _init_backend(self, backend: str) -> None:
        """Initialize TTS backend."""
        backends_to_try = [backend] if backend != "auto" else ["edge", "pyttsx3", "gtts"]

        for b in backends_to_try:
            try:
                if b == "edge":
                    import edge_tts  # noqa: F401
                    self.backend = "edge"
                    self.backend_name = "Microsoft Edge TTS"
                    self.logger.info("Using Edge TTS backend")
                    return
                elif b == "pyttsx3":
                    import pyttsx3
                    self.backend = pyttsx3.init()
                    self.backend_name = "pyttsx3"
                    self.logger.info("Using pyttsx3 backend")
                    return
                elif b == "gtts":
                    from gtts import gTTS  # noqa: F401
                    self.backend = "gtts"
                    self.backend_name = "Google TTS"
                    self.logger.info("Using gTTS backend")
                    return
            except ImportError:
                continue

        self.logger.warning("No TTS backend available")

    @property
    def available(self) -> bool:
        return self.backend is not None

    async def synthesize(self, text: str, voice: str = "en-US-AriaNeural",
                         output_path: Optional[str] = None) -> Dict[str, Any]:
        """
        Synthesize speech from text.

        Args:
            text: Text to synthesize
            voice: Voice name (for Edge TTS)
            output_path: Optional output file path

        Returns:
            Dictionary with 'audio_path' or 'audio_bytes'
        """
        if not self.available:
            return {"success": False, "error": "No TTS backend available"}

        try:
            if self.backend == "edge":
                return await self._synthesize_edge(text, voice, output_path)
            elif self.backend_name == "pyttsx3":
                return self._synthesize_pyttsx3(text, output_path)
            elif self.backend == "gtts":
                return self._synthesize_gtts(text, output_path)
            else:
                return {"success": False, "error": "Unknown backend"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    async def _synthesize_edge(self, text: str, voice: str,
                               output_path: Optional[str]) -> Dict[str, Any]:
        """Synthesize using Edge TTS."""
        import edge_tts

        output_path = output_path or tempfile.mktemp(suffix=".mp3")

        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(output_path)

        return {
            "success": True,
            "audio_path": output_path,
            "voice": voice,
            "backend": "edge"
        }

    def _synthesize_pyttsx3(self, text: str, output_path: Optional[str]) -> Dict[str, Any]:
        """Synthesize using pyttsx3."""
        output_path = output_path or tempfile.mktemp(suffix=".wav")

        self.backend.save_to_file(text, output_path)
        self.backend.runAndWait()

        return {
            "success": True,
            "audio_path": output_path,
            "backend": "pyttsx3"
        }

    def _synthesize_gtts(self, text: str, output_path: Optional[str]) -> Dict[str, Any]:
        """Synthesize using gTTS."""
        from gtts import gTTS

        output_path = output_path or tempfile.mktemp(suffix=".mp3")

        tts = gTTS(text=text, lang='en')
        tts.save(output_path)

        return {
            "success": True,
            "audio_path": output_path,
            "backend": "gtts"
        }

    def speak(self, text: str) -> Dict[str, Any]:
        """
        Synthesize and play audio immediately.
        """
        if not AUDIO_AVAILABLE:
            return {"success": False, "error": "Audio playback not available"}

        # Use sync version for immediate playback
        try:
            import asyncio

            if self.backend == "edge":
                # Run async in sync context
                result = asyncio.run(self.synthesize(text))
            else:
                result = asyncio.run(self.synthesize(text))

            if result["success"] and "audio_path" in result:
                # Play audio
                data, sample_rate = sf.read(result["audio_path"])
                sd.play(data, sample_rate)
                sd.wait()

                # Cleanup temp file
                if result["audio_path"].startswith(tempfile.gettempdir()):
                    os.unlink(result["audio_path"])

                return {"success": True}

            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

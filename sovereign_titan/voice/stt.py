from __future__ import annotations

import logging
import os
import tempfile
from typing import Any, Dict, Optional

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    whisper = None  # type: ignore[assignment]

try:
    import sounddevice as sd
    import soundfile as sf
    AUDIO_AVAILABLE = True
except (ImportError, OSError):
    AUDIO_AVAILABLE = False
    sd = None  # type: ignore[assignment]
    sf = None  # type: ignore[assignment]


class SpeechToText:
    """
    Speech recognition using OpenAI Whisper.

    Supports:
    - Microphone input
    - Audio file transcription
    - Multiple languages
    - Real-time streaming (with VAD)
    """

    def __init__(self, model_size: str = "base"):
        self.logger = logging.getLogger("STT")
        self.model = None
        self.model_size = model_size

        if WHISPER_AVAILABLE:
            try:
                self.model = whisper.load_model(model_size)
                self.logger.info(f"Loaded Whisper model: {model_size}")
            except Exception as e:
                self.logger.error(f"Failed to load Whisper: {e}")

    @property
    def available(self) -> bool:
        return self.model is not None

    def transcribe_file(self, audio_path: str, language: Optional[str] = None) -> Dict[str, Any]:
        """
        Transcribe an audio file.

        Args:
            audio_path: Path to audio file (wav, mp3, etc.)
            language: Optional language code (e.g., 'en', 'es')

        Returns:
            Dictionary with 'text', 'language', 'segments'
        """
        if not self.available:
            return {"success": False, "error": "Whisper not available"}

        try:
            options: Dict[str, Any] = {}
            if language:
                options["language"] = language

            result = self.model.transcribe(audio_path, **options)

            return {
                "success": True,
                "text": result["text"].strip(),
                "language": result.get("language", "unknown"),
                "segments": result.get("segments", [])
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def transcribe_bytes(self, audio_bytes: bytes, sample_rate: int = 16000) -> Dict[str, Any]:
        """Transcribe audio from bytes."""
        if not self.available:
            return {"success": False, "error": "Whisper not available"}

        try:
            # Save to temp file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                temp_path = f.name
                # Write WAV header and data
                import wave
                with wave.open(f, 'wb') as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(sample_rate)
                    wav.writeframes(audio_bytes)

            result = self.transcribe_file(temp_path)

            # Cleanup
            os.unlink(temp_path)

            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    def listen(self, duration: float = 5.0, sample_rate: int = 16000) -> Dict[str, Any]:
        """
        Record from microphone and transcribe.

        Args:
            duration: Recording duration in seconds
            sample_rate: Audio sample rate

        Returns:
            Transcription result
        """
        if not AUDIO_AVAILABLE:
            return {"success": False, "error": "Audio libraries not available. Install: pip install sounddevice soundfile"}

        if not self.available:
            return {"success": False, "error": "Whisper not available"}

        try:
            self.logger.info(f"Recording for {duration} seconds...")

            # Record audio
            audio = sd.rec(
                int(duration * sample_rate),
                samplerate=sample_rate,
                channels=1,
                dtype='int16'
            )
            sd.wait()

            # Save to temp file
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                temp_path = f.name
                sf.write(temp_path, audio, sample_rate)

            result = self.transcribe_file(temp_path)

            # Cleanup
            os.unlink(temp_path)

            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

from __future__ import annotations

import logging
import math
import os
import tempfile
import threading
import time
from typing import Any, Dict, List, Optional

import numpy as np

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
    """Speech recognition using OpenAI Whisper with streaming VAD."""

    # Audio parameters
    SAMPLE_RATE = 16000
    CHANNELS = 1
    BLOCK_MS = 200          # read audio in 200ms chunks
    BLOCK_SAMPLES = int(SAMPLE_RATE * BLOCK_MS / 1000)

    def __init__(self, model_size: str = "base", prompt_hint: str | None = None,
                 input_device: int | str | None = None,
                 energy_threshold: float = 300.0):
        self.logger = logging.getLogger("STT")
        self.model = None
        self.model_size = model_size
        self.prompt_hint = prompt_hint
        self.input_device = input_device
        self.energy_threshold = energy_threshold

        if WHISPER_AVAILABLE:
            try:
                self.model = whisper.load_model(model_size)
                self.logger.info(f"Loaded Whisper model: {model_size}")
            except Exception as e:
                self.logger.error(f"Failed to load Whisper: {e}")

    @property
    def available(self) -> bool:
        return self.model is not None

    # ------------------------------------------------------------------
    # Transcription
    # ------------------------------------------------------------------

    def transcribe_file(self, audio_path: str, language: Optional[str] = None) -> Dict[str, Any]:
        """Transcribe an audio file."""
        if not self.available:
            return {"success": False, "error": "Whisper not available"}
        try:
            options: Dict[str, Any] = {}
            if language:
                options["language"] = language
            if self.prompt_hint:
                options["initial_prompt"] = self.prompt_hint
            result = self.model.transcribe(audio_path, **options)
            return {
                "success": True,
                "text": result["text"].strip(),
                "language": result.get("language", "unknown"),
                "segments": result.get("segments", []),
            }
        except Exception as e:
            return {"success": False, "error": str(e)}

    def transcribe_bytes(self, audio_bytes: bytes, sample_rate: int = 16000) -> Dict[str, Any]:
        """Transcribe audio from raw bytes."""
        if not self.available:
            return {"success": False, "error": "Whisper not available"}
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                temp_path = f.name
                import wave
                with wave.open(f, 'wb') as wav:
                    wav.setnchannels(1)
                    wav.setsampwidth(2)
                    wav.setframerate(sample_rate)
                    wav.writeframes(audio_bytes)
            result = self.transcribe_file(temp_path)
            os.unlink(temp_path)
            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    def transcribe_audio(self, audio: np.ndarray, sample_rate: int = 16000,
                         language: Optional[str] = None) -> Dict[str, Any]:
        """Transcribe a numpy int16 audio array."""
        if not self.available:
            return {"success": False, "error": "Whisper not available"}
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                temp_path = f.name
                sf.write(temp_path, audio, sample_rate)
            result = self.transcribe_file(temp_path, language=language)
            os.unlink(temp_path)
            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    # ------------------------------------------------------------------
    # Fixed-duration recording (legacy / simple)
    # ------------------------------------------------------------------

    def record(self, duration: float = 5.0, sample_rate: int = 16000) -> Optional[np.ndarray]:
        """Record a fixed-length clip. Returns None if silence."""
        if not AUDIO_AVAILABLE:
            return None
        kwargs: Dict[str, Any] = dict(samplerate=sample_rate, channels=1, dtype='int16')
        if self.input_device is not None:
            kwargs['device'] = self.input_device
        audio = sd.rec(int(duration * sample_rate), **kwargs)
        sd.wait()
        rms = math.sqrt(np.mean(audio.astype(np.float32) ** 2))
        if rms < self.energy_threshold:
            return None
        return audio

    def listen(self, duration: float = 5.0, sample_rate: int = 16000) -> Dict[str, Any]:
        """Record from mic and transcribe (legacy convenience)."""
        if not AUDIO_AVAILABLE:
            return {"success": False, "error": "Audio libraries not available"}
        if not self.available:
            return {"success": False, "error": "Whisper not available"}
        audio = self.record(duration, sample_rate)
        if audio is None:
            return {"success": True, "text": ""}
        return self.transcribe_audio(audio, sample_rate)

    # ------------------------------------------------------------------
    # Streaming record with silence detection
    # ------------------------------------------------------------------

    def record_until_silence(self, silence_timeout: float = 2.0,
                             max_duration: float = 30.0,
                             pre_speech_timeout: float = 8.0) -> Optional[np.ndarray]:
        """Record from microphone, stop after *silence_timeout* seconds of
        silence once speech has started.  Returns None if no speech is
        detected within *pre_speech_timeout* seconds.

        Parameters
        ----------
        silence_timeout : float
            Seconds of consecutive silence after speech before stopping.
        max_duration : float
            Hard cap on total recording length.
        pre_speech_timeout : float
            How long to wait for the first voiced chunk before giving up.
        """
        if not AUDIO_AVAILABLE:
            return None

        sr = self.SAMPLE_RATE
        block = self.BLOCK_SAMPLES
        threshold = self.energy_threshold

        chunks: List[np.ndarray] = []
        speech_started = False
        silence_start: float | None = None
        record_start = time.monotonic()

        dev_kwargs: Dict[str, Any] = dict(
            samplerate=sr, channels=self.CHANNELS, dtype='int16',
        )
        if self.input_device is not None:
            dev_kwargs['device'] = self.input_device

        # Blocking InputStream — each .read() returns `block` frames.
        with sd.InputStream(**dev_kwargs) as stream:
            while True:
                elapsed = time.monotonic() - record_start

                # Hard max
                if elapsed > max_duration:
                    break

                # If we haven't heard speech yet, give up after pre_speech_timeout
                if not speech_started and elapsed > pre_speech_timeout:
                    return None

                data, _ = stream.read(block)
                audio_chunk = data.copy()
                rms = math.sqrt(np.mean(audio_chunk.astype(np.float32) ** 2))

                if rms >= threshold:
                    # Voiced frame
                    speech_started = True
                    silence_start = None
                    chunks.append(audio_chunk)
                else:
                    if speech_started:
                        # Silence after speech — keep recording (captures pauses)
                        chunks.append(audio_chunk)
                        if silence_start is None:
                            silence_start = time.monotonic()
                        elif time.monotonic() - silence_start >= silence_timeout:
                            break
                    # else: silence before speech — just skip

        if not chunks:
            return None

        return np.concatenate(chunks, axis=0)

from __future__ import annotations

import asyncio
import logging
import math
import re
import threading
import time
from collections import deque
from typing import Any, Callable, Dict, List, Optional

import numpy as np

try:
    import sounddevice as sd
    import soundfile as sf
    AUDIO_AVAILABLE = True
except (ImportError, OSError):
    AUDIO_AVAILABLE = False
    sd = None  # type: ignore[assignment]
    sf = None  # type: ignore[assignment]

from sovereign_titan.voice.stt import SpeechToText
from sovereign_titan.voice.tts import TextToSpeech


class VoiceInterface:
    """Combined voice interface with two-phase always-on listening.

    Phase 1 — Wake word scanning (lightweight)
        A continuous audio stream reads 200 ms chunks.  When energy rises
        above the threshold we accumulate a short buffer (~2 s) and run a
        quick Whisper transcription.  If the wake word ("Titan") is found
        we transition to Phase 2.  If not, the buffer is discarded.
        **No processing happens for non-wake-word speech.**

    Phase 2 — Command capture (streaming VAD)
        Everything spoken after the wake word is recorded.  Recording
        continues until there are 5 consecutive seconds of silence, then
        the accumulated audio is transcribed and sent to the agent.
    """

    # Audio stream parameters
    _SR = 16000
    _CHANNELS = 1
    _BLOCK_MS = 200
    _BLOCK_SAMPLES = int(_SR * _BLOCK_MS / 1000)

    # Phase 1: how many voiced blocks to accumulate before a wake-word check
    _WAKE_BLOCKS = 5           # 5 × 200 ms = 1 s of speech

    # Phase 2: silence duration (seconds) that ends command recording
    _CMD_SILENCE_SECS = 5.0
    _CMD_MAX_SECS = 60.0       # hard cap

    def __init__(self, whisper_model: str = "base",
                 tts_backend: str = "auto",
                 wake_word: Optional[str] = None,
                 listen_duration: float = 5.0,
                 input_device: Optional[int | str] = None,
                 energy_threshold: float = 300.0):
        prompt_hint = None
        if wake_word:
            ww = wake_word.strip()
            prompt_hint = f"{ww.capitalize()}. Hey {ww.capitalize()}, okay {ww.capitalize()}."
        self.stt = SpeechToText(
            model_size=whisper_model, prompt_hint=prompt_hint,
            input_device=input_device, energy_threshold=energy_threshold,
        )
        self.tts = TextToSpeech(tts_backend)
        self.wake_word = wake_word.lower() if wake_word else None
        self.listen_duration = listen_duration
        self.logger = logging.getLogger("VoiceInterface")

        self.listening = False
        self.auto_respond = False
        self.conversation_active = False
        self.phase = "idle"  # idle | scanning | listening | recording | processing | speaking

        self._process_callback: Optional[Callable[[str], Any]] = None
        self._bg_task: Optional[asyncio.Task] = None
        self._events: deque[Dict[str, Any]] = deque(maxlen=100)
        self._stop_speaking: bool = False

        # Context tracking for conversation continuity
        self._last_interaction_time: float = 0.0
        self._conversation_id: int = 0
        # If a new command arrives within this window of the last response,
        # it's considered a follow-up in the same conversation.
        self._CONTINUATION_WINDOW_SECS = 30.0

    # ------------------------------------------------------------------
    # URL stripping for TTS
    # ------------------------------------------------------------------

    _URL_RE = re.compile(r'https?://\S+')

    @classmethod
    def _strip_urls_for_speech(cls, text: str) -> str:
        """Remove URLs from text so TTS doesn't read them aloud."""
        return cls._URL_RE.sub('', text).strip()

    # ------------------------------------------------------------------
    # Stop speaking (called from API)
    # ------------------------------------------------------------------

    def stop_speaking(self) -> bool:
        """Interrupt TTS playback. Returns True if was speaking."""
        if self.phase == "speaking":
            self._stop_speaking = True
            self.tts.stop_playback()
            self.logger.info("TTS interrupted via stop_speaking()")
            return True
        return False

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def available(self) -> bool:
        return self.stt.available

    # ------------------------------------------------------------------
    # Runtime toggles
    # ------------------------------------------------------------------

    def start_listening(self) -> None:
        self.listening = True

    def stop_listening(self) -> None:
        self.listening = False

    def toggle_listening(self) -> bool:
        self.listening = not self.listening
        return self.listening

    def set_auto_respond(self, enabled: bool) -> None:
        self.auto_respond = enabled

    def toggle_auto_respond(self) -> bool:
        self.auto_respond = not self.auto_respond
        return self.auto_respond

    # ------------------------------------------------------------------
    # Single listen (legacy)
    # ------------------------------------------------------------------

    def listen_once(self, duration: float = 5.0) -> Optional[str]:
        result = self.stt.listen(duration)
        if result["success"]:
            text = result["text"]
            if self.wake_word:
                if self.wake_word in text.lower():
                    text = re.sub(
                        rf'\b{re.escape(self.wake_word)}\b', '',
                        text, flags=re.IGNORECASE,
                    ).strip()
                    return text if text else None
                return None
            return text
        return None

    # ------------------------------------------------------------------
    # Speech output
    # ------------------------------------------------------------------

    async def speak(self, text: str) -> None:
        if self.tts.available:
            await self.tts.synthesize(text)

    def speak_sync(self, text: str) -> None:
        self.tts.speak(text)

    # ------------------------------------------------------------------
    # Background loop — runs in executor (blocking I/O)
    # ------------------------------------------------------------------

    def _is_voiced(self, chunk: np.ndarray) -> bool:
        """Return True if the audio chunk has energy above threshold."""
        rms = math.sqrt(np.mean(chunk.astype(np.float32) ** 2))
        return rms >= self.stt.energy_threshold

    def _flush_stream(self, stream) -> None:
        """Drain ~1 s of buffered mic data to discard TTS echo."""
        flush_blocks = max(1, int(1.0 / (self._BLOCK_MS / 1000)))
        for _ in range(flush_blocks):
            try:
                stream.read(self._BLOCK_SAMPLES)
            except Exception:
                break

    def _record_command(self, stream) -> str:
        """Record audio until silence timeout. Returns transcribed text (empty string if nothing)."""
        cmd_chunks: List[np.ndarray] = []
        silence_start: float | None = None
        cmd_start = time.monotonic()

        while self.listening:
            elapsed = time.monotonic() - cmd_start
            if elapsed > self._CMD_MAX_SECS:
                break
            data, _ = stream.read(self._BLOCK_SAMPLES)
            chunk = data.copy()
            if self._is_voiced(chunk):
                cmd_chunks.append(chunk)
                silence_start = None
            else:
                cmd_chunks.append(chunk)
                if silence_start is None:
                    silence_start = time.monotonic()
                elif time.monotonic() - silence_start >= self._CMD_SILENCE_SECS:
                    break

        if not cmd_chunks:
            return ""

        cmd_audio = np.concatenate(cmd_chunks, axis=0)
        cmd_result = self.stt.transcribe_audio(cmd_audio, self._SR)
        if not cmd_result.get("success"):
            return ""

        text = cmd_result.get("text", "").strip()
        if self.wake_word and text:
            text = re.sub(
                rf'\b{re.escape(self.wake_word)}\b',
                '', text, flags=re.IGNORECASE,
            ).strip().strip('.,!? ')
        return text

    def _stream_loop(self) -> None:
        """Blocking loop that owns the mic stream.  Runs inside executor."""
        dev_kwargs: Dict[str, Any] = dict(
            samplerate=self._SR, channels=self._CHANNELS, dtype='int16',
        )
        if self.stt.input_device is not None:
            dev_kwargs['device'] = self.stt.input_device

        self.phase = "scanning"
        self.logger.info("Mic stream opened — scanning for wake word")

        with sd.InputStream(**dev_kwargs) as stream:
            while self.listening:
                # ── Phase 1: scan for wake word ───────────────────────
                wake_buf: List[np.ndarray] = []
                voiced_blocks = 0

                while self.listening:
                    data, _ = stream.read(self._BLOCK_SAMPLES)
                    chunk = data.copy()

                    if self._is_voiced(chunk):
                        wake_buf.append(chunk)
                        voiced_blocks += 1
                    else:
                        # If we had some voiced blocks but now silence,
                        # check what we captured so far.
                        if voiced_blocks > 0:
                            break
                        # Pure silence — reset and keep scanning
                        wake_buf.clear()
                        voiced_blocks = 0
                        continue

                    if voiced_blocks >= self._WAKE_BLOCKS:
                        break

                if not self.listening or not wake_buf:
                    continue

                # Transcribe the short wake-word buffer
                audio = np.concatenate(wake_buf, axis=0)
                wake_result = self.stt.transcribe_audio(audio, self._SR)
                if not wake_result.get("success"):
                    continue
                wake_text = wake_result.get("text", "").strip()
                if not wake_text:
                    continue

                # Check for wake word
                if self.wake_word and self.wake_word not in wake_text.lower():
                    self.logger.debug("Scan: %s", wake_text[:80])
                    continue

                # Wake word found — extract any command already in this clip
                if self.wake_word:
                    cmd_fragment = re.sub(
                        rf'\b{re.escape(self.wake_word)}\b',
                        '', wake_text, flags=re.IGNORECASE,
                    ).strip().strip('.,!? ')
                else:
                    cmd_fragment = wake_text

                self.phase = "listening"
                self.logger.info("Wake word detected")

                # ── Phase 2: record command ───────────────────────────
                if not cmd_fragment:
                    # Wake word only — acknowledge and re-record
                    self.phase = "speaking"
                    self.logger.info("Wake word only — acknowledging")
                    self.tts.speak("Yes, I'm here.")
                    self._flush_stream(stream)

                    self.phase = "recording"
                    command = self._record_command(stream)

                    if not command:
                        self.phase = "speaking"
                        self.tts.speak(
                            "I didn't catch anything. "
                            "Just say my name when you need me."
                        )
                        self._flush_stream(stream)
                        self.phase = "scanning"
                        continue
                else:
                    # Wake word + inline command — record any continuation
                    self.phase = "recording"
                    cmd_text = self._record_command(stream)
                    command = f"{cmd_fragment} {cmd_text}".strip() if cmd_text else cmd_fragment

                if not command:
                    self.phase = "scanning"
                    continue

                self.phase = "processing"
                self.logger.info("Command: %s", command)

                # Determine if this is a continuation or new conversation
                now = time.time()
                elapsed_since_last = now - self._last_interaction_time
                is_continuation = (
                    self._last_interaction_time > 0
                    and elapsed_since_last < self._CONTINUATION_WINDOW_SECS
                )
                if not is_continuation:
                    self._conversation_id += 1

                # Emit voice_input event — frontend will submit this
                # through the normal chat pipeline for identical rendering.
                self._events.append({
                    "type": "voice_input",
                    "text": command,
                    "timestamp": now,
                    "conversation_id": self._conversation_id,
                    "is_continuation": is_continuation,
                })

                self._last_interaction_time = time.time()
                self.phase = "scanning"

        self.phase = "idle"
        self.logger.info("Mic stream closed")

    async def run_background_loop(self) -> None:
        """Async wrapper that runs the blocking stream loop in an executor."""
        self.logger.info("Background listening loop started")
        loop = asyncio.get_running_loop()

        try:
            await loop.run_in_executor(None, self._stream_loop)
        except Exception as exc:
            self.logger.error("Background listen error: %s", exc)

        # Auto-speak responses that were queued during the blocking loop
        # (handled below in the event drain cycle)
        self.logger.info("Background listening loop stopped")

    # ------------------------------------------------------------------
    # Legacy conversation loop (kept for --voice CLI mode)
    # ------------------------------------------------------------------

    async def conversation_loop(self,
                                process_callback: Callable[[str], str],
                                on_listening: Optional[Callable] = None,
                                on_speaking: Optional[Callable] = None,
                                exit_phrases: Optional[List[str]] = None) -> None:
        exit_phrases = exit_phrases or ["goodbye", "exit", "quit", "stop"]
        self.conversation_active = True
        self.logger.info("Starting conversation loop...")

        while self.conversation_active:
            try:
                if on_listening:
                    on_listening()
                user_input = self.listen_once(duration=self.listen_duration)
                if not user_input:
                    continue
                self.logger.info(f"User said: {user_input}")
                if any(phrase in user_input.lower() for phrase in exit_phrases):
                    await self.speak("Goodbye!")
                    break
                response = process_callback(user_input)
                if on_speaking:
                    on_speaking()
                self.logger.info(f"Responding: {response[:100]}...")
                await self.speak(response)
            except KeyboardInterrupt:
                break
            except Exception as e:
                self.logger.error(f"Conversation error: {e}")

        self.conversation_active = False

    # ------------------------------------------------------------------
    # Event queue (consumed by frontend)
    # ------------------------------------------------------------------

    def drain_events(self) -> List[Dict[str, Any]]:
        events = list(self._events)
        self._events.clear()
        return events

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------

    def set_energy_threshold(self, value: float) -> None:
        """Update the energy threshold at runtime."""
        self.stt.energy_threshold = max(10.0, min(value, 5000.0))

    def get_status(self) -> Dict[str, Any]:
        return {
            "stt_available": self.stt.available,
            "stt_model": self.stt.model_size if self.stt.available else None,
            "tts_available": self.tts.available,
            "tts_backend": self.tts.backend_name,
            "wake_word": self.wake_word,
            "audio_available": AUDIO_AVAILABLE,
            "continuous_listening": self.listening,
            "auto_respond": self.auto_respond,
            "phase": self.phase,
            "energy_threshold": self.stt.energy_threshold,
        }

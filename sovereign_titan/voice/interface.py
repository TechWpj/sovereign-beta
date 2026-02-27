from __future__ import annotations

import asyncio
import logging
import re
from typing import Any, Callable, Dict, List, Optional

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
    """
    Combined voice interface for conversational AI.

    Features:
    - Wake word detection (optional)
    - Continuous listening mode with runtime toggle
    - Auto voice respond (TTS auto-speaks agent replies)
    - Voice activity detection
    - Conversation history
    """

    def __init__(self, whisper_model: str = "base",
                 tts_backend: str = "auto",
                 wake_word: Optional[str] = None,
                 listen_duration: float = 5.0):
        self.stt = SpeechToText(model_size=whisper_model)
        self.tts = TextToSpeech(tts_backend)
        self.wake_word = wake_word.lower() if wake_word else None
        self.listen_duration = listen_duration
        self.logger = logging.getLogger("VoiceInterface")

        self.listening = False
        self.auto_respond = False
        self.conversation_active = False

        # Callback set by server/CLI — receives user text, returns response str
        self._process_callback: Optional[Callable[[str], Any]] = None
        # Track background loop task so we don't spawn duplicates
        self._bg_task: Optional[asyncio.Task] = None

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
        """Enable continuous listening."""
        self.listening = True

    def stop_listening(self) -> None:
        """Disable continuous listening."""
        self.listening = False

    def toggle_listening(self) -> bool:
        """Flip continuous listening and return new state."""
        self.listening = not self.listening
        return self.listening

    def set_auto_respond(self, enabled: bool) -> None:
        """Set auto voice respond on/off."""
        self.auto_respond = enabled

    def toggle_auto_respond(self) -> bool:
        """Flip auto respond and return new state."""
        self.auto_respond = not self.auto_respond
        return self.auto_respond

    # ------------------------------------------------------------------
    # Single listen
    # ------------------------------------------------------------------

    def listen_once(self, duration: float = 5.0) -> Optional[str]:
        """Listen for a single utterance."""
        result = self.stt.listen(duration)

        if result["success"]:
            text = result["text"]

            # Check for wake word if configured
            if self.wake_word:
                if self.wake_word in text.lower():
                    # Remove wake word from text
                    text = re.sub(
                        rf'\b{re.escape(self.wake_word)}\b',
                        '',
                        text,
                        flags=re.IGNORECASE
                    ).strip()
                    return text if text else None
                return None

            return text

        return None

    # ------------------------------------------------------------------
    # Speech output
    # ------------------------------------------------------------------

    async def speak(self, text: str) -> None:
        """Speak a response."""
        if self.tts.available:
            await self.tts.synthesize(text)

    def speak_sync(self, text: str) -> None:
        """Synchronous speak."""
        self.tts.speak(text)

    # ------------------------------------------------------------------
    # Background continuous-listening loop
    # ------------------------------------------------------------------

    async def run_background_loop(self) -> None:
        """Run continuously while self.listening is True.

        1. Record audio via self.stt.listen()
        2. If text detected and wake_word matches, call _process_callback
        3. If auto_respond and callback returns a response, speak it
        4. Short sleep between iterations
        """
        self.logger.info("Background listening loop started")
        while self.listening:
            try:
                # Record + transcribe (blocking I/O — run in executor)
                loop = asyncio.get_running_loop()
                result = await loop.run_in_executor(
                    None, self.stt.listen, self.listen_duration,
                )

                if not result.get("success") or not result.get("text", "").strip():
                    await asyncio.sleep(0.3)
                    continue

                text = result["text"].strip()

                # Wake word filtering
                if self.wake_word:
                    if self.wake_word not in text.lower():
                        await asyncio.sleep(0.3)
                        continue
                    text = re.sub(
                        rf'\b{re.escape(self.wake_word)}\b',
                        '', text, flags=re.IGNORECASE,
                    ).strip()
                    if not text:
                        await asyncio.sleep(0.3)
                        continue

                self.logger.info("Heard: %s", text)

                # Process through callback
                if self._process_callback:
                    response = self._process_callback(text)
                    # Callback may be sync or async
                    if asyncio.iscoroutine(response):
                        response = await response

                    if self.auto_respond and response and self.tts.available:
                        resp_str = str(response)
                        try:
                            await self.speak(resp_str)
                        except Exception as tts_err:
                            self.logger.warning("TTS error: %s", tts_err)

            except Exception as exc:
                self.logger.error("Background listen error: %s", exc)

            await asyncio.sleep(0.3)

        self.logger.info("Background listening loop stopped")

    # ------------------------------------------------------------------
    # Legacy conversation loop (kept for --voice CLI mode)
    # ------------------------------------------------------------------

    async def conversation_loop(self,
                                process_callback: Callable[[str], str],
                                on_listening: Optional[Callable] = None,
                                on_speaking: Optional[Callable] = None,
                                exit_phrases: Optional[List[str]] = None) -> None:
        """
        Run a continuous conversation loop.

        Args:
            process_callback: Function to process user input and return response
            on_listening: Called when starting to listen
            on_speaking: Called when starting to speak
            exit_phrases: Phrases that end the conversation
        """
        exit_phrases = exit_phrases or ["goodbye", "exit", "quit", "stop"]
        self.conversation_active = True

        self.logger.info("Starting conversation loop...")

        while self.conversation_active:
            try:
                if on_listening:
                    on_listening()

                # Listen for input
                user_input = self.listen_once(duration=self.listen_duration)

                if not user_input:
                    continue

                self.logger.info(f"User said: {user_input}")

                # Check for exit
                if any(phrase in user_input.lower() for phrase in exit_phrases):
                    await self.speak("Goodbye!")
                    break

                # Process and respond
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
    # Status
    # ------------------------------------------------------------------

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
        }

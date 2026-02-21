from __future__ import annotations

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
    - Continuous listening mode
    - Voice activity detection
    - Conversation history
    """

    def __init__(self, whisper_model: str = "base",
                 tts_backend: str = "auto",
                 wake_word: Optional[str] = None):
        self.stt = SpeechToText(whisper_model)
        self.tts = TextToSpeech(tts_backend)
        self.wake_word = wake_word.lower() if wake_word else None
        self.logger = logging.getLogger("VoiceInterface")

        self.listening = False
        self.conversation_active = False

    @property
    def available(self) -> bool:
        return self.stt.available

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

    async def speak(self, text: str) -> None:
        """Speak a response."""
        if self.tts.available:
            await self.tts.synthesize(text)

    def speak_sync(self, text: str) -> None:
        """Synchronous speak."""
        self.tts.speak(text)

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
                user_input = self.listen_once(duration=5.0)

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

    def get_status(self) -> Dict[str, Any]:
        return {
            "stt_available": self.stt.available,
            "stt_model": self.stt.model_size if self.stt.available else None,
            "tts_available": self.tts.available,
            "tts_backend": self.tts.backend_name,
            "wake_word": self.wake_word,
            "audio_available": AUDIO_AVAILABLE
        }

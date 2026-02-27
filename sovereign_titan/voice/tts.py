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
        self.speaking: bool = False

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

    def stop_playback(self) -> None:
        """Interrupt any in-progress audio playback."""
        if AUDIO_AVAILABLE:
            sd.stop()
        self.speaking = False

    def _run_async(self, coro):
        """Run an async coroutine safely, whether or not a loop is running."""
        import asyncio
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            # We're inside an executor thread — create a fresh loop for this thread
            new_loop = asyncio.new_event_loop()
            try:
                return new_loop.run_until_complete(coro)
            finally:
                new_loop.close()
        else:
            return asyncio.run(coro)

    def speak(self, text: str) -> Dict[str, Any]:
        """Synthesize and play audio immediately.  Interruptible via stop_playback().

        Uses a subprocess for playback to avoid PortAudio conflicts with
        the mic InputStream that runs in the voice interface.
        """
        try:
            result = self._run_async(self.synthesize(text))

            if result["success"] and "audio_path" in result:
                self.speaking = True
                try:
                    self._play_file(result["audio_path"])
                finally:
                    self.speaking = False
                    if result["audio_path"].startswith(tempfile.gettempdir()):
                        try:
                            os.unlink(result["audio_path"])
                        except OSError:
                            pass
                return {"success": True}

            return result
        except Exception as e:
            self.speaking = False
            return {"success": False, "error": str(e)}

    def _play_file(self, path: str) -> None:
        """Play an audio file using a subprocess (avoids PortAudio conflicts)."""
        import subprocess
        import sys

        ext = os.path.splitext(path)[1].lower()

        if sys.platform == "win32":
            # Use PowerShell's MediaPlayer — works for mp3 and wav
            # Plays synchronously and can be killed via stop_playback()
            ps_script = (
                f'Add-Type -AssemblyName PresentationCore;'
                f'$p = New-Object System.Windows.Media.MediaPlayer;'
                f'$p.Open([Uri]"{path}");'
                f'$p.Play();'
                f'Start-Sleep -Milliseconds 500;'
                f'while($p.Position -lt $p.NaturalDuration.TimeSpan) {{ Start-Sleep -Milliseconds 200 }};'
                f'$p.Close()'
            )
            self._playback_proc = subprocess.Popen(
                ["powershell", "-NoProfile", "-Command", ps_script],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            self._playback_proc.wait()
            self._playback_proc = None
        elif AUDIO_AVAILABLE:
            # Fallback: use sounddevice on non-Windows
            data, sample_rate = sf.read(path)
            sd.play(data, sample_rate)
            sd.wait()

    def stop_playback(self) -> None:
        """Interrupt any in-progress audio playback."""
        proc = getattr(self, '_playback_proc', None)
        if proc and proc.poll() is None:
            proc.kill()
            self._playback_proc = None
        elif AUDIO_AVAILABLE:
            sd.stop()
        self.speaking = False

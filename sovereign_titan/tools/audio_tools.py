"""Audio control tool — volume, TTS, STT, playback, device management."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import subprocess
import tempfile
import time
import wave
from typing import Any, Dict, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult


class AudioControlTool(BaseTool):
    """Control audio: volume, mute, speak (TTS), listen (STT), play files, manage devices."""

    name = "audio_control"
    description = (
        "Control system audio: adjust volume, mute/unmute, speak text aloud through "
        "speakers (TTS), record from microphone and transcribe speech (STT), play audio "
        "files, and list or switch audio devices."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": (
                "Action to perform: 'get_volume', 'set_volume', 'mute', 'unmute', "
                "'speak', 'listen', 'play', 'list_devices', 'set_default'"
            ),
            "required": True,
        },
        "value": {
            "type": "string",
            "description": (
                "Value for the action: volume level 0-100 (set_volume), text to speak "
                "(speak), audio file path (play), device name (set_default), "
                "recording duration in seconds (listen, default 5)"
            ),
            "required": False,
        },
    }

    def __init__(self):
        super().__init__()
        self._pycaw_available = False
        self._sd_available = False
        self._tts_engine = None
        try:
            from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
            from comtypes import CLSCTX_ALL
            self._pycaw_available = True
        except ImportError:
            pass
        try:
            import sounddevice
            self._sd_available = True
        except (ImportError, OSError):
            pass

    @staticmethod
    def _ensure_com_initialized():
        """Ensure COM is initialized on the current thread (required by pycaw)."""
        try:
            import comtypes
            comtypes.CoInitialize()
        except OSError:
            # Already initialized — that's fine
            pass
        except ImportError:
            pass

    def _get_volume_interface(self):
        """Get the Windows audio endpoint volume interface via pycaw."""
        self._ensure_com_initialized()
        from pycaw.pycaw import AudioUtilities
        speakers = AudioUtilities.GetSpeakers()
        # pycaw >=20230407 wraps in AudioDevice with .EndpointVolume
        if hasattr(speakers, 'EndpointVolume'):
            return speakers.EndpointVolume
        # Older pycaw: raw COM activation
        from pycaw.pycaw import IAudioEndpointVolume
        from comtypes import CLSCTX_ALL
        interface = speakers.Activate(IAudioEndpointVolume._iid_, CLSCTX_ALL, None)
        return interface.QueryInterface(IAudioEndpointVolume)

    def execute(self, action: str, value: str = "") -> ToolResult:
        action = action.lower().strip()

        try:
            if action == "get_volume":
                return self._get_volume()
            elif action == "set_volume":
                return self._set_volume(value)
            elif action == "mute":
                return self._set_mute(True)
            elif action == "unmute":
                return self._set_mute(False)
            elif action == "speak":
                return self._speak(value)
            elif action == "listen":
                return self._listen(value)
            elif action == "play":
                return self._play_audio(value)
            elif action == "list_devices":
                return self._list_devices()
            elif action == "set_default":
                return self._set_default_device(value)
            else:
                return ToolResult(
                    False, None,
                    f"Unknown action: {action}. "
                    "Use: get_volume, set_volume, mute, unmute, speak, listen, play, list_devices, set_default"
                )
        except Exception as exc:
            return ToolResult(False, None, f"Audio control error: {exc}")

    def _get_volume(self) -> ToolResult:
        if self._pycaw_available:
            vol = self._get_volume_interface()
            level = round(vol.GetMasterVolumeLevelScalar() * 100)
            muted = bool(vol.GetMute())
            return ToolResult(True, {"volume": level, "muted": muted})

        # Fallback: PowerShell
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "(Get-AudioDevice -PlaybackVolume).ToString()"],
                capture_output=True, text=True, timeout=5,
            )
            if r.stdout.strip():
                return ToolResult(True, {"volume": r.stdout.strip(), "source": "powershell"})
        except Exception:
            pass
        return ToolResult(False, None, "Cannot read volume (pycaw and AudioDeviceCmdlets unavailable)")

    def _set_volume(self, value: str) -> ToolResult:
        try:
            level = int(value)
            level = max(0, min(100, level))
        except (ValueError, TypeError):
            return ToolResult(False, None, f"Invalid volume level: {value}. Use 0-100.")

        if self._pycaw_available:
            vol = self._get_volume_interface()
            vol.SetMasterVolumeLevelScalar(level / 100.0, None)
            # Unmute if setting volume
            if level > 0:
                vol.SetMute(0, None)
            return ToolResult(True, f"Volume set to {level}%")

        # Fallback: nircmd or PowerShell key simulation
        try:
            # Map 0-100 to 0-65535 for nircmd
            nircmd_vol = int(level / 100 * 65535)
            subprocess.run(["nircmd", "setsysvolume", str(nircmd_vol)],
                           capture_output=True, timeout=5)
            return ToolResult(True, f"Volume set to {level}%")
        except FileNotFoundError:
            pass

        return ToolResult(False, None, "Cannot set volume (install pycaw or nircmd)")

    def _set_mute(self, mute: bool) -> ToolResult:
        if self._pycaw_available:
            vol = self._get_volume_interface()
            vol.SetMute(1 if mute else 0, None)
            return ToolResult(True, f"Audio {'muted' if mute else 'unmuted'}")

        # Fallback: toggle via key simulation
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "(New-Object -ComObject WScript.Shell).SendKeys([char]173)"],
                capture_output=True, timeout=5,
            )
            return ToolResult(True, f"Audio mute toggled")
        except Exception as exc:
            return ToolResult(False, None, f"Mute failed: {exc}")

    def _speak(self, text: str) -> ToolResult:
        if not text:
            return ToolResult(False, None, "No text provided to speak")

        # Try edge-tts first (best quality)
        try:
            import edge_tts
            audio_path = tempfile.mktemp(suffix=".mp3", prefix="titan_tts_")

            async def _do_tts():
                communicate = edge_tts.Communicate(text, "en-US-GuyNeural")
                await communicate.save(audio_path)

            asyncio.run(_do_tts())

            # Play the audio
            if self._sd_available:
                import sounddevice as sd
                import soundfile as sf
                data, sr = sf.read(audio_path)
                sd.play(data, sr)
                sd.wait()
                os.unlink(audio_path)
                return ToolResult(True, f"Spoke: {text[:100]}{'...' if len(text)>100 else ''}")
            else:
                return ToolResult(True, {"message": "TTS generated", "audio_path": audio_path})
        except ImportError:
            pass
        except Exception as exc:
            self.logger.debug("edge-tts failed: %s", exc)

        # Fallback: pyttsx3 (already installed, robotic but works)
        try:
            import pyttsx3
            engine = pyttsx3.init()
            engine.say(text)
            engine.runAndWait()
            return ToolResult(True, f"Spoke: {text[:100]}{'...' if len(text)>100 else ''}")
        except Exception as exc:
            self.logger.debug("pyttsx3 failed: %s", exc)

        # Last resort: PowerShell SAPI
        try:
            escaped = text.replace("'", "''")
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 f"Add-Type -AssemblyName System.Speech; "
                 f"$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
                 f"$s.Speak('{escaped}')"],
                capture_output=True, timeout=30,
            )
            return ToolResult(True, f"Spoke: {text[:100]}{'...' if len(text)>100 else ''}")
        except Exception as exc:
            return ToolResult(False, None, f"All TTS backends failed: {exc}")

    def _listen(self, value: str = "") -> ToolResult:
        try:
            duration = float(value) if value else 5.0
        except ValueError:
            duration = 5.0
        duration = max(1.0, min(30.0, duration))

        if not self._sd_available:
            return ToolResult(False, None, "sounddevice not available. Install: pip install sounddevice")

        import sounddevice as sd
        import numpy as np

        sample_rate = 16000
        self.logger.info("Recording for %.1f seconds...", duration)

        try:
            audio = sd.rec(int(duration * sample_rate), samplerate=sample_rate,
                           channels=1, dtype='int16')
            sd.wait()
        except Exception as exc:
            return ToolResult(False, None, f"Microphone recording failed: {exc}")

        # Save to temp WAV
        wav_path = tempfile.mktemp(suffix=".wav", prefix="titan_listen_")
        try:
            with wave.open(wav_path, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(sample_rate)
                wf.writeframes(audio.tobytes())
        except Exception as exc:
            return ToolResult(False, None, f"Failed to save audio: {exc}")

        # Transcribe with SpeechRecognition
        try:
            import speech_recognition as sr
            recognizer = sr.Recognizer()
            with sr.AudioFile(wav_path) as source:
                audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data)
            os.unlink(wav_path)
            return ToolResult(True, {"transcription": text, "duration": duration})
        except ImportError:
            pass
        except Exception as exc:
            self.logger.debug("SpeechRecognition failed: %s", exc)

        # Try whisper if available
        try:
            import whisper
            model = whisper.load_model("base")
            result = model.transcribe(wav_path)
            os.unlink(wav_path)
            return ToolResult(True, {"transcription": result["text"].strip(), "duration": duration})
        except ImportError:
            pass
        except Exception as exc:
            self.logger.debug("Whisper failed: %s", exc)

        os.unlink(wav_path)
        return ToolResult(False, None, "No STT backend available (install SpeechRecognition or openai-whisper)")

    def _play_audio(self, path: str) -> ToolResult:
        if not path:
            return ToolResult(False, None, "No audio file path provided")

        if not os.path.exists(path):
            return ToolResult(False, None, f"File not found: {path}")

        if self._sd_available:
            try:
                import sounddevice as sd
                import soundfile as sf
                data, sr = sf.read(path)
                sd.play(data, sr)
                sd.wait()
                return ToolResult(True, f"Played: {path}")
            except Exception as exc:
                return ToolResult(False, None, f"Playback failed: {exc}")

        # Fallback: use PowerShell
        try:
            safe_path = path.replace("`", "``").replace("$", "`$").replace('"', '`"')
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 f'(New-Object System.Media.SoundPlayer "{safe_path}").PlaySync()'],
                capture_output=True, timeout=60,
            )
            return ToolResult(True, f"Played: {path}")
        except Exception as exc:
            return ToolResult(False, None, f"Playback failed: {exc}")

    def _list_devices(self) -> ToolResult:
        if self._pycaw_available:
            try:
                self._ensure_com_initialized()
                from pycaw.pycaw import AudioUtilities
                sessions = AudioUtilities.GetAllSessions()
                playback = []
                for s in sessions:
                    if s.Process:
                        playback.append({
                            "name": s.Process.name(),
                            "pid": s.Process.pid,
                        })

                # Also get device names via PowerShell
                r = subprocess.run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                     "Get-CimInstance Win32_SoundDevice | Select-Object Name, Status | "
                     "ConvertTo-Json -Compress"],
                    capture_output=True, text=True, timeout=10,
                )
                devices = []
                if r.stdout.strip():
                    data = json.loads(r.stdout.strip())
                    if isinstance(data, dict):
                        data = [data]
                    devices = [{"name": d.get("Name", "?"), "status": d.get("Status", "?")} for d in data]

                return ToolResult(True, {
                    "audio_devices": devices,
                    "active_audio_sessions": playback,
                })
            except Exception as exc:
                return ToolResult(False, None, f"Failed to list devices: {exc}")

        # Fallback
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-NonInteractive", "-Command",
                 "Get-CimInstance Win32_SoundDevice | Select-Object Name, Manufacturer, Status | "
                 "ConvertTo-Json -Compress"],
                capture_output=True, text=True, timeout=10,
            )
            if r.stdout.strip():
                return ToolResult(True, json.loads(r.stdout.strip()))
        except Exception:
            pass
        return ToolResult(False, None, "Cannot list audio devices")

    def _set_default_device(self, device_name: str) -> ToolResult:
        if not device_name:
            return ToolResult(False, None, "No device name provided")

        # Try AudioDeviceCmdlets module
        try:
            r = subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 f'Get-AudioDevice -List | Where-Object {{ $_.Name -match "{device_name}" }} | '
                 f'Set-AudioDevice -ID $_.ID'],
                capture_output=True, text=True, timeout=10,
            )
            if r.returncode == 0:
                return ToolResult(True, f"Default audio device set to: {device_name}")
        except Exception:
            pass

        return ToolResult(
            False, None,
            f"Cannot set default device. Install AudioDeviceCmdlets: "
            f"Install-Module AudioDeviceCmdlets -Force"
        )

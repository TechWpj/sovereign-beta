"""Tests for Voice Upgrade — continuous listening + auto voice respond."""
from __future__ import annotations

import asyncio
from unittest.mock import MagicMock, patch

import pytest


# ---------------------------------------------------------------------------
# Helpers: mock out heavy audio deps so tests run without a mic
# ---------------------------------------------------------------------------

@pytest.fixture(autouse=True)
def _mock_audio(monkeypatch):
    """Prevent real Whisper / sounddevice from loading during tests."""
    fake_stt = MagicMock()
    fake_stt.available = True
    fake_stt.model_size = "base"

    fake_tts = MagicMock()
    fake_tts.available = True
    fake_tts.backend_name = "mock"
    fake_tts.speak = MagicMock()
    async def _noop():
        pass
    fake_tts.synthesize = MagicMock(return_value=_noop())

    monkeypatch.setattr(
        "sovereign_titan.voice.interface.SpeechToText",
        lambda *a, **kw: fake_stt,
    )
    monkeypatch.setattr(
        "sovereign_titan.voice.interface.TextToSpeech",
        lambda *a, **kw: fake_tts,
    )


def _make_voice(**kwargs):
    from sovereign_titan.voice.interface import VoiceInterface
    return VoiceInterface(**kwargs)


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------

class TestVoiceInterfaceConstruction:
    def test_default_params(self):
        vi = _make_voice()
        assert vi.listening is False
        assert vi.auto_respond is False
        assert vi.listen_duration == 5.0
        assert vi.wake_word is None

    def test_custom_params(self):
        vi = _make_voice(whisper_model="small", wake_word="jarvis", listen_duration=3.0)
        assert vi.wake_word == "jarvis"
        assert vi.listen_duration == 3.0


# ---------------------------------------------------------------------------
# Toggles
# ---------------------------------------------------------------------------

class TestToggles:
    def test_toggle_listening(self):
        vi = _make_voice()
        assert vi.listening is False
        result = vi.toggle_listening()
        assert result is True
        assert vi.listening is True
        result = vi.toggle_listening()
        assert result is False
        assert vi.listening is False

    def test_start_stop_listening(self):
        vi = _make_voice()
        vi.start_listening()
        assert vi.listening is True
        vi.stop_listening()
        assert vi.listening is False

    def test_toggle_auto_respond(self):
        vi = _make_voice()
        assert vi.auto_respond is False
        result = vi.toggle_auto_respond()
        assert result is True
        assert vi.auto_respond is True
        result = vi.toggle_auto_respond()
        assert result is False
        assert vi.auto_respond is False

    def test_set_auto_respond(self):
        vi = _make_voice()
        vi.set_auto_respond(True)
        assert vi.auto_respond is True
        vi.set_auto_respond(False)
        assert vi.auto_respond is False


# ---------------------------------------------------------------------------
# get_status
# ---------------------------------------------------------------------------

class TestGetStatus:
    def test_status_includes_new_fields(self):
        vi = _make_voice(wake_word="titan")
        vi.listening = True
        vi.auto_respond = True
        status = vi.get_status()
        assert "continuous_listening" in status
        assert status["continuous_listening"] is True
        assert "auto_respond" in status
        assert status["auto_respond"] is True
        assert status["wake_word"] == "titan"
        assert "stt_available" in status
        assert "tts_available" in status

    def test_status_defaults(self):
        vi = _make_voice()
        status = vi.get_status()
        assert status["continuous_listening"] is False
        assert status["auto_respond"] is False


# ---------------------------------------------------------------------------
# Background loop
# ---------------------------------------------------------------------------

class TestBackgroundLoop:
    @pytest.mark.asyncio
    async def test_loop_stops_when_listening_false(self):
        """Loop should exit promptly when self.listening is set to False."""
        vi = _make_voice()
        vi.listening = False  # not listening → loop body never runs
        # Should return almost immediately
        await asyncio.wait_for(vi.run_background_loop(), timeout=2.0)

    @pytest.mark.asyncio
    async def test_loop_calls_process_callback(self):
        """When STT returns text and callback is set, callback should be invoked."""
        vi = _make_voice()
        vi.listening = True

        # Mock STT to return text once, then we flip listening off
        call_count = 0

        def fake_listen(duration=5.0):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return {"success": True, "text": "hello world"}
            # Stop after first real result
            vi.listening = False
            return {"success": False, "text": ""}

        vi.stt.listen = fake_listen

        callback = MagicMock(return_value="response text")
        vi._process_callback = callback

        await asyncio.wait_for(vi.run_background_loop(), timeout=5.0)
        callback.assert_called_once_with("hello world")

    @pytest.mark.asyncio
    async def test_loop_wake_word_filtering(self):
        """Only text containing wake word should reach the callback."""
        vi = _make_voice(wake_word="titan")
        vi.listening = True

        call_count = 0

        def fake_listen(duration=5.0):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return {"success": True, "text": "random noise"}
            if call_count == 2:
                return {"success": True, "text": "titan play some music"}
            vi.listening = False
            return {"success": False, "text": ""}

        vi.stt.listen = fake_listen

        callback = MagicMock(return_value="ok")
        vi._process_callback = callback

        await asyncio.wait_for(vi.run_background_loop(), timeout=5.0)
        # "random noise" should be skipped; only "play some music" reaches callback
        callback.assert_called_once_with("play some music")

    @pytest.mark.asyncio
    async def test_loop_survives_stt_error(self):
        """Mic errors should not crash the loop."""
        vi = _make_voice()
        vi.listening = True

        call_count = 0

        def fake_listen(duration=5.0):
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                raise RuntimeError("mic unplugged")
            vi.listening = False
            return {"success": False, "text": ""}

        vi.stt.listen = fake_listen
        # Should not raise
        await asyncio.wait_for(vi.run_background_loop(), timeout=5.0)


# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

class TestVoiceSettings:
    def test_settings_exist(self):
        from sovereign_titan import settings
        assert hasattr(settings, "TITAN_VOICE_ENABLED")
        assert hasattr(settings, "TITAN_VOICE_CONTINUOUS_LISTENING")
        assert hasattr(settings, "TITAN_VOICE_AUTO_RESPOND")
        assert hasattr(settings, "TITAN_VOICE_WHISPER_MODEL")
        assert hasattr(settings, "TITAN_VOICE_WAKE_WORD")
        assert hasattr(settings, "TITAN_VOICE_LISTEN_DURATION")

    def test_settings_defaults(self):
        from sovereign_titan import settings
        assert settings.TITAN_VOICE_WHISPER_MODEL == "base"
        assert settings.TITAN_VOICE_WAKE_WORD == "titan"
        assert settings.TITAN_VOICE_LISTEN_DURATION == 5.0

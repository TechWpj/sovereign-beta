"""Tests for the consciousness dialogue module."""
from __future__ import annotations

import os
import tempfile
import threading
import time

import pytest

from sovereign_titan.cognitive.consciousness_dialogue import ConsciousnessDialogue
from sovereign_titan.memory.ledger import ContextLedger


@pytest.fixture
def dialogue(tmp_path):
    """Create a ConsciousnessDialogue backed by a temp ledger."""
    ledger_path = str(tmp_path / "dialogue" / "ledger.md")
    ledger = ContextLedger(filepath=ledger_path)
    return ConsciousnessDialogue(ledger)


class TestConsciousnessDialogueBasic:
    """Basic ask/reply functionality."""

    def test_ask_adds_message(self, dialogue):
        dialogue.ask("What should I focus on?")
        history = dialogue.get_history()
        assert len(history) == 1
        assert history[0]["role"] == "consciousness"
        assert history[0]["text"] == "What should I focus on?"

    def test_reply_adds_user_message(self, dialogue):
        dialogue.ask("Any preferences?")
        msg = dialogue.reply("Focus on security")
        assert msg["role"] == "user"
        assert msg["text"] == "Focus on security"
        history = dialogue.get_history()
        assert len(history) == 2
        assert history[1]["role"] == "user"

    def test_has_pending_question(self, dialogue):
        assert not dialogue.has_pending_question()
        dialogue.ask("Question?")
        assert dialogue.has_pending_question()
        dialogue.reply("Answer")
        assert not dialogue.has_pending_question()

    def test_history_limit(self, dialogue):
        for i in range(60):
            dialogue.ask(f"Question {i}")
        history = dialogue.get_history(limit=10)
        assert len(history) == 10

    def test_empty_history(self, dialogue):
        assert dialogue.get_history() == []


class TestConsciousnessDialoguePersistence:
    """Disk-backed persistence."""

    def test_messages_persist_to_ledger(self, tmp_path):
        ledger_path = str(tmp_path / "dialogue" / "ledger.md")
        ledger = ContextLedger(filepath=ledger_path)
        d = ConsciousnessDialogue(ledger)
        d.ask("Hello user")
        d.reply("Hello consciousness")

        # Check ledger file was written
        assert os.path.exists(ledger_path)
        content = open(ledger_path, "r", encoding="utf-8").read()
        assert "CONSCIOUSNESS" in content
        assert "USER" in content
        assert "Hello user" in content
        assert "Hello consciousness" in content


class TestConsciousnessDialogueBroadcast:
    """SSE broadcast callbacks."""

    def test_broadcast_on_ask(self, dialogue):
        received = []
        dialogue.register_broadcast(lambda msg: received.append(msg))
        dialogue.ask("Test question")
        assert len(received) == 1
        assert received[0]["role"] == "consciousness"

    def test_multiple_callbacks(self, dialogue):
        counts = [0, 0]
        dialogue.register_broadcast(lambda msg: counts.__setitem__(0, counts[0] + 1))
        dialogue.register_broadcast(lambda msg: counts.__setitem__(1, counts[1] + 1))
        dialogue.ask("Broadcast test")
        assert counts == [1, 1]

    def test_failing_callback_doesnt_break(self, dialogue):
        def bad_callback(msg):
            raise RuntimeError("Oops")
        dialogue.register_broadcast(bad_callback)
        received = []
        dialogue.register_broadcast(lambda msg: received.append(msg))
        dialogue.ask("Should still work")
        assert len(received) == 1


class TestConsciousnessDialogueUndeletable:
    """Verify that the dialogue thread is append-only."""

    def test_no_delete_method(self, dialogue):
        """ConsciousnessDialogue should not have a delete method."""
        assert not hasattr(dialogue, "delete")
        assert not hasattr(dialogue, "clear")
        assert not hasattr(dialogue, "remove")

    def test_history_grows_monotonically(self, dialogue):
        dialogue.ask("Q1")
        assert len(dialogue.get_history()) == 1
        dialogue.reply("A1")
        assert len(dialogue.get_history()) == 2
        dialogue.ask("Q2")
        assert len(dialogue.get_history()) == 3
        # No way to shrink it

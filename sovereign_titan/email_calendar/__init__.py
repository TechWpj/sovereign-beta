from __future__ import annotations

from .types import EmailMessage, CalendarEvent
from .providers import EmailProvider, IMAPEmailProvider
from .assistant import EmailCalendarAssistant

__all__ = [
    "EmailMessage",
    "CalendarEvent",
    "EmailProvider",
    "IMAPEmailProvider",
    "EmailCalendarAssistant",
]

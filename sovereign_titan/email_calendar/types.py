from __future__ import annotations

import random
import time
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional


class EmailMessage:
    """Represents an email message."""

    def __init__(self, subject: str, sender: str, recipients: List[str],
                 body: str, timestamp: Optional[float] = None,
                 message_id: Optional[str] = None,
                 attachments: Optional[List[Dict]] = None):
        self.id = message_id or f"msg_{int(time.time())}_{random.randint(1000, 9999)}"
        self.subject = subject
        self.sender = sender
        self.recipients = recipients
        self.body = body
        self.timestamp = timestamp or time.time()
        self.attachments = attachments or []
        self.read = False
        self.labels: List[str] = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "subject": self.subject,
            "sender": self.sender,
            "recipients": self.recipients,
            "body": self.body,
            "timestamp": self.timestamp,
            "attachments": self.attachments,
            "read": self.read,
            "labels": self.labels
        }


class CalendarEvent:
    """Represents a calendar event."""

    def __init__(self, title: str, start_time: datetime,
                 end_time: Optional[datetime] = None,
                 description: str = "",
                 location: str = "",
                 attendees: Optional[List[str]] = None,
                 event_id: Optional[str] = None):
        self.id = event_id or f"evt_{int(time.time())}_{random.randint(1000, 9999)}"
        self.title = title
        self.start_time = start_time
        self.end_time = end_time or (start_time + timedelta(hours=1))
        self.description = description
        self.location = location
        self.attendees = attendees or []
        self.reminders: List[int] = [15]  # minutes before

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "title": self.title,
            "start_time": self.start_time.isoformat(),
            "end_time": self.end_time.isoformat(),
            "description": self.description,
            "location": self.location,
            "attendees": self.attendees,
            "reminders": self.reminders
        }

from __future__ import annotations

import json
import logging
import re
from datetime import datetime, timedelta
from typing import TYPE_CHECKING, Any, Dict, List, Optional

from .providers import EmailProvider, IMAPEmailProvider
from .types import CalendarEvent, EmailMessage

if TYPE_CHECKING:
    pass


class EmailCalendarAssistant:
    """
    AI-powered email and calendar assistant.

    Features:
    - Inbox summarization
    - Smart email drafting
    - Calendar management
    - Meeting scheduling
    - Natural language commands
    """

    def __init__(self, model: Optional[Any] = None):
        self.model = model
        self.logger = logging.getLogger("EmailCalendarAssistant")

        # Email provider
        self.email_provider: Optional[EmailProvider] = None

        # Local calendar storage (in production, would integrate with Google/Outlook)
        self.events: Dict[str, CalendarEvent] = {}

        # Draft storage
        self.drafts: Dict[str, EmailMessage] = {}

    def connect_email(self, provider: str, credentials: Dict[str, str]) -> Dict[str, Any]:
        """Connect to email provider."""
        try:
            if provider == "imap":
                self.email_provider = IMAPEmailProvider()
                if self.email_provider.connect(credentials):
                    return {"success": True, "provider": provider}

            return {"success": False, "error": f"Unknown provider: {provider}"}
        except Exception as e:
            return {"success": False, "error": str(e)}

    def summarize_inbox(self, limit: int = 10) -> Dict[str, Any]:
        """Summarize recent emails."""
        if not self.email_provider:
            return {"success": False, "error": "Email not connected"}

        messages = self.email_provider.get_messages(limit=limit)

        if not messages:
            return {"success": True, "summary": "No messages found", "count": 0}

        # Create summary
        if self.model:
            email_list = "\n\n".join([
                f"From: {m.sender}\nSubject: {m.subject}\nPreview: {m.body[:200]}..."
                for m in messages
            ])

            prompt = f"""Summarize these {len(messages)} emails:

{email_list}

Provide:
1. Quick overview (1-2 sentences)
2. Important/urgent items
3. Items that need response"""

            summary = self.model.generate(prompt=prompt, temperature=0.5, max_tokens=500)
        else:
            summary = f"{len(messages)} emails in inbox"

        return {
            "success": True,
            "summary": summary,
            "count": len(messages),
            "messages": [m.to_dict() for m in messages[:5]]
        }

    def draft_reply(self, original_message: EmailMessage,
                    instructions: str = "",
                    tone: str = "professional") -> Dict[str, Any]:
        """Draft a reply to an email."""
        if not self.model:
            return {"success": False, "error": "No model available"}

        prompt = f"""Draft a reply to this email.

Original email:
From: {original_message.sender}
Subject: {original_message.subject}
Body: {original_message.body[:1000]}

Instructions: {instructions or "Write an appropriate reply"}
Tone: {tone}

Write only the email body (no subject line or headers)."""

        draft_body = self.model.generate(prompt=prompt, temperature=0.7, max_tokens=500)

        draft = EmailMessage(
            subject=f"Re: {original_message.subject}",
            sender="me",
            recipients=[original_message.sender],
            body=draft_body
        )

        self.drafts[draft.id] = draft

        return {
            "success": True,
            "draft": draft.to_dict()
        }

    def compose_email(self, to: List[str], subject: str,
                      instructions: str, tone: str = "professional") -> Dict[str, Any]:
        """Compose a new email."""
        if not self.model:
            return {"success": False, "error": "No model available"}

        prompt = f"""Compose an email.

To: {', '.join(to)}
Subject: {subject}
Instructions: {instructions}
Tone: {tone}

Write only the email body."""

        body = self.model.generate(prompt=prompt, temperature=0.7, max_tokens=500)

        draft = EmailMessage(
            subject=subject,
            sender="me",
            recipients=to,
            body=body
        )

        self.drafts[draft.id] = draft

        return {
            "success": True,
            "draft": draft.to_dict()
        }

    def schedule_event(self, title: str, when: str,
                       duration_minutes: int = 60,
                       description: str = "",
                       attendees: Optional[List[str]] = None) -> Dict[str, Any]:
        """
        Schedule a calendar event.

        Args:
            title: Event title
            when: Natural language time (e.g., "tomorrow at 2pm", "next Monday 10am")
            duration_minutes: Event duration
            description: Event description
            attendees: List of attendee emails
        """
        # Parse natural language time
        start_time = self._parse_time(when)

        if not start_time:
            return {"success": False, "error": f"Could not parse time: {when}"}

        event = CalendarEvent(
            title=title,
            start_time=start_time,
            end_time=start_time + timedelta(minutes=duration_minutes),
            description=description,
            attendees=attendees or []
        )

        self.events[event.id] = event

        return {
            "success": True,
            "event": event.to_dict()
        }

    def _parse_time(self, time_str: str) -> Optional[datetime]:
        """Parse natural language time."""
        now = datetime.now()
        time_lower = time_str.lower()

        # Simple patterns
        if "tomorrow" in time_lower:
            base = now + timedelta(days=1)
        elif "next week" in time_lower:
            base = now + timedelta(weeks=1)
        else:
            base = now

        # Extract time
        time_match = re.search(r'(\d{1,2})(?::(\d{2}))?\s*(am|pm)?', time_lower)
        if time_match:
            hour = int(time_match.group(1))
            minute = int(time_match.group(2)) if time_match.group(2) else 0
            ampm = time_match.group(3)

            if ampm == "pm" and hour < 12:
                hour += 12
            elif ampm == "am" and hour == 12:
                hour = 0

            return base.replace(hour=hour, minute=minute, second=0, microsecond=0)

        return base.replace(hour=9, minute=0, second=0, microsecond=0)

    def get_schedule(self, date: Optional[datetime] = None) -> Dict[str, Any]:
        """Get events for a date."""
        target_date = date or datetime.now()

        day_events = [
            e for e in self.events.values()
            if e.start_time.date() == target_date.date()
        ]

        day_events.sort(key=lambda x: x.start_time)

        return {
            "success": True,
            "date": target_date.strftime("%Y-%m-%d"),
            "events": [e.to_dict() for e in day_events]
        }

    def find_free_time(self, duration_minutes: int = 60,
                       date: Optional[datetime] = None) -> Dict[str, Any]:
        """Find free time slots."""
        target_date = date or datetime.now()

        # Get events for the day
        day_events = [
            e for e in self.events.values()
            if e.start_time.date() == target_date.date()
        ]
        day_events.sort(key=lambda x: x.start_time)

        # Find gaps (assuming 9am-6pm workday)
        work_start = target_date.replace(hour=9, minute=0)
        work_end = target_date.replace(hour=18, minute=0)

        free_slots: List[Dict[str, Any]] = []
        current = work_start

        for event in day_events:
            if event.start_time > current:
                gap = (event.start_time - current).total_seconds() / 60
                if gap >= duration_minutes:
                    free_slots.append({
                        "start": current.strftime("%H:%M"),
                        "end": event.start_time.strftime("%H:%M"),
                        "duration_minutes": int(gap)
                    })
            current = max(current, event.end_time)

        # Check end of day
        if current < work_end:
            gap = (work_end - current).total_seconds() / 60
            if gap >= duration_minutes:
                free_slots.append({
                    "start": current.strftime("%H:%M"),
                    "end": work_end.strftime("%H:%M"),
                    "duration_minutes": int(gap)
                })

        return {
            "success": True,
            "date": target_date.strftime("%Y-%m-%d"),
            "free_slots": free_slots
        }

    def natural_command(self, command: str) -> Dict[str, Any]:
        """Process natural language command."""
        command_lower = command.lower()

        # Email commands
        if "summarize" in command_lower and ("inbox" in command_lower or "email" in command_lower):
            return self.summarize_inbox()

        if "draft" in command_lower or "write" in command_lower or "compose" in command_lower:
            # Extract details using model if available
            if self.model:
                prompt = f"""Extract email details from this command:

Command: {command}

Output JSON:
{{"to": ["email@example.com"], "subject": "Subject line", "instructions": "What to write"}}"""

                response = self.model.generate(prompt=prompt, temperature=0.2, max_tokens=200)

                try:
                    json_match = re.search(r'\{[\s\S]*\}', response)
                    if json_match:
                        details = json.loads(json_match.group())
                        return self.compose_email(**details)
                except Exception:
                    pass

        # Calendar commands
        if "schedule" in command_lower or "meeting" in command_lower or "event" in command_lower:
            if self.model:
                prompt = f"""Extract event details from this command:

Command: {command}

Output JSON:
{{"title": "Event title", "when": "time description", "duration_minutes": 60}}"""

                response = self.model.generate(prompt=prompt, temperature=0.2, max_tokens=200)

                try:
                    json_match = re.search(r'\{[\s\S]*\}', response)
                    if json_match:
                        details = json.loads(json_match.group())
                        return self.schedule_event(**details)
                except Exception:
                    pass

        if "schedule" in command_lower or "calendar" in command_lower or "events" in command_lower:
            if "today" in command_lower:
                return self.get_schedule()
            elif "tomorrow" in command_lower:
                return self.get_schedule(datetime.now() + timedelta(days=1))

        if "free" in command_lower or "available" in command_lower:
            return self.find_free_time()

        return {"success": False, "error": "Could not understand command"}

    def get_stats(self) -> Dict[str, Any]:
        return {
            "email_connected": self.email_provider is not None,
            "events_count": len(self.events),
            "drafts_count": len(self.drafts)
        }

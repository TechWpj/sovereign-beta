from __future__ import annotations

import logging
import smtplib
from abc import ABC, abstractmethod
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from typing import Dict, List, Optional

from .types import EmailMessage


class EmailProvider(ABC):
    """Abstract email provider."""

    @abstractmethod
    def connect(self, credentials: Dict[str, str]) -> bool:
        pass

    @abstractmethod
    def get_messages(self, folder: str = "INBOX", limit: int = 10) -> List[EmailMessage]:
        pass

    @abstractmethod
    def send_message(self, message: EmailMessage) -> bool:
        pass

    @abstractmethod
    def search(self, query: str) -> List[EmailMessage]:
        pass


class IMAPEmailProvider(EmailProvider):
    """IMAP/SMTP email provider."""

    def __init__(self):
        self.connection = None
        self.logger = logging.getLogger("IMAP")

        # SMTP credentials (populated from connect())
        self._smtp_host: Optional[str] = None
        self._smtp_port: int = 587
        self._email: Optional[str] = None
        self._password: Optional[str] = None

    def connect(self, credentials: Dict[str, str]) -> bool:
        try:
            import imaplib

            host = credentials.get("imap_host", "imap.gmail.com")
            port = int(credentials.get("imap_port", 993))

            self.connection = imaplib.IMAP4_SSL(host, port)
            self.connection.login(credentials["email"], credentials["password"])

            # Store SMTP credentials for sending
            self._smtp_host = credentials.get("smtp_host", host.replace("imap", "smtp", 1))
            self._smtp_port = int(credentials.get("smtp_port", 587))
            self._email = credentials["email"]
            self._password = credentials["password"]

            self.logger.info(f"Connected to IMAP: {host}")
            return True
        except Exception as e:
            self.logger.error(f"IMAP connection failed: {e}")
            return False

    def get_messages(self, folder: str = "INBOX", limit: int = 10) -> List[EmailMessage]:
        if not self.connection:
            return []

        try:
            import email
            from email.header import decode_header

            self.connection.select(folder)
            _, message_numbers = self.connection.search(None, "ALL")

            messages: List[EmailMessage] = []
            msg_nums = message_numbers[0].split()[-limit:]

            for num in reversed(msg_nums):
                _, msg_data = self.connection.fetch(num, "(RFC822)")
                email_body = msg_data[0][1]
                msg = email.message_from_bytes(email_body)

                # Decode subject
                subject, encoding = decode_header(msg["Subject"])[0]
                if isinstance(subject, bytes):
                    subject = subject.decode(encoding or "utf-8")

                # Get body
                body = ""
                if msg.is_multipart():
                    for part in msg.walk():
                        if part.get_content_type() == "text/plain":
                            body = part.get_payload(decode=True).decode()
                            break
                else:
                    body = msg.get_payload(decode=True).decode()

                messages.append(EmailMessage(
                    subject=subject,
                    sender=msg["From"],
                    recipients=[msg["To"]],
                    body=body[:5000],  # Limit body size
                    message_id=msg["Message-ID"]
                ))

            return messages
        except Exception as e:
            self.logger.error(f"Failed to get messages: {e}")
            return []

    def send_message(self, message: EmailMessage) -> bool:
        """Send an email via SMTP with STARTTLS."""
        if not self._smtp_host or not self._email or not self._password:
            self.logger.error("SMTP credentials not available — call connect() first")
            return False

        try:
            msg = MIMEMultipart()
            msg["From"] = self._email
            msg["To"] = ", ".join(message.recipients)
            msg["Subject"] = message.subject
            msg.attach(MIMEText(message.body, "plain", "utf-8"))

            with smtplib.SMTP(self._smtp_host, self._smtp_port) as server:
                server.ehlo()
                server.starttls()
                server.ehlo()
                server.login(self._email, self._password)
                server.send_message(msg)

            self.logger.info(f"Sent email to {message.recipients}: {message.subject}")
            return True
        except Exception as e:
            self.logger.error(f"SMTP send failed: {e}")
            return False

    def search(self, query: str) -> List[EmailMessage]:
        if not self.connection:
            return []

        try:
            self.connection.select("INBOX")
            _, message_numbers = self.connection.search(None, f'(SUBJECT "{query}")')
            # Would process results similar to get_messages
            return []
        except Exception:
            return []

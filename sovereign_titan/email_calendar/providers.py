from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Dict, List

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
    """IMAP email provider."""

    def __init__(self):
        self.connection = None
        self.logger = logging.getLogger("IMAP")

    def connect(self, credentials: Dict[str, str]) -> bool:
        try:
            import imaplib

            host = credentials.get("imap_host", "imap.gmail.com")
            port = credentials.get("imap_port", 993)

            self.connection = imaplib.IMAP4_SSL(host, port)
            self.connection.login(credentials["email"], credentials["password"])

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
        # Would use SMTP for sending
        self.logger.warning("SMTP sending not implemented in this provider")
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

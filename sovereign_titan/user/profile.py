"""User profile manager with AES-256-GCM encrypted persistence."""
from __future__ import annotations

import copy
import json
import logging
import os
import tempfile
from typing import Any, Dict, List, Optional

logger = logging.getLogger("UserProfile")

_EMPTY_PROFILE: Dict[str, Any] = {
    "name": "",
    "email": "",
    "phone": "",
    "date_of_birth": "",
    "ssn": "",
    "address": {"street": "", "city": "", "state": "", "zip_code": ""},
    "accounts": [],
    # Google account email used for Chrome persistent profile & Google OAuth
    "google_account": "",
    # Google account password (for auto sign-in to Google services)
    "google_password": "",
    # System PIN used for unlocking password managers, Windows Hello, etc.
    "system_pin": "",
    # Admin/system credentials (flexible dict — Windows login, sudo, etc.)
    "admin_credentials": {},
}


class UserProfileManager:
    """AES-256-GCM encrypted user profile store.

    File format (binary):
        salt(16 bytes) + nonce(12 bytes) + ciphertext_with_tag(variable)

    Key derivation:
        PBKDF2-HMAC-SHA256, 600 000 iterations, 32-byte key from *admin_key*.
    """

    _KDF_ITERATIONS = 600_000
    _SALT_LEN = 16
    _NONCE_LEN = 12

    def __init__(self, persist_path: str, admin_key: str) -> None:
        self._path = os.path.abspath(persist_path)
        self._admin_key = admin_key
        self._profile: Dict[str, Any] = copy.deepcopy(_EMPTY_PROFILE)

        # Derive encryption key
        if os.path.exists(self._path):
            self._load()
        else:
            logger.info("No profile file found at %s — starting fresh", self._path)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def get_profile(self) -> Dict[str, Any]:
        """Return the full decrypted profile dict (deep copy)."""
        return copy.deepcopy(self._profile)

    def update_profile(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Merge *data* into the profile, persist, and return the updated copy."""
        for key in ("name", "email", "phone", "date_of_birth", "ssn",
                     "google_account", "google_password", "system_pin"):
            if key in data:
                self._profile[key] = data[key]

        if "address" in data and isinstance(data["address"], dict):
            for field in ("street", "city", "state", "zip_code"):
                if field in data["address"]:
                    self._profile["address"][field] = data["address"][field]

        if "accounts" in data and isinstance(data["accounts"], list):
            self._profile["accounts"] = data["accounts"]

        if "admin_credentials" in data and isinstance(data["admin_credentials"], dict):
            if not isinstance(self._profile.get("admin_credentials"), dict):
                self._profile["admin_credentials"] = {}
            self._profile["admin_credentials"].update(data["admin_credentials"])

        self._save()
        return self.get_profile()

    def get_credentials_for_site(self, site: str) -> Optional[Dict[str, str]]:
        """Return ``{"username": ..., "password": ...}`` for *site*, or None."""
        site_lower = site.lower()
        for acct in self._profile.get("accounts", []):
            if site_lower in acct.get("site", "").lower():
                return {"username": acct.get("username", ""), "password": acct.get("password", "")}
        return None

    def add_or_update_account(self, site: str, username: str = "",
                              password: str = "", email: str = "") -> Dict[str, Any]:
        """Add or update credentials for a specific site.

        If an account with a matching *site* already exists, it is updated.
        Otherwise a new entry is appended.  Returns the updated profile.
        """
        accounts = self._profile.get("accounts", [])
        site_lower = site.lower()
        for acct in accounts:
            if site_lower in acct.get("site", "").lower():
                if username:
                    acct["username"] = username
                if password:
                    acct["password"] = password
                if email:
                    acct["email"] = email
                self._save()
                return self.get_profile()
        # New account
        entry: Dict[str, str] = {"site": site}
        if username:
            entry["username"] = username
        if password:
            entry["password"] = password
        if email:
            entry["email"] = email
        accounts.append(entry)
        self._profile["accounts"] = accounts
        self._save()
        return self.get_profile()

    def get_safe_context(self) -> str:
        """Build a prompt-safe summary (NO passwords, NO SSN)."""
        p = self._profile
        parts: List[str] = []
        if p.get("name"):
            parts.append(f"Name: {p['name']}")
        if p.get("email"):
            parts.append(f"Email: {p['email']}")
        if p.get("phone"):
            parts.append(f"Phone: {p['phone']}")
        if p.get("date_of_birth"):
            parts.append(f"DOB: {p['date_of_birth']}")
        addr = p.get("address", {})
        addr_parts = [v for k, v in addr.items() if v]
        if addr_parts:
            parts.append(f"Address: {', '.join(addr_parts)}")
        if p.get("google_account"):
            parts.append(f"Google account: {p['google_account']}")
        if p.get("google_password"):
            parts.append("Google password: set")
        sites = [a.get("site", "?") for a in p.get("accounts", []) if a.get("site")]
        if sites:
            parts.append(f"Stored credentials for: {', '.join(sites)}")
        if p.get("system_pin"):
            parts.append("System PIN: set")
        if p.get("admin_credentials"):
            parts.append("Admin credentials: set")
        if not parts:
            return ""
        return "\n".join(parts)

    # ------------------------------------------------------------------
    # Encryption helpers
    # ------------------------------------------------------------------

    def _derive_key(self, salt: bytes) -> bytes:
        from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
        from cryptography.hazmat.primitives import hashes

        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=self._KDF_ITERATIONS,
        )
        return kdf.derive(self._admin_key.encode("utf-8"))

    def _load(self) -> None:
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM

            with open(self._path, "rb") as fh:
                blob = fh.read()

            if len(blob) < self._SALT_LEN + self._NONCE_LEN + 1:
                logger.warning("Profile file too short — starting fresh")
                return

            salt = blob[: self._SALT_LEN]
            nonce = blob[self._SALT_LEN : self._SALT_LEN + self._NONCE_LEN]
            ct = blob[self._SALT_LEN + self._NONCE_LEN :]

            key = self._derive_key(salt)
            plaintext = AESGCM(key).decrypt(nonce, ct, None)
            self._profile = json.loads(plaintext.decode("utf-8"))
            logger.info("Loaded encrypted profile from %s", self._path)
        except Exception as exc:
            logger.error("Failed to load profile: %s — starting fresh", exc)
            self._profile = copy.deepcopy(_EMPTY_PROFILE)

    def _save(self) -> None:
        try:
            from cryptography.hazmat.primitives.ciphers.aead import AESGCM

            salt = os.urandom(self._SALT_LEN)
            nonce = os.urandom(self._NONCE_LEN)
            key = self._derive_key(salt)
            plaintext = json.dumps(self._profile, ensure_ascii=False).encode("utf-8")
            ct = AESGCM(key).encrypt(nonce, plaintext, None)

            # Atomic write via tempfile + os.replace
            dir_name = os.path.dirname(self._path) or "."
            os.makedirs(dir_name, exist_ok=True)
            fd, tmp = tempfile.mkstemp(dir=dir_name, prefix=".profile_")
            try:
                os.write(fd, salt + nonce + ct)
                os.close(fd)
                os.replace(tmp, self._path)
            except BaseException:
                os.close(fd) if not os.get_inheritable(fd) else None
                if os.path.exists(tmp):
                    os.unlink(tmp)
                raise

            logger.info("Saved encrypted profile to %s", self._path)
        except ImportError:
            logger.error("cryptography package not installed — cannot save profile")
        except Exception as exc:
            logger.error("Failed to save profile: %s", exc)

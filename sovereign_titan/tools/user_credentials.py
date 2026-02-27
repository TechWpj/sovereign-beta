"""Tool for agent to retrieve user profile info and site credentials."""
from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from sovereign_titan.tools.base import BaseTool, ToolResult

if TYPE_CHECKING:
    from sovereign_titan.user.profile import UserProfileManager


class UserCredentialsTool(BaseTool):
    """Retrieve user profile info or login credentials for a specific site."""

    name = "user_credentials"
    description = (
        "Retrieve the user's profile info (name, email, phone, address, date of birth) "
        "or login credentials (username + password) for a specific website. "
        "Actions: get_credentials (requires site param), get_profile_field (requires field param)."
    )
    parameters = {
        "action": {
            "type": "string",
            "description": "Action to perform: 'get_credentials' or 'get_profile_field'",
            "required": True,
        },
        "site": {
            "type": "string",
            "description": "Website/service name to look up credentials for (e.g. 'github.com'). Required for get_credentials.",
        },
        "field": {
            "type": "string",
            "description": "Profile field to retrieve: name, email, phone, address, date_of_birth. Required for get_profile_field.",
        },
    }

    def __init__(self) -> None:
        super().__init__()
        self._profile_manager: Optional[UserProfileManager] = None

    def set_profile_manager(self, manager: UserProfileManager) -> None:
        """Late-bind the profile manager (called from entry.py after construction)."""
        self._profile_manager = manager

    def execute(self, action: str, site: str = "", field: str = "") -> ToolResult:
        if self._profile_manager is None:
            return ToolResult(False, None, "User profile not configured. No profile manager available.")

        if action == "get_credentials":
            if not site:
                return ToolResult(False, None, "Missing 'site' parameter for get_credentials action.")
            creds = self._profile_manager.get_credentials_for_site(site)
            if creds is None:
                return ToolResult(False, None, f"No stored credentials found for '{site}'.")
            return ToolResult(True, f"Username: {creds['username']}, Password: {creds['password']}")

        if action == "get_profile_field":
            if not field:
                return ToolResult(False, None, "Missing 'field' parameter for get_profile_field action.")
            profile = self._profile_manager.get_profile()
            field_lower = field.lower().replace(" ", "_")
            if field_lower == "address":
                addr = profile.get("address", {})
                parts = [f"{k}: {v}" for k, v in addr.items() if v]
                if not parts:
                    return ToolResult(True, "No address on file.")
                return ToolResult(True, ", ".join(parts))
            if field_lower in ("name", "email", "phone", "date_of_birth"):
                value = profile.get(field_lower, "")
                if not value:
                    return ToolResult(True, f"No {field} on file.")
                return ToolResult(True, value)
            return ToolResult(False, None, f"Unknown field '{field}'. Valid: name, email, phone, address, date_of_birth.")

        return ToolResult(False, None, f"Unknown action '{action}'. Use 'get_credentials' or 'get_profile_field'.")

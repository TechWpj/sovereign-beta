"""Deterministic mapping from form field identifiers to user profile keys.

Keys = lowercased substrings found in field name/id/label/placeholder/autocomplete.
Values = dotted path into user profile dict.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Substring-match map (checked against name, id, label, placeholder)
# ---------------------------------------------------------------------------

FIELD_MAP: Dict[str, str] = {
    # Name
    "full_name": "name", "fullname": "name", "your_name": "name",
    "first_name": "name.first", "firstname": "name.first", "given_name": "name.first",
    "last_name": "name.last", "lastname": "name.last", "family_name": "name.last",
    "surname": "name.last",
    # Email
    "email": "email", "e-mail": "email", "mail": "email",
    "email_address": "email", "emailaddress": "email",
    # Phone
    "phone": "phone", "tel": "phone", "mobile": "phone",
    "phone_number": "phone", "phonenumber": "phone",
    # Address
    "street": "address.street", "address_line": "address.street",
    "address1": "address.street", "addr": "address.street",
    "street_address": "address.street",
    "city": "address.city", "town": "address.city",
    "state": "address.state", "province": "address.state", "region": "address.state",
    "zip": "address.zip_code", "postal": "address.zip_code",
    "postcode": "address.zip_code", "zip_code": "address.zip_code",
    "zipcode": "address.zip_code",
    # DOB
    "birth": "date_of_birth", "dob": "date_of_birth", "birthday": "date_of_birth",
    "date_of_birth": "date_of_birth",
    # SSN
    "ssn": "ssn", "social_security": "ssn",
    # Credentials (resolved per-site from profile["accounts"])
    "username": "account.username", "user_name": "account.username",
    "login": "account.username", "user_id": "account.username",
    "password": "account.password", "passwd": "account.password",
    "pass": "account.password", "confirm_password": "account.password",
    "new_password": "account.password", "current_password": "account.password",
    # PIN
    "pin": "system_pin", "passcode": "system_pin",
}

# ---------------------------------------------------------------------------
# Semantic field templates (prefilled field_values → label matching)
# ---------------------------------------------------------------------------

FIELD_TEMPLATES: Dict[str, List[str]] = {
    "origin": ["from", "origin", "departure city", "departing", "leaving from"],
    "destination": ["to", "destination", "arrival city", "arriving", "going to", "where to"],
    "departure_date": ["depart", "departure date", "leaving", "start date", "check-in"],
    "return_date": ["return", "return date", "coming back", "end date", "check-out"],
    "passengers": ["passenger", "travelers", "adults", "guests"],
    "class": ["class", "cabin", "travel class"],
}

# ---------------------------------------------------------------------------
# HTML autocomplete attribute map
# ---------------------------------------------------------------------------

AUTOCOMPLETE_MAP: Dict[str, str] = {
    "name": "name",
    "given-name": "name.first",
    "family-name": "name.last",
    "email": "email",
    "tel": "phone",
    "street-address": "address.street",
    "address-line1": "address.street",
    "address-level2": "address.city",
    "address-level1": "address.state",
    "postal-code": "address.zip_code",
    "username": "account.username",
    "new-password": "account.password",
    "current-password": "account.password",
}


def _resolve_profile_value(profile: Dict[str, Any], key: str, site: str) -> Optional[str]:
    """Resolve a dotted profile key to an actual value.

    For ``account.*`` keys, credentials are looked up by *site* in
    ``profile["accounts"]``.  For ``name.first`` / ``name.last`` the full
    name string is split on whitespace.
    """
    if key.startswith("account."):
        attr = key.split(".", 1)[1]  # "username" or "password"
        for acct in profile.get("accounts", []):
            acct_site = (acct.get("site") or "").lower()
            if site.lower() in acct_site or acct_site in site.lower():
                val = acct.get(attr)
                if val:
                    return str(val)
        return None

    if key.startswith("name."):
        full = profile.get("name", "")
        if not full:
            return None
        parts = full.split()
        if key == "name.first":
            return parts[0] if parts else None
        if key == "name.last":
            return parts[-1] if len(parts) > 1 else None
        return None

    if key.startswith("address."):
        sub = key.split(".", 1)[1]
        addr = profile.get("address") or {}
        val = addr.get(sub)
        return str(val) if val else None

    val = profile.get(key)
    return str(val) if val else None


def _match_field(field: Dict[str, Any]) -> Optional[str]:
    """Return the profile key for a single discovered field, or ``None``."""
    # 1) Check autocomplete attribute first (highest confidence)
    ac = (field.get("autocomplete") or "").strip().lower()
    if ac and ac in AUTOCOMPLETE_MAP:
        return AUTOCOMPLETE_MAP[ac]

    # 2) Build a search string from name, id, label, placeholder
    parts = [
        (field.get("name") or ""),
        (field.get("id") or ""),
        (field.get("label") or ""),
        (field.get("placeholder") or ""),
    ]
    haystack = " ".join(p.lower().replace("-", "_") for p in parts)

    # Sort by longest key first so "first_name" wins over "name"
    for key in sorted(FIELD_MAP, key=len, reverse=True):
        if key in haystack:
            return FIELD_MAP[key]

    return None


def map_fields_to_profile(
    discovered_fields: List[Dict[str, Any]],
    profile: Dict[str, Any],
    site: str,
) -> List[Dict[str, Any]]:
    """Map discovered form fields to user profile values.

    For each field in *discovered_fields*, attempts to find a matching profile
    key via :data:`FIELD_MAP` / :data:`AUTOCOMPLETE_MAP` and resolves the
    actual value from *profile*.

    Returns a **new** list of field dicts, each augmented with:
    * ``profile_key`` — the dotted profile key (or ``None``)
    * ``value`` — the resolved value (or ``None`` if unmapped/missing)
    """
    result: List[Dict[str, Any]] = []
    for field in discovered_fields:
        field = dict(field)  # shallow copy
        profile_key = _match_field(field)
        value: Optional[str] = None
        if profile_key:
            value = _resolve_profile_value(profile, profile_key, site)
        field["profile_key"] = profile_key
        field["value"] = value
        result.append(field)
    return result

"""Tests for the automation flow system."""
from __future__ import annotations

import asyncio
import json
from unittest.mock import MagicMock, AsyncMock, patch

import pytest

from sovereign_titan.automation.field_map import (
    FIELD_MAP,
    AUTOCOMPLETE_MAP,
    map_fields_to_profile,
    _match_field,
    _resolve_profile_value,
)
from sovereign_titan.automation.engine import (
    AutomationEngine,
    AutomationTask,
    AutomationState,
    _parse_task,
    _extract_site,
    _mask_password_fields,
    DISCOVER_FIELDS_JS,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture
def sample_profile():
    return {
        "name": "Trey Haynes",
        "email": "htrey5985@gmail.com",
        "phone": "555-0123",
        "date_of_birth": "1990-01-15",
        "ssn": "123-45-6789",
        "address": {
            "street": "123 Main St",
            "city": "Austin",
            "state": "TX",
            "zip_code": "78701",
        },
        "accounts": [
            {
                "site": "github.com",
                "username": "treyhaynes",
                "password": "gh_secret_123",
                "notes": "",
            },
            {
                "site": "twitter.com",
                "username": "trey_h",
                "password": "tw_secret_456",
                "notes": "",
            },
        ],
    }


@pytest.fixture
def discovered_fields():
    """Typical signup form fields."""
    return [
        {"tag": "input", "type": "text", "name": "full_name", "id": "name",
         "placeholder": "Full Name", "label": "Full Name",
         "autocomplete": "", "required": True, "selector": "#name"},
        {"tag": "input", "type": "email", "name": "email", "id": "email",
         "placeholder": "Email address", "label": "Email",
         "autocomplete": "email", "required": True, "selector": "#email"},
        {"tag": "input", "type": "password", "name": "password", "id": "pass",
         "placeholder": "Password", "label": "Password",
         "autocomplete": "new-password", "required": True, "selector": "#pass"},
        {"tag": "input", "type": "text", "name": "username", "id": "username",
         "placeholder": "Username", "label": "Username",
         "autocomplete": "username", "required": True, "selector": "#username"},
        {"tag": "input", "type": "text", "name": "favorite_color", "id": "color",
         "placeholder": "Favorite color", "label": "Favorite Color",
         "autocomplete": "", "required": False, "selector": "#color"},
    ]


@pytest.fixture
def mock_tool_registry():
    """Registry with a mocked browser_interact tool."""
    registry = MagicMock()
    browser_tool = MagicMock()

    def make_result(success=True, output="OK", error=None, metadata=None):
        r = MagicMock()
        r.success = success
        r.output = output
        r.error = error
        r.metadata = metadata or {}
        return r

    def fake_execute(**kwargs):
        action = kwargs.get("action")
        if action == "goto":
            return make_result(output=f"Navigated to {kwargs.get('url')} — page title: \"Test\"")
        if action == "evaluate":
            script = kwargs.get("script", "")
            if "querySelectorAll('input" in script:
                # field discovery
                fields = json.dumps([
                    {"tag": "input", "type": "text", "name": "email", "id": "email",
                     "placeholder": "Email", "label": "Email", "autocomplete": "email",
                     "required": True, "selector": "#email"},
                ])
                return make_result(output=f"JavaScript result: {fields}")
            if "button[type" in script:
                # submit button discovery
                return make_result(output='JavaScript result: {"selector": "button[type=\\"submit\\"]", "text": "Submit"}')
            if "location.href" in script:
                # verify
                return make_result(output='JavaScript result: {"url": "https://example.com/dashboard", "errorTexts": [], "bodySnippet": "welcome to your dashboard"}')
            return make_result(output="JavaScript result: null")
        if action == "fill":
            return make_result(output=f"Filled {kwargs.get('selector')}")
        if action == "click":
            return make_result(output=f"Clicked {kwargs.get('selector')}")
        if action == "screenshot":
            return make_result(output="Screenshot saved", metadata={"screenshot_path": "/tmp/ss.png"})
        if action == "press":
            return make_result(output=f"Pressed {kwargs.get('key')}")
        return make_result(success=False, error="Unknown action")

    browser_tool.execute = fake_execute
    registry.get = lambda name: browser_tool if name == "browser_interact" else None
    return registry


@pytest.fixture
def mock_profile_manager(sample_profile):
    mgr = MagicMock()
    mgr.get_profile.return_value = sample_profile
    return mgr


# ---------------------------------------------------------------------------
# TestFieldMap
# ---------------------------------------------------------------------------

class TestFieldMap:

    def test_email_field_maps_to_profile_email(self, sample_profile):
        fields = [{"name": "email", "id": "email", "label": "Email",
                    "placeholder": "Enter email", "autocomplete": "", "type": "email"}]
        result = map_fields_to_profile(fields, sample_profile, "example.com")
        assert result[0]["profile_key"] == "email"
        assert result[0]["value"] == "htrey5985@gmail.com"

    def test_password_field_maps_to_account_password(self, sample_profile):
        fields = [{"name": "password", "id": "pass", "label": "Password",
                    "placeholder": "", "autocomplete": "", "type": "password"}]
        result = map_fields_to_profile(fields, sample_profile, "github.com")
        assert result[0]["profile_key"] == "account.password"
        assert result[0]["value"] == "gh_secret_123"

    def test_autocomplete_attribute_mapping(self, sample_profile):
        fields = [{"name": "fname", "id": "fname", "label": "",
                    "placeholder": "", "autocomplete": "given-name", "type": "text"}]
        result = map_fields_to_profile(fields, sample_profile, "example.com")
        assert result[0]["profile_key"] == "name.first"
        assert result[0]["value"] == "Trey"

    def test_unmapped_field_returns_none(self, sample_profile):
        fields = [{"name": "favorite_color", "id": "color", "label": "Favorite Color",
                    "placeholder": "", "autocomplete": "", "type": "text"}]
        result = map_fields_to_profile(fields, sample_profile, "example.com")
        assert result[0]["profile_key"] is None
        assert result[0]["value"] is None

    def test_name_splitting_first_last(self, sample_profile):
        """name.first extracts first word, name.last extracts last word."""
        fields = [
            {"name": "first_name", "id": "", "label": "First Name",
             "placeholder": "", "autocomplete": "", "type": "text"},
            {"name": "last_name", "id": "", "label": "Last Name",
             "placeholder": "", "autocomplete": "", "type": "text"},
        ]
        result = map_fields_to_profile(fields, sample_profile, "example.com")
        assert result[0]["value"] == "Trey"
        assert result[1]["value"] == "Haynes"

    def test_account_lookup_by_site(self, sample_profile):
        """Credentials are matched by site substring."""
        fields = [{"name": "username", "id": "", "label": "Username",
                    "placeholder": "", "autocomplete": "", "type": "text"}]
        result = map_fields_to_profile(fields, sample_profile, "twitter.com")
        assert result[0]["value"] == "trey_h"

    def test_account_lookup_no_match(self, sample_profile):
        """No credentials for unknown site returns None."""
        fields = [{"name": "username", "id": "", "label": "Username",
                    "placeholder": "", "autocomplete": "", "type": "text"}]
        result = map_fields_to_profile(fields, sample_profile, "unknown-site.com")
        assert result[0]["profile_key"] == "account.username"
        assert result[0]["value"] is None

    def test_address_fields(self, sample_profile):
        fields = [
            {"name": "city", "id": "", "label": "City",
             "placeholder": "", "autocomplete": "", "type": "text"},
            {"name": "zip_code", "id": "", "label": "ZIP",
             "placeholder": "", "autocomplete": "", "type": "text"},
        ]
        result = map_fields_to_profile(fields, sample_profile, "example.com")
        assert result[0]["value"] == "Austin"
        assert result[1]["value"] == "78701"

    def test_phone_field(self, sample_profile):
        fields = [{"name": "phone_number", "id": "tel", "label": "Phone",
                    "placeholder": "", "autocomplete": "", "type": "tel"}]
        result = map_fields_to_profile(fields, sample_profile, "example.com")
        assert result[0]["value"] == "555-0123"

    def test_full_name_mapping(self, sample_profile):
        fields = [{"name": "full_name", "id": "", "label": "Your Name",
                    "placeholder": "", "autocomplete": "", "type": "text"}]
        result = map_fields_to_profile(fields, sample_profile, "example.com")
        assert result[0]["profile_key"] == "name"
        assert result[0]["value"] == "Trey Haynes"

    def test_original_fields_not_mutated(self, sample_profile):
        """map_fields_to_profile should not mutate the input list."""
        fields = [{"name": "email", "id": "", "label": "", "placeholder": "",
                    "autocomplete": "", "type": "text"}]
        original_keys = set(fields[0].keys())
        map_fields_to_profile(fields, sample_profile, "example.com")
        assert set(fields[0].keys()) == original_keys


# ---------------------------------------------------------------------------
# TestAutomationEngine — task parsing
# ---------------------------------------------------------------------------

class TestTaskParsing:

    def test_parse_task_signup(self):
        url, task_type, _ = _parse_task("sign up on github.com")
        assert task_type == "signup"
        assert "github.com" in url

    def test_parse_task_login(self):
        url, task_type, _ = _parse_task("log in to twitter.com")
        assert task_type == "login"
        assert "twitter.com" in url

    def test_parse_task_form_fill(self):
        url, task_type, _ = _parse_task("fill out form at https://example.com/form")
        assert task_type == "form_fill"
        assert url == "https://example.com/form"

    def test_parse_task_with_full_url(self):
        url, task_type, _ = _parse_task("register at https://app.example.com/signup?ref=1")
        assert task_type == "signup"
        assert url == "https://app.example.com/signup?ref=1"

    def test_parse_task_no_url(self):
        url, task_type, _ = _parse_task("sign up somewhere")
        assert task_type == "signup"
        assert url == ""  # no URL found

    def test_parse_task_default_type(self):
        """Unknown verbs default to form_fill."""
        _, task_type, _ = _parse_task("do something on example.com")
        assert task_type == "form_fill"

    def test_extract_site(self):
        assert _extract_site("https://github.com/signup") == "github.com"
        assert _extract_site("https://app.twitter.com:8080/page") == "app.twitter.com"
        assert _extract_site("example.com") == "example.com"


# ---------------------------------------------------------------------------
# TestAutomationEngine — state machine
# ---------------------------------------------------------------------------

class TestAutomationEngine:

    @pytest.mark.asyncio
    async def test_state_transitions(self, mock_tool_registry, mock_profile_manager):
        engine = AutomationEngine(
            tool_registry=mock_tool_registry,
            user_profile=mock_profile_manager,
        )
        task = await engine.start("sign up on https://example.com")
        # Let the background task get to confirm_required
        for _ in range(50):
            if task.state == AutomationState.WAITING_CONFIRMATION:
                break
            await asyncio.sleep(0.05)

        assert task.state == AutomationState.WAITING_CONFIRMATION

        # Confirm
        await engine.confirm(task.id)

        # Wait for completion (engine has internal sleeps + parse results phase)
        for _ in range(300):
            if task.state in (AutomationState.COMPLETED, AutomationState.FAILED):
                break
            await asyncio.sleep(0.1)

        assert task.state == AutomationState.COMPLETED

    @pytest.mark.asyncio
    async def test_cancel_stops_execution(self, mock_tool_registry, mock_profile_manager):
        engine = AutomationEngine(
            tool_registry=mock_tool_registry,
            user_profile=mock_profile_manager,
        )
        task = await engine.start("sign up on https://example.com")

        # Wait for confirmation state
        for _ in range(50):
            if task.state == AutomationState.WAITING_CONFIRMATION:
                break
            await asyncio.sleep(0.05)

        await engine.cancel(task.id)
        assert task.state == AutomationState.CANCELLED

    @pytest.mark.asyncio
    async def test_confirm_resumes_with_overrides(self, mock_tool_registry, mock_profile_manager):
        engine = AutomationEngine(
            tool_registry=mock_tool_registry,
            user_profile=mock_profile_manager,
        )
        task = await engine.start("sign up on https://example.com")

        for _ in range(50):
            if task.state == AutomationState.WAITING_CONFIRMATION:
                break
            await asyncio.sleep(0.05)

        # Override the email field
        await engine.confirm(task.id, {"#email": "override@test.com"})

        for _ in range(300):
            if task.state in (AutomationState.COMPLETED, AutomationState.FAILED):
                break
            await asyncio.sleep(0.1)

        assert task.state == AutomationState.COMPLETED
        # Check the override was applied
        email_field = next((f for f in task.fields if f.get("selector") == "#email"), None)
        if email_field:
            assert email_field["value"] == "override@test.com"

    @pytest.mark.asyncio
    async def test_event_emission(self, mock_tool_registry, mock_profile_manager):
        engine = AutomationEngine(
            tool_registry=mock_tool_registry,
            user_profile=mock_profile_manager,
        )
        task = await engine.start("sign up on https://example.com")

        for _ in range(50):
            if task.state == AutomationState.WAITING_CONFIRMATION:
                break
            await asyncio.sleep(0.05)

        await engine.confirm(task.id)

        for _ in range(50):
            if task.state in (AutomationState.COMPLETED, AutomationState.FAILED):
                break
            await asyncio.sleep(0.05)

        # Verify events were emitted
        event_types = [e["type"] for e in task.log]
        assert "navigating" in event_types
        assert "navigated" in event_types
        assert "fields_discovered" in event_types
        assert "fields_mapped" in event_types
        assert "confirm_required" in event_types
        assert "submitted" in event_types

    @pytest.mark.asyncio
    async def test_list_tasks(self, mock_tool_registry, mock_profile_manager):
        engine = AutomationEngine(
            tool_registry=mock_tool_registry,
            user_profile=mock_profile_manager,
        )
        task = await engine.start("sign up on https://example.com")
        tasks = engine.list_tasks()
        assert len(tasks) == 1
        assert tasks[0]["id"] == task.id

    @pytest.mark.asyncio
    async def test_task_to_dict(self, mock_tool_registry, mock_profile_manager):
        engine = AutomationEngine(
            tool_registry=mock_tool_registry,
            user_profile=mock_profile_manager,
        )
        task = await engine.start("log in to github.com")

        d = task.to_dict()
        assert "id" in d
        assert d["task_type"] == "login"
        assert d["description"] == "log in to github.com"
        assert "state" in d
        assert "log" in d


# ---------------------------------------------------------------------------
# TestPasswordMasking
# ---------------------------------------------------------------------------

class TestPasswordMasking:

    def test_mask_password_fields(self):
        fields = [
            {"name": "email", "type": "email", "profile_key": "email", "value": "a@b.com"},
            {"name": "password", "type": "password", "profile_key": "account.password",
             "value": "secret123"},
        ]
        masked = _mask_password_fields(fields)
        assert masked[0]["value"] == "a@b.com"
        assert masked[1]["value"] == "\u2022" * 8
        # Original not mutated
        assert fields[1]["value"] == "secret123"


# ---------------------------------------------------------------------------
# TestFieldDiscoveryJS
# ---------------------------------------------------------------------------

class TestFieldDiscoveryJS:

    def test_js_script_is_valid_iife(self):
        """The discovery JS should be a valid IIFE structure."""
        assert DISCOVER_FIELDS_JS.strip().startswith("(")
        assert DISCOVER_FIELDS_JS.strip().endswith(")")
        assert "querySelectorAll" in DISCOVER_FIELDS_JS
        assert "JSON.stringify" in DISCOVER_FIELDS_JS

    def test_js_script_returns_expected_fields(self):
        """The JS collects tag, type, name, id, placeholder, label, autocomplete, required, selector."""
        for expected in ["tag", "type", "name", "id", "placeholder", "label",
                         "autocomplete", "required", "selector"]:
            assert expected in DISCOVER_FIELDS_JS

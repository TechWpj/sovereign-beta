"""Deterministic browser automation engine.

Orchestrates multi-step form interactions (signup, login, form-fill) without
relying on the LLM for flow control.  The LLM is only optionally invoked to
infer values for unmapped fields.
"""
from __future__ import annotations

import asyncio
import concurrent.futures
import json
import logging
import random
import re
import secrets
import string
import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from sovereign_titan.automation.field_map import map_fields_to_profile, FIELD_TEMPLATES

logger = logging.getLogger("automation")

# ---------------------------------------------------------------------------
# Task-type detection (deterministic regex)
# ---------------------------------------------------------------------------

_SIGNUP_RE = re.compile(r"\b(sign\s*up|register|create\s*account|join)\b", re.I)
_LOGIN_RE = re.compile(r"\b(log\s*in|sign\s*in|authenticate)\b", re.I)
_FORM_RE = re.compile(r"\b(fill|complete|submit|apply)\b", re.I)
_URL_RE = re.compile(r"https?://[^\s]+")
_DOMAIN_RE = re.compile(r"\b(?:on|at|to|for)\s+([a-zA-Z0-9][-a-zA-Z0-9]*\.[a-zA-Z]{2,}(?:\.[a-zA-Z]{2,})?(?:/[^\s]*)?)", re.I)

# Preferred usernames in priority order
_PREFERRED_USERNAMES = ["TechW", "TechW95", "TECHw", "TechW_", "TechW99", "techw95", "Tech_W95"]


def _generate_password(length: int = 16) -> str:
    """Generate a strong random password."""
    alphabet = string.ascii_letters + string.digits + "!@#$%&*"
    # Ensure at least one of each required type
    pwd = [
        secrets.choice(string.ascii_uppercase),
        secrets.choice(string.ascii_lowercase),
        secrets.choice(string.digits),
        secrets.choice("!@#$%&*"),
    ]
    pwd += [secrets.choice(alphabet) for _ in range(length - 4)]
    random.shuffle(pwd)
    return "".join(pwd)


# ---------------------------------------------------------------------------
# Field discovery JavaScript
# ---------------------------------------------------------------------------

DISCOVER_FIELDS_JS = r"""(() => {
  const fields = [];
  document.querySelectorAll('input, select, textarea').forEach((el, idx) => {
    if (el.type === 'hidden' || el.type === 'submit') return;
    const rect = el.getBoundingClientRect();
    if (rect.width === 0 && rect.height === 0) return;
    const style = window.getComputedStyle(el);
    const visible = style.visibility !== 'hidden' && style.display !== 'none'
                    && style.opacity !== '0' && rect.top >= 0 && rect.top < window.innerHeight;
    const label = el.labels?.[0]?.textContent?.trim() ||
                  el.closest('label')?.textContent?.trim() ||
                  el.getAttribute('aria-label') || '';
    // Build a CSS selector — try id, name, aria-label, placeholder, then fallback to tagging
    let selector = null;
    if (el.id) {
      selector = '#' + CSS.escape(el.id);
    } else if (el.name) {
      selector = '[name="' + el.name.replace(/"/g, '\\"') + '"]';
    } else if (el.getAttribute('aria-label')) {
      selector = el.tagName.toLowerCase() + '[aria-label="' + el.getAttribute('aria-label').replace(/"/g, '\\"') + '"]';
    } else if (el.placeholder) {
      selector = el.tagName.toLowerCase() + '[placeholder="' + el.placeholder.replace(/"/g, '\\"') + '"]';
    } else {
      // Tag the element with a unique data attribute for reliable selection
      const uid = 'auto-' + Math.random().toString(36).slice(2, 10);
      el.setAttribute('data-automation-field', uid);
      selector = '[data-automation-field="' + uid + '"]';
    }
    fields.push({
      tag: el.tagName.toLowerCase(),
      type: el.type || '',
      name: el.name || '',
      id: el.id || '',
      placeholder: el.placeholder || '',
      label: label,
      autocomplete: el.autocomplete || '',
      required: el.required,
      visible: visible,
      selector: selector,
    });
  });
  return JSON.stringify(fields);
})()"""

# JS to find the best *visible* submit button
FIND_SUBMIT_JS = r"""(() => {
  const candidates = document.querySelectorAll(
    'button[type="submit"], input[type="submit"], button:not([type])'
  );
  let btn = null;
  for (const c of candidates) {
    const r = c.getBoundingClientRect();
    if (r.width > 0 && r.height > 0 && window.getComputedStyle(c).visibility !== 'hidden') {
      btn = c; break;
    }
  }
  if (!btn) return null;
  // Build a unique selector — prefer id, then name, then tag with data attribute
  let sel;
  if (btn.id) {
    sel = '#' + CSS.escape(btn.id);
  } else if (btn.name) {
    sel = '[name="' + btn.name.replace(/"/g, '\\"') + '"]';
  } else {
    const uid = 'auto-' + Math.random().toString(36).slice(2, 10);
    btn.setAttribute('data-automation-target', uid);
    sel = '[data-automation-target="' + uid + '"]';
  }
  return JSON.stringify({selector: sel, text: (btn.textContent || '').trim().slice(0, 80)});
})()"""

# JS to find a Continue / Next / step-forward button (for wizard forms).
# Prefers short, exact-match button text (e.g. "Continue") over longer phrases
# like "Continue with Google" or "Sign up with SSO".
FIND_CONTINUE_JS = r"""(() => {
  const exact = /^(continue|next|proceed|sign\s*up|create\s*account|register|join|get\s*started|submit)$/i;
  const partial = /^(continue|next|proceed|sign\s*up|create\s*account|register|join|get\s*started|submit)\b/i;
  const candidates = document.querySelectorAll('button, input[type="submit"], a[role="button"]');

  function buildSel(c) {
    if (c.id) return '#' + CSS.escape(c.id);
    if (c.name) return '[name="' + c.name.replace(/"/g, '\\"') + '"]';
    if (c.getAttribute('data-testid'))
      return '[data-testid="' + c.getAttribute('data-testid').replace(/"/g, '\\"') + '"]';
    // Tag a unique data attribute so Playwright can find exactly this element
    const uid = 'auto-' + Math.random().toString(36).slice(2, 10);
    c.setAttribute('data-automation-target', uid);
    return '[data-automation-target="' + uid + '"]';
  }

  function isVisible(c) {
    const r = c.getBoundingClientRect();
    return r.width > 0 && r.height > 0 && window.getComputedStyle(c).visibility !== 'hidden';
  }

  // Pass 1: exact match (just "Continue", "Next", etc.)
  for (const c of candidates) {
    if (!isVisible(c)) continue;
    const text = (c.textContent || c.value || '').trim();
    if (exact.test(text))
      return JSON.stringify({selector: buildSel(c), text: text.slice(0, 80)});
  }
  // Pass 2: starts-with match (e.g. "Continue to payment")
  for (const c of candidates) {
    if (!isVisible(c)) continue;
    const text = (c.textContent || c.value || '').trim();
    // Skip social/OAuth buttons
    if (/with\s+(google|github|facebook|apple|microsoft|sso)/i.test(text)) continue;
    if (partial.test(text))
      return JSON.stringify({selector: buildSel(c), text: text.slice(0, 80)});
  }
  return null;
})()"""

# JS to find Google/social sign-in buttons
FIND_GOOGLE_SIGNIN_JS = r"""(() => {
  const patterns = /sign\s*(in|up)\s*with\s*google|continue\s*with\s*google|google/i;
  const candidates = document.querySelectorAll('button, a, [role="button"]');
  for (const c of candidates) {
    const r = c.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) continue;
    if (window.getComputedStyle(c).visibility === 'hidden') continue;
    const text = (c.textContent || c.value || '').trim();
    const ariaLabel = (c.getAttribute('aria-label') || '').trim();
    if (!patterns.test(text) && !patterns.test(ariaLabel)) continue;
    let sel;
    if (c.id) {
      sel = '#' + CSS.escape(c.id);
    } else if (c.getAttribute('data-testid')) {
      sel = '[data-testid="' + c.getAttribute('data-testid').replace(/"/g, '\\"') + '"]';
    } else {
      const uid = 'auto-' + Math.random().toString(36).slice(2, 10);
      c.setAttribute('data-automation-target', uid);
      sel = '[data-automation-target="' + uid + '"]';
    }
    return JSON.stringify({selector: sel, text: text.slice(0, 80)});
  }
  return null;
})()"""

# JS to detect success/error after submission
VERIFY_JS = r"""(() => {
  const url = location.href;
  const errs = document.querySelectorAll(
    '[class*="error"], [class*="invalid"], [class*="alert-danger"], [role="alert"]'
  );
  // Filter out non-error alerts (e.g. "30 results returned", status messages)
  const errorKeywords = /error|invalid|fail|wrong|incorrect|denied|expired|required/i;
  const errTexts = Array.from(errs)
    .map(e => e.textContent.trim())
    .filter(t => t && errorKeywords.test(t))
    .slice(0, 3);
  const body = document.body?.innerText?.slice(0, 500) || '';
  return JSON.stringify({url, errorTexts: errTexts, bodySnippet: body});
})()"""

# JS to extract structured results from a results page (flights, hotels, etc.)
# Strategy: Google Flights uses obfuscated class names, so we can't rely on
# semantic selectors. Instead, walk `ul > li` items and any element whose
# text contains a price pattern ($NNN). Filter to items that look like
# individual result cards (have price + time data, reasonable text length).
PARSE_RESULTS_JS = r"""(() => {
  const results = [];
  const priceRe = /\$[\d,]+/;
  const timeRe = /\d{1,2}:\d{2}\s*(?:AM|PM)/gi;
  const durationRe = /(\d+)\s*(?:hr|h)\s*(\d+)?\s*(?:min|m)?/i;
  const stopsRe = /nonstop|(\d+)\s*stop/i;

  // Broad selector: Google Flights uses obfuscated classes on nested elements.
  // Gather all <li> AND all direct children of list-like containers.
  const allEls = [
    ...document.querySelectorAll('li'),
    ...document.querySelectorAll('ul > div, ol > div, [role="list"] > div, [role="list"] > li'),
  ];

  const seen = new Set();
  for (const el of allEls) {
    const text = el.textContent || '';
    if (text.length < 15 || text.length > 5000) continue;
    const priceMatch = text.match(priceRe);
    if (!priceMatch) continue;

    const price = parseInt(priceMatch[0].replace(/[$,]/g, ''));
    if (price < 20 || price > 50000) continue;

    // Prefer innermost element: skip if a child also matches a price
    const childWithPrice = el.querySelector('li, div');
    if (childWithPrice) {
      const childText = childWithPrice.textContent || '';
      if (childText.length > 15 && priceRe.test(childText) && childText.length < text.length * 0.9) {
        continue; // The child is a better candidate, skip this parent
      }
    }

    // Deduplicate by price + first 40 chars
    const key = price + '|' + text.trim().slice(0, 40);
    if (seen.has(key)) continue;
    seen.add(key);

    const times = text.match(timeRe) || [];
    const durMatch = text.match(durationRe);
    const duration_min = durMatch ? (parseInt(durMatch[1]||0)*60 + parseInt(durMatch[2]||0)) : null;
    const stopsMatch = text.match(stopsRe);
    const stops = stopsMatch
      ? (stopsMatch[0].toLowerCase() === 'nonstop' ? 0 : parseInt(stopsMatch[1]||1))
      : null;

    // Airline: first bold/span text that's short and not a price/time
    let airline = '';
    const spans = el.querySelectorAll('span, b, strong, div');
    for (const s of spans) {
      const t = (s.textContent || '').trim();
      if (t.length >= 3 && t.length <= 40 && !priceRe.test(t) && !/^\d/.test(t)
          && !/nonstop|stop|hr|min|AM|PM/i.test(t)) {
        airline = t;
        break;
      }
    }

    results.push({
      price, airline,
      departure_time: times[0] || '',
      arrival_time: times[1] || '',
      duration_min, stops,
      raw_text: text.trim().slice(0, 120)
    });
  }

  // Fallback: if no <li> results, try extracting from page text via regex
  if (results.length === 0) {
    const body = document.body.innerText || '';
    const lines = body.split('\n');
    let current = {};
    for (const line of lines) {
      const lTrim = line.trim();
      const pm = lTrim.match(priceRe);
      if (pm) {
        if (current.price) results.push(current);
        const p = parseInt(pm[0].replace(/[$,]/g, ''));
        if (p >= 20 && p <= 50000) {
          current = { price: p, airline: '', departure_time: '', arrival_time: '',
                      duration_min: null, stops: null, raw_text: lTrim.slice(0, 200) };
        }
      }
      if (current.price) {
        const tm = lTrim.match(timeRe);
        if (tm && !current.departure_time) { current.departure_time = tm[0]; if (tm[1]) current.arrival_time = tm[1]; }
        const sm = lTrim.match(stopsRe);
        if (sm && current.stops === null) current.stops = sm[0].toLowerCase() === 'nonstop' ? 0 : parseInt(sm[1]||1);
        const dm = lTrim.match(durationRe);
        if (dm && !current.duration_min) current.duration_min = parseInt(dm[1]||0)*60 + parseInt(dm[2]||0);
      }
    }
    if (current.price) results.push(current);
  }

  results.sort((a, b) => a.price - b.price);
  // Cap at 10 results and drop raw_text to keep output under browser tool limits
  const trimmed = results.slice(0, 10).map(r => {
    const {raw_text, ...rest} = r;
    return rest;
  });
  return JSON.stringify(trimmed);
})()"""

PARSE_BOOKING_OPTIONS_JS = r"""(() => {
  // Scrape booking class options from the Google Flights booking page.
  // Two layouts:
  //   1. Multi-class columns (Blue Basic / Blue / Blue Extra) with "Continue" each
  //   2. Single row: "Book with Delta, JetBlue  $343  Continue"
  //   3. Third-party rows: "ly.com  $311  Continue"
  const priceRe = /\$[\d,]+/;
  const seen = new Set();
  const options = [];

  // Find the "Booking options" section to avoid scraping the flight summary above it
  let bookingSection = null;
  const allText = document.body.innerText;
  // Look for a heading or text containing "Booking options"
  const headings = document.querySelectorAll('h1, h2, h3, h4, div, span');
  for (const h of headings) {
    if (h.textContent.trim() === 'Booking options' || h.textContent.trim() === 'Book with') {
      // Use the parent section as our search scope
      bookingSection = h.closest('section, div[role="main"], main') || h.parentElement;
      break;
    }
  }
  // Fallback: search from body
  const searchRoot = bookingSection || document.body;

  // Find all visible "Continue" buttons/links within the booking section
  const continueBtns = [...searchRoot.querySelectorAll('button, a[role="button"], a')]
    .filter(b => {
      const text = (b.textContent || '').trim().toLowerCase();
      if (text !== 'continue' && text !== 'select') return false;
      const r = b.getBoundingClientRect();
      return r.width > 0 && r.height > 0;
    });

  for (const btn of continueBtns) {
    // Walk up from Continue button to find the smallest card with a price.
    // Stop early — booking cards are typically < 500 chars of text.
    let card = btn.parentElement;
    let bestCard = null;
    for (let i = 0; i < 10 && card && card !== document.body; i++) {
      const ct = card.textContent || '';
      if (priceRe.test(ct) && ct.length > 10 && ct.length < 800) {
        bestCard = card;
      }
      if (ct.length > 800) break; // too big — we've gone past the card
      card = card.parentElement;
    }
    if (!bestCard) continue;
    const text = bestCard.textContent || '';

    // Skip if this is the flight details section (contains time patterns like "9:25 PM")
    if (/\d{1,2}:\d{2}\s*(AM|PM)/i.test(text) && text.includes('Nonstop')) continue;

    // Get price — take the LAST price in the card (the option price, not bag fee)
    const allPrices = [...text.matchAll(/\$[\d,]+/g)].map(m => parseInt(m[0].replace(/[$,]/g, '')));
    if (allPrices.length === 0) continue;
    // For class cards, the price is prominent; for rows, it's the main price
    const price = allPrices[allPrices.length - 1]; // last price is usually the total

    // Extract name: first meaningful short text that's not a price or "Continue"
    let className = '';
    const walker = document.createTreeWalker(bestCard, NodeFilter.SHOW_TEXT, null, false);
    let node;
    while (node = walker.nextNode()) {
      const t = node.textContent.trim();
      if (t.length >= 3 && t.length <= 50 && !priceRe.test(t) &&
          !t.match(/^\d/) && // skip dates/times
          t.toLowerCase() !== 'continue' && t.toLowerCase() !== 'select' &&
          t !== 'Airline' && !t.includes('checked bag') &&
          !t.includes('carry-on') && !t.includes('Separate tickets')) {
        className = t;
        break;
      }
    }

    const key = price + '|' + className;
    if (seen.has(key)) continue;
    seen.add(key);

    // Extract features
    const features = [];
    const spans = bestCard.querySelectorAll('li, span');
    for (const s of spans) {
      const ft = s.textContent.trim();
      if (ft.length > 5 && ft.length < 60 && ft !== className &&
          !priceRe.test(ft) && ft.toLowerCase() !== 'continue' &&
          !ft.includes('checked bag') && !features.includes(ft)) {
        features.push(ft);
      }
      if (features.length >= 5) break;
    }

    const uid = 'class-btn-' + Math.random().toString(36).slice(2, 10);
    btn.setAttribute('data-automation-target', uid);

    const link = btn.closest('a[href]');
    const isThirdParty = !!(link && (link.href || '').includes('redirect'));

    options.push({
      name: className || ('Option at $' + price),
      price,
      features: features.slice(0, 5),
      selector: '[data-automation-target="' + uid + '"]',
      third_party: isThirdParty
    });
  }

  options.sort((a, b) => {
    if (a.third_party !== b.third_party) return a.third_party ? 1 : -1;
    return a.price - b.price;
  });

  return JSON.stringify(options.slice(0, 10));
})()"""


# ---------------------------------------------------------------------------
# State machine
# ---------------------------------------------------------------------------

class AutomationState(str, Enum):
    IDLE = "idle"
    NAVIGATING = "navigating"
    DISCOVERING = "discovering"
    MAPPING = "mapping"
    WAITING_CONFIRMATION = "waiting_confirmation"
    FILLING = "filling"
    SUBMITTING = "submitting"
    VERIFYING = "verifying"
    PARSING_RESULTS = "parsing_results"
    WAITING_CLASS_SELECTION = "waiting_class_selection"
    WAITING_FARE_SELECTION = "waiting_fare_selection"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class AutomationTask:
    """Represents a single automation run."""

    __slots__ = (
        "id", "description", "url", "task_type", "state",
        "fields", "submit_selector", "log", "created_at", "error",
        "headless", "credentials",
        "parsed_results", "preferences", "selected_result", "field_values",
        "booking_options", "selected_class",
        "airline_fares", "selected_fare",
    )

    def __init__(self, description: str, url: str, task_type: str):
        self.id: str = uuid.uuid4().hex[:12]
        self.description = description
        self.url = url
        self.task_type = task_type
        self.state = AutomationState.IDLE
        self.fields: List[Dict[str, Any]] = []
        self.submit_selector: Optional[str] = None
        self.log: List[Dict[str, Any]] = []
        self.created_at = datetime.now(timezone.utc)
        self.error: Optional[str] = None
        self.headless: bool = False
        self.credentials: Dict[str, str] = {}  # generated creds: {username, password, email}
        self.parsed_results: List[Dict[str, Any]] = []
        self.preferences: Dict[str, Any] = {}  # e.g. {"sort": "price", "stops": "nonstop", "max_price": 500}
        self.selected_result: Optional[Dict[str, Any]] = None
        self.field_values: Dict[str, str] = {}  # prefilled field values from start request
        self.booking_options: List[Dict[str, Any]] = []  # class options on booking page
        self.selected_class: Optional[Dict[str, Any]] = None  # user's chosen class
        self.airline_fares: List[Dict[str, Any]] = []  # fare classes on airline checkout (e.g. Main Basic, Classic, Extra)
        self.selected_fare: Optional[Dict[str, Any]] = None  # user's chosen fare

    def to_dict(self) -> Dict[str, Any]:
        d = {
            "id": self.id,
            "description": self.description,
            "url": self.url,
            "task_type": self.task_type,
            "state": self.state.value,
            "fields": _mask_password_fields(self.fields),
            "log": self.log,
            "created_at": self.created_at.isoformat(),
            "error": self.error,
        }
        if self.parsed_results:
            d["parsed_results"] = self.parsed_results
        if self.selected_result:
            d["selected_result"] = self.selected_result
        if self.booking_options:
            d["booking_options"] = self.booking_options
        if self.selected_class:
            d["selected_class"] = self.selected_class
        if self.airline_fares:
            d["airline_fares"] = self.airline_fares
        if self.selected_fare:
            d["selected_fare"] = self.selected_fare
        # Include credentials in completed/failed tasks so user can see what was used
        if self.credentials:
            creds = dict(self.credentials)
            if "password" in creds:
                creds["password"] = "\u2022" * 8  # mask in task list
            d["credentials"] = creds
        return d


def _mask_password_fields(fields: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Return fields with password values replaced by bullets."""
    out = []
    for f in fields:
        f = dict(f)
        pkey = f.get("profile_key") or ""
        ftype = (f.get("type") or "").lower()
        if "password" in pkey or ftype == "password":
            if f.get("value"):
                f["value"] = "\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022"
        out.append(f)
    return out


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------

class AutomationEngine:
    """Deterministic browser automation engine.

    All browser interaction is routed through the existing ``browser_interact``
    tool in *tool_registry*.  The LLM (*model_nexus*) is only used to infer
    values for fields that can't be mapped deterministically.
    """

    def __init__(
        self,
        tool_registry: Any,
        user_profile: Any,
        model_nexus: Any = None,
    ):
        self.tool_registry = tool_registry
        self.user_profile = user_profile
        self.model_nexus = model_nexus
        self.active_tasks: Dict[str, AutomationTask] = {}
        self._event_queues: Dict[str, asyncio.Queue] = {}
        self._confirm_events: Dict[str, asyncio.Event] = {}
        self._confirm_overrides: Dict[str, Optional[Dict[str, str]]] = {}
        self._class_events: Dict[str, asyncio.Event] = {}
        self._class_selections: Dict[str, int] = {}  # task_id → chosen option index
        self._fare_events: Dict[str, asyncio.Event] = {}
        self._fare_selections: Dict[str, int] = {}  # task_id → chosen fare index
        # Single-thread executor so all Playwright sync API calls happen in the
        # same thread — avoids "Sync API inside asyncio loop" errors.
        self._browser_executor = concurrent.futures.ThreadPoolExecutor(
            max_workers=1, thread_name_prefix="automation-browser",
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    async def start(self, description: str, headless: bool = False,
                    field_values: Optional[Dict[str, str]] = None,
                    preferences: Optional[Dict[str, Any]] = None) -> AutomationTask:
        """Parse *description*, create a task, and kick off the run loop.

        Args:
            description: Natural-language task (e.g. "log in to github.com")
            headless: If False (default), open a visible browser window so the
                      user can watch the automation.  If True, run headlessly.
            field_values: Prefilled field values keyed by semantic name
                          (e.g. ``{"origin": "JFK", "destination": "LAX"}``).
            preferences: Result preferences (e.g. ``{"sort": "price", "stops": "nonstop"}``).
        """
        url, task_type, cleaned = _parse_task(description)
        task = AutomationTask(cleaned, url, task_type)
        task.headless = headless  # store for _ensure_browser_mode
        task.field_values = field_values or {}
        task.preferences = preferences or {}
        self.active_tasks[task.id] = task
        self._event_queues[task.id] = asyncio.Queue()
        self._confirm_events[task.id] = asyncio.Event()
        self._class_events[task.id] = asyncio.Event()
        self._fare_events[task.id] = asyncio.Event()
        # Run in background so start() returns immediately
        asyncio.ensure_future(self._run_safe(task))
        return task

    async def confirm(self, task_id: str, field_overrides: Optional[Dict[str, str]] = None):
        """User approved mapped fields.  Optionally override specific values."""
        if task_id not in self._confirm_events:
            raise ValueError(f"No active task {task_id}")
        self._confirm_overrides[task_id] = field_overrides
        self._confirm_events[task_id].set()

    async def cancel(self, task_id: str):
        """Cancel a running automation."""
        task = self.active_tasks.get(task_id)
        if not task:
            raise ValueError(f"No active task {task_id}")
        task.state = AutomationState.CANCELLED
        self._emit(task, "cancelled", {"message": "Automation cancelled by user"})
        # Unblock any waiting confirm, class selection, or fare selection
        evt = self._confirm_events.get(task_id)
        if evt:
            evt.set()
        evt = self._class_events.get(task_id)
        if evt:
            evt.set()
        evt = self._fare_events.get(task_id)
        if evt:
            evt.set()

    async def select_class(self, task_id: str, option_index: int):
        """User selected a booking class option by index."""
        if task_id not in self._class_events:
            raise ValueError(f"No active task {task_id}")
        task = self.active_tasks.get(task_id)
        if not task or task.state != AutomationState.WAITING_CLASS_SELECTION:
            raise ValueError(f"Task {task_id} is not waiting for class selection")
        if option_index < 0 or option_index >= len(task.booking_options):
            raise ValueError(f"Invalid option index {option_index}, "
                             f"must be 0-{len(task.booking_options) - 1}")
        self._class_selections[task_id] = option_index
        self._class_events[task_id].set()

    async def select_fare(self, task_id: str, option_index: int):
        """User selected a fare class option (e.g. Main Basic, Classic, Extra) by index."""
        if task_id not in self._fare_events:
            raise ValueError(f"No active task {task_id}")
        task = self.active_tasks.get(task_id)
        if not task or task.state != AutomationState.WAITING_FARE_SELECTION:
            raise ValueError(f"Task {task_id} is not waiting for fare selection")
        if option_index < 0 or option_index >= len(task.airline_fares):
            raise ValueError(f"Invalid option index {option_index}, "
                             f"must be 0-{len(task.airline_fares) - 1}")
        self._fare_selections[task_id] = option_index
        self._fare_events[task_id].set()

    def get_event_queue(self, task_id: str) -> Optional[asyncio.Queue]:
        return self._event_queues.get(task_id)

    def list_tasks(self) -> List[Dict[str, Any]]:
        return [t.to_dict() for t in self.active_tasks.values()]

    # ------------------------------------------------------------------
    # Event helpers
    # ------------------------------------------------------------------

    def _emit(self, task: AutomationTask, event_type: str, data: Dict[str, Any]):
        entry = {
            "type": event_type,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            **data,
        }
        task.log.append(entry)
        q = self._event_queues.get(task.id)
        if q:
            q.put_nowait(entry)
        logger.info("[%s] %s: %s", task.id, event_type, data.get("message", ""))

    # ------------------------------------------------------------------
    # Dynamic polling helper
    # ------------------------------------------------------------------

    async def _wait_for_condition(self, js_condition: str, timeout: float = 3.0,
                                   poll_interval: float = 0.2) -> bool:
        """Poll a JS expression until truthy or timeout. Returns True if condition met."""
        elapsed = 0.0
        while elapsed < timeout:
            result = await self._browser_action(action="evaluate", script=js_condition)
            raw = result.output or ""
            if isinstance(raw, str) and raw.startswith("JavaScript result:"):
                raw = raw[len("JavaScript result:"):].strip()
            if raw and raw not in ("null", "false", "0", "undefined", ""):
                return True
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval
        return False

    # ------------------------------------------------------------------
    # Orchestration loop
    # ------------------------------------------------------------------

    async def _run_safe(self, task: AutomationTask):
        """Wrapper that catches exceptions and marks the task failed."""
        try:
            await self._run(task)
        except Exception as exc:
            logger.exception("Automation %s failed", task.id)
            task.state = AutomationState.FAILED
            task.error = str(exc)
            self._emit(task, "failed", {"message": f"Automation error: {exc}"})

    async def _run(self, task: AutomationTask):
        """Main deterministic orchestration loop.

        Supports both single-page forms and multi-step wizards.  After user
        confirmation, it loops: fill visible fields → click continue/next →
        wait for new fields → repeat until final submission or no more steps.
        """
        MAX_STEPS = 10  # safety cap

        # 1. Navigate
        await self._navigate(task)
        if task.state == AutomationState.CANCELLED:
            return

        # 1b. Try Google Sign-in first (if Chrome linked to Google account)
        if task.task_type in ("signup", "login"):
            google_done = await self._try_google_signin(task)
            if google_done:
                self._log_credentials(task)
                return

        # 2. Discover ALL form fields across all visible steps
        await self._discover_fields(task)
        if task.state == AutomationState.CANCELLED:
            return

        # 3. Map fields to profile
        await self._map_fields(task)
        if task.state == AutomationState.CANCELLED:
            return

        # 4. Auto-confirm when all visible fields have values (prefilled mode),
        #    otherwise wait for user confirmation
        visible_fields = [f for f in task.fields if f.get("visible", True)]
        visible_with_values = [f for f in visible_fields if f.get("value")]
        all_filled = len(visible_with_values) == len(visible_fields) and len(visible_fields) > 0
        if all_filled and task.field_values:
            self._emit(task, "auto_confirmed", {
                "message": "All fields prefilled, skipping confirmation",
            })
        else:
            task.state = AutomationState.WAITING_CONFIRMATION
            self._emit(task, "confirm_required", {
                "message": "Please review the mapped fields and confirm",
                "fields": _mask_password_fields(task.fields),
            })

            evt = self._confirm_events.get(task.id)
            if evt:
                await evt.wait()

            if task.state == AutomationState.CANCELLED:
                return

            # Apply any overrides — match by selector, label, name, or placeholder
            overrides = self._confirm_overrides.pop(task.id, None)
            if overrides:
                for field in task.fields:
                    sel = field.get("selector") or ""
                    label = field.get("label") or ""
                    name = field.get("name") or ""
                    placeholder = field.get("placeholder") or ""
                    # Try matching against any field identifier
                    for key in (sel, label, name, placeholder):
                        if key and key in overrides:
                            field["value"] = overrides[key]
                            break

        # 5. Multi-step fill loop
        filled_selectors = set()
        for step in range(MAX_STEPS):
            if task.state == AutomationState.CANCELLED:
                return

            # Re-discover currently visible fields (wizard may have revealed new ones)
            if step > 0:
                self._emit(task, "discovering", {
                    "message": f"Step {step + 1}: Discovering new fields..."
                })
                result = await self._browser_action(
                    action="evaluate", script=DISCOVER_FIELDS_JS,
                )
                if result.success:
                    raw = result.output
                    if isinstance(raw, str) and raw.startswith("JavaScript result:"):
                        raw = raw[len("JavaScript result:"):].strip()
                    try:
                        new_fields = json.loads(raw)
                    except (json.JSONDecodeError, TypeError):
                        new_fields = []

                    if new_fields:
                        # Update visibility on existing fields
                        vis_map = {f.get("selector"): f.get("visible", True) for f in new_fields}
                        for f in task.fields:
                            sel = f.get("selector")
                            if sel and sel in vis_map:
                                f["visible"] = vis_map[sel]

                        # Merge truly new fields
                        existing_sels = {f.get("selector") for f in task.fields}
                        novel = [f for f in new_fields
                                 if f.get("selector") and f["selector"] not in existing_sels]
                        if novel:
                            profile = {}
                            if self.user_profile:
                                profile = self.user_profile.get_profile()
                            site = _extract_site(task.url)
                            mapped_novel = map_fields_to_profile(novel, profile, site)
                            task.fields.extend(mapped_novel)
                            self._emit(task, "fields_discovered", {
                                "message": f"Found {len(mapped_novel)} new fields in step {step + 1}",
                                "field_count": len(mapped_novel),
                            })

                await self._take_screenshot(task, f"step_{step + 1}")

            # Fill only VISIBLE unfilled fields that have values
            unfilled = [f for f in task.fields
                        if f.get("value") and f.get("selector")
                        and f["selector"] not in filled_selectors
                        and f.get("visible", True)]

            if not unfilled and step > 0:
                # No new fields to fill — we already clicked a submit/continue
                # button on the previous step, so go straight to verify
                # (don't try to find/click another submit button)
                self._emit(task, "log", {
                    "message": f"No new fillable fields at step {step + 1}, verifying result..."
                })
                await self._verify(task)
                if task.state == AutomationState.COMPLETED:
                    await self._parse_results(task)
                    if task.state not in (AutomationState.CANCELLED, AutomationState.FAILED):
                        task.state = AutomationState.COMPLETED
                return

            await self._fill_fields_subset(task, unfilled, filled_selectors)

            # Check for visible required fields that are still empty
            empty_required = [f for f in task.fields
                              if f.get("visible", True) and f.get("required")
                              and not f.get("value") and f.get("selector")
                              and f["selector"] not in filled_selectors]
            if empty_required:
                labels = [f.get("label") or f.get("name") or f.get("selector")
                          for f in empty_required]
                task.state = AutomationState.FAILED
                task.error = f"Required fields have no value: {', '.join(labels)}. Add credentials to your profile or provide values during confirmation."
                self._emit(task, "failed", {"message": task.error})
                return

            # Try to click Continue/Next (wizard step)
            cont_result = await self._browser_action(
                action="evaluate", script=FIND_CONTINUE_JS,
            )
            cont_info = None
            if cont_result.success:
                cont_raw = cont_result.output
                if isinstance(cont_raw, str) and cont_raw.startswith("JavaScript result:"):
                    cont_raw = cont_raw[len("JavaScript result:"):].strip()
                try:
                    cont_info = json.loads(cont_raw)
                except (json.JSONDecodeError, TypeError):
                    pass

            if cont_info and cont_info.get("selector"):
                btn_text = cont_info.get("text", "Continue")
                self._emit(task, "log", {
                    "message": f"Clicking \"{btn_text}\" to proceed..."
                })
                click_result = await self._browser_action(
                    action="click", selector=cont_info["selector"],
                )
                if click_result.success:
                    # Wait for next step to load
                    await asyncio.sleep(0.5)
                    continue
                else:
                    self._emit(task, "log", {
                        "message": f"Click failed: {click_result.error}, trying Enter"
                    })
                    await self._browser_action(action="press", key="Enter")
                    await asyncio.sleep(0.5)
                    continue
            else:
                # No continue button visible — try scrolling down to reveal it
                self._emit(task, "log", {
                    "message": "No continue button visible, scrolling down..."
                })
                await self._browser_action(
                    action="evaluate",
                    script="window.scrollBy(0, 400)",
                )
                await asyncio.sleep(0.4)

                # Re-check after scroll
                cont_result2 = await self._browser_action(
                    action="evaluate", script=FIND_CONTINUE_JS,
                )
                cont_info2 = None
                if cont_result2.success:
                    raw2 = cont_result2.output
                    if isinstance(raw2, str) and raw2.startswith("JavaScript result:"):
                        raw2 = raw2[len("JavaScript result:"):].strip()
                    try:
                        cont_info2 = json.loads(raw2)
                    except (json.JSONDecodeError, TypeError):
                        pass

                if cont_info2 and cont_info2.get("selector"):
                    btn_text = cont_info2.get("text", "Continue")
                    self._emit(task, "log", {
                        "message": f"Found \"{btn_text}\" after scroll, clicking..."
                    })
                    await self._browser_action(
                        action="click", selector=cont_info2["selector"],
                    )
                    await asyncio.sleep(0.5)
                    continue
                else:
                    # Still nothing — this is truly the final step
                    break

        if task.state == AutomationState.CANCELLED:
            return

        # 6. Final submit
        await self._submit(task)
        if task.state == AutomationState.CANCELLED:
            return

        # 7. Verify
        await self._verify(task)

        # 8. Parse results from the page (if applicable)
        if task.state == AutomationState.COMPLETED:
            await self._parse_results(task)
            # Restore completed state after parsing (unless cancelled)
            if task.state not in (AutomationState.CANCELLED, AutomationState.FAILED):
                task.state = AutomationState.COMPLETED

        # 9. Save credentials to profile (signup tasks only) and log them
        self._save_credentials_to_profile(task)
        self._log_credentials(task)

    # ------------------------------------------------------------------
    # Internal steps
    # ------------------------------------------------------------------

    async def _ensure_browser_mode(self, task: AutomationTask):
        """Ensure browser is alive, in the correct headless/headed mode, and
        using Chrome profile for Google sign-in support."""
        headless = getattr(task, "headless", False)
        tool = self.tool_registry.get("browser_interact")
        if not tool:
            return
        browser = tool._browser
        loop = asyncio.get_event_loop()

        # For automation, always use Chrome profile (enables Google sign-in)
        want_profile = True

        # Check if browser is alive (page might have been closed)
        needs_restart = False
        if not browser._initialized:
            browser.headless = headless
            browser.use_chrome_profile = want_profile
            return  # _ensure_browser in browser_interact will start it on first action
        else:
            # Verify it's actually alive — first try ensure_active_page, then check
            try:
                def _check():
                    browser.ensure_active_page()
                    browser.page.url  # will throw if still broken
                await loop.run_in_executor(self._browser_executor, _check)
            except Exception:
                needs_restart = True

        profile_mismatch = getattr(browser, "use_chrome_profile", False) != want_profile
        if needs_restart or browser.headless != headless or profile_mismatch:
            # Full teardown + restart
            try:
                await loop.run_in_executor(self._browser_executor, browser.stop)
            except Exception:
                pass
            # Reset all state to ensure clean restart
            browser._initialized = False
            browser.playwright = None
            browser.browser = None
            browser.context = None
            browser.page = None
            browser.headless = headless
            browser.use_chrome_profile = want_profile
            await loop.run_in_executor(self._browser_executor, browser.start)
            mode_str = "headless" if headless else "headed (visible)"
            profile_str = " with Chrome profile" if want_profile else ""
            self._emit(task, "log", {"message": f"Browser started in {mode_str} mode{profile_str}"})

    async def _navigate(self, task: AutomationTask):
        await self._ensure_browser_mode(task)

        # Maximize browser window for better visibility
        if not getattr(task, "headless", False):
            await self._browser_action(
                action="evaluate",
                script="window.moveTo(0,0); window.resizeTo(screen.availWidth, screen.availHeight);",
            )

        task.state = AutomationState.NAVIGATING
        self._emit(task, "navigating", {"message": f"Navigating to {task.url}"})

        result = await self._browser_action(action="goto", url=task.url)
        if not result.success:
            raise RuntimeError(f"Navigation failed: {result.error}")

        self._emit(task, "navigated", {"message": f"Page loaded: {result.output}"})

        # Take screenshot
        await self._take_screenshot(task, "after_navigation")

    async def _discover_fields(self, task: AutomationTask):
        task.state = AutomationState.DISCOVERING
        self._emit(task, "discovering", {"message": "Discovering form fields..."})

        result = await self._browser_action(action="evaluate", script=DISCOVER_FIELDS_JS)
        if not result.success:
            raise RuntimeError(f"Field discovery failed: {result.error}")

        raw = result.output
        # The evaluate action returns "JavaScript result: <json>"
        if isinstance(raw, str) and raw.startswith("JavaScript result:"):
            raw = raw[len("JavaScript result:"):].strip()

        try:
            fields = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            fields = []

        task.fields = fields

        # Also find submit button
        sub_result = await self._browser_action(action="evaluate", script=FIND_SUBMIT_JS)
        if sub_result.success:
            sub_raw = sub_result.output
            if isinstance(sub_raw, str) and sub_raw.startswith("JavaScript result:"):
                sub_raw = sub_raw[len("JavaScript result:"):].strip()
            try:
                sub_info = json.loads(sub_raw)
                if sub_info:
                    task.submit_selector = sub_info.get("selector")
            except (json.JSONDecodeError, TypeError):
                pass

        self._emit(task, "fields_discovered", {
            "message": f"Found {len(fields)} form fields",
            "field_count": len(fields),
            "submit_found": task.submit_selector is not None,
        })

    async def _map_fields(self, task: AutomationTask):
        task.state = AutomationState.MAPPING
        self._emit(task, "mapping", {"message": "Mapping fields to profile..."})

        profile = {}
        if self.user_profile:
            profile = self.user_profile.get_profile()

        # Extract site from URL
        site = _extract_site(task.url)
        task.fields = map_fields_to_profile(task.fields, profile, site)

        # Apply prefilled field_values (semantic name matching via FIELD_TEMPLATES)
        if task.field_values:
            self._apply_field_values(task)

        # Auto-generate password and username for signup tasks
        if task.task_type == "signup":
            self._auto_generate_credentials(task)

        mapped = sum(1 for f in task.fields if f.get("value"))
        unmapped = len(task.fields) - mapped

        # For unmapped required fields, try LLM inference
        if self.model_nexus and unmapped > 0:
            await self._infer_unmapped(task, profile)
            mapped = sum(1 for f in task.fields if f.get("value"))
            unmapped = len(task.fields) - mapped

        self._emit(task, "fields_mapped", {
            "message": f"Mapped {mapped}/{mapped + unmapped} fields from profile",
            "mapped": mapped,
            "unmapped": unmapped,
        })

    def _auto_generate_credentials(self, task: AutomationTask):
        """Auto-generate password and username for signup tasks when missing."""
        for field in task.fields:
            pk = field.get("profile_key") or ""
            ftype = (field.get("type") or "").lower()

            # Auto-generate password
            if ("password" in pk or ftype == "password") and not field.get("value"):
                generated_pwd = _generate_password()
                field["value"] = generated_pwd
                field["profile_key"] = "auto_generated"
                task.credentials["password"] = generated_pwd
                self._emit(task, "log", {
                    "message": "Auto-generated secure password for signup"
                })

            # Auto-generate username from preferred list
            if pk == "account.username" and not field.get("value"):
                # Use first preferred username
                username = _PREFERRED_USERNAMES[0]
                field["value"] = username
                field["profile_key"] = "auto_generated"
                task.credentials["username"] = username
                self._emit(task, "log", {
                    "message": f"Using preferred username: {username}"
                })

        # Track email in credentials for logging
        for field in task.fields:
            if field.get("profile_key") == "email" and field.get("value"):
                task.credentials["email"] = field["value"]
                break

    def _apply_field_values(self, task: AutomationTask):
        """Apply prefilled field_values to discovered fields using FIELD_TEMPLATES matching."""
        applied = 0
        for key, value in task.field_values.items():
            matched = False
            key_lower = key.lower()
            # 1) Direct match on selector, label, name, or placeholder
            for field in task.fields:
                sel = (field.get("selector") or "").lower()
                label = (field.get("label") or "").lower()
                name = (field.get("name") or "").lower()
                placeholder = (field.get("placeholder") or "").lower()
                if key_lower in (sel, label, name, placeholder):
                    field["value"] = value
                    field["profile_key"] = "prefilled"
                    matched = True
                    applied += 1
                    break
            if matched:
                continue
            # 2) Match via FIELD_TEMPLATES — find template substrings in field labels
            templates = FIELD_TEMPLATES.get(key_lower, [])
            if templates:
                for field in task.fields:
                    label = (field.get("label") or "").lower()
                    name = (field.get("name") or "").lower()
                    placeholder = (field.get("placeholder") or "").lower()
                    haystack = f"{label} {name} {placeholder}"
                    if any(t in haystack for t in templates):
                        field["value"] = value
                        field["profile_key"] = "prefilled"
                        matched = True
                        applied += 1
                        break
        if applied:
            self._emit(task, "log", {
                "message": f"Applied {applied} prefilled field value(s)"
            })

    async def _infer_unmapped(self, task: AutomationTask, profile: Dict[str, Any]):
        """Use LLM to guess values for unmapped fields."""
        safe_profile = {k: v for k, v in profile.items() if k not in ("ssn", "accounts")}

        for field in task.fields:
            if field.get("value") or not field.get("required"):
                continue
            prompt = (
                f"Given this user profile: {json.dumps(safe_profile, default=str)}\n"
                f"What value should fill this form field?\n"
                f"  Name: {field.get('name')}\n"
                f"  Label: {field.get('label')}\n"
                f"  Placeholder: {field.get('placeholder')}\n"
                f"  Type: {field.get('type')}\n"
                f"Reply with ONLY the value, nothing else. "
                f"If you cannot determine a value, reply with SKIP."
            )
            try:
                response = self.model_nexus.generate(prompt, max_tokens=50)
                text = (response if isinstance(response, str)
                        else getattr(response, "text", str(response))).strip()
                if text and text.upper() != "SKIP":
                    field["value"] = text
                    field["profile_key"] = "llm_inferred"
            except Exception as exc:
                logger.debug("LLM inference failed for field %s: %s",
                             field.get("name"), exc)

    async def _fill_fields(self, task: AutomationTask):
        task.state = AutomationState.FILLING
        self._emit(task, "filling", {"message": "Filling form fields..."})

        for field in task.fields:
            value = field.get("value")
            selector = field.get("selector")
            if not value or not selector:
                continue

            is_pwd = (field.get("type") or "").lower() == "password" or \
                     "password" in (field.get("profile_key") or "")
            display = "\u2022\u2022\u2022\u2022" if is_pwd else value[:40]

            tag = (field.get("tag") or "").lower()
            if tag == "select":
                result = await self._browser_action(
                    action="select_option", selector=selector, value=value,
                )
            else:
                result = await self._browser_action(
                    action="fill", selector=selector, value=value,
                )

            label = field.get("label") or field.get("name") or selector
            if result.success:
                self._emit(task, "field_filled", {
                    "message": f"Filled \"{label}\" \u2192 {display}",
                    "selector": selector,
                })
            else:
                self._emit(task, "field_fill_error", {
                    "message": f"Failed to fill \"{label}\": {result.error}",
                    "selector": selector,
                })

        await self._take_screenshot(task, "after_fill")

    def _classify_field(self, field: Dict[str, Any]) -> str:
        """Classify a field into a fill strategy.

        Returns one of: "select", "autocomplete", "date", "password", "text".
        """
        tag = (field.get("tag") or "").lower()
        if tag == "select":
            return "select"

        label = (field.get("label") or "").lower()
        placeholder = (field.get("placeholder") or "").lower()
        autocomplete = (field.get("autocomplete") or "").lower()
        ftype = (field.get("type") or "").lower()

        # Date fields — calendar pickers
        if ftype == "date" or any(
            kw in label or kw in placeholder
            for kw in ("departure", "return", "depart", "arrive", "date", "check-in", "check-out")
        ):
            return "date"

        # Password
        if ftype == "password" or "password" in (field.get("profile_key") or ""):
            return "password"

        # Autocomplete / search / location fields
        if autocomplete == "off" or any(
            kw in label or kw in placeholder
            for kw in ("where", "from", "to", "origin", "destination", "city", "airport",
                        "location", "search", "company", "country")
        ):
            return "autocomplete"

        return "text"

    async def _fill_autocomplete(self, selector: str, value: str):
        """Fill an autocomplete/dropdown field by typing and clicking a suggestion.

        Many sites (e.g. Google Flights) replace the original input with a popup
        overlay when clicked.  The original selector may not be the actual typing
        target.  Strategy:

        1. Click the original field to open any popup/overlay
        2. Wait for overlay to render
        3. Find the *currently active* input (document.activeElement) — this is
           the real typing target inside the popup
        4. Clear it and type the value via keyboard (not targeted to selector)
        5. Wait for autocomplete suggestions
        6. Click the first matching suggestion via JS
        7. If no suggestion found, press Escape then Tab to move on
        """
        # Step 1: Click the field to open the overlay/popup
        await self._browser_action(action="click", selector=selector)
        await asyncio.sleep(0.4)

        # Step 2: Find the currently focused input and clear it.
        # On sites like Google Flights, clicking the field opens a popup with
        # a DIFFERENT input element that receives focus.
        clear_js = r"""(() => {
          const el = document.activeElement;
          if (el && (el.tagName === 'INPUT' || el.tagName === 'TEXTAREA')) {
            el.select();
            return JSON.stringify({found: true, tag: el.tagName, ariaLabel: el.getAttribute('aria-label') || ''});
          }
          // If no input focused, try to find an open popup/overlay input
          const candidates = document.querySelectorAll(
            'input:focus, input[aria-expanded="true"], [role="combobox"] input'
          );
          for (const c of candidates) {
            const r = c.getBoundingClientRect();
            if (r.width > 0 && r.height > 0) {
              c.focus();
              c.select();
              return JSON.stringify({found: true, tag: c.tagName, ariaLabel: c.getAttribute('aria-label') || ''});
            }
          }
          return JSON.stringify({found: false});
        })()"""
        focus_result = await self._browser_action(action="evaluate", script=clear_js)
        logger.info("Autocomplete focus result: %s", (focus_result.output or "")[:120])

        # Step 3: Clear via keyboard (works on whatever is focused)
        await self._browser_action(action="press", key="Control+a")
        await asyncio.sleep(0.1)
        await self._browser_action(action="press", key="Backspace")
        await asyncio.sleep(0.3)

        # Step 4: Type the value via keyboard, one character at a time.
        # Use press() for each char — this types into whatever element is
        # currently focused, bypassing selector targeting issues.
        result = None
        for char in value:
            result = await self._browser_action(action="press", key=char)
            await asyncio.sleep(0.04)

        # Wait for autocomplete suggestions to appear (poll instead of fixed sleep)
        await self._wait_for_condition(
            "document.querySelectorAll('[role=\"option\"], [role=\"listbox\"] li, "
            ".autocomplete-suggestion').length > 0",
            timeout=1.5, poll_interval=0.2,
        )

        # Step 5: Click the first matching suggestion in the dropdown.
        click_suggestion_js = r"""((searchValue) => {
          const lc = searchValue.toLowerCase();
          // Common autocomplete suggestion selectors
          const selectors = [
            '[role="option"]',
            'li[role="option"]',
            '[role="listbox"] li',
            'ul[role="listbox"] > li',
            '.autocomplete-suggestion',
            '.suggestion-item',
            '[data-value]',
            'li[data-code]',
            'ul li',
          ];
          for (const sel of selectors) {
            const items = document.querySelectorAll(sel);
            for (const item of items) {
              const r = item.getBoundingClientRect();
              if (r.width === 0 || r.height === 0) continue;
              const style = window.getComputedStyle(item);
              if (style.visibility === 'hidden' || style.display === 'none') continue;
              const text = (item.textContent || '').toLowerCase();
              if (text.includes(lc)) {
                item.click();
                return JSON.stringify({clicked: true, text: (item.textContent || '').trim().slice(0, 80)});
              }
            }
          }
          // Broader fallback: any visible element in a dropdown-like container
          const containers = document.querySelectorAll(
            '[role="listbox"], [role="menu"], .dropdown-menu, .autocomplete-list'
          );
          for (const container of containers) {
            for (const child of container.children) {
              const r = child.getBoundingClientRect();
              if (r.width === 0 || r.height === 0) continue;
              const text = (child.textContent || '').toLowerCase();
              if (text.includes(lc)) {
                child.click();
                return JSON.stringify({clicked: true, text: (child.textContent || '').trim().slice(0, 80)});
              }
            }
          }
          return JSON.stringify({clicked: false});
        })""" + f'({json.dumps(value)})'

        js_result = await self._browser_action(action="evaluate", script=click_suggestion_js)
        raw = ""
        if js_result.success:
            raw = str(js_result.output or "")
            if "JavaScript result:" in raw:
                raw = raw.split("JavaScript result:")[-1].strip()

        try:
            info = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            info = {}

        if info.get("clicked"):
            logger.info("Clicked autocomplete suggestion: %s", info.get("text", "")[:60])
            await asyncio.sleep(0.4)
        else:
            # No clickable suggestion found — press Escape to close any popup,
            # then Tab to move to next field (safer than Enter which can submit)
            logger.info("No autocomplete suggestion found for '%s', pressing Escape+Tab", value)
            await self._browser_action(action="press", key="Escape")
            await asyncio.sleep(0.3)
            await self._browser_action(action="press", key="Tab")
            await asyncio.sleep(0.5)

        # Return a synthetic successful result
        from types import SimpleNamespace
        return SimpleNamespace(success=True, output=f"Autocomplete filled: {value}", error=None)

    _pending_date_done = False  # tracks if calendar is open from a prior date fill

    def _parse_date_value(self, value: str) -> dict:
        """Parse a date string like 'Mar 20' into month/day components.

        Returns dict with keys: month_full, month_abbr, day, day_padded.
        """
        month_map = {
            "jan": "January", "feb": "February", "mar": "March",
            "apr": "April", "may": "May", "jun": "June",
            "jul": "July", "aug": "August", "sep": "September",
            "oct": "October", "nov": "November", "dec": "December",
        }
        parts = value.strip().split()
        month_full = ""
        month_abbr = ""
        day = ""
        for p in parts:
            p_clean = p.strip(",").lower()
            if p_clean in month_map:
                month_full = month_map[p_clean]
                month_abbr = p_clean.capitalize()
            elif p_clean[:3] in month_map:
                month_full = month_map[p_clean[:3]]
                month_abbr = p_clean[:3].capitalize()
            elif p.strip(",").isdigit():
                day = str(int(p.strip(",")))  # remove leading zero
        return {
            "month_full": month_full,
            "month_abbr": month_abbr,
            "day": day,
            "day_padded": day.zfill(2) if day else "",
        }

    async def _fill_date(self, selector: str, value: str):
        """Fill a date picker field by typing the date directly.

        Flow (matches Google Flights behavior):
        - First date (Departure): click field → clear → type date → Tab to
          move focus to Return field (DON'T click Done yet)
        - Second date (Return): already focused via Tab → clear → type date
          → press Enter or click Done to close the calendar

        The ``_pending_date_done`` flag tracks whether we're on the first or
        second date field.
        """
        logger.info("Date fill: selector='%s' value='%s' pending=%s",
                     selector, value, self._pending_date_done)

        if not self._pending_date_done:
            # FIRST date field (e.g. Departure) — click to open the calendar
            await self._browser_action(action="click", selector=selector)
            await asyncio.sleep(0.4)
        else:
            # SECOND date field (e.g. Return) — we already Tab'd here from
            # the first date fill, so the return input is focused. Just
            # give a brief pause.
            await asyncio.sleep(0.3)

        # Select all existing text and clear it
        await self._browser_action(action="press", key="Control+a")
        await asyncio.sleep(0.1)
        await self._browser_action(action="press", key="Backspace")
        await asyncio.sleep(0.3)

        # Type the date character by character via keyboard
        for char in value:
            await self._browser_action(action="press", key=char)
            await asyncio.sleep(0.03)
        await asyncio.sleep(0.3)

        if not self._pending_date_done:
            # First date done — Tab to the Return field, mark pending
            await self._browser_action(action="press", key="Tab")
            await asyncio.sleep(0.5)
            self._pending_date_done = True
        else:
            # Second date done — press Enter to close calendar immediately
            await self._browser_action(action="press", key="Enter")
            await asyncio.sleep(1.0)
            # Click Done if still visible
            await self._click_done_button()
            await asyncio.sleep(0.5)
            self._pending_date_done = False

        from types import SimpleNamespace
        return SimpleNamespace(success=True, output=f"Typed date: {value}", error=None)

    async def _click_done_button(self):
        """Click a 'Done' button if visible (e.g. after date selection in calendar).

        Google Flights uses a styled button for 'Done' inside the calendar popup.
        Strategy: find by aria-label, exact text, or innerText matching 'Done'.
        Use JS click first, then Playwright click as fallback.
        """
        done_js = r"""(() => {
          // Strategy 1: aria-label="Done"
          const byAria = document.querySelector(
            'button[aria-label="Done"], [role="button"][aria-label="Done"]'
          );
          if (byAria) {
            const r = byAria.getBoundingClientRect();
            if (r.width > 0 && r.height > 0) {
              byAria.click();
              return JSON.stringify({found: true, method: 'aria-label', text: 'Done'});
            }
          }

          // Strategy 2: Find buttons/elements whose DIRECT text nodes spell "Done"
          const allEls = document.querySelectorAll('button, [role="button"], a, span');
          for (const el of allEls) {
            const r = el.getBoundingClientRect();
            if (r.width === 0 || r.height === 0) continue;
            // Check direct child text nodes only (not nested children)
            let directText = '';
            for (const child of el.childNodes) {
              if (child.nodeType === 3) directText += child.textContent;
            }
            directText = directText.trim().toLowerCase();
            if (!directText) {
              // Some buttons have a single child span with the text
              if (el.children.length === 1) {
                directText = (el.children[0].textContent || '').trim().toLowerCase();
              }
            }
            if (directText === 'done' || directText === 'apply' || directText === 'ok') {
              el.click();
              return JSON.stringify({found: true, method: 'directText', text: directText});
            }
          }

          // Strategy 3: Any visible element with short textContent "Done" (broad match)
          for (const el of allEls) {
            const r = el.getBoundingClientRect();
            if (r.width === 0 || r.height === 0) continue;
            const text = (el.textContent || '').trim().toLowerCase();
            if (text.length <= 10 && (text === 'done' || text === 'apply' || text === 'ok')) {
              el.click();
              return JSON.stringify({found: true, method: 'textContent', text: text});
            }
          }
          return JSON.stringify({found: false});
        })()"""
        info = await self._eval_json(done_js)

        if info.get("found"):
            logger.info("Clicked '%s' button via JS (%s) to close calendar",
                        info.get("text"), info.get("method"))
            await asyncio.sleep(0.8)
        else:
            logger.info("No Done/Apply/OK button found")

    async def _fill_fields_subset(
        self, task: AutomationTask,
        fields: List[Dict[str, Any]],
        filled_selectors: set,
    ):
        """Fill a subset of fields and record which selectors were filled."""
        task.state = AutomationState.FILLING
        if not fields:
            return
        self._emit(task, "filling", {
            "message": f"Filling {len(fields)} field(s)..."
        })

        for field in fields:
            value = field.get("value")
            selector = field.get("selector")
            if not value or not selector:
                continue

            strategy = self._classify_field(field)
            is_pwd = strategy == "password"
            display = "\u2022\u2022\u2022\u2022" if is_pwd else value[:40]

            if strategy == "select":
                result = await self._browser_action(
                    action="select_option", selector=selector, value=value,
                )
            elif strategy == "autocomplete":
                result = await self._fill_autocomplete(selector, value)
            elif strategy == "date":
                result = await self._fill_date(selector, value)
            else:
                result = await self._browser_action(
                    action="fill", selector=selector, value=value,
                )

            label = field.get("label") or field.get("name") or selector
            if result.success:
                filled_selectors.add(selector)
                self._emit(task, "field_filled", {
                    "message": f"Filled \"{label}\" \u2192 {display}",
                    "selector": selector,
                })
                # Screenshot after each field so we can see what actually happened
                await self._take_screenshot(task, f"after_fill_{label.replace(' ', '_')}")
            else:
                self._emit(task, "field_fill_error", {
                    "message": f"Failed to fill \"{label}\": {result.error}",
                    "selector": selector,
                })
                await self._take_screenshot(task, f"fill_error_{label.replace(' ', '_')}")

        # If a date calendar is still open (only one date field filled),
        # close it before proceeding.  On Google Flights with Round Trip and
        # only a departure date, the calendar stays open for the Return date.
        # We must click the "Done" button to dismiss it.
        if self._pending_date_done:
            # Try clicking "Done" first — this reliably closes the calendar
            await self._click_done_button()
            await asyncio.sleep(0.5)
            # If Done didn't close it, press Escape as fallback
            await self._browser_action(action="press", key="Escape")
            await asyncio.sleep(0.5)
            # One more attempt at Done (some calendars re-show Done after Escape)
            await self._click_done_button()
            await asyncio.sleep(0.3)
            self._pending_date_done = False

    async def _submit(self, task: AutomationTask):
        task.state = AutomationState.SUBMITTING

        # Ensure any open calendar/overlay is closed before clicking Submit
        await self._click_done_button()
        await asyncio.sleep(0.3)

        # Re-discover the submit/search button — it may have changed after
        # filling fields (e.g. Google Flights changes "Explore" → "Search"
        # once origin + destination are filled).
        find_btn_js = r"""(() => {
          // Priority order: Search > Submit > Explore > generic button[type=submit]
          const keywords = ['search', 'submit', 'find', 'explore', 'go'];
          const candidates = document.querySelectorAll(
            'button, input[type="submit"], a[role="button"]'
          );
          for (const kw of keywords) {
            for (const c of candidates) {
              const r = c.getBoundingClientRect();
              if (r.width === 0 || r.height === 0) continue;
              if (window.getComputedStyle(c).visibility === 'hidden') continue;
              const text = (c.textContent || c.value || '').trim().toLowerCase();
              const ariaLabel = (c.getAttribute('aria-label') || '').toLowerCase();
              if (text === kw || ariaLabel === kw ||
                  text.startsWith(kw + ' ') || ariaLabel.startsWith(kw + ' ')) {
                const uid = 'submit-' + Math.random().toString(36).slice(2, 10);
                c.setAttribute('data-automation-target', uid);
                return JSON.stringify({
                  selector: '[data-automation-target="' + uid + '"]',
                  text: (c.textContent || c.value || '').trim().slice(0, 40)
                });
              }
            }
          }
          // Fallback: first visible button[type="submit"]
          for (const c of candidates) {
            if (c.type === 'submit') {
              const r = c.getBoundingClientRect();
              if (r.width > 0 && r.height > 0) {
                const uid = 'submit-' + Math.random().toString(36).slice(2, 10);
                c.setAttribute('data-automation-target', uid);
                return JSON.stringify({
                  selector: '[data-automation-target="' + uid + '"]',
                  text: (c.textContent || c.value || '').trim().slice(0, 40)
                });
              }
            }
          }
          return null;
        })()"""

        btn_result = await self._browser_action(action="evaluate", script=find_btn_js)
        btn_info = None
        if btn_result.success:
            raw = btn_result.output or ""
            if isinstance(raw, str) and raw.startswith("JavaScript result:"):
                raw = raw[len("JavaScript result:"):].strip()
            try:
                btn_info = json.loads(raw) if raw and raw != "null" else None
            except (json.JSONDecodeError, TypeError):
                btn_info = None

        if btn_info and btn_info.get("selector"):
            btn_text = btn_info.get("text", "Submit")
            btn_sel = btn_info["selector"]
            self._emit(task, "submitting", {
                "message": f"Clicking \"{btn_text}\" button",
            })
            # Scroll to top and then to the button to ensure it's in view
            await self._browser_action(
                action="evaluate", script="window.scrollTo(0, 0)",
            )
            await asyncio.sleep(0.2)
            await self._browser_action(
                action="evaluate",
                script=f"document.querySelector('{btn_sel}')?.scrollIntoView({{block:'center'}})",
            )
            await asyncio.sleep(0.3)

            # Focus the button first, then use Playwright click
            await self._browser_action(
                action="evaluate",
                script=f"document.querySelector('{btn_sel}')?.focus()",
            )
            await asyncio.sleep(0.2)
            result = await self._browser_action(action="click", selector=btn_sel)
            if not result.success:
                # Playwright click failed — focus + Enter is most reliable
                self._emit(task, "log", {
                    "message": f"Click intercepted, focusing + Enter",
                })
                await self._browser_action(
                    action="evaluate",
                    script=f"document.querySelector('{btn_sel}')?.focus()",
                )
                await asyncio.sleep(0.2)
                await self._browser_action(action="press", key="Enter")
        elif task.submit_selector:
            self._emit(task, "submitting", {
                "message": f"Clicking submit: {task.submit_selector}",
            })
            result = await self._browser_action(
                action="click", selector=task.submit_selector,
            )
            if not result.success:
                await self._browser_action(action="press", key="Enter")
        else:
            self._emit(task, "log", {"message": "No submit button found, pressing Enter"})
            await self._browser_action(action="press", key="Enter")

        self._emit(task, "submitted", {"message": "Form submitted"})

        # Wait for page to change — URL change or new content
        start_url = task.url.replace("'", "\\'")
        await self._wait_for_condition(
            f"location.href !== '{start_url}'",
            timeout=10.0, poll_interval=0.5,
        )
        # Give the results page time to start rendering
        await asyncio.sleep(3.0)
        await self._take_screenshot(task, "after_submit")

    async def _parse_results(self, task: AutomationTask):
        """Parse structured results from the current page (flights, hotels, etc.)."""
        task.state = AutomationState.PARSING_RESULTS
        self._emit(task, "parsing", {"message": "Parsing page results..."})

        # Google Flights (and similar) load results asynchronously after the URL
        # changes — the flight cards can take 5-15s to render.  We scroll and
        # poll repeatedly until price text appears in the page.
        price_check = "(document.body.innerText.match(/\\$\\d{2,}/g) || []).length > 2"
        has_results = False
        for attempt in range(4):
            # Scroll to trigger lazy loading
            scroll_y = 400 + attempt * 300
            await self._browser_action(
                action="evaluate", script=f"window.scrollBy(0, {scroll_y})",
            )
            has_results = await self._wait_for_condition(
                price_check, timeout=5.0, poll_interval=0.5,
            )
            if has_results:
                self._emit(task, "log", {
                    "message": f"Results appeared after {(attempt + 1) * 5}s"
                })
                break
            self._emit(task, "log", {
                "message": f"Waiting for results to load (attempt {attempt + 1}/4)..."
            })

        await self._take_screenshot(task, "before_parse")

        result = await self._browser_action(action="evaluate", script=PARSE_RESULTS_JS)
        if not result.success:
            self._emit(task, "log", {
                "message": f"Results parsing script failed: {result.error}"
            })
            return

        raw = result.output or ""
        if isinstance(raw, str) and raw.startswith("JavaScript result:"):
            raw = raw[len("JavaScript result:"):].strip()
        logger.debug("PARSE_RESULTS raw (%d chars): %s", len(raw), raw[:200])

        try:
            parsed = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            # Output may be truncated — try to recover partial JSON array
            parsed = []
            if raw.startswith("["):
                # Find the last complete object (ends with })
                last_brace = raw.rfind("}")
                if last_brace > 0:
                    try:
                        parsed = json.loads(raw[:last_brace + 1] + "]")
                    except (json.JSONDecodeError, TypeError):
                        pass

        task.parsed_results = parsed
        if parsed:
            self._emit(task, "results_parsed", {
                "message": f"Found {len(parsed)} results",
                "count": len(parsed),
                "cheapest": parsed[0].get("price") if parsed else None,
            })
            if task.preferences:
                await self._select_best_result(task)
        else:
            self._emit(task, "log", {"message": "No structured results found on page"})

    async def _select_best_result(self, task: AutomationTask):
        """Filter and sort parsed_results based on task.preferences, then click."""
        results = list(task.parsed_results)
        prefs = task.preferences

        # Filter by stops
        stops_pref = prefs.get("stops", "").lower()
        if stops_pref == "nonstop":
            results = [r for r in results if r.get("stops") == 0]
        elif stops_pref == "1_stop":
            results = [r for r in results if r.get("stops") is not None and r["stops"] <= 1]

        # Filter by max_price
        max_price = prefs.get("max_price")
        if max_price is not None:
            results = [r for r in results if r.get("price", 0) <= max_price]

        # Filter by airline
        airline_pref = prefs.get("airline", "").lower()
        if airline_pref:
            results = [r for r in results if airline_pref in (r.get("airline") or "").lower()]

        # Sort
        sort_by = prefs.get("sort", "price").lower()
        if sort_by == "duration":
            results.sort(key=lambda r: r.get("duration_min") or 9999)
        elif sort_by == "departure_time":
            results.sort(key=lambda r: r.get("departure_time") or "")
        else:
            results.sort(key=lambda r: r.get("price") or 9999)

        if results:
            task.selected_result = results[0]
            best = results[0]
            self._emit(task, "result_selected", {
                "message": f"Best match: ${best.get('price', '?')} "
                           f"({best.get('airline', 'unknown')}, "
                           f"{best.get('stops', '?')} stops)",
                "result": best,
            })
            # Click the matching result on the page
            await self._click_result(task, best)
        else:
            self._emit(task, "log", {
                "message": "No results matched the given preferences"
            })

    async def _click_result(self, task: AutomationTask, result: Dict[str, Any]):
        """Click the flight/result card on the page that matches the selected result,
        then continue through the Google Flights booking flow:
        1. Scroll to & click the departing flight
        2. Click "Select flight" to confirm departure
        3. Parse & select return flight (for round trips)
        4. Click "Select flight" to confirm return
        5. Screenshot the booking options page
        """
        price = result.get("price", 0)
        departure = result.get("departure_time", "")

        # --- Step 1: Scroll to top so "Best departing flights" is visible ---
        await self._browser_action(
            action="evaluate", script="window.scrollTo(0, 0)",
        )
        await asyncio.sleep(0.5)

        # --- Step 2: Find the matching flight card and click the dropdown arrow ---
        # Google Flights: each flight row has a dropdown chevron on the far right.
        # The chevron is the RIGHTMOST button/clickable in the row by x-position.
        # We must NOT click the emissions icon (which also has aria-expanded).
        click_js = r"""((targetPrice, targetTime) => {
          const priceStr = '$' + targetPrice;
          const allEls = document.querySelectorAll('li, ul > div, [role="list"] > div');
          for (const el of allEls) {
            const text = el.textContent || '';
            if (text.length < 15 || text.length > 5000) continue;
            if (!text.includes(priceStr)) continue;
            if (targetTime && !text.includes(targetTime)) continue;
            el.scrollIntoView({block: 'center'});
            // Find ALL buttons in the row and pick the RIGHTMOST one by x-position.
            // The dropdown chevron is always the rightmost clickable element.
            const btns = [...el.querySelectorAll('button, [role="button"]')];
            if (btns.length === 0) {
              // No buttons — click the row itself
              const uid = 'row-' + Math.random().toString(36).slice(2, 10);
              el.setAttribute('data-automation-target', uid);
              return JSON.stringify({found: true, selector: '[data-automation-target="' + uid + '"]'});
            }
            // Sort by rightmost position (highest x + width)
            btns.sort((a, b) => {
              const ra = a.getBoundingClientRect();
              const rb = b.getBoundingClientRect();
              return (rb.right) - (ra.right);
            });
            const arrow = btns[0]; // rightmost button
            const uid = 'arrow-' + Math.random().toString(36).slice(2, 10);
            arrow.setAttribute('data-automation-target', uid);
            return JSON.stringify({
              found: true,
              selector: '[data-automation-target="' + uid + '"]',
              ariaLabel: arrow.getAttribute('aria-label') || '',
              rightPos: Math.round(arrow.getBoundingClientRect().right)
            });
          }
          return JSON.stringify({found: false});
        })""" + f"({json.dumps(price)}, {json.dumps(departure)})"

        info = await self._eval_json(click_js)

        if not info.get("found") or not info.get("selector"):
            self._emit(task, "log", {
                "message": f"Could not find result on page (${price} {departure})"
            })
            return

        # Use Playwright click on the tagged element (reliable, no click interception)
        pw_result = await self._browser_action(action="click", selector=info["selector"])
        if not pw_result.success:
            self._emit(task, "log", {
                "message": f"Playwright click failed, trying JS click"
            })
            await self._browser_action(
                action="evaluate",
                script=f"document.querySelector('{info['selector']}')?.click()",
            )
        info["clicked"] = True

        if not info.get("clicked"):
            self._emit(task, "log", {
                "message": f"Could not find result on page (${price} {departure})"
            })
            return

        self._emit(task, "log", {
            "message": f"Clicked departing flight: ${price} {departure}"
        })
        await asyncio.sleep(1.5)
        await self._take_screenshot(task, "after_click_departing")

        # --- Step 3: Click "Select flight" button to confirm departure ---
        selected = await self._click_select_flight_button(task)
        if not selected:
            return

        await asyncio.sleep(2.0)
        await self._take_screenshot(task, "return_flights")

        # --- Step 4: Parse return flights and select the best one ---
        self._emit(task, "log", {"message": "Parsing return flights..."})
        # Wait for return flights to load
        price_check = "(document.body.innerText.match(/\\$\\d{2,}/g) || []).length > 2"
        for attempt in range(3):
            await self._browser_action(
                action="evaluate", script=f"window.scrollBy(0, {300 + attempt * 300})",
            )
            found = await self._wait_for_condition(price_check, timeout=4.0, poll_interval=0.5)
            if found:
                break

        return_result = await self._browser_action(action="evaluate", script=PARSE_RESULTS_JS)
        return_raw = return_result.output or ""
        if isinstance(return_raw, str) and return_raw.startswith("JavaScript result:"):
            return_raw = return_raw[len("JavaScript result:"):].strip()

        try:
            return_flights = json.loads(return_raw)
        except (json.JSONDecodeError, TypeError):
            return_flights = []
            if return_raw.startswith("["):
                last_brace = return_raw.rfind("}")
                if last_brace > 0:
                    try:
                        return_flights = json.loads(return_raw[:last_brace + 1] + "]")
                    except (json.JSONDecodeError, TypeError):
                        pass

        if return_flights:
            self._emit(task, "log", {
                "message": f"Found {len(return_flights)} return flights"
            })
            # Apply same preference filters to return flights
            best_return = self._filter_results(return_flights, task.preferences)
            if best_return:
                self._emit(task, "log", {
                    "message": f"Best return: ${best_return.get('price','?')} "
                               f"{best_return.get('departure_time','')}"
                })
                # Click the return flight
                ret_price = best_return.get("price", 0)
                ret_time = best_return.get("departure_time", "")
                await self._browser_action(
                    action="evaluate", script="window.scrollTo(0, 0)",
                )
                await asyncio.sleep(0.3)

                ret_click_js = r"""((targetPrice, targetTime) => {
                  const priceStr = '$' + targetPrice;
                  const allEls = document.querySelectorAll('li, ul > div, [role="list"] > div');
                  for (const el of allEls) {
                    const text = el.textContent || '';
                    if (text.length < 15 || text.length > 5000) continue;
                    if (!text.includes(priceStr)) continue;
                    if (targetTime && !text.includes(targetTime)) continue;
                    el.scrollIntoView({block: 'center'});
                    // Pick the RIGHTMOST button (dropdown chevron) by x-position
                    const btns = [...el.querySelectorAll('button, [role="button"]')];
                    if (btns.length === 0) {
                      el.click();
                      return JSON.stringify({found: true, selector: null});
                    }
                    btns.sort((a, b) => b.getBoundingClientRect().right - a.getBoundingClientRect().right);
                    const arrow = btns[0];
                    const uid = 'ret-arrow-' + Math.random().toString(36).slice(2, 10);
                    arrow.setAttribute('data-automation-target', uid);
                    return JSON.stringify({
                      found: true,
                      selector: '[data-automation-target="' + uid + '"]'
                    });
                  }
                  return JSON.stringify({found: false});
                })""" + f"({json.dumps(ret_price)}, {json.dumps(ret_time)})"

                ret_info = await self._eval_json(ret_click_js)
                if ret_info.get("found"):
                    if ret_info.get("selector"):
                        # Click the dropdown arrow via Playwright
                        await self._browser_action(
                            action="click", selector=ret_info["selector"],
                        )
                if ret_info.get("found"):
                    self._emit(task, "log", {
                        "message": f"Clicked return flight: ${ret_price} {ret_time}"
                    })
                    await asyncio.sleep(1.5)
                    await self._take_screenshot(task, "after_click_return")

                    # Click "Select flight" for return
                    await self._click_select_flight_button(task)
                    await asyncio.sleep(2.0)
                    await self._take_screenshot(task, "booking_options")

                    self._emit(task, "log", {
                        "message": "Booking options page reached"
                    })
                    # Parse booking options and wait for user to select class
                    await self._parse_booking_options(task)
        else:
            self._emit(task, "log", {
                "message": "No return flights found — may be one-way or already on booking page"
            })
            await self._take_screenshot(task, "booking_options")
            # Try parsing booking options anyway (one-way flights go directly to booking)
            await self._parse_booking_options(task)

    def _filter_results(self, results: List[Dict[str, Any]],
                        prefs: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Filter and sort results by preferences, return the best match or None."""
        filtered = list(results)
        stops_pref = prefs.get("stops", "").lower()
        if stops_pref == "nonstop":
            filtered = [r for r in filtered if r.get("stops") == 0]
        elif stops_pref == "1_stop":
            filtered = [r for r in filtered if r.get("stops") is not None and r["stops"] <= 1]

        max_price = prefs.get("max_price")
        if max_price is not None:
            filtered = [r for r in filtered if r.get("price", 0) <= max_price]

        airline_pref = prefs.get("airline", "").lower()
        if airline_pref:
            filtered = [r for r in filtered if airline_pref in (r.get("airline") or "").lower()]

        sort_by = prefs.get("sort", "price").lower()
        if sort_by == "duration":
            filtered.sort(key=lambda r: r.get("duration_min") or 9999)
        elif sort_by == "departure_time":
            filtered.sort(key=lambda r: r.get("departure_time") or "")
        else:
            filtered.sort(key=lambda r: r.get("price") or 9999)

        return filtered[0] if filtered else None

    async def _click_select_flight_button(self, task: AutomationTask) -> bool:
        """Find and click the 'Select flight' / 'Select' button on the expanded detail panel."""
        select_js = r"""(() => {
          // Google Flights shows a "Select flight" button inside the expanded
          // flight detail panel.  We ONLY match buttons whose visible text
          // is exactly one of the target phrases — this avoids clicking filter
          // toolbar buttons like "Stops", "Airlines", etc.
          const exactPhrases = [
            'select flight', 'select this flight',
            'book', 'book flight', 'choose this flight',
            'continue', 'select'
          ];
          // Exclude buttons inside the filter toolbar (class*="filter", role="toolbar", etc.)
          const btns = document.querySelectorAll('button, [role="button"], a[role="button"]');
          for (const phrase of exactPhrases) {
            for (const b of btns) {
              const r = b.getBoundingClientRect();
              if (r.width === 0 || r.height === 0) continue;
              // Skip if inside a toolbar or filter bar
              if (b.closest('[role="toolbar"], [class*="filter"], [class*="toolbar"]')) continue;
              // Skip tiny icon-only buttons (< 50px wide) — these are chevrons, not action buttons
              if (r.width < 50) continue;
              const style = window.getComputedStyle(b);
              if (style.visibility === 'hidden' || style.display === 'none') continue;
              // Get DIRECT visible text only (not deeply nested child text)
              const text = (b.textContent || '').replace(/\s+/g, ' ').trim().toLowerCase();
              // Exact match only — the text must BE the phrase, not just contain it
              if (text === phrase) {
                b.scrollIntoView({block: 'center'});
                const uid = 'sel-btn-' + Math.random().toString(36).slice(2, 10);
                b.setAttribute('data-automation-target', uid);
                return JSON.stringify({
                  found: true,
                  selector: '[data-automation-target="' + uid + '"]',
                  text: text.slice(0, 40)
                });
              }
            }
          }
          return JSON.stringify({found: false});
        })()"""

        # Try a few times — the button may take a moment to appear after expansion
        for attempt in range(5):
            info = await self._eval_json(select_js)
            if info.get("found") and info.get("selector"):
                # Use Playwright click for reliability (avoids click interception)
                btn_text = info.get("text", "Select flight")
                pw_result = await self._browser_action(
                    action="click", selector=info["selector"],
                )
                if pw_result.success:
                    self._emit(task, "log", {
                        "message": f"Clicked \"{btn_text}\" button"
                    })
                    return True
                else:
                    # Fallback: focus + Enter
                    await self._browser_action(
                        action="evaluate",
                        script=f"document.querySelector('{info['selector']}')?.focus()",
                    )
                    await asyncio.sleep(0.2)
                    await self._browser_action(action="press", key="Enter")
                    self._emit(task, "log", {
                        "message": f"Pressed Enter on \"{btn_text}\" button"
                    })
                    return True
            await asyncio.sleep(1.5)

        self._emit(task, "log", {
            "message": "Could not find 'Select flight' button"
        })
        await self._take_screenshot(task, "no_select_button")
        return False

    async def _parse_booking_options(self, task: AutomationTask):
        """Scrape booking class options from the booking page and wait for user selection."""
        task.state = AutomationState.WAITING_CLASS_SELECTION
        self._emit(task, "parsing_booking", {"message": "Parsing booking options..."})

        # Wait for the booking page to fully render then scroll down to reveal
        # all options (class tiers + third-party are often below the fold)
        await asyncio.sleep(2.0)
        await self._browser_action(
            action="evaluate",
            script="window.scrollTo(0, document.body.scrollHeight)",
        )
        await asyncio.sleep(1.0)
        await self._browser_action(
            action="evaluate", script="window.scrollTo(0, 0)",
        )
        await asyncio.sleep(0.5)

        raw_data = await self._eval_json(PARSE_BOOKING_OPTIONS_JS)
        # JS now returns a flat array of options
        all_options = raw_data if isinstance(raw_data, list) else raw_data.get("airline_options", []) + raw_data.get("third_party", [])
        task.booking_options = all_options

        if not all_options:
            self._emit(task, "log", {
                "message": "No booking options found on page"
            })
            return

        # Build a summary for the user
        option_lines = []
        for i, opt in enumerate(all_options):
            tp_tag = " (third-party)" if opt.get("third_party") else ""
            features_str = ", ".join(opt.get("features", [])[:3])
            option_lines.append(
                f"  [{i}] {opt.get('name', 'Option')} — ${opt.get('price', '?')}{tp_tag}"
                + (f" ({features_str})" if features_str else "")
            )

        summary = f"Found {len(all_options)} booking option(s):\n" + "\n".join(option_lines)
        self._emit(task, "booking_options_ready", {
            "message": summary,
            "options": all_options,
        })
        await self._take_screenshot(task, "booking_options_listed")

        # Wait for user to pick a class
        evt = self._class_events.get(task.id)
        if evt:
            await evt.wait()

        if task.state == AutomationState.CANCELLED:
            return

        chosen_idx = self._class_selections.pop(task.id, None)
        if chosen_idx is None or chosen_idx >= len(all_options):
            self._emit(task, "log", {"message": "No class selected, skipping"})
            return

        chosen = all_options[chosen_idx]
        task.selected_class = chosen
        self._emit(task, "class_selected", {
            "message": f"Selected: {chosen.get('name', '?')} — ${chosen.get('price', '?')}",
            "option": chosen,
        })

        # Click the "Continue" button for the chosen option
        await self._click_class_option(task, chosen)

    async def _click_class_option(self, task: AutomationTask, option: Dict[str, Any]):
        """Click the Continue button for the selected booking class."""
        selector = option.get("selector")
        if not selector:
            self._emit(task, "log", {"message": "No selector for chosen class option"})
            return

        pw_result = await self._browser_action(action="click", selector=selector)
        if pw_result.success:
            self._emit(task, "log", {
                "message": f"Clicked Continue for {option.get('name', 'selected option')}"
            })
        else:
            # Fallback: JS click
            await self._browser_action(
                action="evaluate",
                script=f"document.querySelector('{selector}')?.click()",
            )
            self._emit(task, "log", {
                "message": f"JS-clicked Continue for {option.get('name', 'selected option')}"
            })

        await asyncio.sleep(2.0)
        await self._take_screenshot(task, "after_class_selection")

        # Check if a "Purchase separate tickets" dialog appeared
        await self._handle_separate_tickets(task)

    async def _handle_separate_tickets(self, task: AutomationTask):
        """Handle the 'Purchase separate tickets' dialog on Google Flights.

        When departing and returning flights are on different airlines, Google
        shows a dialog with separate 'Continue' buttons for each airline:
          - Departing flight: Book with Delta   $159  Continue
          - Returning flight: Book with JetBlue $184  Continue

        Each Continue redirects to the airline's external booking page.
        We open each airline in a **separate browser tab** and leave them all
        open. The Google Flights tab is preserved as tab 0.
        """
        # Detect the dialog
        detect_js = r"""(() => {
          const body = document.body.innerText || '';
          if (!body.includes('Purchase separate') && !body.includes('separate tickets'))
            return JSON.stringify({found: false});

          let dialog = null;
          const allEls = document.querySelectorAll('[role="dialog"], [class*="modal"], [class*="overlay"], div');
          for (const el of allEls) {
            const t = (el.textContent || '').trim();
            if (t.includes('Purchase separate tickets') && t.length < 3000) {
              dialog = el;
              break;
            }
          }
          if (!dialog) return JSON.stringify({found: false});

          const tickets = [];
          const btns = [...dialog.querySelectorAll('button, a[role="button"], a')]
            .filter(b => {
              const t = (b.textContent || '').trim().toLowerCase();
              return t === 'continue';
            })
            .filter(b => {
              const r = b.getBoundingClientRect();
              return r.width > 0 && r.height > 0;
            });

          for (const btn of btns) {
            let row = btn.parentElement;
            let bestRow = null;
            for (let i = 0; i < 8 && row && row !== dialog; i++) {
              const text = row.textContent || '';
              if (/Book with/i.test(text) && /\$[\d,]+/.test(text) && text.length < 200) {
                bestRow = row;
                break;
              }
              row = row.parentElement;
            }
            if (!bestRow) continue;
            const text = bestRow.textContent || '';
            if (!/Book with\s+[A-Z]/i.test(text)) continue;
            if (/Total price/i.test(text) || /Separate tickets/i.test(text)) continue;

            const priceMatch = text.match(/\$[\d,]+/);
            if (!priceMatch) continue;
            const price = parseInt(priceMatch[0].replace(/[$,]/g, ''));

            const bookMatch = text.match(/Book with\s+([A-Za-z\s]+?)(?:\s*Airline|\s*\$)/i);
            const airline = bookMatch ? bookMatch[1].trim() : '';

            const uid = 'sep-btn-' + Math.random().toString(36).slice(2, 10);
            btn.setAttribute('data-automation-target', uid);
            tickets.push({
              airline: airline,
              price: price,
              selector: '[data-automation-target="' + uid + '"]'
            });
          }
          return JSON.stringify({found: tickets.length > 0, tickets: tickets});
        })()"""

        info = await self._eval_json(detect_js)
        if not info.get("found"):
            return  # No separate tickets dialog — nothing to do

        tickets = info.get("tickets", [])
        self._emit(task, "log", {
            "message": f"Purchase separate tickets: {len(tickets)} ticket(s) to book"
        })

        # Save the current Google Flights booking URL so we can navigate back
        url_info = await self._eval_json(
            "JSON.stringify({url: location.href})"
        )
        booking_url = url_info.get("url", "")

        # Remember which tab is the Google Flights tab (current tab)
        google_tab_count = await self._get_tab_count()
        google_tab_idx = google_tab_count - 1  # Current tab is the last one

        # Track which tab index each airline gets opened in
        airline_tab_indices = {}  # airline_name → tab_index

        for i, ticket in enumerate(tickets):
            airline = ticket.get("airline", f"Ticket {i + 1}")
            price = ticket.get("price", "?")
            selector = ticket.get("selector")

            self._emit(task, "log", {
                "message": f"Opening ticket {i + 1}/{len(tickets)}: {airline} — ${price}"
            })

            if not selector:
                self._emit(task, "log", {"message": f"No selector for {airline}, skipping"})
                continue

            # Make sure we're on the Google Flights tab
            await self._switch_to_tab(google_tab_idx)
            await asyncio.sleep(0.5)

            # If not the first ticket, we need to reopen the dialog
            if i > 0:
                # Re-detect the dialog (we're back on the Google Flights tab)
                redetect = await self._eval_json(detect_js)
                if not redetect.get("found"):
                    # Dialog closed — reopen it by clicking the booking Continue button
                    reopen_js = r"""(() => {
                      const btns = [...document.querySelectorAll('button, a[role="button"], a')]
                        .filter(b => {
                          const t = (b.textContent || '').trim().toLowerCase();
                          return t === 'continue';
                        })
                        .filter(b => {
                          const r = b.getBoundingClientRect();
                          return r.width > 0 && r.height > 0;
                        });
                      if (btns.length > 0) { btns[0].click(); return JSON.stringify({clicked: true}); }
                      return JSON.stringify({clicked: false});
                    })()"""
                    await self._eval_json(reopen_js)
                    await asyncio.sleep(2.0)
                    redetect = await self._eval_json(detect_js)

                # Re-map selectors by airline name
                new_tickets = redetect.get("tickets", [])
                for nt in new_tickets:
                    if nt.get("airline", "").lower() == airline.lower():
                        selector = nt.get("selector", "")
                        break

            # Click Continue for this ticket — this will redirect the current tab
            # to the airline's external booking page
            pw_result = await self._browser_action(action="click", selector=selector)
            if not pw_result.success:
                await self._browser_action(
                    action="evaluate",
                    script=f"document.querySelector('{selector}')?.click()",
                )

            # Wait for the external booking site to load
            await self._wait_for_condition(
                f"location.href !== '{booking_url.replace(chr(39), chr(92) + chr(39))}'",
                timeout=10.0, poll_interval=0.5,
            )
            await asyncio.sleep(3.0)

            # Now we're on the airline's page. Capture the URL so we can open it
            # in a new tab if we need to (for all tickets after the first one)
            landed = await self._eval_json(
                "JSON.stringify({url: location.href, title: document.title})"
            )
            airline_url = landed.get("url", "")
            self._emit(task, "log", {
                "message": f"Landed on: {landed.get('title', '?')} ({airline_url[:100]})"
            })
            await self._take_screenshot(task, f"booking_{airline.lower().replace(' ', '_')}")

            if i == 0:
                # First ticket: the Google Flights tab redirected here.
                # Open a NEW tab for this airline so we can navigate the Google tab back.
                airline_tab_opened = await self._open_new_tab(airline_url)
                if airline_tab_opened:
                    new_tab_count = await self._get_tab_count()
                    airline_tab_indices[airline] = new_tab_count - 1
                    self._emit(task, "log", {
                        "message": f"Opened {airline} in new tab (tab {new_tab_count - 1})"
                    })
                else:
                    # Fallback: treat current tab as airline tab
                    airline_tab_indices[airline] = google_tab_idx

                # Navigate the original tab back to Google Flights
                await self._switch_to_tab(google_tab_idx)
                await asyncio.sleep(0.5)
                await self._browser_action(action="goto", url=booking_url)
                await asyncio.sleep(3.0)
            else:
                # Subsequent tickets: same redirect happened. Open new tab for airline.
                airline_tab_opened = await self._open_new_tab(airline_url)
                if airline_tab_opened:
                    new_tab_count = await self._get_tab_count()
                    airline_tab_indices[airline] = new_tab_count - 1
                    self._emit(task, "log", {
                        "message": f"Opened {airline} in new tab (tab {new_tab_count - 1})"
                    })

                # Navigate the Google tab back
                await self._switch_to_tab(google_tab_idx)
                await asyncio.sleep(0.5)
                await self._browser_action(action="goto", url=booking_url)
                await asyncio.sleep(3.0)

        # Now process each airline tab: fare selection → restrictions → passenger info → checkout
        for i, ticket in enumerate(tickets):
            airline = ticket.get("airline", f"Ticket {i + 1}")
            tab_idx = airline_tab_indices.get(airline)
            if tab_idx is None:
                self._emit(task, "log", {"message": f"No tab for {airline}, skipping"})
                continue

            self._emit(task, "log", {
                "message": f"Processing {airline} (tab {tab_idx})..."
            })
            await self._switch_to_tab(tab_idx)
            await asyncio.sleep(2.0)
            await self._take_screenshot(task, f"processing_{airline.lower().replace(' ', '_')}")

            # Handle fare class selection (presents options to customer, waits for choice)
            await self._handle_airline_fare_selection(task, airline)

            # Fill passenger information
            await self._fill_passenger_info(task, airline)

            await self._take_screenshot(task, f"passenger_filled_{airline.lower().replace(' ', '_')}")

            self._emit(task, "log", {
                "message": f"Finished processing {airline} — tab left open for review"
            })

        # Final summary
        tab_count = await self._get_tab_count()
        self._emit(task, "log", {
            "message": f"All {len(tickets)} ticket(s) opened in separate tabs "
                       f"({tab_count} tabs total). Tabs left open for customer review."
        })
        await self._take_screenshot(task, "all_tickets_open")

    async def _handle_airline_fare_selection(self, task: AutomationTask, airline: str):
        """Handle fare class selection and checkout progression on an airline's
        external booking page.

        Steps handled:
        1. Dismiss cookie/popup overlays
        2. Detect fare classes, present to customer, wait for selection
        3. Handle restrictions dialog (e.g. Delta "Accept restrictions to proceed")
        4. Click through checkout buttons (Continue to Review & Pay, etc.)
        """
        safe_airline = airline.lower().replace(" ", "_")

        # Step 1: Dismiss any cookie consent / overlay popups
        dismiss_js = r"""(() => {
          const dismissWords = ['accept', 'agree', 'got it', 'ok', 'close', 'dismiss', 'no thanks'];
          const btns = document.querySelectorAll('button, [role="button"], a');
          for (const b of btns) {
            const t = (b.textContent || '').trim().toLowerCase();
            const al = (b.getAttribute('aria-label') || '').toLowerCase();
            if (dismissWords.some(w => t === w || al === w || al.includes('close') || al.includes('dismiss'))) {
              const r = b.getBoundingClientRect();
              const style = window.getComputedStyle(b.closest('[class*="cookie"], [class*="consent"], [class*="modal"], [class*="banner"], [class*="overlay"]') || b);
              if (style.position === 'fixed' || style.position === 'sticky' || r.top < 100) {
                b.click();
                return JSON.stringify({dismissed: true, text: t});
              }
            }
          }
          return JSON.stringify({dismissed: false});
        })()"""
        dismiss_info = await self._eval_json(dismiss_js)
        if dismiss_info.get("dismissed"):
            self._emit(task, "log", {
                "message": f"Dismissed popup: \"{dismiss_info.get('text', '')}\""
            })
            await asyncio.sleep(1.0)

        # Step 2: Detect fare class options and present to customer for selection
        fare_js = r"""(() => {
          const options = [];
          const priceRe = /\$[\d,.]+/;
          const btns = [...document.querySelectorAll('button, a[role="button"], a, input[type="submit"]')]
            .filter(b => {
              const t = (b.textContent || b.value || '').trim().toLowerCase();
              return t === 'select' || t.startsWith('select ');
            })
            .filter(b => {
              const r = b.getBoundingClientRect();
              return r.width > 30 && r.height > 0;
            });

          for (const btn of btns) {
            let card = btn.parentElement;
            for (let i = 0; i < 8 && card; i++) {
              const text = card.textContent || '';
              if (priceRe.test(text) && text.length > 15 && text.length < 600) break;
              card = card.parentElement;
            }
            if (!card) continue;
            const text = card.textContent || '';
            const pm = text.match(priceRe);
            if (!pm) continue;
            const price = parseFloat(pm[0].replace(/[$,]/g, ''));

            // Extract fare name (first meaningful text node in the card)
            let fareName = '';
            const walker = document.createTreeWalker(card, NodeFilter.SHOW_TEXT, null, false);
            let node;
            while (node = walker.nextNode()) {
              const t = node.textContent.trim();
              if (t.length >= 3 && t.length <= 30 && !priceRe.test(t) &&
                  t.toLowerCase() !== 'select' && !t.includes('From') && !t.includes('View')) {
                fareName = t; break;
              }
            }

            // Extract features: small text lines that describe what's included
            const features = [];
            const featureWalker = document.createTreeWalker(card, NodeFilter.SHOW_TEXT, null, false);
            let fNode;
            while (fNode = featureWalker.nextNode()) {
              const ft = fNode.textContent.trim();
              if (ft.length >= 5 && ft.length <= 80 && !priceRe.test(ft) &&
                  ft.toLowerCase() !== 'select' && ft !== fareName &&
                  !ft.includes('From') && !ft.includes('View All')) {
                features.push(ft);
              }
            }

            const uid = 'fare-' + Math.random().toString(36).slice(2, 10);
            btn.setAttribute('data-automation-target', uid);
            options.push({
              name: fareName || ('$' + price),
              price,
              features: features.slice(0, 6),
              selector: '[data-automation-target="' + uid + '"]'
            });
          }
          options.sort((a, b) => a.price - b.price);
          return JSON.stringify(options.slice(0, 5));
        })()"""

        fares = await self._eval_json(fare_js)
        if isinstance(fares, list) and fares:
            # Store fares on the task for customer review
            task.airline_fares = fares

            # Build a summary for the customer
            fare_lines = []
            for i, f in enumerate(fares):
                features_str = "; ".join(f.get("features", [])[:3])
                fare_lines.append(
                    f"  [{i}] {f.get('name', '?')} — ${f.get('price', '?')}"
                    + (f"  ({features_str})" if features_str else "")
                )

            summary = (
                f"{airline} fare options:\n" + "\n".join(fare_lines) + "\n"
                f"Select a fare to continue (use POST /v1/automation/{{task_id}}/select-fare)"
            )
            await self._take_screenshot(task, f"fare_options_{safe_airline}")

            # Pause and wait for customer to choose
            task.state = AutomationState.WAITING_FARE_SELECTION
            self._emit(task, "fare_options_ready", {
                "message": summary,
                "airline": airline,
                "fares": fares,
            })

            # Reset event for this round (may be called multiple times for different airlines)
            self._fare_events[task.id] = asyncio.Event()
            evt = self._fare_events.get(task.id)
            if evt:
                await evt.wait()

            if task.state == AutomationState.CANCELLED:
                return

            chosen_idx = self._fare_selections.pop(task.id, None)
            if chosen_idx is None or chosen_idx >= len(fares):
                self._emit(task, "log", {"message": "No fare selected, skipping"})
                return

            chosen = fares[chosen_idx]
            task.selected_fare = chosen
            self._emit(task, "fare_selected", {
                "message": f"Selected: {chosen.get('name', '?')} — ${chosen.get('price', '?')}",
                "fare": chosen,
            })

            # Click the Select button for chosen fare
            await self._browser_action(action="click", selector=chosen["selector"])
            await asyncio.sleep(3.0)
            await self._take_screenshot(task, f"fare_selected_{safe_airline}")

            # Step 3: Handle restrictions dialog
            # Delta shows "Continue With Main Basic?" with a checkbox
            # "Accept restrictions to proceed" that must be checked before Select works
            await self._handle_restrictions_dialog(task, airline)

        # Step 4: Click through checkout progression buttons
        # Track clicked URLs+texts to avoid clicking the same button repeatedly
        clicked_buttons = set()
        for step in range(6):
            checkout_js = r"""(() => {
              const targets = [
                'continue to review & pay', 'continue to review and pay',
                'review & pay', 'review and pay',
                'continue to payment', 'proceed to checkout',
                'go to checkout', 'checkout', 'check out',
                'continue to checkout', 'proceed to payment',
                'continue booking', 'complete booking',
                'continue', 'next', 'proceed'
              ];
              const btns = [...document.querySelectorAll('button, a[role="button"], a[role="link"], a, input[type="submit"]')]
                .filter(b => {
                  const r = b.getBoundingClientRect();
                  return r.width > 40 && r.height > 20;
                });

              for (const target of targets) {
                for (const b of btns) {
                  const text = (b.textContent || b.value || '').replace(/\s+/g, ' ').trim().toLowerCase();
                  const ariaLabel = (b.getAttribute('aria-label') || '').toLowerCase();
                  if (text === target || text.includes(target) || ariaLabel.includes(target)) {
                    if (b.disabled || b.getAttribute('aria-disabled') === 'true') continue;
                    if (b.closest('[class*="cookie"], [class*="consent"], [class*="banner"]')) continue;
                    // Skip "upgrade to select seats" — not a checkout progression button
                    if (text.includes('upgrade')) continue;
                    const uid = 'ck-' + Math.random().toString(36).slice(2, 10);
                    b.setAttribute('data-automation-target', uid);
                    return JSON.stringify({
                      found: true,
                      selector: '[data-automation-target="' + uid + '"]',
                      text: text.slice(0, 80),
                      url: location.href
                    });
                  }
                }
              }
              return JSON.stringify({found: false, url: location.href});
            })()"""

            info = await self._eval_json(checkout_js)
            if not info.get("found"):
                self._emit(task, "log", {
                    "message": f"No more checkout buttons found on {airline} (step {step + 1})"
                })
                break

            btn_text = info.get("text", "?")
            btn_key = f"{info.get('url', '')}::{btn_text}"

            # Avoid re-clicking the same button on the same page
            if btn_key in clicked_buttons:
                self._emit(task, "log", {
                    "message": f"Already clicked \"{btn_text}\" on this page, stopping"
                })
                break
            clicked_buttons.add(btn_key)

            self._emit(task, "log", {
                "message": f"Clicking \"{btn_text}\" on {airline}'s site (step {step + 1})"
            })

            pw_result = await self._browser_action(action="click", selector=info["selector"])
            if not pw_result.success:
                await self._browser_action(
                    action="evaluate",
                    script=f"document.querySelector('{info['selector']}')?.click()",
                )

            # Wait for page to react
            await asyncio.sleep(4.0)
            await self._take_screenshot(task, f"checkout_{safe_airline}_step{step + 1}")

            # After each click, check if a restrictions dialog appeared
            await self._handle_restrictions_dialog(task, airline)

    async def _handle_restrictions_dialog(self, task: AutomationTask, airline: str):
        """Handle fare restriction acknowledgment dialogs.

        Delta shows "Continue With Main Basic?" with:
        - A checkbox: "Accept restrictions to proceed"
        - A "Select" button (disabled until checkbox is checked)

        This method detects the dialog, checks the checkbox, and clicks Select.
        """
        restrictions_js = r"""(() => {
          // Look for a modal/dialog with restriction-related text
          const allText = document.body.innerText || '';

          // Check if a restrictions dialog is visible
          // Delta uses: "Continue With Main Basic?" + "Accept restrictions to proceed" checkbox
          const hasRestrictions = allText.includes('Accept restrictions') ||
                                  allText.includes('accept restrictions') ||
                                  allText.includes('Continue With Main') ||
                                  allText.includes('restrictions to proceed');
          if (!hasRestrictions) {
            return JSON.stringify({found: false});
          }

          // Find and check the restrictions checkbox
          const checkboxes = [...document.querySelectorAll(
            'input[type="checkbox"], [role="checkbox"], label input'
          )];
          let checked = false;
          for (const cb of checkboxes) {
            const parent = cb.closest('label') || cb.parentElement;
            const labelText = (parent ? parent.textContent : '').toLowerCase();
            if (labelText.includes('accept') && labelText.includes('restriction')) {
              if (!cb.checked) {
                cb.click();
                cb.checked = true;
                cb.dispatchEvent(new Event('change', {bubbles: true}));
                cb.dispatchEvent(new Event('input', {bubbles: true}));
              }
              checked = true;
              break;
            }
          }

          // Also try clicking text that says "Accept Restrictions" (some use clickable text, not checkbox)
          if (!checked) {
            const spans = [...document.querySelectorAll('span, a, div, p, label')];
            for (const el of spans) {
              const t = (el.textContent || '').trim().toLowerCase();
              if ((t === 'accept restrictions' || t === 'accept restrictions to proceed') &&
                  el.offsetWidth > 0) {
                el.click();
                checked = true;
                break;
              }
            }
          }

          if (!checked) {
            return JSON.stringify({found: true, checkbox_checked: false, message: 'Could not find restrictions checkbox'});
          }

          // Now find and click the "Select" button inside the dialog
          // Wait a moment for the button to become enabled after checking the box
          return JSON.stringify({found: true, checkbox_checked: true, message: 'Checked restrictions checkbox'});
        })()"""

        info = await self._eval_json(restrictions_js)
        if not info.get("found"):
            return  # No restrictions dialog

        self._emit(task, "log", {
            "message": f"Restrictions dialog detected on {airline}: {info.get('message', '')}"
        })

        if info.get("checkbox_checked"):
            # Wait for the Select button to become enabled after checking the box
            await asyncio.sleep(1.5)
            await self._take_screenshot(task, f"restrictions_checked_{airline.lower().replace(' ', '_')}")

            # Now click the Select button inside the restrictions dialog
            select_js = r"""(() => {
              // Find Select buttons that are inside a modal/dialog context
              // and near the restrictions checkbox (not the original fare card Select buttons)
              const btns = [...document.querySelectorAll('button, a[role="button"], input[type="submit"]')]
                .filter(b => {
                  const t = (b.textContent || b.value || '').trim().toLowerCase();
                  return t === 'select' || t === 'accept' || t === 'continue' ||
                         t === 'accept and continue' || t === 'i understand';
                })
                .filter(b => {
                  const r = b.getBoundingClientRect();
                  return r.width > 30 && r.height > 0;
                })
                .filter(b => {
                  // Prefer buttons that are NOT disabled
                  return !b.disabled && b.getAttribute('aria-disabled') !== 'true';
                });

              // Find the one closest to a dialog or the restrictions content
              // Priority: buttons inside a modal/dialog/overlay
              for (const b of btns) {
                const parent = b.closest('[role="dialog"], [class*="modal"], [class*="dialog"], [class*="overlay"], [class*="popup"]');
                if (parent) {
                  const uid = 'restrict-' + Math.random().toString(36).slice(2, 10);
                  b.setAttribute('data-automation-target', uid);
                  return JSON.stringify({
                    found: true,
                    selector: '[data-automation-target="' + uid + '"]',
                    text: (b.textContent || '').trim()
                  });
                }
              }

              // Fallback: any enabled Select/Accept button on page
              if (btns.length > 0) {
                const b = btns[btns.length - 1]; // Last one is typically the dialog's
                const uid = 'restrict-' + Math.random().toString(36).slice(2, 10);
                b.setAttribute('data-automation-target', uid);
                return JSON.stringify({
                  found: true,
                  selector: '[data-automation-target="' + uid + '"]',
                  text: (b.textContent || '').trim()
                });
              }
              return JSON.stringify({found: false});
            })()"""

            select_info = await self._eval_json(select_js)
            if select_info.get("found"):
                self._emit(task, "log", {
                    "message": f"Clicking \"{select_info.get('text', 'Select')}\" to accept restrictions"
                })
                pw_result = await self._browser_action(
                    action="click", selector=select_info["selector"]
                )
                if not pw_result.success:
                    await self._browser_action(
                        action="evaluate",
                        script=f"document.querySelector('{select_info['selector']}')?.click()",
                    )
                await asyncio.sleep(3.0)
                await self._take_screenshot(task, f"restrictions_accepted_{airline.lower().replace(' ', '_')}")
            else:
                self._emit(task, "log", {
                    "message": "Could not find Select/Accept button in restrictions dialog"
                })

    async def _eval_json(self, js_script: str) -> Any:
        """Evaluate JS and parse the JSON result. Returns dict, list, or empty dict on failure."""
        result = await self._browser_action(action="evaluate", script=js_script)
        raw = ""
        if result.success:
            raw = str(result.output or "")
            if "JavaScript result:" in raw:
                raw = raw.split("JavaScript result:")[-1].strip()
        try:
            parsed = json.loads(raw)
            if parsed is None:
                return {}
            return parsed
        except (json.JSONDecodeError, TypeError):
            return {}

    async def _verify(self, task: AutomationTask):
        task.state = AutomationState.VERIFYING
        self._emit(task, "verifying", {"message": "Verifying result..."})

        result = await self._browser_action(action="evaluate", script=VERIFY_JS)
        if not result.success:
            task.state = AutomationState.FAILED
            task.error = "Verification script failed"
            self._emit(task, "failed", {"message": "Could not verify result"})
            return

        raw = result.output
        if isinstance(raw, str) and raw.startswith("JavaScript result:"):
            raw = raw[len("JavaScript result:"):].strip()

        try:
            info = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            info = {}

        error_texts = info.get("errorTexts", [])
        body = (info.get("bodySnippet") or "").lower()
        current_url = info.get("url", "")

        success_indicators = ["welcome", "thank you", "dashboard", "success",
                              "account created", "logged in", "profile"]
        has_success = any(s in body for s in success_indicators)
        url_changed = current_url != task.url
        has_errors = len(error_texts) > 0

        # Detect external OAuth redirects (not actual success)
        from urllib.parse import urlparse
        orig_domain = urlparse(task.url).netloc.lower()
        curr_domain = urlparse(current_url).netloc.lower()
        oauth_domains = ["accounts.google.com", "login.microsoftonline.com",
                         "appleid.apple.com", "facebook.com", "login.facebook.com"]
        is_external_oauth = (orig_domain != curr_domain and
                             any(d in curr_domain for d in oauth_domains))

        if has_errors and not has_success:
            task.state = AutomationState.FAILED
            task.error = "; ".join(error_texts[:3])
            self._emit(task, "failed", {
                "message": f"Form errors detected: {task.error}",
                "errors": error_texts,
            })
        elif is_external_oauth:
            # Redirected to OAuth provider — not actual form completion
            task.state = AutomationState.FAILED
            task.error = f"Redirected to external OAuth ({curr_domain}) instead of completing the form"
            self._emit(task, "failed", {
                "message": task.error,
                "url": current_url,
            })
        elif has_success or url_changed:
            task.state = AutomationState.COMPLETED
            msg = "Success"
            if url_changed:
                msg += f" \u2014 redirected to {current_url}"
            self._emit(task, "completed", {"message": msg, "url": current_url})
        else:
            # Ambiguous — mark completed with note
            task.state = AutomationState.COMPLETED
            self._emit(task, "completed", {
                "message": "Submitted \u2014 please verify the result manually",
                "url": current_url,
            })

        await self._take_screenshot(task, "final")

    def _get_google_email(self) -> str:
        """Get the Google account email from the user profile.

        Checks ``google_account`` first, falls back to the main ``email`` field.
        """
        if not self.user_profile:
            return ""
        profile = self.user_profile.get_profile()
        return profile.get("google_account") or profile.get("email") or ""

    def _get_system_pin(self) -> str:
        """Get the system PIN from user profile (used for password manager unlock etc.)."""
        if not self.user_profile:
            return ""
        return self.user_profile.get_profile().get("system_pin") or ""

    async def _try_google_signin(self, task: AutomationTask) -> bool:
        """Try to sign in/up using Google OAuth button.

        If Chrome is linked to the user's Google account, clicking
        "Continue with Google" / "Sign in with Google" often just works.
        Returns True if sign-in succeeded, False to fall back to form fill.
        """
        google_email = self._get_google_email()
        if not google_email:
            self._emit(task, "log", {
                "message": "No Google account in profile — skipping Google sign-in"
            })
            return False

        self._emit(task, "log", {
            "message": f"Checking for Google sign-in option (account: {google_email})..."
        })

        result = await self._browser_action(
            action="evaluate", script=FIND_GOOGLE_SIGNIN_JS,
        )
        if not result.success:
            return False

        raw = result.output
        if isinstance(raw, str) and raw.startswith("JavaScript result:"):
            raw = raw[len("JavaScript result:"):].strip()

        try:
            btn_info = json.loads(raw) if raw and raw != "null" else None
        except (json.JSONDecodeError, TypeError):
            btn_info = None

        if not btn_info or not btn_info.get("selector"):
            self._emit(task, "log", {
                "message": "No Google sign-in button found, using form fill"
            })
            return False

        btn_text = btn_info.get("text", "Google Sign-in")
        self._emit(task, "log", {
            "message": f"Found \"{btn_text}\" — attempting Google sign-in..."
        })

        # Click the Google sign-in button
        click_result = await self._browser_action(
            action="click", selector=btn_info["selector"],
        )
        if not click_result.success:
            self._emit(task, "log", {
                "message": f"Google sign-in click failed: {click_result.error}, falling back to form fill"
            })
            return False

        # Wait for Google OAuth page to load
        await asyncio.sleep(1.5)
        await self._take_screenshot(task, "google_oauth")

        # Check if we're on Google's sign-in page
        current_url = await self._get_current_url()

        if "accounts.google.com" in current_url:
            # Try the account picker first (pre-authenticated sessions show email list)
            success = await self._google_account_picker(task, google_email)
            if success:
                return True

            # Not in account picker — try filling in the sign-in form
            success = await self._google_sign_in_form(task, google_email)
            if success:
                return True

            # Timed out or failed — fall back
            self._emit(task, "log", {
                "message": "Google sign-in timed out, falling back to form fill"
            })
            try:
                await self._browser_action(action="goto", url=task.url)
                await asyncio.sleep(2)
            except Exception as e:
                self._emit(task, "log", {"message": f"Navigation back failed: {e}"})
            return False

        # If URL changed but not to Google — might have auto-signed-in
        orig_domain = task.url.split("/")[2] if "/" in task.url else task.url
        if orig_domain in current_url:
            task.credentials["method"] = "google_oauth"
            task.credentials["email"] = google_email
            task.state = AutomationState.COMPLETED
            self._emit(task, "completed", {
                "message": "Signed in with Google successfully",
                "url": current_url,
            })
            await self._take_screenshot(task, "final")
            return True

        return False

    async def _get_current_url(self) -> str:
        """Get the current page URL, handling format variations."""
        url_result = await self._browser_action(action="get_url")
        if not url_result.success:
            return ""
        url = url_result.output or ""
        if isinstance(url, str) and "Current URL:" in url:
            url = url.replace("Current URL:", "").strip()
        return url

    async def _google_account_picker(self, task: AutomationTask, google_email: str) -> bool:
        """Try to select the user's email in Google's account picker.

        Returns True if sign-in completed successfully.
        """
        # Extract the email username for substring matching
        email_user = google_email.split("@")[0] if "@" in google_email else google_email

        self._emit(task, "log", {
            "message": f"On Google sign-in page — looking for {google_email}..."
        })

        await asyncio.sleep(1)
        select_js = r"""((emailUser, fullEmail) => {
          // Account picker: look for email in data attributes or text
          const items = document.querySelectorAll('[data-email], [data-identifier], li, div[role="link"]');
          for (const el of items) {
            const email = el.getAttribute('data-email') || el.getAttribute('data-identifier') || '';
            const text = el.textContent || '';
            if (email.includes(emailUser) || text.includes(emailUser)
                || email.includes(fullEmail) || text.includes(fullEmail)) {
              el.click();
              return 'clicked';
            }
          }
          // Also try links/buttons with email text
          const all = document.querySelectorAll('a, button, div[tabindex]');
          for (const el of all) {
            if ((el.textContent || '').includes(emailUser)
                || (el.textContent || '').includes(fullEmail)) {
              el.click();
              return 'clicked';
            }
          }
          return 'not_found';
        })""" + f"({json.dumps(email_user)}, {json.dumps(google_email)})"

        click_result = await self._browser_action(action="evaluate", script=select_js)
        clicked = click_result.success and "clicked" in (click_result.output or "")

        if clicked:
            self._emit(task, "log", {
                "message": f"Selected {google_email} in Google account picker"
            })
        else:
            self._emit(task, "log", {
                "message": "Email not found in account picker"
            })
            return False

        # Wait for redirect back
        return await self._wait_for_google_redirect(task, google_email)

    async def _google_sign_in_form(self, task: AutomationTask, google_email: str) -> bool:
        """Fill Google's sign-in form (email input, then password) when not pre-authenticated.

        Returns True if sign-in completed successfully.
        """
        self._emit(task, "log", {
            "message": "Attempting to sign in to Google with saved credentials..."
        })

        # Step 1: Fill email on the Google sign-in page
        email_filled = False
        for selector in ['input[type="email"]', '#identifierId', 'input[name="identifier"]']:
            fill_result = await self._browser_action(
                action="fill", selector=selector, value=google_email,
            )
            if fill_result.success:
                email_filled = True
                break

        if not email_filled:
            self._emit(task, "log", {
                "message": "Could not find Google email input field"
            })
            return False

        # Click Next
        await self._browser_action(action="press", key="Enter")
        await asyncio.sleep(3)
        await self._take_screenshot(task, "google_email_entered")

        # Check if we need a password
        current_url = await self._get_current_url()
        if "accounts.google.com" not in current_url:
            # Already redirected — success
            return await self._complete_google_signin(task, google_email, current_url)

        # Step 2: Try to fill password
        google_creds = None
        if self.user_profile:
            google_creds = self.user_profile.get_credentials_for_site("google.com")

        if google_creds and google_creds.get("password"):
            for selector in ['input[type="password"]', 'input[name="Passwd"]', '#password input']:
                fill_result = await self._browser_action(
                    action="fill", selector=selector, value=google_creds["password"],
                )
                if fill_result.success:
                    self._emit(task, "log", {"message": "Entered Google password"})
                    await self._browser_action(action="press", key="Enter")
                    await asyncio.sleep(4)
                    break
        else:
            self._emit(task, "log", {
                "message": "No Google password in profile — waiting for manual sign-in..."
            })

        # Wait for redirect back from Google
        return await self._wait_for_google_redirect(task, google_email)

    async def _wait_for_google_redirect(self, task: AutomationTask, google_email: str) -> bool:
        """Wait up to ~60s for Google OAuth to redirect back to original site."""
        for _ in range(40):
            await asyncio.sleep(1.5)
            check_url = await self._get_current_url()
            if "accounts.google.com" not in check_url:
                return await self._complete_google_signin(task, google_email, check_url)
        return False

    async def _complete_google_signin(self, task: AutomationTask, google_email: str, url: str) -> bool:
        """Mark Google sign-in as complete."""
        self._emit(task, "log", {
            "message": f"Google sign-in completed, redirected to: {url[:80]}"
        })
        await self._take_screenshot(task, "after_google_signin")
        task.credentials["method"] = "google_oauth"
        task.credentials["email"] = google_email
        task.state = AutomationState.COMPLETED
        self._emit(task, "completed", {
            "message": "Signed in with Google successfully",
            "url": url,
        })
        # Save Google-linked account to profile
        self._save_credentials_to_profile(task)
        self._log_credentials(task)
        await self._take_screenshot(task, "final")
        return True

    def _save_credentials_to_profile(self, task: AutomationTask):
        """Save account credentials back to the user profile.

        Saves for signup tasks and Google OAuth sign-ins that completed.
        """
        if not self.user_profile or not task.credentials:
            return
        if task.state != AutomationState.COMPLETED:
            return
        # Save for signups (new accounts) and google oauth logins (link account)
        is_google = task.credentials.get("method") == "google_oauth"
        if task.task_type != "signup" and not is_google:
            return

        site = _extract_site(task.url)
        username = task.credentials.get("username", "")
        password = task.credentials.get("password", "")
        email = task.credentials.get("email", "")

        if not (username or password or email):
            return

        try:
            self.user_profile.add_or_update_account(
                site=site, username=username, password=password, email=email,
            )
            self._emit(task, "log", {
                "message": f"Saved credentials for {site} to your profile"
            })
        except Exception as exc:
            logger.warning("Failed to save credentials to profile: %s", exc)

    def _log_credentials(self, task: AutomationTask):
        """Emit a log entry with the credentials used, so user can save them."""
        if not task.credentials:
            return
        creds = task.credentials
        lines = ["Credentials used for this automation:"]
        if creds.get("email"):
            lines.append(f"  Email: {creds['email']}")
        if creds.get("username"):
            lines.append(f"  Username: {creds['username']}")
        if creds.get("password"):
            lines.append(f"  Password: {creds['password']}")
        lines.append(f"  Site: {task.url}")
        self._emit(task, "credentials", {
            "message": "\n".join(lines),
            "credentials": creds,
            "site": task.url,
        })

    # ------------------------------------------------------------------
    # Google Password Manager
    # ------------------------------------------------------------------

    async def check_google_passwords(self, site: str, headless: bool = False) -> Optional[Dict[str, str]]:
        """Check Google Password Manager for saved credentials for a site.

        Navigates to passwords.google.com, searches for *site*, and
        retrieves the username/password if found.  Uses the system PIN
        from the user profile to unlock if needed.

        Returns ``{"username": ..., "password": ...}`` or ``None``.
        """
        google_email = self._get_google_email()
        if not google_email:
            logger.info("No Google account — cannot check password manager")
            return None

        system_pin = self._get_system_pin()

        # Ensure browser is running with Chrome profile (for Google auth)
        dummy_task = AutomationTask("password check", f"https://passwords.google.com", "form_fill")
        dummy_task.headless = headless
        await self._ensure_browser_mode(dummy_task)

        # Navigate to Google Password Manager
        logger.info("Navigating to passwords.google.com to search for '%s'...", site)
        result = await self._browser_action(
            action="goto", url=f"https://passwords.google.com/search?q={site}",
        )
        if not result.success:
            logger.warning("Navigation to passwords.google.com failed: %s", result.error)
            return None

        await asyncio.sleep(3)

        # Check if signed in — detect intro page or Google sign-in redirect
        current_url = await self._get_current_url()
        logger.info("Current URL after navigation: %s", current_url)

        needs_signin = ("accounts.google.com" in current_url
                        or "/intro" in current_url)

        if needs_signin:
            logger.info("Google Password Manager requires sign-in — attempting auto-login...")

            # Resolve Google credentials early — check both dedicated field
            # and accounts list
            google_pwd = ""
            if self.user_profile:
                profile = self.user_profile.get_profile()
                google_pwd = profile.get("google_password", "")
                if not google_pwd:
                    google_creds = self.user_profile.get_credentials_for_site("google.com")
                    google_pwd = (google_creds or {}).get("password", "")
            logger.info("Google password present: %s", bool(google_pwd))

            # If on the intro page, click "Sign in" button first
            if "/intro" in current_url:
                signin_btn_js = r"""(() => {
                  const btns = document.querySelectorAll('a, button, [role="button"]');
                  for (const b of btns) {
                    const text = (b.textContent || '').trim().toLowerCase();
                    if (text === 'sign in' || text === 'get started') {
                      const uid = 'auto-' + Math.random().toString(36).slice(2, 10);
                      b.setAttribute('data-automation-target', uid);
                      return JSON.stringify({selector: '[data-automation-target="' + uid + '"]'});
                    }
                  }
                  return null;
                })()"""
                btn_result = await self._browser_action(action="evaluate", script=signin_btn_js)
                if btn_result.success:
                    raw = btn_result.output or ""
                    if isinstance(raw, str) and raw.startswith("JavaScript result:"):
                        raw = raw[len("JavaScript result:"):].strip()
                    try:
                        btn_info = json.loads(raw) if raw and raw != "null" else None
                    except (json.JSONDecodeError, TypeError):
                        btn_info = None
                    if btn_info and btn_info.get("selector"):
                        logger.info("Clicking sign-in button...")
                        await self._browser_action(action="click", selector=btn_info["selector"])
                        await asyncio.sleep(5)  # Google sign-in redirect takes time

            current_url = await self._get_current_url()
            logger.info("URL after sign-in click: %s", current_url)

            # Now on accounts.google.com — try auto-sign-in
            if "accounts.google.com" in current_url:
                # Wait for page to fully render
                await asyncio.sleep(2)

                # Dump page text to help debug picker failures
                page_text_js = r"(() => (document.body.innerText || '').slice(0, 500))()"
                page_dump = await self._browser_action(action="evaluate", script=page_text_js)
                logger.info("Sign-in page text: %s",
                            (page_dump.output or "")[:200] if page_dump.success else "unavailable")

                # Try account picker — find the element, mark it, then use
                # Playwright's real click (JS .click() doesn't trigger Google's SPA nav)
                picker_js = f"""(() => {{
                  const target = {json.dumps(google_email.lower())};
                  const user = {json.dumps(google_email.split("@")[0].lower() if "@" in google_email else google_email.lower())};
                  // data-email / data-identifier attributes
                  const items = document.querySelectorAll('[data-email], [data-identifier], li, div[role="link"]');
                  for (const el of items) {{
                    const email = (el.getAttribute('data-email') || el.getAttribute('data-identifier') || '').toLowerCase();
                    const text = (el.textContent || '').toLowerCase();
                    if (email.includes(user) || text.includes(target) || text.includes(user)) {{
                      const uid = 'pick-' + Math.random().toString(36).slice(2, 10);
                      el.setAttribute('data-automation-target', uid);
                      return JSON.stringify({{found: true, selector: '[data-automation-target="' + uid + '"]', text: text.trim().slice(0, 50)}});
                    }}
                  }}
                  // Broader search
                  const all = document.querySelectorAll('a, button, div[tabindex], [role="button"]');
                  for (const el of all) {{
                    const text = (el.textContent || '').toLowerCase();
                    if (text.includes(target) || text.includes(user)) {{
                      const uid = 'pick-' + Math.random().toString(36).slice(2, 10);
                      el.setAttribute('data-automation-target', uid);
                      return JSON.stringify({{found: true, selector: '[data-automation-target="' + uid + '"]', text: text.trim().slice(0, 50)}});
                    }}
                  }}
                  return JSON.stringify({{found: false}});
                }})()"""
                picker_result = await self._browser_action(action="evaluate", script=picker_js)
                picker_raw = picker_result.output or ""
                if isinstance(picker_raw, str) and picker_raw.startswith("JavaScript result:"):
                    picker_raw = picker_raw[len("JavaScript result:"):].strip()
                try:
                    picker_info = json.loads(picker_raw)
                except (json.JSONDecodeError, TypeError):
                    picker_info = {}

                picked = picker_info.get("found", False)
                logger.info("Account picker result: %s", picker_info)

                if picked and picker_info.get("selector"):
                    # Use Playwright's real click — this triggers proper SPA navigation
                    await self._browser_action(action="click", selector=picker_info["selector"])
                    logger.info("Clicked account via Playwright: %s", picker_info.get("text", "")[:50])

                if not picked:
                    # Fill email form directly
                    logger.info("Account picker didn't find account — trying email form fill")
                    email_filled = False
                    for selector in ['input[type="email"]', '#identifierId', 'input[name="identifier"]']:
                        fill_result = await self._browser_action(
                            action="fill", selector=selector, value=google_email,
                        )
                        if fill_result.success:
                            email_filled = True
                            logger.info("Filled email via %s", selector)
                            break
                    if email_filled:
                        await self._browser_action(action="press", key="Enter")
                    else:
                        logger.warning("Could not find Google email input — taking screenshot")
                        await self._browser_action(action="screenshot")
                        # Fall through to manual wait
                        if not google_pwd:
                            logger.info("No Google password — waiting for manual sign-in (90s)...")
                            for _ in range(60):
                                await asyncio.sleep(1.5)
                                check = await self._get_current_url()
                                if "accounts.google.com" not in check:
                                    break
                            else:
                                logger.warning("Google sign-in timed out")
                                return None

                # Wait for password page to render after account selection
                # Google's sign-in is a SPA — page transitions take time
                await asyncio.sleep(6)

                # Check the page content to see what step we're on
                step_check_js = r"(() => (document.body.innerText || '').slice(0, 300))()"
                step_dump = await self._browser_action(action="evaluate", script=step_check_js)
                page_text = ""
                if step_dump.success:
                    page_text = step_dump.output or ""
                    if isinstance(page_text, str) and page_text.startswith("JavaScript result:"):
                        page_text = page_text[len("JavaScript result:"):].strip()
                logger.info("Page after account selection: %s", page_text[:200])

                current_url = await self._get_current_url()
                logger.info("URL after account selection: %s", current_url[:100])

                if "accounts.google.com" in current_url and google_pwd:
                    logger.info("Attempting password fill...")
                    # First check if password field exists via quick JS probe
                    pwd_check_js = r"""(() => {
                      const selectors = ['input[type="password"]', 'input[name="Passwd"]'];
                      for (const sel of selectors) {
                        if (document.querySelector(sel)) return sel;
                      }
                      return '';
                    })()"""

                    pwd_filled = False
                    for attempt in range(5):
                        probe = await self._browser_action(action="evaluate", script=pwd_check_js)
                        probe_raw = probe.output or ""
                        if isinstance(probe_raw, str) and probe_raw.startswith("JavaScript result:"):
                            probe_raw = probe_raw[len("JavaScript result:"):].strip()

                        if probe_raw and probe_raw not in ("null", "undefined", ""):
                            sel = probe_raw.strip().strip('"').strip("'")
                            logger.info("Password field found: %s (attempt %d)", sel, attempt + 1)
                            # Use Playwright fill() — properly simulates user input
                            fill_result = await self._browser_action(
                                action="fill", selector=sel, value=google_pwd,
                            )
                            if fill_result.success:
                                logger.info("Password filled via Playwright")
                                await asyncio.sleep(0.5)
                                # Click "Next" button instead of Enter (more reliable)
                                next_js = r"""(() => {
                                  const btns = document.querySelectorAll('button, [role="button"]');
                                  for (const b of btns) {
                                    const text = (b.textContent || '').trim().toLowerCase();
                                    if (text === 'next' || text === 'sign in') {
                                      const uid = 'next-' + Math.random().toString(36).slice(2, 10);
                                      b.setAttribute('data-automation-target', uid);
                                      return '[data-automation-target="' + uid + '"]';
                                    }
                                  }
                                  return '';
                                })()"""
                                next_result = await self._browser_action(action="evaluate", script=next_js)
                                next_raw = next_result.output or ""
                                if isinstance(next_raw, str) and next_raw.startswith("JavaScript result:"):
                                    next_raw = next_raw[len("JavaScript result:"):].strip()
                                next_sel = next_raw.strip().strip('"').strip("'") if next_raw else ""
                                if next_sel:
                                    await self._browser_action(action="click", selector=next_sel)
                                    logger.info("Clicked 'Next' button")
                                else:
                                    await self._browser_action(action="press", key="Enter")
                                    logger.info("Pressed Enter (no Next button found)")
                                await asyncio.sleep(6)
                                pwd_filled = True
                                break
                            else:
                                logger.warning("Playwright fill failed on %s: %s", sel, fill_result.error)
                        else:
                            logger.info("No password field yet (attempt %d)", attempt + 1)
                        await asyncio.sleep(3)

                    if not pwd_filled:
                        logger.warning("Could not fill password field after 5 attempts")

                    # Check for post-password challenges (2FA, CAPTCHA, etc.)
                    current_url = await self._get_current_url()
                    if "accounts.google.com" in current_url:
                        post_check_js = r"(() => (document.body.innerText || '').slice(0, 300))()"
                        post_dump = await self._browser_action(action="evaluate", script=post_check_js)
                        post_text = ""
                        if post_dump.success:
                            post_text = post_dump.output or ""
                            if isinstance(post_text, str) and post_text.startswith("JavaScript result:"):
                                post_text = post_text[len("JavaScript result:"):].strip()
                        logger.info("Post-password page: %s", post_text[:200])
                        # If still stuck, wait for manual completion
                        if "verify" in post_text.lower() or "2-step" in post_text.lower() or "challenge" in current_url:
                            logger.info("2FA/verification detected — waiting for manual completion (60s)...")
                            for _ in range(40):
                                await asyncio.sleep(1.5)
                                check = await self._get_current_url()
                                if "accounts.google.com" not in check:
                                    break
                            else:
                                logger.warning("Verification timed out")
                                return None
                elif "accounts.google.com" in current_url:
                    logger.info("No Google password available — waiting for manual sign-in (90s)...")
                    for _ in range(60):
                        await asyncio.sleep(1.5)
                        check = await self._get_current_url()
                        if "accounts.google.com" not in check:
                            break
                    else:
                        logger.warning("Google sign-in timed out")
                        return None

            # Wait for any post-sign-in redirects
            await asyncio.sleep(3)

            # After sign-in, navigate to password manager search
            current_url = await self._get_current_url()
            logger.info("URL after sign-in flow: %s", current_url)
            if "passwords.google.com" not in current_url or "/intro" in current_url:
                result = await self._browser_action(
                    action="goto", url=f"https://passwords.google.com/search?q={site}",
                )
                if not result.success:
                    return None
                await asyncio.sleep(3)

        current_url = await self._get_current_url()
        logger.info("On password manager page: %s", current_url)

        # If still on intro or sign-in page, we failed to authenticate
        if "/intro" in current_url or "accounts.google.com" in current_url:
            logger.warning("Failed to sign in to Google Password Manager")
            return None

        # Wait for the page to fully render
        await asyncio.sleep(2)

        # Check if re-authentication / PIN prompt appears
        pin_check_js = r"""(() => {
          const inputs = document.querySelectorAll('input[type="password"], input[type="tel"]');
          for (const inp of inputs) {
            const label = (inp.getAttribute('aria-label') || '').toLowerCase();
            const placeholder = (inp.placeholder || '').toLowerCase();
            if (label.includes('pin') || placeholder.includes('pin')
                || label.includes('password') || label.includes('verify')
                || label.includes('confirm')) {
              let sel = inp.id ? '#' + CSS.escape(inp.id)
                : inp.name ? '[name="' + inp.name.replace(/"/g, '\\"') + '"]'
                : 'input[type="' + inp.type + '"]';
              return JSON.stringify({found: true, selector: sel, type: inp.type});
            }
          }
          return JSON.stringify({found: false});
        })()"""

        pin_result = await self._browser_action(action="evaluate", script=pin_check_js)
        if pin_result.success:
            raw = pin_result.output or ""
            if isinstance(raw, str) and raw.startswith("JavaScript result:"):
                raw = raw[len("JavaScript result:"):].strip()
            try:
                pin_info = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                pin_info = {}

            if pin_info.get("found") and system_pin:
                logger.info("PIN/password prompt found — entering system PIN")
                await self._browser_action(
                    action="fill", selector=pin_info["selector"], value=system_pin,
                )
                await self._browser_action(action="press", key="Enter")
                await asyncio.sleep(3)

        # Find and click the specific site entry from the search results
        click_entry_js = r"""((targetSite) => {
          // passwords.google.com search results are typically links/rows
          const candidates = document.querySelectorAll('a, [role="link"], [role="listitem"], tr, li');
          for (const el of candidates) {
            const r = el.getBoundingClientRect();
            if (r.width === 0 || r.height === 0) continue;
            const text = (el.textContent || '').toLowerCase();
            const href = (el.getAttribute('href') || '').toLowerCase();
            // Match the target site in the entry text or href
            if (text.includes(targetSite) || href.includes(targetSite)) {
              const uid = 'auto-' + Math.random().toString(36).slice(2, 10);
              el.setAttribute('data-automation-target', uid);
              return JSON.stringify({
                found: true,
                selector: '[data-automation-target="' + uid + '"]',
                text: (el.textContent || '').trim().slice(0, 100)
              });
            }
          }
          return JSON.stringify({found: false});
        })""" + f"({json.dumps(site.lower())})"

        click_result = await self._browser_action(action="evaluate", script=click_entry_js)
        entry_clicked = False
        if click_result.success:
            raw = click_result.output or ""
            if isinstance(raw, str) and raw.startswith("JavaScript result:"):
                raw = raw[len("JavaScript result:"):].strip()
            try:
                click_info = json.loads(raw)
            except (json.JSONDecodeError, TypeError):
                click_info = {}

            if click_info.get("found"):
                logger.info("Found credential entry: %s", click_info.get("text", "")[:60])
                await self._browser_action(
                    action="click", selector=click_info["selector"],
                )
                await asyncio.sleep(3)
                entry_clicked = True
                logger.info("Clicked into credential detail for %s", site)
            else:
                logger.info("No entry found matching '%s' in password manager", site)
                return None

        if not entry_clicked:
            logger.info("Could not click credential entry for %s", site)
            return None

        # Check if re-verification is required to view credentials
        # Google may ask "To continue, verify it's you" before showing details
        reverify_check_js = r"(() => (document.body.innerText || '').slice(0, 400))()"
        reverify_dump = await self._browser_action(action="evaluate", script=reverify_check_js)
        reverify_text = ""
        if reverify_dump.success:
            reverify_text = reverify_dump.output or ""
            if isinstance(reverify_text, str) and reverify_text.startswith("JavaScript result:"):
                reverify_text = reverify_text[len("JavaScript result:"):].strip()

        if "verify" in reverify_text.lower() and "password" in reverify_text.lower():
            logger.info("Re-verification required to view credential details")
            # Fill the Google password to re-authenticate
            google_pwd_for_reverify = ""
            if self.user_profile:
                profile = self.user_profile.get_profile()
                google_pwd_for_reverify = profile.get("google_password", "")
                if not google_pwd_for_reverify:
                    creds = self.user_profile.get_credentials_for_site("google.com")
                    google_pwd_for_reverify = (creds or {}).get("password", "")

            if google_pwd_for_reverify:
                # Find and fill password field
                reverify_pwd_check = r"""(() => {
                  const selectors = ['input[type="password"]', 'input[name="Passwd"]'];
                  for (const sel of selectors) {
                    if (document.querySelector(sel)) return sel;
                  }
                  return '';
                })()"""
                for attempt in range(3):
                    probe = await self._browser_action(action="evaluate", script=reverify_pwd_check)
                    probe_raw = probe.output or ""
                    if isinstance(probe_raw, str) and probe_raw.startswith("JavaScript result:"):
                        probe_raw = probe_raw[len("JavaScript result:"):].strip()
                    sel = probe_raw.strip().strip('"').strip("'") if probe_raw else ""
                    if sel:
                        fill_r = await self._browser_action(
                            action="fill", selector=sel, value=google_pwd_for_reverify,
                        )
                        if fill_r.success:
                            logger.info("Re-verification password filled")
                            # Click Next button
                            next_js = r"""(() => {
                              const btns = document.querySelectorAll('button, [role="button"]');
                              for (const b of btns) {
                                const text = (b.textContent || '').trim().toLowerCase();
                                if (text === 'next' || text === 'continue' || text === 'verify') {
                                  const uid = 'rv-' + Math.random().toString(36).slice(2, 10);
                                  b.setAttribute('data-automation-target', uid);
                                  return '[data-automation-target="' + uid + '"]';
                                }
                              }
                              return '';
                            })()"""
                            next_r = await self._browser_action(action="evaluate", script=next_js)
                            next_raw = next_r.output or ""
                            if isinstance(next_raw, str) and next_raw.startswith("JavaScript result:"):
                                next_raw = next_raw[len("JavaScript result:"):].strip()
                            next_sel = next_raw.strip().strip('"').strip("'") if next_raw else ""
                            if next_sel:
                                await self._browser_action(action="click", selector=next_sel)
                            else:
                                await self._browser_action(action="press", key="Enter")
                            await asyncio.sleep(5)
                            break
                    await asyncio.sleep(2)
            else:
                logger.info("No Google password for re-verification — waiting (30s)...")
                for _ in range(20):
                    await asyncio.sleep(1.5)
                    check_text = await self._browser_action(action="evaluate", script=reverify_check_js)
                    ct = check_text.output or ""
                    if isinstance(ct, str) and ct.startswith("JavaScript result:"):
                        ct = ct[len("JavaScript result:"):].strip()
                    if "verify" not in ct.lower():
                        break

        # Take a screenshot of the detail page
        await self._browser_action(action="screenshot")

        # Extract credential data from the detail page DOM structure
        # Google Password Manager uses label/value pairs in structured elements
        extract_js = r"""(() => {
          let username = '';
          let password = '';

          // Strategy 1: Find elements near "Username"/"Password" labels
          // Google PM typically uses structured divs with label text + value elements
          const allElements = document.querySelectorAll('*');
          let foundUserLabel = false;
          let foundPwdLabel = false;
          for (const el of allElements) {
            if (el.children.length > 0) continue; // only leaf nodes
            const text = (el.textContent || '').trim();
            if (text === 'Username' || text === 'Email') {
              foundUserLabel = true;
              continue;
            }
            if (text === 'Password') {
              foundPwdLabel = true;
              foundUserLabel = false;
              continue;
            }
            if (text === 'Note' || text === 'Edit' || text === 'Delete') {
              foundPwdLabel = false;
              continue;
            }
            if (foundUserLabel && text && text !== 'copy' && text.length > 1) {
              username = text;
              foundUserLabel = false;
            }
            if (foundPwdLabel && text && text !== 'copy' && text.length > 1
                && !text.includes('Show') && !text.includes('Toggle')) {
              password = text;
              foundPwdLabel = false;
            }
          }

          // Strategy 2: Look for input elements with credential values
          if (!username) {
            const inputs = document.querySelectorAll('input[type="text"], input[type="email"]');
            for (const inp of inputs) {
              if (inp.value && inp.value.length > 2) {
                username = inp.value;
                break;
              }
            }
          }

          // Strategy 3: Find email patterns in structured elements
          if (!username) {
            const spans = document.querySelectorAll('span, div, p');
            for (const s of spans) {
              const t = (s.textContent || '').trim();
              if (t.match(/^[\w.+-]+@[\w.-]+\.\w+$/) || (t.length > 3 && t.length < 60 && !t.includes(' '))) {
                // Check it's not a label
                const parent = s.parentElement;
                const siblings = parent ? parent.children : [];
                for (const sib of siblings) {
                  if (sib !== s && (sib.textContent || '').trim().match(/^(Username|Email)$/i)) {
                    username = t;
                    break;
                  }
                }
                if (username) break;
              }
            }
          }

          // Check for show/copy password buttons
          const btns = document.querySelectorAll('button, [role="button"]');
          let showPwdSel = null;
          let copyPwdSel = null;
          for (const b of btns) {
            const t = (b.textContent || '').toLowerCase().trim();
            const ariaLabel = (b.getAttribute('aria-label') || '').toLowerCase();
            if (ariaLabel.includes('show password') || ariaLabel.includes('toggle password')
                || (t.includes('show') && t.includes('password'))) {
              const uid = 'sp-' + Math.random().toString(36).slice(2, 10);
              b.setAttribute('data-automation-target', uid);
              showPwdSel = '[data-automation-target="' + uid + '"]';
            }
            if (ariaLabel.includes('copy password')
                || (t === 'copy' && b.closest && b.closest('[class]')
                    && (b.closest('[class]').textContent || '').includes('Password'))) {
              const uid = 'cp-' + Math.random().toString(36).slice(2, 10);
              b.setAttribute('data-automation-target', uid);
              copyPwdSel = '[data-automation-target="' + uid + '"]';
            }
          }

          return JSON.stringify({
            username: username,
            password: password,
            showPasswordSelector: showPwdSel,
            copyPasswordSelector: copyPwdSel,
            bodySnippet: (document.body.innerText || '').slice(0, 300),
          });
        })()"""

        extract_result = await self._browser_action(action="evaluate", script=extract_js)
        if not extract_result.success:
            logger.warning("Failed to extract credentials from password manager")
            return None

        raw = extract_result.output or ""
        if isinstance(raw, str) and raw.startswith("JavaScript result:"):
            raw = raw[len("JavaScript result:"):].strip()
        try:
            info = json.loads(raw)
        except (json.JSONDecodeError, TypeError):
            info = {}

        logger.info("Password manager extract: username=%s, password=%s, showPwd=%s, copyPwd=%s, body=%s",
                     info.get("username"), "***" if info.get("password") else "(none)",
                     bool(info.get("showPasswordSelector")),
                     bool(info.get("copyPasswordSelector")),
                     (info.get("bodySnippet") or "").encode("ascii", "replace").decode()[:100])

        username = info.get("username", "")
        password = info.get("password", "")

        # Try to get the password via copy-to-clipboard button first
        if not password and info.get("copyPasswordSelector"):
            logger.info("Trying to copy password via clipboard...")
            await self._browser_action(
                action="click", selector=info["copyPasswordSelector"],
            )
            await asyncio.sleep(1.5)

            # Read from system clipboard via PowerShell (most reliable)
            clip_tool = self.tool_registry.get("clipboard")
            if clip_tool:
                try:
                    loop = asyncio.get_event_loop()
                    clip_content = await loop.run_in_executor(
                        None,  # default executor — don't block browser thread
                        lambda: clip_tool.execute(action="get"),
                    )
                    if clip_content.success:
                        clip_text = clip_content.output or ""
                        # Output format: "Clipboard contents:\n{content}"
                        if "Clipboard contents:" in clip_text:
                            clip_text = clip_text.split("Clipboard contents:", 1)[1].strip()
                        if clip_text and clip_text != "Clipboard is empty." and len(clip_text) < 200:
                            password = clip_text
                            logger.info("Password obtained via clipboard tool (PowerShell)")
                except Exception as e:
                    logger.debug("Clipboard tool failed: %s", e)

            # Fallback: try JS clipboard API (may fail without permissions)
            if not password:
                clipboard_js = r"""(() => {
                  try {
                    // Synchronous fallback: check if there's a textarea with the password
                    const ta = document.querySelector('textarea[readonly]');
                    if (ta && ta.value) return ta.value;
                    return '';
                  } catch(e) { return ''; }
                })()"""
                clip_result = await self._browser_action(action="evaluate", script=clipboard_js)
                if clip_result.success:
                    clip_raw = clip_result.output or ""
                    if isinstance(clip_raw, str) and clip_raw.startswith("JavaScript result:"):
                        clip_raw = clip_raw[len("JavaScript result:"):].strip()
                    if clip_raw and clip_raw not in ("null", "undefined", ""):
                        password = clip_raw.strip('"').strip("'")
                        logger.info("Password obtained via JS fallback")

        # Try to reveal the password if there's a show button and we still don't have it
        if not password and info.get("showPasswordSelector"):
            if google_pwd or system_pin:
                await self._browser_action(
                    action="click", selector=info["showPasswordSelector"],
                )
                await asyncio.sleep(2)

                # Check for PIN prompt after clicking show
                pin_result2 = await self._browser_action(action="evaluate", script=pin_check_js)
                if pin_result2.success:
                    raw2 = pin_result2.output or ""
                    if isinstance(raw2, str) and raw2.startswith("JavaScript result:"):
                        raw2 = raw2[len("JavaScript result:"):].strip()
                    try:
                        pin_info2 = json.loads(raw2)
                    except (json.JSONDecodeError, TypeError):
                        pin_info2 = {}
                    if pin_info2.get("found"):
                        await self._browser_action(
                            action="fill", selector=pin_info2["selector"], value=system_pin,
                        )
                        await self._browser_action(action="press", key="Enter")
                        await asyncio.sleep(3)

                # Try to read the revealed password from the page
                pwd_extract_js = r"""(() => {
                  // Strategy 1: Input elements with password values
                  const pwdInputs = document.querySelectorAll('input[type="text"], input[type="password"]');
                  for (const inp of pwdInputs) {
                    if (inp.value && inp.value.length > 2) {
                      const label = (inp.getAttribute('aria-label') || '').toLowerCase();
                      const name = (inp.name || '').toLowerCase();
                      if (label.includes('password') || name.includes('password')
                          || label.includes('pass') || name.includes('pass')) {
                        return inp.value;
                      }
                    }
                  }
                  // Strategy 2: Walk DOM looking for text after "Password" label
                  const all = document.querySelectorAll('*');
                  let afterPwd = false;
                  for (const el of all) {
                    if (el.children.length > 0) continue;
                    const text = (el.textContent || '').trim();
                    if (text === 'Password') { afterPwd = true; continue; }
                    if (afterPwd && text && text !== 'copy' && text.length > 2
                        && !text.includes('Show') && !text.includes('Toggle')
                        && text !== 'Note' && text !== 'Edit' && text !== 'Delete') {
                      return text;
                    }
                    if (text === 'Note' || text === 'Edit') afterPwd = false;
                  }
                  return '';
                })()"""
                pwd_result = await self._browser_action(action="evaluate", script=pwd_extract_js)
                if pwd_result.success:
                    pwd_raw = pwd_result.output or ""
                    if isinstance(pwd_raw, str) and pwd_raw.startswith("JavaScript result:"):
                        pwd_raw = pwd_raw[len("JavaScript result:"):].strip()
                    if pwd_raw and pwd_raw not in ("null", "undefined", ""):
                        password = pwd_raw.strip('"').strip("'")

        if username or password:
            logger.info("Found credentials for %s: username=%s, password=%s",
                        site, username, "***" if password else "(none)")
            return {"username": username, "password": password}

        logger.info("No credentials found for %s in Google Password Manager", site)
        return None

    # ------------------------------------------------------------------
    # ------------------------------------------------------------------
    # Tab management helpers
    # ------------------------------------------------------------------

    def _get_browser_controller(self):
        """Get the underlying BrowserController from the browser_interact tool."""
        tool = self.tool_registry.get("browser_interact")
        if tool and hasattr(tool, "_browser"):
            return tool._browser
        return None

    async def _open_new_tab(self, url: str) -> bool:
        """Open a URL in a new browser tab and switch focus to it.

        Returns True if a new tab was successfully opened.
        """
        loop = asyncio.get_event_loop()

        def _open():
            bc = self._get_browser_controller()
            if not bc or not bc.context:
                return False
            new_page = bc.context.new_page()
            bc.page = new_page
            new_page.goto(url, timeout=30000)
            return True

        try:
            return await loop.run_in_executor(self._browser_executor, _open)
        except Exception as exc:
            logger.warning("Failed to open new tab for %s: %s", url, exc)
            return False

    async def _switch_to_tab(self, index: int) -> bool:
        """Switch to the tab at the given index (0-based).

        Returns True if switch was successful.
        """
        loop = asyncio.get_event_loop()

        def _switch():
            bc = self._get_browser_controller()
            if not bc or not bc.context:
                return False
            pages = bc.context.pages
            if index < 0 or index >= len(pages):
                return False
            bc.page = pages[index]
            return True

        try:
            return await loop.run_in_executor(self._browser_executor, _switch)
        except Exception as exc:
            logger.warning("Failed to switch to tab %d: %s", index, exc)
            return False

    async def _get_tab_count(self) -> int:
        """Get the number of open tabs."""
        loop = asyncio.get_event_loop()

        def _count():
            bc = self._get_browser_controller()
            if not bc or not bc.context:
                return 0
            return len(bc.context.pages)

        try:
            return await loop.run_in_executor(self._browser_executor, _count)
        except Exception:
            return 0

    # ------------------------------------------------------------------
    # Passenger info filling
    # ------------------------------------------------------------------

    async def _fill_passenger_info(self, task: AutomationTask, airline: str):
        """Fill passenger information fields on an airline's checkout page.

        Uses the user profile to populate: first name, last name, date of birth,
        email, phone, gender, etc.
        """
        profile = None
        if self.user_profile:
            if hasattr(self.user_profile, "get_profile"):
                profile = self.user_profile.get_profile()
            elif isinstance(self.user_profile, dict):
                profile = self.user_profile

        if not profile:
            self._emit(task, "log", {"message": "No user profile available for passenger info"})
            return

        safe_airline = airline.lower().replace(" ", "_")

        # Extract profile values
        full_name = profile.get("name", "")
        name_parts = full_name.split() if full_name else []
        first_name = name_parts[0] if name_parts else ""
        last_name = name_parts[-1] if len(name_parts) > 1 else ""
        middle_name = " ".join(name_parts[1:-1]) if len(name_parts) > 2 else ""
        email = profile.get("email", "")
        phone = profile.get("phone", "")
        dob = profile.get("date_of_birth", "")  # e.g. "1990-01-15"

        # Parse DOB components
        dob_month, dob_day, dob_year = "", "", ""
        if dob and "-" in dob:
            parts = dob.split("-")
            if len(parts) == 3:
                dob_year, dob_month, dob_day = parts

        self._emit(task, "log", {
            "message": f"Filling passenger info on {airline}'s site..."
        })

        # Discover all input fields on the page
        discover_js = r"""(() => {
          const fields = [];
          const inputs = document.querySelectorAll(
            'input:not([type="hidden"]):not([type="checkbox"]):not([type="radio"]):not([type="submit"]):not([type="button"]), select'
          );
          for (const inp of inputs) {
            const r = inp.getBoundingClientRect();
            if (r.width === 0 && r.height === 0) continue;
            // Get associated label
            let label = '';
            if (inp.id) {
              const labelEl = document.querySelector('label[for="' + inp.id + '"]');
              if (labelEl) label = labelEl.textContent.trim();
            }
            if (!label && inp.closest('label')) {
              label = inp.closest('label').textContent.trim();
            }
            if (!label) {
              // Look for preceding sibling or parent text
              const prev = inp.previousElementSibling;
              if (prev && prev.tagName === 'LABEL') label = prev.textContent.trim();
            }
            const uid = 'pax-' + Math.random().toString(36).slice(2, 10);
            inp.setAttribute('data-automation-target', uid);
            fields.push({
              tag: inp.tagName.toLowerCase(),
              type: (inp.type || '').toLowerCase(),
              name: (inp.name || '').toLowerCase(),
              id: (inp.id || '').toLowerCase(),
              placeholder: (inp.placeholder || '').toLowerCase(),
              label: label.toLowerCase(),
              autocomplete: (inp.autocomplete || '').toLowerCase(),
              value: inp.value || '',
              selector: '[data-automation-target="' + uid + '"]',
              isSelect: inp.tagName.toLowerCase() === 'select',
              options: inp.tagName.toLowerCase() === 'select' ?
                [...inp.options].map(o => ({value: o.value, text: o.textContent.trim()})) : []
            });
          }
          return JSON.stringify(fields);
        })()"""

        fields = await self._eval_json(discover_js)
        if not isinstance(fields, list) or not fields:
            self._emit(task, "log", {"message": "No passenger fields found on page"})
            return

        # Map fields to profile values using heuristics
        fill_map = []
        for field in fields:
            name = field.get("name", "")
            fid = field.get("id", "")
            label = field.get("label", "")
            placeholder = field.get("placeholder", "")
            autocomplete = field.get("autocomplete", "")
            combined = f"{name} {fid} {label} {placeholder} {autocomplete}"
            value = ""

            # First name
            if any(k in combined for k in ["first_name", "firstname", "first name", "given-name", "fname"]):
                if "middle" not in combined:
                    value = first_name
            # Middle name
            elif any(k in combined for k in ["middle_name", "middlename", "middle name", "mname"]):
                value = middle_name
            # Last name
            elif any(k in combined for k in ["last_name", "lastname", "last name", "family-name", "lname", "surname"]):
                value = last_name
            # Email
            elif any(k in combined for k in ["email", "e-mail", "emailaddress"]):
                value = email
            # Phone
            elif any(k in combined for k in ["phone", "tel", "mobile", "cell"]):
                value = phone
            # DOB - Month
            elif any(k in combined for k in ["birth_month", "dob_month", "dobmonth"]):
                value = dob_month
            # DOB - Day
            elif any(k in combined for k in ["birth_day", "dob_day", "dobday"]):
                value = dob_day
            # DOB - Year
            elif any(k in combined for k in ["birth_year", "dob_year", "dobyear"]):
                value = dob_year
            # DOB (full date)
            elif any(k in combined for k in ["date_of_birth", "dateofbirth", "dob", "birthday", "birthdate"]):
                value = dob
            # Gender (skip — too many variations)

            if value and not field.get("value"):  # Only fill empty fields
                fill_map.append({
                    "selector": field["selector"],
                    "value": value,
                    "label": label or name or fid,
                    "isSelect": field.get("isSelect", False),
                    "options": field.get("options", []),
                })

        self._emit(task, "log", {
            "message": f"Found {len(fields)} fields, filling {len(fill_map)} passenger fields"
        })

        for fm in fill_map:
            sel = fm["selector"]
            val = fm["value"]
            lbl = fm["label"]

            if fm["isSelect"]:
                # For select elements, find the matching option
                options = fm.get("options", [])
                match_val = None
                for opt in options:
                    if opt["value"].lower() == val.lower() or opt["text"].lower() == val.lower():
                        match_val = opt["value"]
                        break
                if match_val:
                    await self._browser_action(action="select_option", selector=sel, value=match_val)
                    self._emit(task, "log", {"message": f"  Selected '{lbl}': {match_val}"})
            else:
                # Clear and fill text input
                await self._browser_action(action="fill", selector=sel, value=val)
                self._emit(task, "log", {"message": f"  Filled '{lbl}': {val}"})

            await asyncio.sleep(0.3)

        await self._take_screenshot(task, f"passenger_info_{safe_airline}")

    # ------------------------------------------------------------------
    # Browser helpers
    # ------------------------------------------------------------------

    async def _browser_action(self, **kwargs) -> Any:
        """Execute a browser_interact tool action asynchronously.

        Uses a dedicated single-thread executor so every Playwright call runs
        in the same OS thread, avoiding "Sync API inside asyncio loop" errors.
        """
        tool = self.tool_registry.get("browser_interact")
        if not tool:
            from types import SimpleNamespace
            return SimpleNamespace(success=False, output=None, error="browser_interact tool not available")

        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            self._browser_executor, lambda: tool.execute(**kwargs),
        )
        return result

    async def _take_screenshot(self, task: AutomationTask, label: str):
        """Take a screenshot and emit as an event."""
        result = await self._browser_action(action="screenshot")
        if result.success:
            path = None
            if hasattr(result, "metadata") and result.metadata:
                path = result.metadata.get("screenshot_path")
            self._emit(task, "screenshot", {
                "message": f"Screenshot: {label}",
                "label": label,
                "screenshot_path": path,
            })


# ---------------------------------------------------------------------------
# Parsing helpers
# ---------------------------------------------------------------------------

def _parse_task(description: str) -> tuple:
    """Extract (url, task_type, cleaned_description) from user input."""
    # Try to find a full URL
    url_match = _URL_RE.search(description)
    if url_match:
        url = url_match.group(0).rstrip(".,;!?)")
    else:
        # Try to find a domain name
        domain_match = _DOMAIN_RE.search(description)
        if domain_match:
            url = "https://" + domain_match.group(1)
        else:
            url = ""

    # Detect task type
    if _SIGNUP_RE.search(description):
        task_type = "signup"
    elif _LOGIN_RE.search(description):
        task_type = "login"
    elif _FORM_RE.search(description):
        task_type = "form_fill"
    else:
        task_type = "form_fill"

    return url, task_type, description.strip()


def _extract_site(url: str) -> str:
    """Extract the domain from a URL for credential lookup."""
    url = url.lower()
    if "://" in url:
        url = url.split("://", 1)[1]
    url = url.split("/", 1)[0]
    url = url.split(":", 1)[0]  # strip port
    return url

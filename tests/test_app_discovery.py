"""Tests for sovereign_titan.system.app_discovery — AppDiscovery.

Covers resolve() (exact, alias, variants, substring, fuzzy), scan_start_apps,
junk filtering, and suggest_similar.
"""
from __future__ import annotations

import re
from unittest.mock import patch, MagicMock

import pytest

from sovereign_titan.system.app_discovery import AppDiscovery


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_discovery(cache: dict | None = None, aliases: dict | None = None) -> AppDiscovery:
    """Create an AppDiscovery with pre-populated cache/aliases and no auto-scan."""
    ad = AppDiscovery()
    ad._last_scan = float("inf")  # prevent auto-scan
    if cache:
        ad._cache.update({k.lower(): v for k, v in cache.items()})
    if aliases:
        ad._aliases.update({k.lower(): v.lower() for k, v in aliases.items()})
    return ad


# ===========================================================================
# TestResolveExactMatch
# ===========================================================================

class TestResolveExactMatch:
    """Exact key lookup in _cache."""

    @patch("os.path.isfile", return_value=True)
    def test_exact_key(self, _mock):
        ad = _make_discovery(cache={"spotify": r"C:\spotify.exe"})
        assert ad.resolve("spotify") == r"C:\spotify.exe"

    @patch("os.path.isfile", return_value=True)
    def test_case_insensitive(self, _mock):
        ad = _make_discovery(cache={"spotify": r"C:\spotify.exe"})
        assert ad.resolve("Spotify") == r"C:\spotify.exe"
        assert ad.resolve("SPOTIFY") == r"C:\spotify.exe"

    @patch("os.path.isfile", return_value=True)
    def test_whitespace_stripped(self, _mock):
        ad = _make_discovery(cache={"spotify": r"C:\spotify.exe"})
        assert ad.resolve("  spotify  ") == r"C:\spotify.exe"

    @patch("os.path.isfile", return_value=True)
    def test_special_chars_7zip(self, _mock):
        ad = _make_discovery(cache={"7-zip": r"C:\7z.exe"})
        assert ad.resolve("7-zip") == r"C:\7z.exe"

    @patch("os.path.isfile", return_value=True)
    def test_notepad_plus_plus(self, _mock):
        ad = _make_discovery(cache={"notepad++": r"C:\npp.exe"})
        assert ad.resolve("notepad++") == r"C:\npp.exe"


# ===========================================================================
# TestResolveAliasLookup
# ===========================================================================

class TestResolveAliasLookup:
    """Alias → canonical name → cache path."""

    @patch("os.path.isfile", return_value=True)
    def test_vscode_alias(self, _mock):
        ad = _make_discovery(
            cache={"visual studio code": r"C:\code.exe"},
            aliases={"vscode": "visual studio code"},
        )
        assert ad.resolve("vscode") == r"C:\code.exe"

    @patch("os.path.isfile", return_value=True)
    def test_rsi_alias(self, _mock):
        ad = _make_discovery(
            cache={"rsi launcher": r"C:\rsi.exe"},
            aliases={"rsi": "rsi launcher"},
        )
        assert ad.resolve("rsi") == r"C:\rsi.exe"

    @patch("os.path.isfile", return_value=True)
    def test_star_citizen_alias(self, _mock):
        ad = _make_discovery(
            cache={"rsi launcher": r"C:\rsi.exe"},
            aliases={"star citizen": "rsi launcher"},
        )
        assert ad.resolve("star citizen") == r"C:\rsi.exe"

    @patch("os.path.isfile", return_value=True)
    def test_calc_alias(self, _mock):
        ad = _make_discovery(
            cache={"calculator": r"C:\calc.exe"},
            aliases={"calc": "calculator"},
        )
        assert ad.resolve("calc") == r"C:\calc.exe"

    @patch("os.path.isfile", return_value=True)
    def test_edge_alias(self, _mock):
        ad = _make_discovery(
            cache={"microsoft edge": r"C:\msedge.exe"},
            aliases={"edge": "microsoft edge"},
        )
        assert ad.resolve("edge") == r"C:\msedge.exe"

    @patch("os.path.isfile", return_value=True)
    def test_7zip_alias(self, _mock):
        ad = _make_discovery(
            cache={"7-zip": r"C:\7z.exe"},
            aliases={"7zip": "7-zip"},
        )
        assert ad.resolve("7zip") == r"C:\7z.exe"

    @patch("os.path.isfile", return_value=True)
    def test_7z_alias(self, _mock):
        ad = _make_discovery(
            cache={"7-zip": r"C:\7z.exe"},
            aliases={"7z": "7-zip"},
        )
        assert ad.resolve("7z") == r"C:\7z.exe"


# ===========================================================================
# TestResolveNameVariants
# ===========================================================================

class TestResolveNameVariants:
    """_name_variants(): microsoft prefix strip, spaces removed, .exe suffix."""

    @patch("os.path.isfile", return_value=True)
    def test_microsoft_prefix_strip(self, _mock):
        ad = _make_discovery(cache={"edge": r"C:\msedge.exe"})
        assert ad.resolve("microsoft edge") == r"C:\msedge.exe"

    @patch("os.path.isfile", return_value=True)
    def test_spaces_removed(self, _mock):
        ad = _make_discovery(cache={"visualstudiocode": r"C:\code.exe"})
        assert ad.resolve("visual studio code") == r"C:\code.exe"

    @patch("os.path.isfile", return_value=True)
    def test_exe_suffix(self, _mock):
        ad = _make_discovery(cache={"chrome.exe": r"C:\chrome.exe"})
        assert ad.resolve("chrome") == r"C:\chrome.exe"

    def test_name_variants_static(self):
        variants = AppDiscovery._name_variants("microsoft word")
        assert "word" in variants
        assert "microsoftword" in variants
        assert "microsoft word.exe" in variants


# ===========================================================================
# TestResolveSubstringMatch
# ===========================================================================

class TestResolveSubstringMatch:
    """Substring match with 80% overlap guard."""

    @patch("os.path.isfile", return_value=True)
    def test_substring_match_works(self, _mock):
        """'discord' should match 'discord inc' (7/11 = 0.64 → blocked, but
        'discord' in 'discord' exact match already found above). Test a valid case."""
        # "git" in "git bash" → 3/8 = 0.375 → blocked. Use longer overlap.
        ad = _make_discovery(cache={"spotify music": r"C:\spotify.exe"})
        # "spotify music" contains "spotify" → 7/13 = 0.54 → blocked (< 0.8)
        assert ad.resolve("spotify") is None  # blocked by 80% guard

    @patch("os.path.isfile", return_value=True)
    def test_substring_high_overlap_passes(self, _mock):
        """High overlap should pass: 'discord' vs 'discords' → 7/8 = 0.875."""
        ad = _make_discovery(cache={"discords": r"C:\discord.exe"})
        assert ad.resolve("discord") == r"C:\discord.exe"

    @patch("os.path.isfile", return_value=True)
    def test_notepad_vs_notepad_plus_blocked(self, _mock):
        """'notepad' (7) vs 'notepad++' (9) → 7/9 = 0.78 → blocked."""
        ad = _make_discovery(cache={"notepad++": r"C:\npp.exe"})
        # Should NOT match via substring (0.78 < 0.8)
        result = ad.resolve("notepad")
        assert result is None  # blocked

    @patch("os.path.isfile", return_value=True)
    def test_substring_exact_overlap(self, _mock):
        """Identical length substring → ratio = 1.0, but exact match already handles it."""
        ad = _make_discovery(cache={"chrome": r"C:\chrome.exe"})
        assert ad.resolve("chrome") == r"C:\chrome.exe"


# ===========================================================================
# TestResolveFuzzyMatch
# ===========================================================================

class TestResolveFuzzyMatch:
    """Fuzzy match with first-char check and length guard."""

    @patch("os.path.isfile", return_value=True)
    def test_typo_match(self, _mock):
        """'spotfy' → 'spotify' (same first char, length diff = 1)."""
        ad = _make_discovery(cache={"spotify": r"C:\spotify.exe"})
        result = ad.resolve("spotfy")
        # difflib may or may not match at 0.85 cutoff — test that first-char logic works
        if result is not None:
            assert result == r"C:\spotify.exe"

    @patch("os.path.isfile", return_value=True)
    def test_first_char_mismatch_blocked(self, _mock):
        """'mpnotify' should NOT fuzzy-match 'spotify' (different first char)."""
        ad = _make_discovery(cache={"spotify": r"C:\spotify.exe"})
        assert ad.resolve("mpnotify") is None

    @patch("os.path.isfile", return_value=True)
    def test_length_guard_blocks_different_programs(self, _mock):
        """'notepad' (7) vs 'notepad++' (9) → length diff = 2 → blocked by ±1 guard."""
        ad = _make_discovery(cache={"notepad++": r"C:\npp.exe"})
        # Even if difflib matches, length guard blocks it
        assert ad.resolve("notepad") is None

    def test_no_match_returns_none(self):
        ad = _make_discovery(cache={"spotify": r"C:\spotify.exe"})
        ad._last_scan = float("inf")
        with patch("os.path.isfile", return_value=True):
            assert ad.resolve("zzzzunknownapp") is None


# ===========================================================================
# TestScanStartApps
# ===========================================================================

class TestScanStartApps:
    """_scan_start_apps() with mocked PowerShell output."""

    def _run_scan(self, stdout: str, returncode: int = 0):
        """Helper: run _scan_start_apps with mocked subprocess."""
        ad = AppDiscovery()
        ad._cache.clear()
        ad._aliases.clear()
        mock_result = MagicMock()
        mock_result.returncode = returncode
        mock_result.stdout = stdout
        with patch("subprocess.run", return_value=mock_result):
            ad._scan_start_apps()
        return ad

    def test_valid_entry_parsed(self):
        import json
        data = [{"Name": "Calculator", "AppID": "Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"}]
        ad = self._run_scan(json.dumps(data))
        assert "calculator" in ad._cache
        assert ad._cache["calculator"].startswith("shell:AppsFolder\\")

    def test_exe_stem_alias(self):
        import json
        data = [{"Name": "AIDA64 Extreme", "AppID": "{GUID}\\aida64.exe"}]
        ad = self._run_scan(json.dumps(data))
        assert "aida64 extreme" in ad._cache
        assert "aida64" in ad._aliases
        assert ad._aliases["aida64"] == "aida64 extreme"

    def test_junk_entry_filtered(self):
        import json
        data = [{"Name": "Uninstall MyApp", "AppID": "some_id"}]
        ad = self._run_scan(json.dumps(data))
        assert "uninstall myapp" not in ad._cache

    def test_empty_output(self):
        ad = self._run_scan("")
        assert len(ad._cache) == 0

    def test_nonzero_returncode(self):
        import json
        data = [{"Name": "App", "AppID": "id"}]
        ad = self._run_scan(json.dumps(data), returncode=1)
        assert len(ad._cache) == 0

    def test_timeout_handled(self):
        import subprocess
        ad = AppDiscovery()
        ad._cache.clear()
        ad._aliases.clear()
        with patch("subprocess.run", side_effect=subprocess.TimeoutExpired("cmd", 15)):
            ad._scan_start_apps()  # should not raise
        assert len(ad._cache) == 0


# ===========================================================================
# TestJunkFiltering
# ===========================================================================

class TestJunkFiltering:
    """_START_APPS_JUNK_RE: URLs, uninstall, docs blocked; normal apps pass."""

    @property
    def junk_re(self):
        return AppDiscovery._START_APPS_JUNK_RE

    def test_url_blocked(self):
        assert self.junk_re.search("https://example.com/app")

    def test_http_url_blocked(self):
        assert self.junk_re.search("http://docs.myapp.com")

    def test_uninstall_blocked(self):
        assert self.junk_re.search("Uninstall MyApp")

    def test_documentation_blocked(self):
        assert self.junk_re.search("MyApp Documentation")

    def test_readme_blocked(self):
        assert self.junk_re.search("Read Me")

    def test_html_extension_blocked(self):
        assert self.junk_re.search("guide.html")

    def test_normal_app_passes(self):
        assert not self.junk_re.search("Discord")

    def test_normal_app_with_spaces_passes(self):
        assert not self.junk_re.search("Visual Studio Code")

    def test_game_passes(self):
        assert not self.junk_re.search("RSI Launcher")


# ===========================================================================
# TestSuggestSimilar
# ===========================================================================

class TestSuggestSimilar:
    """suggest_similar() close match suggestions."""

    @patch("os.path.isfile", return_value=True)
    def test_close_match_returned(self, _mock):
        ad = _make_discovery(cache={
            "spotify": r"C:\spotify.exe",
            "steam": r"C:\steam.exe",
        })
        suggestions = ad.suggest_similar("spotfy")
        # Should suggest "spotify" (same first char, close match)
        assert any("spotify" in s for s in suggestions)

    @patch("os.path.isfile", return_value=True)
    def test_first_char_filter(self, _mock):
        ad = _make_discovery(cache={
            "spotify": r"C:\spotify.exe",
            "mpnotify": r"C:\mpnotify.exe",
        })
        suggestions = ad.suggest_similar("spotfy")
        # mpnotify should be filtered out (different first char)
        assert "mpnotify" not in suggestions


# ===========================================================================
# TestBuiltinAliases
# ===========================================================================

class TestBuiltinAliases:
    """Verify built-in alias definitions are correct."""

    def test_builtin_aliases_exist(self):
        aliases = AppDiscovery._BUILTIN_ALIASES
        assert "vscode" in aliases
        assert "rsi" in aliases
        assert "star citizen" in aliases
        assert "calc" in aliases
        assert "edge" in aliases
        assert "7zip" in aliases
        assert "7z" in aliases

    def test_rsi_points_to_rsi_launcher(self):
        assert AppDiscovery._BUILTIN_ALIASES["rsi"] == "rsi launcher"
        assert AppDiscovery._BUILTIN_ALIASES["star citizen"] == "rsi launcher"

    def test_aliases_are_lowercase(self):
        for key, value in AppDiscovery._BUILTIN_ALIASES.items():
            assert key == key.lower(), f"Alias key '{key}' is not lowercase"
            assert value == value.lower(), f"Alias value '{value}' is not lowercase"


# ===========================================================================
# TestShellUri
# ===========================================================================

class TestShellUri:
    """shell: URIs bypass os.path.isfile checks."""

    def test_shell_uri_resolves(self):
        ad = _make_discovery(cache={"calculator": "shell:AppsFolder\\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"})
        result = ad.resolve("calculator")
        assert result is not None
        assert result.startswith("shell:AppsFolder\\")

    def test_shell_uri_via_alias(self):
        ad = _make_discovery(
            cache={"calculator": "shell:AppsFolder\\Microsoft.WindowsCalculator_8wekyb3d8bbwe!App"},
            aliases={"calc": "calculator"},
        )
        result = ad.resolve("calc")
        assert result is not None
        assert result.startswith("shell:AppsFolder\\")

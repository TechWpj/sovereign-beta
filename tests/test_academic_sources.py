"""Tests for academic source integration (Phase 7).

Covers: source registry, topic detector, override rules, API clients (mocked),
academic search tool, web search blending, deep analysis integration, skill registry.
"""
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch, call

import pytest


# =========================================================================
# 1. Source Registry
# =========================================================================

class TestSourceRegistry:
    def test_academic_sources_populated(self):
        from sovereign_titan.sources.registry import ACADEMIC_SOURCES
        assert len(ACADEMIC_SOURCES) >= 16

    def test_semantic_scholar_has_api(self):
        from sovereign_titan.sources.registry import ACADEMIC_SOURCES
        ss = ACADEMIC_SOURCES["semantic_scholar"]
        assert ss.has_api is True
        assert "semanticscholar" in ss.api_url

    def test_ssrn_no_api(self):
        from sovereign_titan.sources.registry import ACADEMIC_SOURCES
        ssrn = ACADEMIC_SOURCES["ssrn"]
        assert ssrn.has_api is False

    def test_domain_sources_mapping(self):
        from sovereign_titan.sources.registry import DOMAIN_SOURCES
        assert "pubmed" in DOMAIN_SOURCES["medical"]
        assert "semantic_scholar" in DOMAIN_SOURCES["ai"]
        assert "arxiv" in DOMAIN_SOURCES["cs"]

    def test_get_sources_for_ai_topic(self):
        from sovereign_titan.sources.registry import get_sources_for_topic
        sources = get_sources_for_topic(["ai"])
        names = [s.name for s in sources]
        assert "semantic_scholar" in names
        assert "arxiv" in names

    def test_get_sources_for_medical_topic(self):
        from sovereign_titan.sources.registry import get_sources_for_topic
        sources = get_sources_for_topic(["medical"])
        names = [s.name for s in sources]
        assert "pubmed" in names

    def test_get_sources_fallback_to_general(self):
        from sovereign_titan.sources.registry import get_sources_for_topic
        sources = get_sources_for_topic(["nonexistent_domain_xyz"])
        assert len(sources) > 0  # Should fall back to general

    def test_sources_sorted_by_priority(self):
        from sovereign_titan.sources.registry import get_sources_for_topic
        sources = get_sources_for_topic(["science"])
        priorities = [s.priority for s in sources]
        assert priorities == sorted(priorities)

    def test_sources_deduplicated(self):
        from sovereign_titan.sources.registry import get_sources_for_topic
        # ai and cs share semantic_scholar and arxiv
        sources = get_sources_for_topic(["ai", "cs"])
        names = [s.name for s in sources]
        assert len(names) == len(set(names))

    def test_second_line_sources_exist(self):
        from sovereign_titan.sources.registry import SECOND_LINE_SOURCES
        assert "nature" in SECOND_LINE_SOURCES
        assert "google_scholar" in SECOND_LINE_SOURCES


# =========================================================================
# 2. Topic Detector
# =========================================================================

class TestTopicDetector:
    def test_detect_ai_domain(self):
        from sovereign_titan.sources.topic_detector import detect_domains
        domains = detect_domains("machine learning transformer architecture")
        assert "ai" in domains

    def test_detect_medical_domain(self):
        from sovereign_titan.sources.topic_detector import detect_domains
        domains = detect_domains("clinical trial for diabetes medication")
        assert "medical" in domains

    def test_detect_cs_domain(self):
        from sovereign_titan.sources.topic_detector import detect_domains
        domains = detect_domains("distributed database performance optimization")
        assert "cs" in domains

    def test_detect_economics_domain(self):
        from sovereign_titan.sources.topic_detector import detect_domains
        domains = detect_domains("GDP growth and inflation rates")
        assert "economics" in domains

    def test_detect_multiple_domains(self):
        from sovereign_titan.sources.topic_detector import detect_domains
        domains = detect_domains("deep learning genomic protein structure prediction")
        assert len(domains) >= 2

    def test_fallback_to_general(self):
        from sovereign_titan.sources.topic_detector import detect_domains
        domains = detect_domains("random words that match nothing specific")
        assert domains == ["general"]

    def test_empty_query_returns_general(self):
        from sovereign_titan.sources.topic_detector import detect_domains
        assert detect_domains("") == ["general"]
        assert detect_domains("   ") == ["general"]

    def test_detect_journalism(self):
        from sovereign_titan.sources.topic_detector import detect_domains
        domains = detect_domains("investigative journalism press freedom")
        assert "journalism" in domains

    def test_detect_biology(self):
        from sovereign_titan.sources.topic_detector import detect_domains
        domains = detect_domains("genomic sequencing DNA analysis")
        assert "biology" in domains


# =========================================================================
# 3. Override Rules
# =========================================================================

class TestOverrides:
    def test_music_playback_detected(self):
        from sovereign_titan.sources.overrides import is_music_playback_request
        assert is_music_playback_request("play some jazz music") is True
        assert is_music_playback_request("listen to hip hop playlist") is True

    def test_music_research_not_skipped(self):
        from sovereign_titan.sources.overrides import should_skip_academic_sources
        assert should_skip_academic_sources("research the history of jazz music") is False
        assert should_skip_academic_sources("analyze the impact of rock music") is False

    def test_non_music_not_skipped(self):
        from sovereign_titan.sources.overrides import should_skip_academic_sources
        assert should_skip_academic_sources("what is quantum computing") is False

    def test_playback_skips_academic(self):
        from sovereign_titan.sources.overrides import should_skip_academic_sources
        assert should_skip_academic_sources("play relaxing songs") is True

    def test_site_operator_detected(self):
        from sovereign_titan.sources.overrides import get_user_site_override
        assert get_user_site_override("search site:reuters.com inflation") == "reuters.com"

    def test_from_pattern_detected(self):
        from sovereign_titan.sources.overrides import get_user_site_override
        assert get_user_site_override("find articles from nature.com") == "nature.com"
        assert get_user_site_override("get data on bbc.co.uk") == "bbc.co.uk"

    def test_no_override_for_normal_query(self):
        from sovereign_titan.sources.overrides import get_user_site_override
        assert get_user_site_override("what is machine learning") is None

    def test_empty_query_no_override(self):
        from sovereign_titan.sources.overrides import get_user_site_override
        assert get_user_site_override("") is None


# =========================================================================
# 4. API Clients (mocked)
# =========================================================================

class TestAPIClients:
    """Test each API client with mocked HTTP responses."""

    def _mock_response(self, json_data=None, text_data=None, status=200):
        resp = MagicMock()
        resp.status_code = status
        resp.raise_for_status = MagicMock()
        if json_data is not None:
            resp.json.return_value = json_data
        if text_data is not None:
            resp.text = text_data
        return resp

    @patch("sovereign_titan.sources.clients.httpx")
    def test_semantic_scholar(self, mock_httpx):
        mock_httpx.get.return_value = self._mock_response(json_data={
            "data": [{
                "title": "Attention Is All You Need",
                "url": "https://www.semanticscholar.org/paper/xxx",
                "year": 2017,
                "abstract": "The dominant sequence transduction models...",
                "citationCount": 100000,
                "tldr": {"text": "Introduces the Transformer architecture."},
            }]
        })
        from sovereign_titan.sources.clients import search_semantic_scholar
        results = search_semantic_scholar("transformer")
        assert len(results) == 1
        assert results[0]["title"] == "Attention Is All You Need"
        assert results[0]["source"] == "Semantic Scholar"

    @patch("sovereign_titan.sources.clients.httpx")
    def test_arxiv(self, mock_httpx):
        xml = """<?xml version="1.0" encoding="UTF-8"?>
        <feed xmlns="http://www.w3.org/2005/Atom">
          <entry>
            <title>Test Paper Title</title>
            <summary>This paper explores...</summary>
            <published>2024-01-15T00:00:00Z</published>
            <link type="text/html" href="https://arxiv.org/abs/2401.12345"/>
          </entry>
        </feed>"""
        mock_httpx.get.return_value = self._mock_response(text_data=xml)
        from sovereign_titan.sources.clients import search_arxiv
        results = search_arxiv("test query")
        assert len(results) == 1
        assert results[0]["source"] == "arXiv"
        assert results[0]["year"] == 2024

    @patch("sovereign_titan.sources.clients.httpx")
    def test_pubmed(self, mock_httpx):
        # Two-step: esearch then esummary
        search_resp = self._mock_response(json_data={
            "esearchresult": {"idlist": ["12345"]}
        })
        summary_resp = self._mock_response(json_data={
            "result": {
                "12345": {
                    "title": "A Clinical Study",
                    "pubdate": "2023 Jun",
                    "sorttitle": "a clinical study",
                }
            }
        })
        mock_httpx.get.side_effect = [search_resp, summary_resp]
        from sovereign_titan.sources.clients import search_pubmed
        results = search_pubmed("clinical trial")
        assert len(results) == 1
        assert results[0]["source"] == "PubMed"
        assert results[0]["year"] == 2023

    @patch("sovereign_titan.sources.clients.httpx")
    def test_doaj(self, mock_httpx):
        mock_httpx.get.return_value = self._mock_response(json_data={
            "results": [{
                "bibjson": {
                    "title": "Open Access Paper",
                    "abstract": "This study...",
                    "year": "2024",
                    "link": [{"url": "https://example.com/paper"}],
                    "identifier": [],
                }
            }]
        })
        from sovereign_titan.sources.clients import search_doaj
        results = search_doaj("open access")
        assert len(results) == 1
        assert results[0]["source"] == "DOAJ"

    @patch("sovereign_titan.sources.clients.httpx")
    def test_hackernews(self, mock_httpx):
        mock_httpx.get.return_value = self._mock_response(json_data={
            "hits": [{
                "title": "Show HN: My Project",
                "url": "https://example.com",
                "created_at": "2025-03-01T00:00:00.000Z",
                "points": 150,
                "num_comments": 42,
                "objectID": "99999",
            }]
        })
        from sovereign_titan.sources.clients import search_hackernews
        results = search_hackernews("startup")
        assert len(results) == 1
        assert results[0]["source"] == "Hacker News"

    @patch("sovereign_titan.sources.clients.httpx")
    def test_plos(self, mock_httpx):
        mock_httpx.get.return_value = self._mock_response(json_data={
            "response": {
                "docs": [{
                    "id": "10.1371/journal.pone.0000001",
                    "title_display": "A PLOS Paper",
                    "abstract": ["Abstract text here."],
                    "publication_date": "2024-06-15T00:00:00Z",
                }]
            }
        })
        from sovereign_titan.sources.clients import search_plos
        results = search_plos("biology")
        assert len(results) == 1
        assert results[0]["source"] == "PLOS ONE"

    @patch("sovereign_titan.sources.clients._safe_get")
    def test_client_failure_returns_empty(self, mock_get):
        mock_get.return_value = None
        from sovereign_titan.sources.clients import search_semantic_scholar
        results = search_semantic_scholar("test")
        assert results == []

    def test_api_clients_dispatch_table(self):
        from sovereign_titan.sources.clients import API_CLIENTS
        assert "semantic_scholar" in API_CLIENTS
        assert "arxiv" in API_CLIENTS
        assert "pubmed" in API_CLIENTS
        assert "doaj" in API_CLIENTS
        assert "hackernews" in API_CLIENTS
        assert "plos" in API_CLIENTS
        assert "youtube" in API_CLIENTS
        assert len(API_CLIENTS) == 7


# =========================================================================
# 5. AcademicSearchTool
# =========================================================================

class TestAcademicSearchTool:
    def test_tool_instantiates(self):
        from sovereign_titan.tools.academic_search import AcademicSearchTool
        tool = AcademicSearchTool()
        assert tool.name == "academic_search"

    def test_tool_in_registry(self, tool_registry):
        assert "academic_search" in tool_registry.list_tools()

    def test_tool_schema(self):
        from sovereign_titan.tools.academic_search import AcademicSearchTool
        tool = AcademicSearchTool()
        schema = tool.get_schema()
        assert schema["function"]["name"] == "academic_search"
        assert "query" in schema["function"]["parameters"]["properties"]

    def test_tool_execute_returns_results(self):
        mock_client = MagicMock(return_value=[{
            "title": "Test Paper",
            "url": "https://example.com",
            "snippet": "Test snippet",
            "source": "Semantic Scholar",
            "year": 2024,
            "citations": 50,
        }])
        with patch.dict(
            "sovereign_titan.sources.clients.API_CLIENTS",
            {"semantic_scholar": mock_client, "arxiv": MagicMock(return_value=[]),
             "hackernews": MagicMock(return_value=[])},
        ):
            from sovereign_titan.tools.academic_search import AcademicSearchTool
            tool = AcademicSearchTool()
            result = tool.execute(query="transformer architecture", domain="ai")
            assert result.success is True
            assert "Test Paper" in result.output
            assert result.metadata["count"] >= 1

    @patch("sovereign_titan.sources.clients.search_semantic_scholar")
    def test_tool_skips_music_playback(self, mock_ss):
        from sovereign_titan.tools.academic_search import AcademicSearchTool
        tool = AcademicSearchTool()
        result = tool.execute(query="play jazz songs")
        assert result.success is True
        assert "skipped" in result.output.lower() or result.metadata.get("skipped")
        mock_ss.assert_not_called()


# =========================================================================
# 6. Web Search Blending
# =========================================================================

class TestWebSearchBlending:
    def test_research_context_flag_exists(self):
        from sovereign_titan.tools.web import WebSearchTool
        tool = WebSearchTool()
        assert hasattr(tool, "_research_context")
        assert tool._research_context is False

    def test_search_ddg_method_exists(self):
        from sovereign_titan.tools.web import WebSearchTool
        tool = WebSearchTool()
        assert hasattr(tool, "_search_ddg")

    def test_search_google_method_exists(self):
        from sovereign_titan.tools.web import WebSearchTool
        tool = WebSearchTool()
        assert hasattr(tool, "_search_google")

    def test_blend_academic_method_exists(self):
        from sovereign_titan.tools.web import WebSearchTool
        tool = WebSearchTool()
        assert hasattr(tool, "_blend_academic")

    def test_google_returns_none_without_keys(self):
        from sovereign_titan.tools.web import WebSearchTool
        tool = WebSearchTool()
        result = tool._search_google("test query", 5)
        assert result is None  # No API keys configured


# =========================================================================
# 7. Settings
# =========================================================================

class TestSettings:
    def test_academic_settings_exist(self):
        from sovereign_titan import settings
        assert hasattr(settings, "TITAN_ACADEMIC_SOURCES_ENABLED")
        assert hasattr(settings, "TITAN_GOOGLE_API_KEY")
        assert hasattr(settings, "TITAN_GOOGLE_CSE_ID")
        assert hasattr(settings, "TITAN_NCBI_API_KEY")
        assert hasattr(settings, "TITAN_CORE_API_KEY")

    def test_academic_sources_enabled_by_default(self):
        from sovereign_titan.settings import TITAN_ACADEMIC_SOURCES_ENABLED
        assert TITAN_ACADEMIC_SOURCES_ENABLED is True


# =========================================================================
# 8. Schema Validation
# =========================================================================

class TestSchemaValidation:
    def test_academic_search_schema_exists(self):
        from sovereign_titan.tools.schemas import TOOL_SCHEMAS
        assert "academic_search" in TOOL_SCHEMAS

    def test_academic_search_params_validation(self):
        from sovereign_titan.tools.schemas import validate_tool_params
        params = validate_tool_params("academic_search", {
            "query": "machine learning",
            "max_results": "5",
            "domain": "ai",
        })
        assert params["query"] == "machine learning"
        assert params["max_results"] == 5

    def test_academic_search_params_coerce_max_results(self):
        from sovereign_titan.tools.schemas import validate_tool_params
        params = validate_tool_params("academic_search", {
            "query": "test",
            "max_results": "3",
        })
        assert params["max_results"] == 3


# =========================================================================
# 9. Preflight / Resource Bounds
# =========================================================================

class TestPreflight:
    def test_academic_search_resource_bounds(self):
        from sovereign_titan.tools.preflight import RESOURCE_BOUNDS
        assert "academic_search" in RESOURCE_BOUNDS
        bounds = RESOURCE_BOUNDS["academic_search"]
        assert bounds["timeout"] == 15
        assert bounds["rate_limit_per_minute"] == 20


# =========================================================================
# 10. Deep Analysis Integration
# =========================================================================

class TestDeepAnalysisIntegration:
    def test_academic_search_in_whitelist(self):
        from sovereign_titan.agents.deep_analysis import DeepAnalysisPipeline
        assert "academic_search" in DeepAnalysisPipeline._RESEARCH_TOOL_WHITELIST


# =========================================================================
# 11. Distiller Template
# =========================================================================

class TestDistillerTemplate:
    def test_academic_search_template_exists(self):
        from sovereign_titan.agents.distiller import _TOOL_TEMPLATES
        assert "academic_search" in _TOOL_TEMPLATES
        assert "paper" in _TOOL_TEMPLATES["academic_search"].lower()


# =========================================================================
# 12. Skill Registry Integration
# =========================================================================

class TestSkillRegistryIntegration:
    def test_source_skill_patterns_registered(self):
        from sovereign_titan.prompts.skill_registry import _SKILL_PATTERNS
        assert "source-skill" in _SKILL_PATTERNS

    def test_source_skill_matches_arxiv(self):
        from sovereign_titan.prompts.skill_registry import _SKILL_PATTERNS
        import re
        patterns = _SKILL_PATTERNS["source-skill"]
        matched = False
        for pattern_str, _ in patterns:
            if re.search(pattern_str, "search arxiv for papers"):
                matched = True
                break
        assert matched

    def test_source_skill_matches_peer_reviewed(self):
        from sovereign_titan.prompts.skill_registry import _SKILL_PATTERNS
        import re
        patterns = _SKILL_PATTERNS["source-skill"]
        matched = False
        for pattern_str, _ in patterns:
            if re.search(pattern_str, "find peer-reviewed sources"):
                matched = True
                break
        assert matched

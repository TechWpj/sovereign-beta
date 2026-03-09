"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 32).

Nums 3620-3639 (20 examples).
Focus: web search, web fetch, academic search, external AI delegation.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3620: basic web search
    _tc(3620, "Search for the best Python frameworks for web development",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- I have parametric knowledge but framework rankings shift yearly\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current rankings. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, rankings may be stale)\n"
        "Selection: Option A --- temporal variance is HIGH so web_search gives current data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top Python web frameworks with current popularity data.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best Python web frameworks 2025"}'),

    # 3621: current events search
    _tc(3621, "What happened in tech news today?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- today's news is post-training-cutoff data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for today's tech news. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, cannot know today's events)\n"
        "Selection: Option A --- current events require live search.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5-10 tech headlines from today.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "tech news today March 7 2025"}'),

    # 3622: fetch a specific webpage
    _tc(3622, "Get the content of the Python release schedule page",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I know old release info but active versions change quarterly\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the Python downloads page directly. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for release schedule. (Risk: Low, Time: Fast, less direct)\n"
        "Selection: Option A --- web_fetch targets the known canonical URL.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current Python release versions with dates and status.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.python.org/downloads/", "extract_text": true}'),

    # 3623: search for documentation
    _tc(3623, "How do I use Python's asyncio.gather?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- asyncio.gather API is stable and well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for official docs and examples. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Low, API is stable)\n"
        "Selection: Option A --- web_search provides the latest docs and verified examples.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns asyncio.gather signature, description, and usage examples.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "python asyncio.gather documentation usage example"}'),

    # 3624: search academic papers
    _tc(3624, "Find papers about transformer attention mechanisms",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I know seminal papers but citation counts and new papers change\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: academic_search on arxiv for attention mechanisms. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for papers. (Risk: Low, but academic_search is purpose-built)\n"
        "Selection: Option A --- academic_search indexes arxiv directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5+ papers including Vaswani et al. and FlashAttention.\n\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "transformer attention mechanism efficiency", "source": "arxiv"}'),

    # 3625: search for recent research
    _tc(3625, "What's the latest research on RAG systems?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- RAG field moves fast, new papers weekly\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: academic_search for recent RAG papers. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for RAG research. (Risk: Low, but academic_search is more focused)\n"
        "Selection: Option A --- academic_search on arxiv for peer-reviewed results.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns recent RAG papers from 2024-2025 with novel approaches.\n\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "retrieval augmented generation RAG 2025", "source": "arxiv"}'),

    # 3626: fetch and extract info from a URL
    _tc(3626, "What does the MDN page say about JavaScript Promises?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- Promise API is stable but MDN may have updated content\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the MDN Promise page directly. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for Promise docs. (Risk: Low, Time: Fast, less targeted)\n"
        "Selection: Option A --- MDN URL is well-known, direct fetch is more efficient.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Promise documentation with states, methods, and usage.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise", "extract_text": true}'),

    # 3627: delegate to external AI
    _tc(3627, "Ask Claude to review this code snippet for security issues",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- I can spot some issues but Claude specializes in deep code analysis\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: external_ai with Claude for security review. (Risk: Low, Time: Moderate)\n"
        "Option B: Answer from own parametric knowledge. (Risk: Medium, may miss subtle vulns)\n"
        "Selection: Option A --- user explicitly requested Claude, and external AI gives deeper analysis.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Claude returns a list of security vulnerabilities with fixes.\n\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "claude", "prompt": "Review this Python code for security vulnerabilities:\\n\\ndef login(request):\\n    username = request.POST[\'username\']\\n    password = request.POST[\'password\']\\n    query = f\'SELECT * FROM users WHERE username=\\\"{username}\\\" AND password=\\\"{password}\\\"\'\\n    user = db.execute(query).fetchone()\\n    if user:\\n        session[\'user_id\'] = user.id\\n        return redirect(\'/dashboard\')\\n    return render(\'login.html\', error=\'Invalid credentials\')"}'),

    # 3628: translate text via external AI
    _tc(3628, "Translate 'The quick brown fox jumps over the lazy dog' to Japanese",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- I have some translation ability but external AI is more reliable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: external_ai with Claude for translation. (Risk: Low, Time: Moderate)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may have nuance errors)\n"
        "Selection: Option A --- external_ai provides verified translation with romaji.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns Japanese translation with romaji transliteration.\n\n"
        "ACTION: external_ai\n"
        'ACTION_INPUT: {"provider": "claude", "prompt": "Translate to Japanese: \'The quick brown fox jumps over the lazy dog\'"}'),

    # 3629: summarize a long article
    _tc(3629, "Summarize this article about quantum computing",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- article content is external live data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the article URL to get content. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for a summary. (Risk: Medium, may not find the specific article)\n"
        "Selection: Option A --- web_fetch retrieves the exact article for summarization.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns article text about quantum computing milestones.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://www.nature.com/articles/quantum-computing-2025", "extract_text": true}'),

    # 3630: multi-step: research a topic comprehensively
    _mt(3630, "Research the current state of Rust vs Go for backend development",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I have baseline knowledge but benchmarks and adoption shift yearly\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for performance benchmarks, then ecosystem comparison. (Risk: Low, Time: Moderate)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, data may be stale)\n"
        "Selection: Option A --- two-step web_search for comprehensive current data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns benchmark comparisons and adoption data for Rust vs Go.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Rust vs Go backend development comparison 2025 benchmarks"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Rust vs Go for Backend (2025):\n- Rust: 2-5x faster, zero-cost abstractions, memory safety without GC\n- Go: Faster compilation, simpler syntax, goroutines for concurrency\n- Benchmarks (TechEmpower): Rust (actix-web) tops, Go (fiber) close behind\n- Adoption: Go more popular for microservices, Rust growing for performance-critical\n- Companies: Discord moved from Go to Rust for latency, Cloudflare uses Rust workers<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- have performance data, need ecosystem and DX comparison\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for developer experience and hiring data. (Risk: Low, Time: Fast)\n"
        "Option B: Synthesize answer from first search alone. (Risk: Medium, incomplete picture)\n"
        "Selection: Option A --- second search completes the comparison.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns DX comparison, ecosystem maturity, and job market data.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Rust Go developer experience ecosystem backend 2025"}<|im_end|>'),

    # 3631: search with specific constraints
    _tc(3631, "Find a Python library for working with Excel files",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.6 --- I know popular libraries but new options emerge\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current best libraries. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Low, major libraries are stable)\n"
        "Selection: Option A --- web_search captures newer options like polars.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top Python Excel libraries with feature comparison.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "best Python library read write Excel files xlsx 2025"}'),

    # 3632: check cryptocurrency price
    _tc(3632, "What's the current Bitcoin price?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- cryptocurrency prices change by the second\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current BTC price. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, price is real-time data)\n"
        "Selection: Option A --- live price requires web_search.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current BTC/USD price with 24h change.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "Bitcoin price USD today"}'),

    # 3633: weather search
    _tc(3633, "What's the weather like in Austin, Texas?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- weather is real-time environmental data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current Austin weather. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, weather changes hourly)\n"
        "Selection: Option A --- weather requires live search.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns temperature, conditions, humidity, wind, and forecast.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "weather Austin Texas today"}'),

    # 3634: search for a specific error
    _tc(3634, "I'm getting a CUDA out of memory error, how do I fix it?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- CUDA OOM solutions are well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for PyTorch CUDA OOM solutions. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Low, solutions are stable)\n"
        "Selection: Option A --- web_search may surface newer PyTorch-specific fixes.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns ranked list of CUDA OOM fixes: batch size, mixed precision, gradient checkpointing.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "CUDA out of memory error fix PyTorch solutions"}'),

    # 3635: search for a recipe
    _tc(3635, "Find me a quick chicken stir-fry recipe",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- recipes are subjective and vary by source\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for a quick recipe. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss best current recipes)\n"
        "Selection: Option A --- web_search provides tested recipes with ratings.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns a 15-minute chicken stir-fry recipe with ingredients and steps.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "quick easy chicken stir fry recipe 15 minutes"}'),

    # 3636: look up a public API
    _tc(3636, "Find a free public API for getting random jokes",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- I know some joke APIs but availability changes\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for free joke API endpoints. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, APIs may have shut down)\n"
        "Selection: Option A --- web_search confirms which APIs are currently live.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 3-5 free joke APIs with URLs and features.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "free public API random jokes endpoint"}'),

    # 3637: fetch API documentation
    _tc(3637, "Fetch the OpenAPI spec for the GitHub API",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- GitHub API root is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the GitHub API root. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for GitHub API documentation. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- web_fetch targets the known API root directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns JSON with GitHub API endpoint URLs.\n\n"
        "ACTION: web_fetch\n"
        'ACTION_INPUT: {"url": "https://api.github.com", "extract_text": true}'),

    # 3638: search for fine-tuning papers
    _tc(3638, "Find research papers about fine-tuning small language models",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- I know seminal papers but new work appears frequently\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: academic_search on arxiv for fine-tuning small LMs. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for papers. (Risk: Low, but academic_search is purpose-built)\n"
        "Selection: Option A --- academic_search indexes arxiv with citation counts.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns LoRA, QLoRA, Phi-3, TinyLlama, and LLM.int8() papers.\n\n"
        "ACTION: academic_search\n"
        'ACTION_INPUT: {"query": "fine-tuning small language models efficiency LoRA", "source": "arxiv"}'),

    # 3639: multi-step: research and summarize
    _mt(3639, "Compare React, Vue, and Svelte for a new frontend project",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- framework landscape shifts with releases and adoption\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for performance and bundle sizes, then job market data. (Risk: Low, Time: Moderate)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, bundle sizes and rankings change)\n"
        "Selection: Option A --- two-step web_search for comprehensive comparison.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns bundle sizes, performance benchmarks, and download stats.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "React vs Vue vs Svelte comparison 2025 performance bundle size"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Framework comparison (2025):\n- React 19: Virtual DOM, massive ecosystem, 42KB gzipped\n- Vue 3.5: Composition API, balanced DX, 33KB gzipped\n- Svelte 5: No virtual DOM, compile-time, 2KB gzipped runtime\n- Performance: Svelte > Vue > React (benchmarks)\n- NPM downloads/week: React 25M, Vue 4.5M, Svelte 800K<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- have performance data, need hiring and ecosystem data\n"
        "TEMPORAL VARIANCE: MEDIUM\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for job market and ecosystem comparison. (Risk: Low, Time: Fast)\n"
        "Option B: Synthesize from first search only. (Risk: Medium, incomplete comparison)\n"
        "Selection: Option A --- second search completes the full picture.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns job market percentages, ecosystem sizes, and corporate adopters.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "React Vue Svelte job market ecosystem 2025"}<|im_end|>'),
]

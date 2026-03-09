"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 49).

Nums 3960-3979 (20 examples).
Focus: web search variations, research workflows, information retrieval.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

EXAMPLES: List[Dict] = [

    # 3960: current events search
    _tc(3960, "What happened in tech news today?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current events are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for today's tech news. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a specific news site. (Risk: Low, limited to one source)\n"
        "Selection: Option A --- web search aggregates multiple sources for broader coverage.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 3-5 tech news headlines from today.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"tech news today March 7 2025\"}"),

    # 3961: product comparison search
    _tc(3961, "Compare RTX 4090 vs RX 7900 XTX specs",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- GPU specs are mostly stable but benchmarks evolve with drivers\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for specification comparison. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss recent benchmark changes)\n"
        "Selection: Option A --- web search gets current specs and up-to-date benchmark data.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns core count, VRAM, TDP, MSRP, and performance comparison.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"RTX 4090 vs RX 7900 XTX specifications comparison\"}"),

    # 3962: fetch specific webpage
    _tc(3962, "What does the FastAPI docs say about WebSockets?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- documentation may have been updated since training\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the official FastAPI WebSocket docs page. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for FastAPI WebSocket tutorial. (Risk: Low, may return third-party guides)\n"
        "Selection: Option A --- fetching the official docs URL gets authoritative, current content.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns WebSocket decorator usage, accept/send/receive/close methods.\n\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://fastapi.tiangolo.com/advanced/websockets/\"}"),

    # 3963: academic paper search
    _tc(3963, "Find recent papers on mixture of experts models",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- MoE research is rapidly evolving\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: academic_search on arxiv for MoE papers. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for MoE papers. (Risk: Low, less structured results)\n"
        "Selection: Option A --- academic_search targets arxiv directly for structured paper metadata.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 recent MoE papers with titles and key contributions.\n\n"
        "ACTION: academic_search\n"
        "ACTION_INPUT: {\"query\": \"mixture of experts language models 2024 2025\", \"max_results\": 5}"),

    # 3964: search for a code example
    _tc(3964, "Show me how to use asyncio.gather in Python",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- asyncio.gather is stable stdlib with well-known API\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge with code example. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for asyncio.gather tutorial. (Risk: Low, unnecessary for stable API)\n"
        "Selection: Option A --- asyncio.gather has been stable since Python 3.4.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: ```python\nimport asyncio\n\nasync def fetch_data(url: str) -> str:\n    await asyncio.sleep(1)  # simulate I/O\n    return f\"Data from {url}\"\n\nasync def main():\n    # Run multiple coroutines concurrently\n    results = await asyncio.gather(\n        fetch_data(\"api/users\"),\n        fetch_data(\"api/posts\"),\n        fetch_data(\"api/comments\"),\n    )\n    for r in results:\n        print(r)\n\nasyncio.run(main())\n```\n\n`asyncio.gather()` runs coroutines concurrently and returns results in order. Use `return_exceptions=True` to catch errors without canceling other tasks."),

    # 3965: fetch GitHub release info
    _tc(3965, "What's the latest release of llama.cpp?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- release information is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with gh api for latest release. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch the GitHub releases page. (Risk: Low, more data to parse)\n"
        "Selection: Option A --- gh api returns structured JSON with tag, date, and name.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns tag name, published date, and release name.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"gh api repos/ggerganov/llama.cpp/releases/latest --jq '.tag_name, .published_at, .name'\"}"),

    # 3966: search for error solution
    _tc(3966, "How do I fix 'CUDA out of memory' errors?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- solutions evolve with PyTorch versions\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current CUDA OOM solutions. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss newer solutions)\n"
        "Selection: Option A --- web search confirms current best practices and new options.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5-7 solutions including batch size, gradient checkpointing, quantization.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"fix CUDA out of memory error PyTorch solutions\"}"),

    # 3967: weather search
    _tc(3967, "What's the weather in Austin Texas?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- weather is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for Austin TX weather. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a weather API. (Risk: Low, needs API key)\n"
        "Selection: Option A --- web search returns current conditions without API authentication.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current temperature, conditions, high/low, humidity, wind.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"weather Austin Texas today\"}"),

    # 3968: stock price search
    _tc(3968, "What's AMD stock at right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- stock prices are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for AMD stock price. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a finance API. (Risk: Medium, needs API key)\n"
        "Selection: Option A --- web search returns current price with market context.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns AMD price, daily change, range, and market cap.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"AMD stock price today\"}"),

    # 3969: documentation fetch
    _tc(3969, "Pull up the PyTorch installation page",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- install URLs and commands change between versions\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the official PyTorch get-started page. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for PyTorch install. (Risk: Low, may return outdated guides)\n"
        "Selection: Option A --- fetching the official page gets current install commands.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns pip install commands for CUDA, ROCm, and CPU variants.\n\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://pytorch.org/get-started/locally/\"}"),

    # 3970: multi-step search + summarize
    _mt(3970, "Research the pros and cons of Rust vs Go for backend development",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- language ecosystem comparisons evolve rapidly\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for general comparison, then benchmarks. (Risk: Low, Time: Medium)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss recent benchmark updates)\n"
        "Selection: Option A --- two searches give comprehensive qualitative and quantitative comparison.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns pros/cons for both languages with use case recommendations.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Rust vs Go backend development pros cons 2025\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: Rust: memory safety without GC, zero-cost abstractions, excellent performance, steep learning curve, slower compilation. Go: fast compilation, goroutines for concurrency, simple syntax, GC pauses, less control over memory. Rust better for: systems programming, performance-critical, WebAssembly. Go better for: microservices, quick prototyping, DevOps tools.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- need current benchmark data to complete comparison\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for performance benchmarks. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- quantitative data completes the qualitative comparison.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns req/s, memory usage, compile time, and latency benchmarks.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Rust vs Go performance benchmarks web server 2025\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: Benchmarks: Rust (Actix Web) handles ~450K req/s. Go (Gin) handles ~320K req/s. Rust uses 3x less memory. Go compiles 10x faster. Rust latency p99: 0.8ms. Go latency p99: 1.2ms.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: **Rust vs Go for Backend Development:**\n\n| Aspect | Rust | Go |\n|--------|------|----|\n| Performance | ~450K req/s | ~320K req/s |\n| Memory usage | 3x less | Higher (GC) |\n| Compile time | Slow | 10x faster |\n| Learning curve | Steep | Gentle |\n| Concurrency | async/await, tokio | Goroutines (built-in) |\n| p99 Latency | 0.8ms | 1.2ms |\n\n**Choose Rust** for: max performance, memory-critical, long-running services.\n**Choose Go** for: fast iteration, microservices, team onboarding, DevOps tools.\n"
        "<|im_end|>"),

    # 3971: API documentation lookup
    _tc(3971, "What HTTP status codes mean 'rate limited'?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- HTTP status codes are defined in stable RFCs\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for rate limiting codes. (Risk: Low, unnecessary for RFC-defined codes)\n"
        "Selection: Option A --- HTTP status codes are stable standards that do not change.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: Rate limiting HTTP status codes:\n\n| Code | Name | When Used |\n|------|------|----------|\n| **429** | Too Many Requests | Standard rate limit (RFC 6585) |\n| **503** | Service Unavailable | Server overloaded |\n\n**429** is the standard. Headers to look for:\n- `Retry-After: 30` (seconds to wait)\n- `X-RateLimit-Limit: 100` (max requests)\n- `X-RateLimit-Remaining: 0` (requests left)\n- `X-RateLimit-Reset: 1678234567` (reset timestamp)"),

    # 3972: search for a tutorial
    _tc(3972, "Find a guide on setting up SSH keys for GitHub",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- SSH key setup may have changed with recent GitHub updates\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_fetch the official GitHub SSH docs. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for SSH key setup guide. (Risk: Low, may return outdated tutorials)\n"
        "Selection: Option A --- official docs are always the most current and accurate.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns step-by-step SSH key generation and GitHub configuration.\n\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent\"}"),

    # 3973: search with date constraint
    _tc(3973, "What AI models were released this week?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current week's releases are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for AI model releases this week. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a specific AI news site. (Risk: Low, limited to one source)\n"
        "Selection: Option A --- web search aggregates multiple sources for comprehensive coverage.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 3-5 model releases from this week.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"AI models released this week March 2025\"}"),

    # 3974: external AI query
    _tc(3974, "Ask Claude to explain quantum entanglement simply",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.4 --- delegating to external AI for a different perspective\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: external_ai with Anthropic provider. (Risk: Low, Time: Medium)\n"
        "Option B: Answer from own parametric knowledge. (Risk: Low, but user explicitly asked for Claude)\n"
        "Selection: Option A --- user explicitly requested Claude's explanation.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns a simple 2-3 sentence explanation of quantum entanglement.\n\n"
        "ACTION: external_ai\n"
        "ACTION_INPUT: {\"provider\": \"anthropic\", \"prompt\": \"Explain quantum entanglement in simple terms, 3 sentences max\"}"),

    # 3975: search and fetch combo
    _mt(3975, "What are the system requirements for Unreal Engine 5?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.2 --- system requirements may have changed with recent UE5 updates\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current UE5 requirements. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch the Epic Games docs directly. (Risk: Low, URL may have changed)\n"
        "Selection: Option A --- web search finds the most current requirements page.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns minimum and recommended specs for CPU, RAM, GPU, and storage.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Unreal Engine 5 system requirements 2025\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: UE5 requirements: OS: Windows 10/11 64-bit. CPU: Quad-core Intel/AMD, 2.5 GHz+. RAM: 32 GB recommended. GPU: DirectX 12 compatible, 8GB VRAM (RTX 2080/RX 6800 minimum for Nanite/Lumen). Storage: SSD, 100 GB+. For Nanite+Lumen: 12GB+ VRAM recommended.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: **Unreal Engine 5 System Requirements:**\n\n| Component | Minimum | Recommended |\n|-----------|---------|-------------|\n| OS | Windows 10 64-bit | Windows 11 64-bit |\n| CPU | Quad-core 2.5 GHz | 6+ cores, 3.5 GHz+ |\n| RAM | 16 GB | 32 GB |\n| GPU | DX12, 8 GB VRAM | 12+ GB VRAM (RTX 3080+) |\n| Storage | HDD 100 GB | SSD 100 GB+ |\n\nYour RX 7900 XT (20 GB VRAM) exceeds the recommended specs.\n"
        "<|im_end|>"),

    # 3976: search for package/library
    _tc(3976, "Is there a Python library for PDF generation?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- library landscape changes with new releases\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current Python PDF libraries. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss newer libraries)\n"
        "Selection: Option A --- web search confirms current availability and rankings.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 5 PDF libraries with install commands and use cases.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"best Python library PDF generation 2025\"}"),

    # 3977: translation via search
    _tc(3977, "How do you say 'thank you' in Japanese?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- basic Japanese phrases are stable, well-known knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for translation. (Risk: Low, unnecessary for basic phrases)\n"
        "Selection: Option A --- common Japanese phrases are stable linguistic knowledge.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: \"Thank you\" in Japanese:\n\n| Formality | Japanese | Romaji |\n|-----------|----------|--------|\n| Casual | \\u3042\\u308a\\u304c\\u3068\\u3046 | arigatou |\n| Polite | \\u3042\\u308a\\u304c\\u3068\\u3046\\u3054\\u3056\\u3044\\u307e\\u3059 | arigatou gozaimasu |\n| Very formal | \\u8aa0\\u306b\\u3042\\u308a\\u304c\\u3068\\u3046\\u3054\\u3056\\u3044\\u307e\\u3059 | makoto ni arigatou gozaimasu |\n\nThe polite form (\\u3042\\u308a\\u304c\\u3068\\u3046\\u3054\\u3056\\u3044\\u307e\\u3059) is the safest default."),

    # 3978: search for a config example
    _tc(3978, "Show me an example nginx reverse proxy config for a Python app",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- nginx reverse proxy config is stable, well-documented\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer from parametric knowledge with a complete config. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for nginx reverse proxy config. (Risk: Low, unnecessary for stable config)\n"
        "Selection: Option A --- nginx proxy config syntax has been stable for years.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: ```nginx\nserver {\n    listen 80;\n    server_name yourdomain.com;\n\n    location / {\n        proxy_pass http://127.0.0.1:8000;\n        proxy_set_header Host $host;\n        proxy_set_header X-Real-IP $remote_addr;\n        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\n        proxy_set_header X-Forwarded-Proto $scheme;\n    }\n\n    location /static/ {\n        alias /var/www/static/;\n    }\n}\n```\n\nSave to `/etc/nginx/sites-available/myapp`, symlink to `sites-enabled/`, then `nginx -t && systemctl reload nginx`."),

    # 3979: multi-step research
    _mt(3979, "What's the best way to deploy a FastAPI app in production?",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.3 --- deployment best practices evolve with new tooling\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current FastAPI deployment best practices. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Medium, may miss recent improvements)\n"
        "Selection: Option A --- web search gets the latest recommended deployment stack.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns deployment checklist with Gunicorn, Docker, Nginx, and HTTPS.\n\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"FastAPI production deployment best practices 2025\"}\n"
        "<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: Best practices: 1) Use Gunicorn + Uvicorn workers. 2) Docker container. 3) Nginx reverse proxy. 4) systemd service. 5) Health checks. 6) HTTPS via Let's Encrypt. 7) Environment variables for config. 8) Structured logging.<|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: **FastAPI Production Deployment:**\n\n**1. Run with Gunicorn + Uvicorn workers:**\n```bash\ngunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000\n```\n\n**2. Docker:**\n```dockerfile\nFROM python:3.11-slim\nCOPY . /app\nWORKDIR /app\nRUN pip install -r requirements.txt\nCMD [\"gunicorn\", \"app.main:app\", \"-w\", \"4\", \"-k\", \"uvicorn.workers.UvicornWorker\"]\n```\n\n**3. Nginx reverse proxy** (see previous example)\n\n**4. systemd service** for auto-restart\n\n**Checklist:**\n- HTTPS via Let's Encrypt\n- Health check endpoint (`/health`)\n- Structured logging (JSON)\n- Environment variables for secrets\n- Rate limiting at Nginx level\n"
        "<|im_end|>"),
]

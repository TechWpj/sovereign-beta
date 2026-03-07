"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 49).

Nums 3960-3979 (20 examples).
Focus: web search variations, research workflows, information retrieval.
"""

from typing import Dict, List

from r5_tool_calling_01 import _SYS


def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}


def _mt(num: int, user: str, turns: str) -> Dict:
    return {"num": num, "cat": 1, "trace": (
        f"<|im_start|>system\n{_SYS}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"{turns}"
    )}


EXAMPLES: List[Dict] = [

    # 3960: current events search
    _tc(3960, "What happened in tech news today?",
        "THOUGHT: G:today's tech news | H:none | N:current info | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"tech news today March 7 2025\"}\n"
        "OBSERVATION: Top stories: 1) NVIDIA announces Blackwell Ultra B300 GPU. 2) Apple Vision Pro 2 rumors with M4 chip. 3) EU Digital Markets Act enforcement begins for Meta. 4) OpenAI GPT-5 testing phase.\n"
        "ANSWER: Today's top tech news:\n\n1. **NVIDIA** announced the Blackwell Ultra B300 GPU\n2. **Apple** Vision Pro 2 rumored with M4 chip\n3. **EU** DMA enforcement begins for Meta\n4. **OpenAI** GPT-5 entering testing phase"),

    # 3961: product comparison search
    _tc(3961, "Compare RTX 4090 vs RX 7900 XTX specs",
        "THOUGHT: G:GPU comparison specs | H:RTX 4090 vs RX 7900 XTX | N:specs lookup | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"RTX 4090 vs RX 7900 XTX specifications comparison\"}\n"
        "OBSERVATION: RTX 4090: 16384 CUDA cores, 24GB GDDR6X, 450W TDP, $1599. RX 7900 XTX: 6144 stream processors, 24GB GDDR6, 355W TDP, $999. RTX 4090 ~20-30% faster in rasterization, larger gap in ray tracing. 7900 XTX better value per dollar.\n"
        "ANSWER: | Spec | RTX 4090 | RX 7900 XTX |\n|------|----------|-------------|\n| Cores | 16,384 CUDA | 6,144 Stream |\n| VRAM | 24 GB GDDR6X | 24 GB GDDR6 |\n| TDP | 450W | 355W |\n| MSRP | $1,599 | $999 |\n| Raster perf | ~20-30% faster | — |\n| RT perf | Significantly faster | — |\n| Value | — | Better $/perf |\n\nThe 4090 wins on raw performance; the 7900 XTX wins on value."),

    # 3962: fetch specific webpage
    _tc(3962, "What does the FastAPI docs say about WebSockets?",
        "THOUGHT: G:FastAPI WebSocket docs | H:none | N:specific page | T:web_fetch\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://fastapi.tiangolo.com/advanced/websockets/\"}\n"
        "OBSERVATION: FastAPI WebSockets: Use `@app.websocket(\"/ws\")` decorator. Accept with `await websocket.accept()`. Send: `await websocket.send_text(data)`. Receive: `data = await websocket.receive_text()`. Close: `await websocket.close()`. Supports JSON via send_json/receive_json. Can use Depends() for auth.\n"
        "ANSWER: FastAPI WebSockets:\n\n```python\n@app.websocket(\"/ws\")\nasync def websocket_endpoint(websocket: WebSocket):\n    await websocket.accept()\n    data = await websocket.receive_text()\n    await websocket.send_text(f\"Response: {data}\")\n```\n\nKey methods: `accept()`, `send_text()`, `receive_text()`, `send_json()`, `receive_json()`, `close()`. Supports `Depends()` for auth."),

    # 3963: academic paper search
    _tc(3963, "Find recent papers on mixture of experts models",
        "THOUGHT: G:MoE papers | H:none | N:academic search | T:academic_search\n"
        "ACTION: academic_search\n"
        "ACTION_INPUT: {\"query\": \"mixture of experts language models 2024 2025\", \"max_results\": 5}\n"
        "OBSERVATION: 1. \"DeepSeekMoE: Towards Ultimate Expert Specialization\" (2024) - Fine-grained expert segmentation. 2. \"Mixtral 8x22B\" (Mistral, 2024) - Sparse MoE, 39B active params. 3. \"Branch-Train-MiX\" (Meta, 2024) - Training efficiency for MoE. 4. \"JetMoE\" (2024) - MoE with only 2B active params matching 7B dense. 5. \"Scaling Laws for MoE\" (Google, 2024) - Optimal expert count analysis.\n"
        "ANSWER: Recent MoE papers:\n\n| Paper | Key Contribution |\n|-------|------------------|\n| DeepSeekMoE (2024) | Fine-grained expert specialization |\n| Mixtral 8x22B (Mistral) | Sparse MoE, 39B active of 141B total |\n| Branch-Train-MiX (Meta) | Efficient MoE training method |\n| JetMoE (2024) | 2B active params matches 7B dense |\n| Scaling Laws for MoE (Google) | Optimal expert count analysis |"),

    # 3964: search for a code example
    _tc(3964, "Show me how to use asyncio.gather in Python",
        "THOUGHT: G:asyncio.gather usage | H:none | N:direct knowledge sufficient | T:none (ANSWER directly)\n"
        "ANSWER: ```python\nimport asyncio\n\nasync def fetch_data(url: str) -> str:\n    await asyncio.sleep(1)  # simulate I/O\n    return f\"Data from {url}\"\n\nasync def main():\n    # Run multiple coroutines concurrently\n    results = await asyncio.gather(\n        fetch_data(\"api/users\"),\n        fetch_data(\"api/posts\"),\n        fetch_data(\"api/comments\"),\n    )\n    for r in results:\n        print(r)\n\nasyncio.run(main())\n```\n\n`asyncio.gather()` runs coroutines concurrently and returns results in order. Use `return_exceptions=True` to catch errors without canceling other tasks."),

    # 3965: fetch GitHub release info
    _tc(3965, "What's the latest release of llama.cpp?",
        "THOUGHT: G:latest llama.cpp release | H:none | N:GitHub API | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"gh api repos/ggerganov/llama.cpp/releases/latest --jq '.tag_name, .published_at, .name'\"}\n"
        "OBSERVATION: b4567\n2025-03-05T12:00:00Z\nBuild 4567\n"
        "ANSWER: Latest llama.cpp release: **Build 4567** (b4567), published **March 5, 2025**."),

    # 3966: search for error solution
    _tc(3966, "How do I fix 'CUDA out of memory' errors?",
        "THOUGHT: G:fix CUDA OOM | H:none | N:common solutions | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"fix CUDA out of memory error PyTorch solutions\"}\n"
        "OBSERVATION: Solutions: 1) Reduce batch size. 2) Use gradient checkpointing (model.gradient_checkpointing_enable()). 3) Use mixed precision (torch.cuda.amp). 4) Clear cache with torch.cuda.empty_cache(). 5) Use model parallelism or offloading. 6) Use 8-bit/4-bit quantization (bitsandbytes). 7) Set PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True.\n"
        "ANSWER: Fixes for CUDA OOM:\n\n1. **Reduce batch size** — most common fix\n2. **Gradient checkpointing** — `model.gradient_checkpointing_enable()`\n3. **Mixed precision** — `torch.cuda.amp.autocast()`\n4. **Clear cache** — `torch.cuda.empty_cache()`\n5. **Quantization** — 8-bit/4-bit via bitsandbytes\n6. **Model offloading** — CPU/disk offload with accelerate\n7. **Set env** — `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`"),

    # 3967: weather search
    _tc(3967, "What's the weather in Austin Texas?",
        "THOUGHT: G:Austin TX weather | H:none | N:current weather | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"weather Austin Texas today\"}\n"
        "OBSERVATION: Austin, TX: 72°F (22°C), partly cloudy. High: 78°F. Low: 58°F. Humidity: 55%. Wind: 10 mph S. UV Index: 6 (High). Sunset: 6:38 PM.\n"
        "ANSWER: **Austin, TX** weather:\n\n| Metric | Value |\n|--------|-------|\n| Current | 72°F (22°C), partly cloudy |\n| High / Low | 78°F / 58°F |\n| Humidity | 55% |\n| Wind | 10 mph S |\n| UV Index | 6 (High) |\n| Sunset | 6:38 PM |"),

    # 3968: stock price search
    _tc(3968, "What's AMD stock at right now?",
        "THOUGHT: G:AMD stock price | H:none | N:market data | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"AMD stock price today\"}\n"
        "OBSERVATION: AMD (NASDAQ: AMD) $178.45, +2.3% today. Day range: $174.20 - $179.80. 52-week range: $93.12 - $227.30. Market cap: $288.6B. P/E: 46.2.\n"
        "ANSWER: **AMD** (NASDAQ): **$178.45** (+2.3% today)\n\n| Metric | Value |\n|--------|-------|\n| Day Range | $174.20 - $179.80 |\n| 52-Week Range | $93.12 - $227.30 |\n| Market Cap | $288.6B |\n| P/E Ratio | 46.2 |"),

    # 3969: documentation fetch
    _tc(3969, "Pull up the PyTorch installation page",
        "THOUGHT: G:PyTorch install docs | H:none | N:fetch page | T:web_fetch\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://pytorch.org/get-started/locally/\"}\n"
        "OBSERVATION: PyTorch Installation: pip install torch torchvision torchaudio. For CUDA 12.4: pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124. For ROCm 6.2: pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/rocm6.2. For CPU only: pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu.\n"
        "ANSWER: PyTorch installation commands:\n\n**CUDA 12.4:**\n```bash\npip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu124\n```\n\n**ROCm 6.2:**\n```bash\npip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/rocm6.2\n```\n\n**CPU only:**\n```bash\npip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu\n```"),

    # 3970: multi-step search + summarize
    _mt(3970, "Research the pros and cons of Rust vs Go for backend development",
        "<|im_start|>assistant\n"
        "THOUGHT: G:Rust vs Go backend comparison | H:none | N:comprehensive comparison | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Rust vs Go backend development pros cons 2025\"}\n"
        "OBSERVATION: Rust: memory safety without GC, zero-cost abstractions, excellent performance, steep learning curve, slower compilation. Go: fast compilation, goroutines for concurrency, simple syntax, GC pauses, less control over memory. Rust better for: systems programming, performance-critical, WebAssembly. Go better for: microservices, quick prototyping, DevOps tools.\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: got general comparison | S:2/2 get benchmarks | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Rust vs Go performance benchmarks web server 2025\"}\n"
        "OBSERVATION: Benchmarks: Rust (Actix Web) handles ~450K req/s. Go (Gin) handles ~320K req/s. Rust uses 3x less memory. Go compiles 10x faster. Rust latency p99: 0.8ms. Go latency p99: 1.2ms.\n"
        "ANSWER: **Rust vs Go for Backend Development:**\n\n| Aspect | Rust | Go |\n|--------|------|----|\n| Performance | ~450K req/s | ~320K req/s |\n| Memory usage | 3x less | Higher (GC) |\n| Compile time | Slow | 10x faster |\n| Learning curve | Steep | Gentle |\n| Concurrency | async/await, tokio | Goroutines (built-in) |\n| p99 Latency | 0.8ms | 1.2ms |\n\n**Choose Rust** for: max performance, memory-critical, long-running services.\n**Choose Go** for: fast iteration, microservices, team onboarding, DevOps tools.\n"
        "<|im_end|>"),

    # 3971: API documentation lookup
    _tc(3971, "What HTTP status codes mean 'rate limited'?",
        "THOUGHT: G:rate limiting HTTP status codes | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: Rate limiting HTTP status codes:\n\n| Code | Name | When Used |\n|------|------|----------|\n| **429** | Too Many Requests | Standard rate limit (RFC 6585) |\n| **503** | Service Unavailable | Server overloaded |\n\n**429** is the standard. Headers to look for:\n- `Retry-After: 30` (seconds to wait)\n- `X-RateLimit-Limit: 100` (max requests)\n- `X-RateLimit-Remaining: 0` (requests left)\n- `X-RateLimit-Reset: 1678234567` (reset timestamp)"),

    # 3972: search for a tutorial
    _tc(3972, "Find a guide on setting up SSH keys for GitHub",
        "THOUGHT: G:GitHub SSH key setup guide | H:none | N:tutorial lookup | T:web_fetch\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://docs.github.com/en/authentication/connecting-to-github-with-ssh/generating-a-new-ssh-key-and-adding-it-to-the-ssh-agent\"}\n"
        "OBSERVATION: Steps: 1) ssh-keygen -t ed25519 -C \"your_email@example.com\". 2) Start ssh-agent: eval \"$(ssh-agent -s)\". 3) Add key: ssh-add ~/.ssh/id_ed25519. 4) Copy public key: cat ~/.ssh/id_ed25519.pub. 5) Go to GitHub Settings > SSH Keys > New SSH key. 6) Test: ssh -T git@github.com.\n"
        "ANSWER: GitHub SSH key setup:\n\n```bash\n# 1. Generate key\nssh-keygen -t ed25519 -C \"your_email@example.com\"\n\n# 2. Start agent & add key\neval \"$(ssh-agent -s)\"\nssh-add ~/.ssh/id_ed25519\n\n# 3. Copy public key\ncat ~/.ssh/id_ed25519.pub\n```\n\n4. Paste the public key at **GitHub > Settings > SSH Keys > New SSH key**\n5. Test: `ssh -T git@github.com`"),

    # 3973: search with date constraint
    _tc(3973, "What AI models were released this week?",
        "THOUGHT: G:AI model releases this week | H:none | N:recent news | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"AI models released this week March 2025\"}\n"
        "OBSERVATION: This week: 1) Anthropic Claude 3.5 Opus update. 2) Google Gemma 2 9B open-weight. 3) Stability AI Stable Diffusion 4.0 beta. 4) Meta Llama 3.1 405B quantized versions.\n"
        "ANSWER: AI models released this week (March 2025):\n\n1. **Claude 3.5 Opus** (Anthropic) — updated release\n2. **Gemma 2 9B** (Google) — open-weight\n3. **Stable Diffusion 4.0** (Stability AI) — beta\n4. **Llama 3.1 405B** (Meta) — new quantized variants"),

    # 3974: external AI query
    _tc(3974, "Ask Claude to explain quantum entanglement simply",
        "THOUGHT: G:explain quantum entanglement via external AI | H:none | N:AI explanation | T:external_ai\n"
        "ACTION: external_ai\n"
        "ACTION_INPUT: {\"provider\": \"anthropic\", \"prompt\": \"Explain quantum entanglement in simple terms, 3 sentences max\"}\n"
        "OBSERVATION: Quantum entanglement is when two particles become connected so that measuring one instantly reveals information about the other, no matter how far apart they are. It's like having two magic coins that always land on opposite sides — if one shows heads, the other always shows tails. Einstein called it 'spooky action at a distance' because the connection seems to happen faster than light.\n"
        "ANSWER: From Claude:\n\n> Quantum entanglement is when two particles become connected so that measuring one instantly reveals information about the other, no matter how far apart they are. It's like having two magic coins that always land on opposite sides. Einstein called it \"spooky action at a distance.\""),

    # 3975: search and fetch combo
    _mt(3975, "What are the system requirements for Unreal Engine 5?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:UE5 system requirements | H:none | N:official specs | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Unreal Engine 5 system requirements 2025\"}\n"
        "OBSERVATION: UE5 requirements: OS: Windows 10/11 64-bit. CPU: Quad-core Intel/AMD, 2.5 GHz+. RAM: 32 GB recommended. GPU: DirectX 12 compatible, 8GB VRAM (RTX 2080/RX 6800 minimum for Nanite/Lumen). Storage: SSD, 100 GB+. For Nanite+Lumen: 12GB+ VRAM recommended.\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: got requirements | S:2/2 | T:none\n"
        "ANSWER: **Unreal Engine 5 System Requirements:**\n\n| Component | Minimum | Recommended |\n|-----------|---------|-------------|\n| OS | Windows 10 64-bit | Windows 11 64-bit |\n| CPU | Quad-core 2.5 GHz | 6+ cores, 3.5 GHz+ |\n| RAM | 16 GB | 32 GB |\n| GPU | DX12, 8 GB VRAM | 12+ GB VRAM (RTX 3080+) |\n| Storage | HDD 100 GB | SSD 100 GB+ |\n\nYour RX 7900 XT (20 GB VRAM) exceeds the recommended specs.\n"
        "<|im_end|>"),

    # 3976: search for package/library
    _tc(3976, "Is there a Python library for PDF generation?",
        "THOUGHT: G:Python PDF generation library | H:none | N:library recommendation | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"best Python library PDF generation 2025\"}\n"
        "OBSERVATION: Top libraries: 1) ReportLab - most mature, free + commercial. 2) FPDF2 - lightweight, simple API. 3) WeasyPrint - HTML/CSS to PDF. 4) pdfkit - wkhtmltopdf wrapper. 5) borb - pure Python, newer.\n"
        "ANSWER: Top Python PDF libraries:\n\n| Library | Best For | Install |\n|---------|----------|--------|\n| **ReportLab** | Full-featured, most mature | `pip install reportlab` |\n| **FPDF2** | Simple, lightweight | `pip install fpdf2` |\n| **WeasyPrint** | HTML/CSS to PDF | `pip install weasyprint` |\n| **pdfkit** | wkhtmltopdf wrapper | `pip install pdfkit` |\n| **borb** | Pure Python, modern | `pip install borb` |\n\nFor most cases, start with **FPDF2** (simplest) or **ReportLab** (most powerful)."),

    # 3977: translation via search
    _tc(3977, "How do you say 'thank you' in Japanese?",
        "THOUGHT: G:translate thank you to Japanese | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: \"Thank you\" in Japanese:\n\n| Formality | Japanese | Romaji |\n|-----------|----------|--------|\n| Casual | ありがとう | arigatou |\n| Polite | ありがとうございます | arigatou gozaimasu |\n| Very formal | 誠にありがとうございます | makoto ni arigatou gozaimasu |\n\nThe polite form (ありがとうございます) is the safest default."),

    # 3978: search for a config example
    _tc(3978, "Show me an example nginx reverse proxy config for a Python app",
        "THOUGHT: G:nginx reverse proxy config example | H:Python app on port 8000 | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: ```nginx\nserver {\n    listen 80;\n    server_name yourdomain.com;\n\n    location / {\n        proxy_pass http://127.0.0.1:8000;\n        proxy_set_header Host $host;\n        proxy_set_header X-Real-IP $remote_addr;\n        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;\n        proxy_set_header X-Forwarded-Proto $scheme;\n    }\n\n    location /static/ {\n        alias /var/www/static/;\n    }\n}\n```\n\nSave to `/etc/nginx/sites-available/myapp`, symlink to `sites-enabled/`, then `nginx -t && systemctl reload nginx`."),

    # 3979: multi-step research
    _mt(3979, "What's the best way to deploy a FastAPI app in production?",
        "<|im_start|>assistant\n"
        "THOUGHT: G:FastAPI production deployment | H:none | N:best practices | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"FastAPI production deployment best practices 2025\"}\n"
        "OBSERVATION: Best practices: 1) Use Gunicorn + Uvicorn workers. 2) Docker container. 3) Nginx reverse proxy. 4) systemd service. 5) Health checks. 6) HTTPS via Let's Encrypt. 7) Environment variables for config. 8) Structured logging.\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: got best practices | S:2/2 provide deployment config\n"
        "ANSWER: **FastAPI Production Deployment:**\n\n**1. Run with Gunicorn + Uvicorn workers:**\n```bash\ngunicorn app.main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000\n```\n\n**2. Docker:**\n```dockerfile\nFROM python:3.11-slim\nCOPY . /app\nWORKDIR /app\nRUN pip install -r requirements.txt\nCMD [\"gunicorn\", \"app.main:app\", \"-w\", \"4\", \"-k\", \"uvicorn.workers.UvicornWorker\"]\n```\n\n**3. Nginx reverse proxy** (see previous example)\n\n**4. systemd service** for auto-restart\n\n**Checklist:**\n- HTTPS via Let's Encrypt\n- Health check endpoint (`/health`)\n- Structured logging (JSON)\n- Environment variables for secrets\n- Rate limiting at Nginx level\n"
        "<|im_end|>"),
]

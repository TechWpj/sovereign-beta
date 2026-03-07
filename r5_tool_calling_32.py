"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 32).

Nums 3620-3639 (20 examples).
Focus: web search, web fetch, academic search, external AI delegation.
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

    # 3620: basic web search
    _tc(3620, "Search for the best Python frameworks for web development",
        "THOUGHT: G:best Python web frameworks | H:none | N:web search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"best Python web frameworks 2025\"}\n"
        "OBSERVATION: Top Python web frameworks in 2025:\n1. Django - full-featured, batteries-included\n2. FastAPI - async, modern, automatic OpenAPI docs\n3. Flask - lightweight, flexible microframework\n4. Litestar - high-performance async (formerly Starlite)\n5. Sanic - async with built-in server\n"
        "ANSWER: Top Python web frameworks for 2025:\n\n| Framework | Best For |\n|-----------|----------|\n| **Django** | Full-stack apps, admin panels, CMS |\n| **FastAPI** | APIs, async services, auto-documentation |\n| **Flask** | Lightweight apps, prototyping |\n| **Litestar** | High-performance async APIs |\n| **Sanic** | Async apps needing built-in server |\n\nFor APIs, go with **FastAPI**. For full-stack, **Django**."),

    # 3621: current events search
    _tc(3621, "What happened in tech news today?",
        "THOUGHT: G:today's tech news | H:none | N:current events | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"tech news today March 7 2025\"}\n"
        "OBSERVATION: Top tech headlines March 7, 2025:\n- Apple announces M4 Ultra chip for Mac Studio\n- OpenAI releases GPT-5 API preview for developers\n- EU Digital Markets Act enforcement begins for app stores\n- Nvidia reports record Q4 earnings driven by AI demand\n- Rust foundation announces Rust 2025 Edition roadmap\n"
        "ANSWER: Today's tech news highlights:\n\n1. **Apple** announced the M4 Ultra chip for Mac Studio\n2. **OpenAI** released GPT-5 API preview\n3. **EU** Digital Markets Act enforcement starts for app stores\n4. **Nvidia** reports record Q4 earnings (AI demand)\n5. **Rust** Foundation announces 2025 Edition roadmap"),

    # 3622: fetch a specific webpage
    _tc(3622, "Get the content of the Python release schedule page",
        "THOUGHT: G:Python release schedule | H:URL known | N:fetch page | T:web_fetch\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://www.python.org/downloads/\", \"extract_text\": true}\n"
        "OBSERVATION: Python Downloads\nLatest Python 3: Python 3.13.2\nRelease date: February 4, 2025\n\nActive Python Releases:\n- Python 3.13.2 (Feb 2025) - Latest\n- Python 3.12.9 (Feb 2025) - Maintenance\n- Python 3.11.11 (Dec 2024) - Security fixes only\n- Python 3.10.16 (Dec 2024) - Security fixes only\n- Python 3.9.21 (Dec 2024) - End of life October 2025\n"
        "ANSWER: Python release status:\n\n| Version | Status | Latest Release |\n|---------|--------|---------------|\n| 3.13.2 | **Latest** | Feb 2025 |\n| 3.12.9 | Maintenance | Feb 2025 |\n| 3.11.11 | Security only | Dec 2024 |\n| 3.10.16 | Security only | Dec 2024 |\n| 3.9.21 | EOL Oct 2025 | Dec 2024 |"),

    # 3623: search for documentation
    _tc(3623, "How do I use Python's asyncio.gather?",
        "THOUGHT: G:asyncio.gather usage | H:none | N:documentation lookup | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"python asyncio.gather documentation usage example\"}\n"
        "OBSERVATION: asyncio.gather(*aws, return_exceptions=False)\nRun awaitable objects concurrently. If all awaitables are completed successfully, the result is an aggregate list of returned values.\n\nExample:\nimport asyncio\n\nasync def fetch(url):\n    await asyncio.sleep(1)\n    return f\"fetched {url}\"\n\nasync def main():\n    results = await asyncio.gather(\n        fetch(\"url1\"),\n        fetch(\"url2\"),\n        fetch(\"url3\")\n    )\n    print(results)  # ['fetched url1', 'fetched url2', 'fetched url3']\n\nasyncio.run(main())\n"
        "ANSWER: **`asyncio.gather(*aws, return_exceptions=False)`**\n\nRuns multiple coroutines concurrently and collects results:\n\n```python\nimport asyncio\n\nasync def fetch(url):\n    await asyncio.sleep(1)\n    return f\"fetched {url}\"\n\nasync def main():\n    results = await asyncio.gather(\n        fetch(\"url1\"),\n        fetch(\"url2\"),\n        fetch(\"url3\")\n    )\n    # All 3 run concurrently — takes ~1s, not 3s\n    print(results)  # ['fetched url1', 'fetched url2', 'fetched url3']\n```\n\nSet `return_exceptions=True` to catch individual failures without canceling others."),

    # 3624: search academic papers
    _tc(3624, "Find papers about transformer attention mechanisms",
        "THOUGHT: G:transformer attention papers | H:none | N:academic search | T:academic_search\n"
        "ACTION: academic_search\n"
        "ACTION_INPUT: {\"query\": \"transformer attention mechanism efficiency\", \"source\": \"arxiv\"}\n"
        "OBSERVATION: Results from arXiv:\n1. \"Attention Is All You Need\" - Vaswani et al. (2017) - 95,000 citations\n2. \"FlashAttention: Fast and Memory-Efficient Exact Attention\" - Dao et al. (2022) - 3,200 citations\n3. \"FlashAttention-2: Faster Attention with Better Parallelism\" - Dao (2023) - 1,800 citations\n4. \"Ring Attention with Blockwise Transformers for Near-Infinite Context\" - Liu et al. (2023) - 450 citations\n5. \"GQA: Training Generalized Multi-Query Attention Models\" - Ainslie et al. (2023) - 380 citations\n"
        "ANSWER: Top papers on transformer attention:\n\n| Paper | Authors | Year | Citations |\n|-------|---------|------|----------|\n| Attention Is All You Need | Vaswani et al. | 2017 | 95K |\n| FlashAttention | Dao et al. | 2022 | 3.2K |\n| FlashAttention-2 | Dao | 2023 | 1.8K |\n| Ring Attention | Liu et al. | 2023 | 450 |\n| GQA (Multi-Query) | Ainslie et al. | 2023 | 380 |\n\nFlashAttention is the big efficiency breakthrough — reduces memory from O(N²) to O(N)."),

    # 3625: search for recent research
    _tc(3625, "What's the latest research on RAG systems?",
        "THOUGHT: G:latest RAG research | H:none | N:academic search recent | T:academic_search\n"
        "ACTION: academic_search\n"
        "ACTION_INPUT: {\"query\": \"retrieval augmented generation RAG 2025\", \"source\": \"arxiv\"}\n"
        "OBSERVATION: Recent RAG papers (2025):\n1. \"Self-RAG: Learning to Retrieve, Generate, and Critique\" - Asai et al. - self-reflective RAG\n2. \"CRAG: Corrective Retrieval Augmented Generation\" - Yan et al. - verifies retrieval quality\n3. \"Adaptive-RAG: Learning to Adapt Retrieval-Augmented LLMs\" - Jeong et al. - query complexity routing\n4. \"GraphRAG: Unlocking LLM Discovery on Narrative Private Data\" - Edge et al. - knowledge graph RAG\n5. \"Speculative RAG: Enhancing RAG with Speculative Decoding\" - Zhang et al. - parallel draft generation\n"
        "ANSWER: Latest RAG research (2025):\n\n| Paper | Key Innovation |\n|-------|---------------|\n| **Self-RAG** | Model learns when to retrieve and self-critiques |\n| **CRAG** | Verifies retrieval quality before generation |\n| **Adaptive-RAG** | Routes queries by complexity |\n| **GraphRAG** | Combines knowledge graphs with RAG |\n| **Speculative RAG** | Parallel draft generation for speed |\n\nGraphRAG and Self-RAG are the most impactful recent approaches."),

    # 3626: fetch and extract info from a URL
    _tc(3626, "What does the MDN page say about JavaScript Promises?",
        "THOUGHT: G:JS Promises MDN docs | H:known URL | N:fetch content | T:web_fetch\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://developer.mozilla.org/en-US/docs/Web/JavaScript/Reference/Global_Objects/Promise\", \"extract_text\": true}\n"
        "OBSERVATION: Promise - JavaScript | MDN\n\nThe Promise object represents the eventual completion (or failure) of an asynchronous operation and its resulting value.\n\nA Promise is in one of these states:\n- pending: initial state\n- fulfilled: operation completed successfully\n- rejected: operation failed\n\nMethods:\n- Promise.all() - waits for all promises\n- Promise.allSettled() - waits for all, ignores failures\n- Promise.any() - returns first fulfilled\n- Promise.race() - returns first settled\n\nInstance methods:\n- .then() - handles fulfillment\n- .catch() - handles rejection\n- .finally() - runs regardless\n"
        "ANSWER: **JavaScript Promises** (MDN):\n\nA Promise has 3 states: **pending** → **fulfilled** or **rejected**.\n\n**Static methods:**\n| Method | Behavior |\n|--------|----------|\n| `Promise.all()` | Wait for ALL to fulfill |\n| `Promise.allSettled()` | Wait for ALL (ignore failures) |\n| `Promise.any()` | First to fulfill wins |\n| `Promise.race()` | First to settle wins |\n\n**Instance:** `.then()` → `.catch()` → `.finally()`"),

    # 3627: delegate to external AI
    _tc(3627, "Ask Claude to review this code snippet for security issues",
        "THOUGHT: G:security code review via external AI | H:code context | N:AI analysis | T:external_ai\n"
        "ACTION: external_ai\n"
        "ACTION_INPUT: {\"provider\": \"claude\", \"prompt\": \"Review this Python code for security vulnerabilities:\\n\\ndef login(request):\\n    username = request.POST['username']\\n    password = request.POST['password']\\n    query = f'SELECT * FROM users WHERE username=\\\"{username}\\\" AND password=\\\"{password}\\\"'\\n    user = db.execute(query).fetchone()\\n    if user:\\n        session['user_id'] = user.id\\n        return redirect('/dashboard')\\n    return render('login.html', error='Invalid credentials')\"}\n"
        "OBSERVATION: Claude's analysis:\n\nCRITICAL VULNERABILITIES:\n1. SQL Injection - f-string query construction allows arbitrary SQL. Use parameterized queries.\n2. Plaintext passwords - passwords should be hashed (bcrypt/argon2), never compared directly.\n3. No CSRF protection - POST endpoint has no CSRF token validation.\n4. Information leakage - generic error is good, but no rate limiting for brute force.\n\nFixed version:\ndef login(request):\n    verify_csrf_token(request)\n    username = request.POST['username']\n    password = request.POST['password']\n    user = db.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()\n    if user and bcrypt.checkpw(password.encode(), user.password_hash):\n        session['user_id'] = user.id\n        return redirect('/dashboard')\n    return render('login.html', error='Invalid credentials')\n"
        "ANSWER: Claude found **4 security vulnerabilities**:\n\n| Issue | Severity | Fix |\n|-------|----------|-----|\n| SQL Injection | **CRITICAL** | Use parameterized queries (`?` placeholders) |\n| Plaintext passwords | **CRITICAL** | Hash with bcrypt/argon2 |\n| No CSRF protection | HIGH | Add CSRF token validation |\n| No rate limiting | MEDIUM | Add brute-force protection |\n\nThe f-string SQL query is the most dangerous — it allows full database takeover."),

    # 3628: translate text via external AI
    _tc(3628, "Translate 'The quick brown fox jumps over the lazy dog' to Japanese",
        "THOUGHT: G:translate to Japanese | H:English text | N:translation | T:external_ai\n"
        "ACTION: external_ai\n"
        "ACTION_INPUT: {\"provider\": \"claude\", \"prompt\": \"Translate to Japanese: 'The quick brown fox jumps over the lazy dog'\"}\n"
        "OBSERVATION: 素早い茶色の狐が怠惰な犬を飛び越える (Subayai chairo no kitsune ga taida na inu o tobikoeru)\n"
        "ANSWER: **Japanese:** 素早い茶色の狐が怠惰な犬を飛び越える\n\n**Romaji:** Subayai chairo no kitsune ga taida na inu o tobikoeru"),

    # 3629: summarize a long article
    _tc(3629, "Summarize this article about quantum computing",
        "THOUGHT: G:summarize article | H:URL or context needed | N:fetch then summarize | T:web_fetch\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://www.nature.com/articles/quantum-computing-2025\", \"extract_text\": true}\n"
        "OBSERVATION: Quantum Computing Reaches New Milestone\n\nResearchers at Google and IBM have independently demonstrated quantum error correction below the fault-tolerance threshold. Google's Willow processor achieved a logical error rate of 10^-6 using 72 physical qubits per logical qubit. IBM's Heron chip showed similar results with a different architecture.\n\nKey findings:\n- Error rates decrease exponentially as more qubits are added (below threshold)\n- First demonstration of \"useful\" quantum advantage for chemistry simulation\n- Commercial quantum computing timeline moved up to 2027-2028\n- Remaining challenges: qubit connectivity, cryogenic cooling costs, software tooling\n"
        "ANSWER: **Summary: Quantum Computing Milestone (2025)**\n\nGoogle and IBM both achieved quantum error correction below the fault-tolerance threshold:\n\n- **Google Willow**: 10⁻⁶ logical error rate with 72 physical qubits per logical qubit\n- Error rates now decrease exponentially when adding qubits\n- First \"useful\" quantum advantage demonstrated for chemistry simulation\n- Commercial quantum computing timeline: **2027-2028**\n- Remaining challenges: qubit connectivity, cooling costs, software tooling"),

    # 3630: multi-step: research a topic comprehensively
    _mt(3630, "Research the current state of Rust vs Go for backend development",
        "<|im_start|>assistant\n"
        "THOUGHT: G:Rust vs Go backend comparison | H:none | N:web research | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Rust vs Go backend development comparison 2025 benchmarks\"}\n"
        "OBSERVATION: Rust vs Go for Backend (2025):\n- Rust: 2-5x faster, zero-cost abstractions, memory safety without GC\n- Go: Faster compilation, simpler syntax, goroutines for concurrency\n- Benchmarks (TechEmpower): Rust (actix-web) tops, Go (fiber) close behind\n- Adoption: Go more popular for microservices, Rust growing for performance-critical\n- Companies: Discord moved from Go to Rust for latency, Cloudflare uses Rust workers\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: have performance data | S:2/2 get ecosystem/DX comparison\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Rust Go developer experience ecosystem backend 2025\"}\n"
        "OBSERVATION: Developer experience comparison:\n- Go: 30 min to productive, excellent stdlib, go mod dependency management\n- Rust: Steep learning curve (borrow checker), but compiler catches more bugs\n- Go ecosystem: gin, echo, fiber (web), sqlx (DB), cobra (CLI)\n- Rust ecosystem: actix-web, axum (web), sqlx/diesel (DB), clap (CLI)\n- Hiring: Go devs easier to find, Rust salaries 10-15% higher\n- Docker image sizes: Rust ~10MB static binary, Go ~15MB\n"
        "ANSWER: **Rust vs Go for Backend Development (2025):**\n\n| Aspect | Go | Rust |\n|--------|----|------|\n| Performance | Fast | 2-5x faster |\n| Learning curve | ~30 min to productive | Steep (borrow checker) |\n| Concurrency | Goroutines (easy) | async/await (powerful) |\n| Compilation | Very fast | Slower |\n| Memory safety | GC (runtime cost) | Compile-time (zero cost) |\n| Ecosystem | Mature (gin, echo) | Growing (actix, axum) |\n| Hiring | Easier, more devs | Harder, higher salaries |\n| Binary size | ~15 MB | ~10 MB |\n\n**Choose Go** for: Microservices, quick prototyping, team ramp-up\n**Choose Rust** for: Performance-critical paths, low-latency, memory-constrained\n\nNotable: Discord switched from Go to Rust for their read states service and saw major latency improvements.\n"
        "<|im_end|>"),

    # 3631: search with specific constraints
    _tc(3631, "Find a Python library for working with Excel files",
        "THOUGHT: G:Python Excel library | H:none | N:search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"best Python library read write Excel files xlsx 2025\"}\n"
        "OBSERVATION: Top Python Excel libraries:\n1. openpyxl - read/write .xlsx files, formatting, charts\n2. pandas - DataFrame.to_excel() / read_excel(), best for data analysis\n3. xlsxwriter - write-only, advanced formatting and charts\n4. python-pptx - PowerPoint (not Excel)\n5. polars - fast DataFrame with Excel I/O via rust backend\n"
        "ANSWER: Best Python libraries for Excel:\n\n| Library | Read | Write | Best For |\n|---------|------|-------|----------|\n| **openpyxl** | Yes | Yes | Full .xlsx manipulation with formatting |\n| **pandas** | Yes | Yes | Data analysis (wraps openpyxl) |\n| **xlsxwriter** | No | Yes | Complex reports with charts |\n| **polars** | Yes | Yes | Fast processing (Rust backend) |\n\nFor most cases: `pip install openpyxl pandas`"),

    # 3632: check cryptocurrency price
    _tc(3632, "What's the current Bitcoin price?",
        "THOUGHT: G:Bitcoin price | H:none | N:current price | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"Bitcoin price USD today\"}\n"
        "OBSERVATION: Bitcoin (BTC) Price: $67,842.50 USD\n24h Change: +2.3% ($1,530)\n24h Volume: $28.4 billion\nMarket Cap: $1.33 trillion\n"
        "ANSWER: **Bitcoin: $67,842.50 USD**\n- 24h change: +2.3% (+$1,530)\n- Volume: $28.4B\n- Market cap: $1.33T"),

    # 3633: weather search
    _tc(3633, "What's the weather like in Austin, Texas?",
        "THOUGHT: G:Austin TX weather | H:none | N:current weather | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"weather Austin Texas today\"}\n"
        "OBSERVATION: Austin, TX Weather:\nCurrent: 72°F (22°C), Partly Cloudy\nHigh: 78°F / Low: 55°F\nHumidity: 45%\nWind: 12 mph SSE\nForecast: Clear evening, sunny tomorrow\n"
        "ANSWER: **Austin, TX weather:**\n\n| Metric | Value |\n|--------|-------|\n| Current | 72°F (22°C), Partly Cloudy |\n| High/Low | 78°F / 55°F |\n| Humidity | 45% |\n| Wind | 12 mph SSE |\n| Forecast | Clear evening, sunny tomorrow |"),

    # 3634: search for a specific error
    _tc(3634, "I'm getting a CUDA out of memory error, how do I fix it?",
        "THOUGHT: G:fix CUDA OOM error | H:error message | N:solutions | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"CUDA out of memory error fix PyTorch solutions\"}\n"
        "OBSERVATION: CUDA Out of Memory Solutions:\n1. Reduce batch size (most common fix)\n2. Use gradient accumulation instead of large batches\n3. Enable mixed precision (torch.cuda.amp)\n4. Use gradient checkpointing (trade compute for memory)\n5. Clear cache: torch.cuda.empty_cache()\n6. Use model parallelism for large models\n7. Set PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:128\n8. Profile with torch.cuda.memory_summary()\n"
        "ANSWER: **CUDA Out of Memory fixes** (most to least common):\n\n1. **Reduce batch size** — halve it and test\n2. **Mixed precision** — `torch.cuda.amp.autocast()` cuts VRAM ~40%\n3. **Gradient accumulation** — simulate large batches without the memory\n4. **Gradient checkpointing** — `model.gradient_checkpointing_enable()`\n5. **Clear cache** — `torch.cuda.empty_cache()` between runs\n6. **Env var** — `PYTORCH_CUDA_ALLOC_CONF=max_split_size_mb:128`\n7. **Profile** — `torch.cuda.memory_summary()` to find the bottleneck"),

    # 3635: search for a recipe
    _tc(3635, "Find me a quick chicken stir-fry recipe",
        "THOUGHT: G:chicken stir-fry recipe | H:none | N:recipe search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"quick easy chicken stir fry recipe 15 minutes\"}\n"
        "OBSERVATION: Quick Chicken Stir-Fry (15 min):\n\nIngredients:\n- 1 lb chicken breast, sliced thin\n- 2 cups mixed vegetables (bell pepper, broccoli, snap peas)\n- 3 tbsp soy sauce\n- 1 tbsp sesame oil\n- 2 cloves garlic, minced\n- 1 tbsp cornstarch + 2 tbsp water\n- Rice for serving\n\nInstructions:\n1. Cook chicken in hot oil, 4-5 min\n2. Add garlic and vegetables, stir-fry 3-4 min\n3. Add soy sauce and sesame oil\n4. Add cornstarch slurry, cook until thickened\n5. Serve over rice\n"
        "ANSWER: **Quick Chicken Stir-Fry (15 min)**\n\n**Ingredients:** 1 lb chicken, mixed veggies, soy sauce, sesame oil, garlic, cornstarch\n\n**Steps:**\n1. Sear chicken 4-5 min\n2. Add garlic + veggies, stir-fry 3-4 min\n3. Add soy sauce + sesame oil\n4. Thicken with cornstarch slurry\n5. Serve over rice"),

    # 3636: look up a public API
    _tc(3636, "Find a free public API for getting random jokes",
        "THOUGHT: G:free joke API | H:none | N:API search | T:web_search\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"free public API random jokes endpoint\"}\n"
        "OBSERVATION: Free joke APIs:\n1. JokeAPI (https://v2.jokeapi.dev/) - Categories, filters, safe mode\n2. Official Joke API (https://official-joke-api.appspot.com/random_joke)\n3. icanhazdadjoke.com - Dad jokes, Accept: application/json\n4. Chuck Norris API (https://api.chucknorris.io/jokes/random)\n"
        "ANSWER: Free joke APIs:\n\n| API | URL | Features |\n|-----|-----|----------|\n| JokeAPI | `v2.jokeapi.dev/joke/Any` | Categories, filters, safe mode |\n| Official Joke | `official-joke-api.appspot.com/random_joke` | Simple setup/punchline |\n| icanhazdadjoke | `icanhazdadjoke.com` | Dad jokes, JSON header |\n| Chuck Norris | `api.chucknorris.io/jokes/random` | Chuck Norris facts |\n\nQuickest to use:\n```bash\ncurl -H 'Accept: application/json' https://icanhazdadjoke.com/\n```"),

    # 3637: fetch API documentation
    _tc(3637, "Fetch the OpenAPI spec for the GitHub API",
        "THOUGHT: G:GitHub API spec | H:known URL | N:fetch docs | T:web_fetch\n"
        "ACTION: web_fetch\n"
        "ACTION_INPUT: {\"url\": \"https://api.github.com\", \"extract_text\": true}\n"
        "OBSERVATION: {\n  \"current_user_url\": \"https://api.github.com/user\",\n  \"authorizations_url\": \"https://api.github.com/authorizations\",\n  \"repository_url\": \"https://api.github.com/repos/{owner}/{repo}\",\n  \"organization_url\": \"https://api.github.com/orgs/{org}\",\n  \"gists_url\": \"https://api.github.com/gists{/gist_id}\",\n  \"rate_limit_url\": \"https://api.github.com/rate_limit\"\n}\n"
        "ANSWER: GitHub API root endpoints:\n\n| Endpoint | URL Pattern |\n|----------|-------------|\n| Current User | `/user` |\n| Repository | `/repos/{owner}/{repo}` |\n| Organization | `/orgs/{org}` |\n| Gists | `/gists{/gist_id}` |\n| Rate Limit | `/rate_limit` |\n\nBase URL: `https://api.github.com`. Add `Accept: application/vnd.github+json` header."),

    # 3638: search for scholarships/grants
    _tc(3638, "Find research papers about fine-tuning small language models",
        "THOUGHT: G:fine-tuning small LMs papers | H:none | N:academic search | T:academic_search\n"
        "ACTION: academic_search\n"
        "ACTION_INPUT: {\"query\": \"fine-tuning small language models efficiency LoRA\", \"source\": \"arxiv\"}\n"
        "OBSERVATION: Results:\n1. \"LoRA: Low-Rank Adaptation of Large Language Models\" - Hu et al. (2021) - 8,500 citations\n2. \"QLoRA: Efficient Finetuning of Quantized LLMs\" - Dettmers et al. (2023) - 3,100 citations\n3. \"Phi-3 Technical Report: A Highly Capable Small Language Model\" - Microsoft (2024) - 890 citations\n4. \"TinyLlama: An Open-Source Small Language Model\" - Zhang et al. (2024) - 650 citations\n5. \"LLM.int8(): 8-bit Matrix Multiplication for Transformers\" - Dettmers et al. (2022) - 2,400 citations\n"
        "ANSWER: Key papers on fine-tuning small language models:\n\n| Paper | Year | Key Contribution |\n|-------|------|------------------|\n| **LoRA** | 2021 | Low-rank adaptation (reduce trainable params 10,000x) |\n| **QLoRA** | 2023 | Fine-tune quantized models (4-bit) with full 16-bit performance |\n| **Phi-3** | 2024 | 3.8B model rivaling GPT-3.5 via data quality |\n| **TinyLlama** | 2024 | 1.1B model trained on 3T tokens |\n| **LLM.int8()** | 2022 | 8-bit inference without degradation |\n\nQLoRA + LoRA is the standard approach for fine-tuning on consumer GPUs."),

    # 3639: multi-step: research and summarize
    _mt(3639, "Compare React, Vue, and Svelte for a new frontend project",
        "<|im_start|>assistant\n"
        "THOUGHT: G:compare React Vue Svelte | H:none | N:comprehensive search | T:web_search S:1/2\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"React vs Vue vs Svelte comparison 2025 performance bundle size\"}\n"
        "OBSERVATION: Framework comparison (2025):\n- React 19: Virtual DOM, massive ecosystem, 42KB gzipped\n- Vue 3.5: Composition API, balanced DX, 33KB gzipped\n- Svelte 5: No virtual DOM, compile-time, 2KB gzipped runtime\n- Performance: Svelte > Vue > React (benchmarks)\n- NPM downloads/week: React 25M, Vue 4.5M, Svelte 800K\n- GitHub stars: React 225K, Vue 210K, Svelte 80K\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: have performance/size data | S:2/2 check ecosystem/jobs\n"
        "ACTION: web_search\n"
        "ACTION_INPUT: {\"query\": \"React Vue Svelte job market ecosystem 2025\"}\n"
        "OBSERVATION: Job market and ecosystem:\n- React: 72% of frontend jobs, 200K+ npm packages, Meta-backed\n- Vue: 15% of jobs, strong in Asia/Europe, Nuxt.js for SSR\n- Svelte: 5% of jobs but growing fast, SvelteKit for full-stack\n- Learning curve: Svelte easiest, Vue moderate, React steepest (hooks, JSX)\n- Corporate adoption: React (Meta, Netflix, Airbnb), Vue (Alibaba, GitLab), Svelte (Apple, NY Times)\n"
        "ANSWER: **React vs Vue vs Svelte (2025):**\n\n| Aspect | React | Vue | Svelte |\n|--------|-------|-----|--------|\n| Bundle size | 42 KB | 33 KB | 2 KB |\n| Performance | Good | Better | Best |\n| Ecosystem | Massive (200K+ pkgs) | Strong | Growing |\n| Job market | 72% | 15% | 5% |\n| Learning curve | Steepest | Moderate | Easiest |\n| SSR framework | Next.js | Nuxt.js | SvelteKit |\n| Backed by | Meta | Community | Vercel |\n\n**Recommendation:**\n- **React** if: hiring matters, need max ecosystem\n- **Vue** if: balanced DX + performance, team experience\n- **Svelte** if: performance priority, smaller bundle, new project\n"
        "<|im_end|>"),
]

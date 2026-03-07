"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 35).

Nums 3680-3699 (20 examples).
Focus: memory search, user credentials, clock, direct ANSWER (no tool needed).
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

    # 3680: search memories
    _tc(3680, "What do you remember about my project preferences?",
        "THOUGHT: G:recall project preferences | H:none | N:memory lookup | T:memory_search\n"
        "ACTION: memory_search\n"
        "ACTION_INPUT: {\"query\": \"project preferences\"}\n"
        "OBSERVATION: Memories found:\n1. [2025-02-15] User prefers Python 3.12+ for new projects\n2. [2025-02-20] User uses black for formatting, ruff for linting\n3. [2025-03-01] User prefers pytest over unittest\n4. [2025-03-05] User likes functional style over OOP when possible\n"
        "ANSWER: Here's what I remember about your project preferences:\n\n1. **Python 3.12+** for new projects\n2. **Black** for formatting, **Ruff** for linting\n3. **Pytest** over unittest\n4. **Functional style** preferred over OOP when possible"),

    # 3681: search for specific memory
    _tc(3681, "What was that website I bookmarked last week?",
        "THOUGHT: G:recall bookmarked website | H:none | N:memory search | T:memory_search\n"
        "ACTION: memory_search\n"
        "ACTION_INPUT: {\"query\": \"bookmarked website last week\"}\n"
        "OBSERVATION: Memories found:\n1. [2025-03-02] User bookmarked https://roadmap.sh/python for Python developer roadmap\n2. [2025-03-03] User saved https://fastapi.tiangolo.com/tutorial/ for FastAPI tutorial\n"
        "ANSWER: You bookmarked two websites last week:\n\n1. **Python Developer Roadmap** — https://roadmap.sh/python\n2. **FastAPI Tutorial** — https://fastapi.tiangolo.com/tutorial/"),

    # 3682: get credentials
    _tc(3682, "What's my GitHub username?",
        "THOUGHT: G:retrieve GitHub username | H:none | N:credential lookup | T:user_credentials\n"
        "ACTION: user_credentials\n"
        "ACTION_INPUT: {\"action\": \"get\", \"site\": \"github\", \"field\": \"username\"}\n"
        "OBSERVATION: GitHub username: TechWpj\n"
        "ANSWER: Your GitHub username is **TechWpj**."),

    # 3683: get profile info
    _tc(3683, "What email do I use for work?",
        "THOUGHT: G:retrieve work email | H:none | N:profile lookup | T:user_credentials\n"
        "ACTION: user_credentials\n"
        "ACTION_INPUT: {\"action\": \"get\", \"site\": \"work\", \"field\": \"email\"}\n"
        "OBSERVATION: Work email: trey@company.com\n"
        "ANSWER: Your work email is **trey@company.com**."),

    # 3684: get current time
    _tc(3684, "What time is it?",
        "THOUGHT: G:current time | H:none | N:clock | T:clock\n"
        "ACTION: clock\n"
        "ACTION_INPUT: {}\n"
        "OBSERVATION: 2025-03-07 15:42:30 CST (Friday)\n"
        "ANSWER: It's **3:42 PM CST** — Friday, March 7, 2025."),

    # 3685: get date
    _tc(3685, "What's today's date?",
        "THOUGHT: G:today's date | H:none | N:clock | T:clock\n"
        "ACTION: clock\n"
        "ACTION_INPUT: {}\n"
        "OBSERVATION: 2025-03-07 15:43:00 CST (Friday)\n"
        "ANSWER: Today is **Friday, March 7, 2025**."),

    # 3686: direct answer - programming concept
    _tc(3686, "What's the difference between a list and a tuple in Python?",
        "THOUGHT: G:list vs tuple difference | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **List vs Tuple in Python:**\n\n| Feature | List | Tuple |\n|---------|------|-------|\n| Syntax | `[1, 2, 3]` | `(1, 2, 3)` |\n| Mutable | Yes — can add/remove/change | No — immutable after creation |\n| Performance | Slightly slower | Slightly faster |\n| Use case | Dynamic collections | Fixed data, dict keys, function returns |\n| Methods | append, extend, pop, sort, etc. | count, index only |\n\nRule of thumb: use tuples for data that shouldn't change (coordinates, RGB colors, DB records), lists for everything else."),

    # 3687: direct answer - git concept
    _tc(3687, "What does git rebase do?",
        "THOUGHT: G:explain git rebase | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **`git rebase`** replays your branch's commits on top of another branch (usually `main`), creating a linear history.\n\n```\nBefore rebase:          After rebase:\nmain:  A─B─C           main:  A─B─C\n        \\                           \\\nfeat:    D─E            feat:        D'─E'\n```\n\n**vs merge:** Merge creates a merge commit preserving branch history. Rebase rewrites commits for a clean, linear history.\n\n**When to use:**\n- `rebase` for feature branches before merging (clean history)\n- `merge` for shared branches (preserves context)\n\n**Golden rule:** Never rebase commits that others have pulled."),

    # 3688: direct answer - HTTP methods
    _tc(3688, "Explain the HTTP methods",
        "THOUGHT: G:explain HTTP methods | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **HTTP Methods:**\n\n| Method | Purpose | Idempotent | Body |\n|--------|---------|-----------|------|\n| GET | Retrieve resource | Yes | No |\n| POST | Create resource | No | Yes |\n| PUT | Replace resource entirely | Yes | Yes |\n| PATCH | Partial update | No | Yes |\n| DELETE | Remove resource | Yes | Optional |\n| HEAD | GET without body (headers only) | Yes | No |\n| OPTIONS | List allowed methods (CORS) | Yes | No |\n\n**Most common pattern:**\n- `GET /users` — list users\n- `POST /users` — create user\n- `GET /users/1` — get user 1\n- `PUT /users/1` — replace user 1\n- `PATCH /users/1` — update fields\n- `DELETE /users/1` — delete user 1"),

    # 3689: direct answer - data structures
    _tc(3689, "When should I use a hash map vs a tree map?",
        "THOUGHT: G:hash map vs tree map | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **HashMap vs TreeMap:**\n\n| Feature | HashMap | TreeMap |\n|---------|---------|--------|\n| Ordering | Unordered | Sorted by key |\n| Lookup | O(1) average | O(log n) |\n| Insert | O(1) average | O(log n) |\n| Memory | Less overhead | More (tree pointers) |\n| Null keys | 1 null key allowed | No null keys |\n\n**Use HashMap when:** You just need fast key-value lookup and don't care about order.\n\n**Use TreeMap when:** You need sorted iteration, range queries (`subMap`, `headMap`), or finding min/max keys."),

    # 3690: direct answer - networking
    _tc(3690, "What's the difference between TCP and UDP?",
        "THOUGHT: G:TCP vs UDP | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **TCP vs UDP:**\n\n| Feature | TCP | UDP |\n|---------|-----|-----|\n| Connection | Connection-oriented (handshake) | Connectionless |\n| Reliability | Guaranteed delivery, ordering | No guarantees |\n| Speed | Slower (overhead) | Faster (minimal overhead) |\n| Flow control | Yes | No |\n| Use cases | Web, email, file transfer, SSH | Gaming, streaming, DNS, VoIP |\n\n**TCP** = reliable but slower (like certified mail)\n**UDP** = fast but unreliable (like shouting across a room)"),

    # 3691: memory search for context
    _tc(3691, "Do you remember what model I'm running?",
        "THOUGHT: G:recall user's model info | H:none | N:memory search | T:memory_search\n"
        "ACTION: memory_search\n"
        "ACTION_INPUT: {\"query\": \"model running GPU hardware\"}\n"
        "OBSERVATION: Memories found:\n1. [2025-02-10] User runs Qwen2.5-14B-Instruct GGUF on AMD RX 7900 XT (20GB VRAM)\n2. [2025-02-15] Using q5_k_m quantization, ~52 tok/s prompt, ~78 tok/s generation\n3. [2025-03-01] Flash attention enabled with f16 KV cache\n"
        "ANSWER: Yes! You're running **Qwen2.5-14B-Instruct** (q5_k_m quantization) on your **AMD RX 7900 XT** (20 GB VRAM). Performance: ~52 tok/s prompt, ~78 tok/s generation with flash attention enabled."),

    # 3692: direct answer - design pattern
    _tc(3692, "Explain the observer pattern",
        "THOUGHT: G:explain observer pattern | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **Observer Pattern** — one-to-many dependency where multiple observers watch a subject for changes.\n\n```python\nclass Subject:\n    def __init__(self):\n        self._observers = []\n    \n    def subscribe(self, observer):\n        self._observers.append(observer)\n    \n    def notify(self, data):\n        for obs in self._observers:\n            obs.update(data)\n\nclass Logger:\n    def update(self, data):\n        print(f\"Log: {data}\")\n\nclass Alert:\n    def update(self, data):\n        if data[\"level\"] == \"critical\":\n            send_alert(data)\n```\n\n**Real-world examples:** Event systems, pub/sub, React state, DOM event listeners, WebSocket handlers."),

    # 3693: get login credential
    _tc(3693, "What's my username for the internal dashboard?",
        "THOUGHT: G:get dashboard username | H:none | N:credential lookup | T:user_credentials\n"
        "ACTION: user_credentials\n"
        "ACTION_INPUT: {\"action\": \"get\", \"site\": \"internal_dashboard\", \"field\": \"username\"}\n"
        "OBSERVATION: Internal dashboard username: trey.d\n"
        "ANSWER: Your internal dashboard username is **trey.d**."),

    # 3694: direct answer - algorithm
    _tc(3694, "What's the time complexity of quicksort?",
        "THOUGHT: G:quicksort time complexity | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **Quicksort complexities:**\n\n| Case | Time | When |\n|------|------|------|\n| Best | O(n log n) | Good pivot selection |\n| Average | O(n log n) | Random data |\n| Worst | O(n²) | Already sorted + bad pivot |\n| Space | O(log n) | Recursive call stack |\n\nWorst case is rare with randomized pivot selection. In practice, quicksort is the fastest general-purpose sort for most data — that's why it's the default in many standard libraries."),

    # 3695: recall setup instructions
    _tc(3695, "How did we set up the training pipeline?",
        "THOUGHT: G:recall training pipeline setup | H:none | N:memory search | T:memory_search\n"
        "ACTION: memory_search\n"
        "ACTION_INPUT: {\"query\": \"training pipeline setup fine-tuning\"}\n"
        "OBSERVATION: Memories found:\n1. [2025-02-20] Training pipeline: build_training_data.py aggregates r4_*.py into JSONL\n2. [2025-02-20] SFT training via train_specialist.py --role combined on Lambda Labs A100\n3. [2025-02-25] DPO training via train_dpo.py, needs SFT adapter first\n4. [2025-03-01] Flow: build_training_data -> SFT -> DPO -> GGUF conversion\n"
        "ANSWER: Your training pipeline:\n\n1. **Data generation** — `build_training_data.py` aggregates `r4_*.py` → JSONL\n2. **SFT training** — `train_specialist.py --role combined` on Lambda Labs A100\n3. **DPO training** — `train_dpo.py --sft-adapter ./finetuned_models/sft/best`\n4. **Conversion** — SFT+DPO model → GGUF for local inference"),

    # 3696: direct answer - security concept
    _tc(3696, "What is CORS and why does it exist?",
        "THOUGHT: G:explain CORS | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **CORS (Cross-Origin Resource Sharing)** — a browser security mechanism that controls which domains can make requests to your API.\n\n**Why it exists:** Without CORS, a malicious site (`evil.com`) could make API requests using your cookies to `bank.com` — known as CSRF.\n\n**How it works:**\n1. Browser sends preflight `OPTIONS` request with `Origin` header\n2. Server responds with `Access-Control-Allow-Origin`\n3. If origins match, browser allows the actual request\n\n**Common headers:**\n```\nAccess-Control-Allow-Origin: https://myapp.com\nAccess-Control-Allow-Methods: GET, POST, PUT\nAccess-Control-Allow-Headers: Content-Type, Authorization\n```\n\n**Fix CORS errors:** Configure your API server to allow your frontend's origin, not `*` in production."),

    # 3697: direct answer - Docker concept
    _tc(3697, "What's the difference between a Docker image and a container?",
        "THOUGHT: G:Docker image vs container | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **Docker Image vs Container:**\n\n| Aspect | Image | Container |\n|--------|-------|----------|\n| What | Blueprint/template | Running instance |\n| State | Immutable (read-only) | Mutable (has writable layer) |\n| Analogy | Class | Object (instance) |\n| Created by | `docker build` / `Dockerfile` | `docker run` |\n| Storage | Layers on disk | Image layers + writable layer |\n| Sharing | Push to registry | Can't share directly |\n\n**One image → many containers.** Think of it like a recipe (image) vs the actual dishes (containers) made from it."),

    # 3698: search memory for decision
    _tc(3698, "What database did we decide to use for the project?",
        "THOUGHT: G:recall database decision | H:none | N:memory search | T:memory_search\n"
        "ACTION: memory_search\n"
        "ACTION_INPUT: {\"query\": \"database decision project\"}\n"
        "OBSERVATION: Memories found:\n1. [2025-02-28] Decided on SQLite for local storage — simple, zero config, good for single-user desktop app\n2. [2025-02-28] Knowledge graph stored in sovereign_titan/knowledge/graph.py using in-memory dict with JSON persistence\n"
        "ANSWER: We decided on **SQLite** for local storage — it's simple, zero-config, and well-suited for a single-user desktop app. The knowledge graph uses an in-memory dict with JSON persistence (`knowledge/graph.py`)."),

    # 3699: direct answer - async concept
    _tc(3699, "Explain async/await in Python",
        "THOUGHT: G:explain async/await | H:none | N:direct knowledge | T:none (ANSWER directly)\n"
        "ANSWER: **async/await in Python:**\n\n```python\nimport asyncio\n\nasync def fetch_data(url):          # 'async def' makes it a coroutine\n    response = await http_get(url)   # 'await' pauses here, lets other tasks run\n    return response.json()\n\nasync def main():\n    # Run 3 requests concurrently (not sequentially!)\n    results = await asyncio.gather(\n        fetch_data(\"url1\"),\n        fetch_data(\"url2\"),\n        fetch_data(\"url3\")\n    )\n\nasyncio.run(main())                  # Start the event loop\n```\n\n**Key concepts:**\n- `async def` — declares a coroutine (not a regular function)\n- `await` — suspends execution until result is ready, allows other tasks to run\n- `asyncio.gather()` — run multiple coroutines concurrently\n- **Not parallel** — single thread, but overlaps I/O waits\n\n**Use when:** I/O-bound tasks (HTTP, DB, file). Not for CPU-bound work (use `multiprocessing`)."),
]

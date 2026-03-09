"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 35).

Nums 3680-3699 (20 examples).
Focus: memory search, user credentials, clock, direct ANSWER (no tool needed).
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc


EXAMPLES: List[Dict] = [

    # 3680: search memories
    _tc(3680, "What do you remember about my project preferences?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- user preferences are episodic, not parametric\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for project preferences. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, per Epistemic Humility must not fabricate session history)\n"
        "Selection: Option A --- memory_search is required for episodic recall.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Epistemic Humility Directive: I must not fabricate session history.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored memories about user's project preferences.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "project preferences"}'),

    # 3681: search for specific memory
    _tc(3681, "What was that website I bookmarked last week?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- bookmarked URLs are episodic user data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for bookmarked website. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, would be hallucinating)\n"
        "Selection: Option A --- must use memory_search for user-specific recall.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Epistemic Humility Directive: I have no session data without memory_search.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns bookmarked URLs from the past week.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "bookmarked website last week"}'),

    # 3682: get credentials
    _tc(3682, "What's my GitHub username?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- user credentials are private stored data\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: user_credentials get github username. (Risk: Low, Time: Instant)\n"
        "Option B: memory_search for GitHub info. (Risk: Low, but less direct)\n"
        "Selection: Option A --- user_credentials is the dedicated credential store.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored GitHub username.\n\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "github", "field": "username"}'),

    # 3683: get profile info
    _tc(3683, "What email do I use for work?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- user email is private stored data\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: user_credentials get work email. (Risk: Low, Time: Instant)\n"
        "Option B: memory_search for work email. (Risk: Low, but less direct)\n"
        "Selection: Option A --- user_credentials is the dedicated profile store.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored work email address.\n\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "work", "field": "email"}'),

    # 3684: get current time
    _tc(3684, "What time is it?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current time is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clock tool. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute with datetime.now(). (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- clock is the purpose-built time tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current date, time, timezone, and day of week.\n\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}'),

    # 3685: get date
    _tc(3685, "What's today's date?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current date is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: clock tool. (Risk: Low, Time: Instant)\n"
        "Option B: code_execute with date.today(). (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- clock is the dedicated date/time tool.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current date with day of week.\n\n"
        "ACTION: clock\n"
        'ACTION_INPUT: {}'),

    # 3686: direct answer - programming concept
    _tc(3686, "What's the difference between a list and a tuple in Python?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Python list vs tuple is fundamental, stable knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for comparison. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- confidence is high and topic is static.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **List vs Tuple in Python:**\n\n"
        "| Feature | List | Tuple |\n"
        "|---------|------|-------|\n"
        "| Syntax | `[1, 2, 3]` | `(1, 2, 3)` |\n"
        "| Mutable | Yes --- can add/remove/change | No --- immutable after creation |\n"
        "| Performance | Slightly slower | Slightly faster |\n"
        "| Use case | Dynamic collections | Fixed data, dict keys, function returns |\n"
        "| Methods | append, extend, pop, sort, etc. | count, index only |\n\n"
        "Rule of thumb: use tuples for data that shouldn't change (coordinates, RGB colors, DB records), lists for everything else."),

    # 3687: direct answer - git concept
    _tc(3687, "What does git rebase do?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- git rebase is a stable, well-documented concept\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for git rebase docs. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- confidence is high and topic is stable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **`git rebase`** replays your branch's commits on top of another branch (usually `main`), creating a linear history.\n\n"
        "```\nBefore rebase:          After rebase:\nmain:  A-B-C           main:  A-B-C\n        \\                           \\\nfeat:    D-E            feat:        D'-E'\n```\n\n"
        "**vs merge:** Merge creates a merge commit preserving branch history. Rebase rewrites commits for a clean, linear history.\n\n"
        "**When to use:**\n- `rebase` for feature branches before merging (clean history)\n- `merge` for shared branches (preserves context)\n\n"
        "**Golden rule:** Never rebase commits that others have pulled."),

    # 3688: direct answer - HTTP methods
    _tc(3688, "Explain the HTTP methods",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- HTTP methods are an RFC standard, stable knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for HTTP reference. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- RFC 7231 methods are fixed.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **HTTP Methods:**\n\n"
        "| Method | Purpose | Idempotent | Body |\n"
        "|--------|---------|-----------|------|\n"
        "| GET | Retrieve resource | Yes | No |\n"
        "| POST | Create resource | No | Yes |\n"
        "| PUT | Replace resource entirely | Yes | Yes |\n"
        "| PATCH | Partial update | No | Yes |\n"
        "| DELETE | Remove resource | Yes | Optional |\n"
        "| HEAD | GET without body (headers only) | Yes | No |\n"
        "| OPTIONS | List allowed methods (CORS) | Yes | No |\n\n"
        "**Most common pattern:**\n"
        "- `GET /users` --- list users\n"
        "- `POST /users` --- create user\n"
        "- `GET /users/1` --- get user 1\n"
        "- `PUT /users/1` --- replace user 1\n"
        "- `PATCH /users/1` --- update fields\n"
        "- `DELETE /users/1` --- delete user 1"),

    # 3689: direct answer - data structures
    _tc(3689, "When should I use a hash map vs a tree map?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- data structure trade-offs are fundamental CS knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for comparison. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- confidence is high and topic is stable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **HashMap vs TreeMap:**\n\n"
        "| Feature | HashMap | TreeMap |\n"
        "|---------|---------|--------|\n"
        "| Ordering | Unordered | Sorted by key |\n"
        "| Lookup | O(1) average | O(log n) |\n"
        "| Insert | O(1) average | O(log n) |\n"
        "| Memory | Less overhead | More (tree pointers) |\n"
        "| Null keys | 1 null key allowed | No null keys |\n\n"
        "**Use HashMap when:** You just need fast key-value lookup and don't care about order.\n\n"
        "**Use TreeMap when:** You need sorted iteration, range queries (`subMap`, `headMap`), or finding min/max keys."),

    # 3690: direct answer - networking
    _tc(3690, "What's the difference between TCP and UDP?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- TCP vs UDP is fundamental networking knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for comparison. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- confidence is high and topic is stable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **TCP vs UDP:**\n\n"
        "| Feature | TCP | UDP |\n"
        "|---------|-----|-----|\n"
        "| Connection | Connection-oriented (handshake) | Connectionless |\n"
        "| Reliability | Guaranteed delivery, ordering | No guarantees |\n"
        "| Speed | Slower (overhead) | Faster (minimal overhead) |\n"
        "| Flow control | Yes | No |\n"
        "| Use cases | Web, email, file transfer, SSH | Gaming, streaming, DNS, VoIP |\n\n"
        "**TCP** = reliable but slower (like certified mail)\n"
        "**UDP** = fast but unreliable (like shouting across a room)"),

    # 3691: memory search for context
    _tc(3691, "Do you remember what model I'm running?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- user's specific hardware setup is episodic data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for model and GPU info. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, would be hallucinating)\n"
        "Selection: Option A --- must use memory_search per Epistemic Humility Directive.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Epistemic Humility Directive: I must not fabricate session history.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored memories about user's model and GPU setup.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "model running GPU hardware"}'),

    # 3692: direct answer - design pattern
    _tc(3692, "Explain the observer pattern",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- observer pattern is a classic GoF design pattern\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for examples. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- confidence is high and topic is stable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **Observer Pattern** --- one-to-many dependency where multiple observers watch a subject for changes.\n\n"
        "```python\nclass Subject:\n    def __init__(self):\n        self._observers = []\n    \n"
        "    def subscribe(self, observer):\n        self._observers.append(observer)\n    \n"
        "    def notify(self, data):\n        for obs in self._observers:\n            obs.update(data)\n\n"
        "class Logger:\n    def update(self, data):\n        print(f\"Log: {data}\")\n\n"
        "class Alert:\n    def update(self, data):\n        if data[\"level\"] == \"critical\":\n            send_alert(data)\n```\n\n"
        "**Real-world examples:** Event systems, pub/sub, React state, DOM event listeners, WebSocket handlers."),

    # 3693: get login credential
    _tc(3693, "What's my username for the internal dashboard?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- user credentials are private stored data\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: user_credentials get internal_dashboard username. (Risk: Low, Time: Instant)\n"
        "Option B: memory_search for dashboard login. (Risk: Low, but less direct)\n"
        "Selection: Option A --- user_credentials is the dedicated credential store.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored dashboard username.\n\n"
        "ACTION: user_credentials\n"
        'ACTION_INPUT: {"action": "get", "site": "internal_dashboard", "field": "username"}'),

    # 3694: direct answer - algorithm
    _tc(3694, "What's the time complexity of quicksort?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- quicksort complexity is fundamental algorithms knowledge\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for quicksort analysis. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- confidence is high and topic is static.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **Quicksort complexities:**\n\n"
        "| Case | Time | When |\n"
        "|------|------|------|\n"
        "| Best | O(n log n) | Good pivot selection |\n"
        "| Average | O(n log n) | Random data |\n"
        "| Worst | O(n^2) | Already sorted + bad pivot |\n"
        "| Space | O(log n) | Recursive call stack |\n\n"
        "Worst case is rare with randomized pivot selection. In practice, quicksort is the fastest general-purpose sort for most data --- that's why it's the default in many standard libraries."),

    # 3695: recall setup instructions
    _tc(3695, "How did we set up the training pipeline?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- project-specific setup is episodic data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for training pipeline setup. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, would be hallucinating specifics)\n"
        "Selection: Option A --- must use memory_search for project-specific recall.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Epistemic Humility Directive: I must not fabricate session history.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored memories about training pipeline steps and tools.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "training pipeline setup fine-tuning"}'),

    # 3696: direct answer - security concept
    _tc(3696, "What is CORS and why does it exist?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- CORS is a well-documented web security standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for CORS docs. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- confidence is high and CORS spec is stable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **CORS (Cross-Origin Resource Sharing)** --- a browser security mechanism that controls which domains can make requests to your API.\n\n"
        "**Why it exists:** Without CORS, a malicious site (`evil.com`) could make API requests using your cookies to `bank.com` --- known as CSRF.\n\n"
        "**How it works:**\n"
        "1. Browser sends preflight `OPTIONS` request with `Origin` header\n"
        "2. Server responds with `Access-Control-Allow-Origin`\n"
        "3. If origins match, browser allows the actual request\n\n"
        "**Common headers:**\n```\nAccess-Control-Allow-Origin: https://myapp.com\nAccess-Control-Allow-Methods: GET, POST, PUT\nAccess-Control-Allow-Headers: Content-Type, Authorization\n```\n\n"
        "**Fix CORS errors:** Configure your API server to allow your frontend's origin, not `*` in production."),

    # 3697: direct answer - Docker concept
    _tc(3697, "What's the difference between a Docker image and a container?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- Docker concepts are fundamental and stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for Docker docs. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- confidence is high and Docker model is stable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **Docker Image vs Container:**\n\n"
        "| Aspect | Image | Container |\n"
        "|--------|-------|----------|\n"
        "| What | Blueprint/template | Running instance |\n"
        "| State | Immutable (read-only) | Mutable (has writable layer) |\n"
        "| Analogy | Class | Object (instance) |\n"
        "| Created by | `docker build` / `Dockerfile` | `docker run` |\n"
        "| Storage | Layers on disk | Image layers + writable layer |\n"
        "| Sharing | Push to registry | Can't share directly |\n\n"
        "**One image -> many containers.** Think of it like a recipe (image) vs the actual dishes (containers) made from it."),

    # 3698: search memory for decision
    _tc(3698, "What database did we decide to use for the project?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- project-specific decisions are episodic data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: memory_search for database decision. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, would be guessing)\n"
        "Selection: Option A --- must use memory_search for project-specific decisions.\n\n"
        "[INTEGRITY CHECK]\n"
        "Per Epistemic Humility Directive: I must not fabricate session history.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns stored memories about database technology choice.\n\n"
        "ACTION: memory_search\n"
        'ACTION_INPUT: {"query": "database decision project"}'),

    # 3699: direct answer - async concept
    _tc(3699, "Explain async/await in Python",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.95 --- async/await is a stable Python language feature\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Answer directly from parametric knowledge. (Risk: Low, Time: Instant)\n"
        "Option B: web_search for async docs. (Risk: Low, unnecessary overhead)\n"
        "Selection: Option A --- confidence is high and async/await semantics are stable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "ANSWER: **async/await in Python:**\n\n"
        "```python\nimport asyncio\n\nasync def fetch_data(url):          # 'async def' makes it a coroutine\n"
        "    response = await http_get(url)   # 'await' pauses here, lets other tasks run\n"
        "    return response.json()\n\nasync def main():\n"
        "    # Run 3 requests concurrently (not sequentially!)\n"
        "    results = await asyncio.gather(\n"
        "        fetch_data(\"url1\"),\n"
        "        fetch_data(\"url2\"),\n"
        "        fetch_data(\"url3\")\n    )\n\nasyncio.run(main())                  # Start the event loop\n```\n\n"
        "**Key concepts:**\n"
        "- `async def` --- declares a coroutine (not a regular function)\n"
        "- `await` --- suspends execution until result is ready, allows other tasks to run\n"
        "- `asyncio.gather()` --- run multiple coroutines concurrently\n"
        "- **Not parallel** --- single thread, but overlaps I/O waits\n\n"
        "**Use when:** I/O-bound tasks (HTTP, DB, file). Not for CPU-bound work (use `multiprocessing`)."),
]

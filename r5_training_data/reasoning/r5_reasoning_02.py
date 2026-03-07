"""Round 5 — Complex Reasoning SFT Examples (Batch 02).

Nums 6020-6039 (20 examples).
Focus: software architecture, debugging strategies, data structures, system design.
"""

from typing import Dict, List

_SYS_REASONING = (
    "You are Sovereign Titan, an autonomous AI operating system. "
    "You are in REASONING mode. Analyze the question deeply, "
    "draw on your technical knowledge, and provide a thorough, "
    "structured explanation. Use THOUGHT/ANSWER format."
)


def _tc(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 2, "trace": (
        f"<|im_start|>system\n{_SYS_REASONING}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}


EXAMPLES: List[Dict] = [

    # 6020: design patterns — singleton vs dependency injection
    _tc(6020, "When should I use the Singleton pattern and when should I avoid it?",
        "THOUGHT: G:singleton pattern trade-offs | analyze usage and anti-patterns\n"
        "ANSWER: **Use Singleton when** you genuinely need exactly one instance with global access — database connection pools, configuration managers, or hardware interface wrappers. The pattern ensures a single point of control.\n\n"
        "**Avoid it when** you're using it as a glorified global variable. Singletons create tight coupling, make unit testing painful (you can't easily swap in mocks), and hide dependencies — a function that secretly calls `Config.instance()` is lying about its inputs.\n\n"
        "**Better alternative**: Dependency injection. Create the object once at startup and pass it explicitly to the components that need it. You get the same \"one instance\" guarantee without the global state. In Python, pass it through constructors; in frameworks like FastAPI, use `Depends()`."),

    # 6021: debugging — memory leaks
    _tc(6021, "How do I find and fix memory leaks in a Python application?",
        "THOUGHT: G:Python memory leak debugging | systematic approach\n"
        "ANSWER: **Symptoms**: Growing RSS over time, `MemoryError` exceptions, or OOM kills.\n\n"
        "**Step 1 — Measure**: Use `tracemalloc` (stdlib) to snapshot memory at two points and compare:\n```python\nimport tracemalloc\ntracemalloc.start()\n# ... run code ...\nsnapshot = tracemalloc.take_snapshot()\ntop = snapshot.statistics('lineno')[:10]\n```\n\n"
        "**Step 2 — Identify**: Common culprits:\n"
        "- **Accumulating lists/dicts** that never get cleared (caches without eviction)\n"
        "- **Circular references** with `__del__` methods (prevents garbage collection)\n"
        "- **Event handlers** that hold references to large objects\n"
        "- **C extensions** that don't properly free memory\n\n"
        "**Step 3 — Fix**: Use `weakref` for caches, implement `__slots__` on data classes, use generators instead of lists for large sequences, and call `gc.collect()` in long-running loops if needed.\n\n"
        "**Tools**: `objgraph` for reference graphs, `memory_profiler` for line-by-line tracking, `py-spy` for production profiling without code changes."),

    # 6022: B-trees and database indexing
    _tc(6022, "Why do databases use B-trees for indexing instead of binary search trees?",
        "THOUGHT: G:B-tree vs BST for DB indexing | disk I/O optimization\n"
        "ANSWER: The key constraint is **disk I/O**. Reading from disk is ~100,000x slower than reading from RAM, so the goal is to minimize the number of disk reads per query.\n\n"
        "A **binary search tree** has one key per node and two children. For 1 million records, you'd need ~20 levels (log₂(1M) ≈ 20), meaning 20 disk reads per lookup.\n\n"
        "A **B-tree** packs hundreds of keys into each node (matching the disk page size, typically 4-16 KB). With a branching factor of 500, you need only ~3 levels (log₅₀₀(1M) ≈ 3) for the same million records — **3 disk reads vs 20**.\n\n"
        "Additional advantages:\n"
        "- **Sequential access**: B-tree leaves are linked, enabling efficient range scans (`WHERE age BETWEEN 20 AND 30`)\n"
        "- **Cache-friendly**: Large nodes exploit CPU cache lines and OS page caching\n"
        "- **Balanced by construction**: B-trees are always perfectly balanced, guaranteeing O(log n) worst case\n"
        "- **Write-optimized variants**: B+ trees (all data in leaves) and LSM trees (for write-heavy workloads) build on this foundation"),

    # 6023: race conditions
    _tc(6023, "Explain race conditions and how to prevent them",
        "THOUGHT: G:race conditions explained | concurrency fundamentals\n"
        "ANSWER: A **race condition** occurs when two or more threads access shared data simultaneously and at least one modifies it, producing unpredictable results depending on execution timing.\n\n"
        "**Classic example**: Two threads incrementing a counter.\n"
        "```\nThread A: read counter (= 5)\nThread B: read counter (= 5)\nThread A: write counter (= 6)\nThread B: write counter (= 6)  ← should be 7!\n```\n\n"
        "**Prevention strategies**:\n"
        "1. **Mutexes/Locks**: `threading.Lock()` ensures only one thread enters the critical section. Simple but risk of deadlocks.\n"
        "2. **Atomic operations**: `threading.atomic` or `queue.Queue` — operations that complete in a single step.\n"
        "3. **Immutable data**: If data never changes, races can't happen. Functional programming leverages this.\n"
        "4. **Message passing**: Instead of sharing memory, threads communicate via channels (Go's goroutines, Python's `multiprocessing.Queue`).\n"
        "5. **Database-level**: Use transactions with appropriate isolation levels (SERIALIZABLE for strictest guarantees).\n\n"
        "**Rule of thumb**: Prefer not sharing mutable state at all. If you must share, use the highest-level primitive available (queues > locks > atomic ops)."),

    # 6024: OAuth 2.0 flow
    _tc(6024, "Explain the OAuth 2.0 authorization code flow step by step",
        "THOUGHT: G:OAuth 2.0 auth code flow | security protocol walkthrough\n"
        "ANSWER: The **Authorization Code flow** is the most secure OAuth 2.0 grant type, used for server-side web apps.\n\n"
        "**Step 1 — Authorization Request**: Your app redirects the user to the authorization server (e.g., Google):\n"
        "`GET /authorize?response_type=code&client_id=YOUR_ID&redirect_uri=YOUR_CALLBACK&scope=read`\n\n"
        "**Step 2 — User Consents**: The user logs in and approves the requested permissions on the auth server's UI.\n\n"
        "**Step 3 — Authorization Code**: The auth server redirects back to your app with a short-lived code:\n"
        "`GET /callback?code=AUTH_CODE_HERE`\n\n"
        "**Step 4 — Token Exchange**: Your server (not the browser) exchanges the code for tokens:\n"
        "`POST /token` with `code`, `client_id`, `client_secret`, `redirect_uri`\n\n"
        "**Step 5 — Access Token**: The auth server returns an access token (and optionally a refresh token).\n\n"
        "**Step 6 — API Calls**: Use the access token in API requests: `Authorization: Bearer TOKEN`\n\n"
        "**Why the code exchange?** The authorization code is visible in the URL (browser history, logs). By exchanging it server-side with the client_secret, the actual access token never touches the browser. Adding **PKCE** (Proof Key for Code Exchange) prevents interception attacks even for public clients."),

    # 6025: functional programming concepts
    _tc(6025, "What are pure functions and why do they matter?",
        "THOUGHT: G:pure functions | functional programming core concept\n"
        "ANSWER: A **pure function** has two properties:\n"
        "1. **Deterministic**: Same inputs always produce the same output. `add(2, 3)` always returns 5.\n"
        "2. **No side effects**: It doesn't modify external state — no database writes, no file I/O, no mutating global variables, no printing.\n\n"
        "**Why they matter**:\n"
        "- **Testable**: No mocking needed. Pass inputs, assert outputs. Done.\n"
        "- **Cacheable**: Since `f(x)` always returns the same value, you can memoize results (`@functools.lru_cache`).\n"
        "- **Parallelizable**: No shared mutable state means no race conditions. Safe to run on multiple threads.\n"
        "- **Debuggable**: You can reproduce any bug by replaying the inputs. No hidden state to reconstruct.\n"
        "- **Composable**: Pure functions snap together like LEGO — `compose(f, g, h)(x)` is predictable.\n\n"
        "**Practical approach**: You can't make everything pure (apps need I/O), but push side effects to the edges. Keep your core logic pure, and let a thin outer layer handle I/O, database calls, and user interaction. This is the \"functional core, imperative shell\" pattern."),

    # 6026: container orchestration
    _tc(6026, "What problem does Kubernetes solve that Docker alone can't?",
        "THOUGHT: G:Kubernetes vs Docker alone | orchestration necessity\n"
        "ANSWER: Docker runs containers on **one machine**. Kubernetes orchestrates containers across **many machines**. The gap becomes apparent at scale:\n\n"
        "**Problems Kubernetes solves**:\n"
        "1. **Scheduling**: Which server should run this container? K8s considers CPU, memory, affinity rules, and spreading across availability zones.\n"
        "2. **Self-healing**: If a container crashes, K8s restarts it. If a node dies, K8s reschedules those containers elsewhere — automatically.\n"
        "3. **Scaling**: `kubectl scale deployment api --replicas=10` instantly spins up more instances. Horizontal Pod Autoscaler does it based on CPU/memory metrics.\n"
        "4. **Service discovery**: Containers find each other by name (`http://api-service:8080`) without hardcoding IPs.\n"
        "5. **Rolling updates**: Deploy new versions gradually, rolling back automatically if health checks fail.\n"
        "6. **Secret management**: Encrypted secrets injected as environment variables or mounted files.\n\n"
        "**When you don't need K8s**: Single server, small team, fewer than ~10 services. Docker Compose handles that well. Kubernetes adds operational complexity that only pays off at scale or when you need the reliability guarantees."),

    # 6027: type systems
    _tc(6027, "What's the difference between static and dynamic typing, and which is better?",
        "THOUGHT: G:static vs dynamic typing | language design trade-offs\n"
        "ANSWER: **Static typing** (Rust, Go, Java, TypeScript): Types are checked at **compile time**. The compiler catches `add(\"hello\", 5)` before the code ever runs.\n\n"
        "**Dynamic typing** (Python, JavaScript, Ruby): Types are checked at **runtime**. `add(\"hello\", 5)` compiles fine but may crash when executed.\n\n"
        "**Static advantages**:\n"
        "- Bugs caught early (before deployment)\n"
        "- Better IDE support (autocomplete, refactoring)\n"
        "- Self-documenting — function signatures tell you what goes in and out\n"
        "- Compiler optimizations (knowing types enables faster machine code)\n\n"
        "**Dynamic advantages**:\n"
        "- Faster prototyping — less ceremony, quicker iteration\n"
        "- More flexible — duck typing, metaprogramming, monkey patching\n"
        "- Shorter code for simple tasks\n\n"
        "**Which is better?** Neither universally. The industry is converging on **gradual typing** — Python added type hints (`def add(a: int, b: int) -> int`), TypeScript adds types to JavaScript, and Mypy/Pyright catch errors statically while keeping Python's flexibility. Use strict types for large codebases and libraries; use dynamic typing for scripts and exploration."),

    # 6028: database normalization
    _tc(6028, "Explain database normalization through the first three normal forms",
        "THOUGHT: G:database normalization 1NF-3NF | relational design principles\n"
        "ANSWER: Normalization eliminates data redundancy and update anomalies by organizing tables according to rules called **normal forms**.\n\n"
        "**1NF (First Normal Form)**: Every column contains atomic (indivisible) values. No arrays, no comma-separated lists.\n"
        "- **Bad**: `skills = \"Python, Rust, SQL\"` in one cell\n"
        "- **Good**: Separate `skills` table with one row per skill per person\n\n"
        "**2NF (Second Normal Form)**: 1NF + every non-key column depends on the **entire** primary key, not just part of it.\n"
        "- **Bad**: Table `(student_id, course_id, student_name, grade)` — `student_name` depends only on `student_id`, not the full composite key\n"
        "- **Good**: Split into `students(student_id, student_name)` and `enrollments(student_id, course_id, grade)`\n\n"
        "**3NF (Third Normal Form)**: 2NF + no non-key column depends on another non-key column (no transitive dependencies).\n"
        "- **Bad**: `orders(order_id, customer_id, customer_city)` — `customer_city` depends on `customer_id`, not `order_id`\n"
        "- **Good**: Move `customer_city` to the `customers` table\n\n"
        "**When to denormalize**: Read-heavy analytics, reporting dashboards, or when JOIN performance becomes a bottleneck. Normalization optimizes for write correctness; denormalization optimizes for read speed."),

    # 6029: async programming pitfalls
    _tc(6029, "What are the common pitfalls of async/await in Python?",
        "THOUGHT: G:Python async pitfalls | concurrency gotchas\n"
        "ANSWER: **Pitfall 1 — Blocking the event loop**: Calling `time.sleep(5)` or `requests.get()` inside an async function blocks the entire event loop. Use `await asyncio.sleep(5)` and `httpx.AsyncClient` instead.\n\n"
        "**Pitfall 2 — Forgetting to await**: `result = fetch_data()` without `await` gives you a coroutine object, not the result. The function never actually executes.\n\n"
        "**Pitfall 3 — Sequential awaits when parallel is possible**:\n"
        "```python\n# Slow — runs sequentially (10 seconds total)\na = await fetch_a()  # 5s\nb = await fetch_b()  # 5s\n\n# Fast — runs concurrently (5 seconds total)\na, b = await asyncio.gather(fetch_a(), fetch_b())\n```\n\n"
        "**Pitfall 4 — Exception swallowing**: `asyncio.gather()` with `return_exceptions=True` silently stores exceptions as return values. Always check results or use `return_exceptions=False` (default).\n\n"
        "**Pitfall 5 — Mixing sync and async**: Calling async code from sync context requires `asyncio.run()` or `loop.run_until_complete()`. Nesting event loops crashes — use `nest_asyncio` as a last resort.\n\n"
        "**Pitfall 6 — Resource cleanup**: Use `async with` for connections and sessions to ensure proper cleanup, even on exceptions."),

    # 6030: cache invalidation
    _tc(6030, "Why is cache invalidation considered one of the hardest problems in computer science?",
        "THOUGHT: G:cache invalidation difficulty | distributed systems challenge\n"
        "ANSWER: Phil Karlton's famous quote: *\"There are only two hard things in computer science: cache invalidation and naming things.\"*\n\n"
        "**The core problem**: A cache is a copy of data. When the original changes, the copy becomes stale. Knowing *when* and *what* to invalidate is where the difficulty lies.\n\n"
        "**Why it's hard**:\n"
        "1. **Multiple writers**: If two servers update the same record, which cached value is correct? You need distributed consensus.\n"
        "2. **Consistency windows**: Between an update and cache invalidation, users see stale data. How long is acceptable?\n"
        "3. **Cache stampedes**: When a popular cache key expires, hundreds of requests simultaneously hit the database. Use locking or staggered TTLs.\n"
        "4. **Dependent invalidation**: Changing a user's name should invalidate their profile cache, their comments cache, their friends' feed caches... the dependency graph explodes.\n"
        "5. **Partial updates**: Do you invalidate the entire cache entry or just the changed field? Granularity matters.\n\n"
        "**Common strategies**:\n"
        "- **TTL (Time-To-Live)**: Simple but allows staleness up to TTL duration\n"
        "- **Write-through**: Update cache on every write — consistent but slower writes\n"
        "- **Event-driven**: Publish change events, subscribers invalidate — complex but accurate\n"
        "- **Cache-aside**: Application manages cache explicitly — most control, most code"),

    # 6031: GraphQL vs REST
    _tc(6031, "When should I choose GraphQL over REST?",
        "THOUGHT: G:GraphQL vs REST trade-offs | API design decision\n"
        "ANSWER: **Choose GraphQL when**:\n"
        "- **Multiple clients need different data shapes**: A mobile app needs 3 fields, a web dashboard needs 30. REST returns the same payload to both (over-fetching) or requires multiple endpoints. GraphQL lets each client request exactly what it needs.\n"
        "- **Deep, interconnected data**: Fetching a user → their posts → each post's comments → each comment's author requires 4 REST calls but 1 GraphQL query.\n"
        "- **Rapid iteration**: Adding a field to the API doesn't require a new endpoint or version.\n\n"
        "**Choose REST when**:\n"
        "- **Simple CRUD**: If your API maps cleanly to resources (users, products, orders), REST is simpler and well-understood.\n"
        "- **Caching matters**: HTTP caching works naturally with REST (GET /users/123 → cacheable). GraphQL uses POST for everything, making HTTP caching impossible without extra work.\n"
        "- **File uploads**: REST handles multipart uploads natively. GraphQL requires workarounds.\n"
        "- **Team familiarity**: REST has decades of tooling, documentation, and developer experience.\n\n"
        "**The honest truth**: Most applications don't need GraphQL. It adds a schema layer, resolver complexity, and N+1 query risks. Start with REST; adopt GraphQL when you feel the pain of over/under-fetching across multiple clients."),

    # 6032: how compilers work
    _tc(6032, "Explain how a compiler transforms source code into machine code",
        "THOUGHT: G:compiler pipeline overview | language implementation\n"
        "ANSWER: A compiler transforms human-readable source code into machine instructions through a series of stages:\n\n"
        "**1. Lexical Analysis (Lexer/Tokenizer)**: Breaks source text into tokens. `int x = 42;` becomes `[INT, IDENT(x), EQUALS, NUM(42), SEMICOLON]`. Strips whitespace and comments.\n\n"
        "**2. Parsing (Syntax Analysis)**: Builds an Abstract Syntax Tree (AST) from tokens according to the language grammar. Catches syntax errors like missing parentheses.\n\n"
        "**3. Semantic Analysis**: Walks the AST checking types, scoping rules, and declarations. Catches \"variable not declared\" and \"cannot add string to int\" errors.\n\n"
        "**4. Intermediate Representation (IR)**: Translates the AST into a platform-independent representation (like LLVM IR or three-address code). This separates language-specific logic from machine-specific optimization.\n\n"
        "**5. Optimization**: Transforms the IR to run faster or use less memory — dead code elimination, loop unrolling, constant folding (`2+3` → `5`), inlining small functions.\n\n"
        "**6. Code Generation**: Translates optimized IR into target machine instructions (x86, ARM, RISC-V). Handles register allocation, instruction selection, and scheduling.\n\n"
        "**7. Linking**: Combines compiled object files with libraries into a final executable, resolving function references across files.\n\n"
        "Modern compilers like LLVM separate the frontend (steps 1-3, language-specific) from the backend (steps 5-7, architecture-specific), so adding a new language or a new CPU target is independent work."),

    # 6033: eventual consistency
    _tc(6033, "What is eventual consistency and when is it acceptable?",
        "THOUGHT: G:eventual consistency | distributed systems concept\n"
        "ANSWER: **Eventual consistency** is a guarantee that if no new updates are made, all replicas of data will *eventually* converge to the same value. There's no guarantee about *when* — it could be milliseconds or seconds.\n\n"
        "**Contrast with strong consistency**: A strongly consistent system guarantees that every read returns the most recent write. This requires coordination (consensus protocols, distributed locks), which adds latency.\n\n"
        "**When eventual consistency is acceptable**:\n"
        "- **Social media feeds**: Seeing a post 2 seconds late is fine\n"
        "- **Search indexes**: Elasticsearch updating a few seconds after a database write\n"
        "- **Shopping cart counts**: \"You have ~3 items\" is acceptable while syncing\n"
        "- **DNS propagation**: Changes take hours to propagate globally — by design\n"
        "- **Analytics dashboards**: Real-time accuracy isn't critical\n\n"
        "**When it's NOT acceptable**:\n"
        "- **Bank account balances**: You cannot show $100 and allow two $80 withdrawals\n"
        "- **Inventory counts**: Overselling physical products is costly\n"
        "- **Authentication state**: Revoking access must take effect immediately\n\n"
        "**Key insight**: Eventual consistency is a spectrum. Systems like DynamoDB let you choose per-request: eventually consistent reads (cheaper, faster) or strongly consistent reads (slower, guaranteed current)."),

    # 6034: monorepo vs polyrepo
    _tc(6034, "What are the trade-offs between monorepo and polyrepo architectures?",
        "THOUGHT: G:monorepo vs polyrepo | engineering org decision\n"
        "ANSWER: **Monorepo**: All code in one repository (Google, Meta, Microsoft use this at massive scale).\n\n"
        "**Monorepo advantages**:\n"
        "- **Atomic changes**: Refactor an API and all its consumers in one commit\n"
        "- **Code sharing**: Import shared libraries directly, no publishing/versioning dance\n"
        "- **Unified CI/CD**: One pipeline, one build system, one set of linting rules\n"
        "- **Discoverability**: `grep` the entire codebase to find usage patterns\n\n"
        "**Monorepo disadvantages**:\n"
        "- **Build times**: Without advanced tooling (Bazel, Nx, Turborepo), building everything on every change is slow\n"
        "- **Permissions**: Hard to restrict access to sensitive code within one repo\n"
        "- **Git performance**: Standard Git struggles at 10M+ files (need virtual filesystems like VFS for Git)\n"
        "- **Cognitive overload**: New developers face the entire codebase at once\n\n"
        "**Polyrepo advantages**: Independent deployment, clear ownership, simpler Git operations, natural team boundaries.\n\n"
        "**Polyrepo disadvantages**: Dependency hell (diamond dependencies), cross-repo refactoring is painful, inconsistent tooling across repos.\n\n"
        "**Practical guideline**: Small-to-medium teams (under ~50 engineers) usually benefit from a monorepo with Turborepo or Nx. Large organizations with distinct product lines often need polyrepo with strong internal package registries."),

    # 6035: how does garbage collection work
    _tc(6035, "How does garbage collection work in Python?",
        "THOUGHT: G:Python garbage collection | memory management internals\n"
        "ANSWER: Python uses **two mechanisms** for memory management:\n\n"
        "**1. Reference Counting** (primary):\n"
        "Every object has a counter tracking how many references point to it. When you write `x = [1, 2, 3]`, the list's refcount is 1. When you write `y = x`, it becomes 2. When `del x`, it drops to 1. When the refcount hits 0, the memory is freed **immediately**.\n\n"
        "**Advantage**: Deterministic — memory is freed the instant it's no longer referenced.\n"
        "**Weakness**: Cannot detect **circular references**.\n\n"
        "**2. Cycle Detector** (secondary):\n"
        "For circular references (`a.ref = b; b.ref = a`), refcounts never reach 0 even when both are unreachable. Python's `gc` module periodically scans for unreachable reference cycles using a generational algorithm:\n"
        "- **Generation 0**: Newly created objects, collected frequently\n"
        "- **Generation 1**: Survived one collection, checked less often\n"
        "- **Generation 2**: Long-lived objects, checked rarely\n\n"
        "Objects that survive collections are promoted to higher generations (the assumption: if it's survived this long, it'll probably stick around).\n\n"
        "**Practical implications**:\n"
        "- `__del__` methods on objects in reference cycles may never be called (or called at unpredictable times)\n"
        "- Use `weakref` for caches to avoid preventing garbage collection\n"
        "- `gc.collect()` forces a cycle collection — useful in long-running services\n"
        "- `gc.disable()` can improve performance if you guarantee no cycles (rare)"),

    # 6036: load balancing algorithms
    _tc(6036, "Compare different load balancing algorithms and when to use each",
        "THOUGHT: G:load balancing algorithms comparison | infrastructure design\n"
        "ANSWER: **Round Robin**: Requests distributed sequentially (1→A, 2→B, 3→C, 4→A...). Simple, works when servers are identical. Fails when servers have different capacities or requests have different costs.\n\n"
        "**Weighted Round Robin**: Like round robin but servers with higher weights get proportionally more traffic. Server A (weight 3) gets 3x the requests of Server C (weight 1). Good for heterogeneous hardware.\n\n"
        "**Least Connections**: Routes to the server with the fewest active connections. Adapts to varying request durations — a slow query doesn't cause pile-up. Best general-purpose algorithm for most web applications.\n\n"
        "**IP Hash**: Hash the client IP to determine the server. Same client always hits the same server (sticky sessions). Useful for stateful applications that store session data in local memory.\n\n"
        "**Random**: Surprisingly effective at scale — with enough servers and traffic, random distribution approaches uniform. Used in some service mesh implementations for its simplicity.\n\n"
        "**Least Response Time**: Routes to the server with the fastest recent response time. Best for latency-sensitive applications. Requires continuous health monitoring.\n\n"
        "**Recommendation**: Start with **least connections** for stateless APIs. Use **IP hash** if you need session affinity. Use **weighted round robin** if your servers have different specs."),

    # 6037: how HTTPS certificates work
    _tc(6037, "How does a browser verify that an HTTPS certificate is legitimate?",
        "THOUGHT: G:HTTPS certificate verification chain | security infrastructure\n"
        "ANSWER: When you visit `https://example.com`, the browser performs a **certificate chain verification**:\n\n"
        "**Step 1 — Server sends its certificate**: Contains the domain name, public key, expiration date, and the identity of the Certificate Authority (CA) that signed it.\n\n"
        "**Step 2 — Chain of trust**: The server's cert was signed by an **intermediate CA**, which was signed by a **root CA**. The browser has ~150 root CA certificates pre-installed (the \"trust store\"). It walks the chain:\n"
        "```\nRoot CA (pre-installed, trusted)  ← signs →  Intermediate CA  ← signs →  example.com\n```\n\n"
        "**Step 3 — Signature verification**: Each certificate is cryptographically signed by its parent. The browser verifies each signature using the parent's public key. If the chain terminates at a trusted root, the certificate is valid.\n\n"
        "**Step 4 — Additional checks**:\n"
        "- **Domain match**: The cert's Common Name or Subject Alternative Names must match the URL\n"
        "- **Expiration**: Current date must be within the cert's validity period\n"
        "- **Revocation**: Check CRL (Certificate Revocation List) or OCSP to see if the cert was revoked\n"
        "- **Key usage**: The cert must be authorized for server authentication\n\n"
        "**Why this works**: Forging a certificate requires the CA's private key, which is stored in air-gapped HSMs (Hardware Security Modules). Compromising a CA is catastrophic but extremely rare — when it happens (DigiNotar, 2011), the CA is permanently removed from all trust stores."),

    # 6038: event sourcing
    _tc(6038, "What is event sourcing and when should I use it?",
        "THOUGHT: G:event sourcing pattern | architecture decision\n"
        "ANSWER: **Event sourcing** stores the history of state changes as an immutable sequence of events, rather than storing current state directly.\n\n"
        "**Traditional approach**: `UPDATE accounts SET balance = 920 WHERE id = 1`\n"
        "**Event sourcing**: Append `{type: 'withdrawal', amount: 80, account: 1, timestamp: ...}` to the event log. Current balance is computed by replaying all events.\n\n"
        "**Advantages**:\n"
        "- **Complete audit trail**: Every change is recorded with who, what, when, and why\n"
        "- **Time travel**: Reconstruct the state at any point in history\n"
        "- **Event replay**: Fix bugs, then replay events to rebuild correct state\n"
        "- **Decoupling**: Other services react to events asynchronously (CQRS pattern)\n"
        "- **Natural fit for domains with regulatory requirements**: Finance, healthcare, legal\n\n"
        "**Disadvantages**:\n"
        "- **Complexity**: Querying current state requires replaying or maintaining projections\n"
        "- **Event schema evolution**: Changing event formats while maintaining backward compatibility is hard\n"
        "- **Storage growth**: Events accumulate forever (snapshotting helps but adds complexity)\n"
        "- **Eventually consistent reads**: Projections lag behind the event stream\n\n"
        "**Use it for**: Financial systems, collaborative editing, gaming (replay systems), any domain where \"how we got here\" matters as much as \"where we are.\" **Don't use it for**: Simple CRUD apps, prototypes, or systems where current state is all that matters."),

    # 6039: testing strategies
    _tc(6039, "What's the difference between unit tests, integration tests, and end-to-end tests?",
        "THOUGHT: G:testing pyramid | software quality strategy\n"
        "ANSWER: The **testing pyramid** has three layers, ordered by speed and scope:\n\n"
        "**Unit Tests** (base — many, fast):\n"
        "- Test a single function or class in isolation\n"
        "- Mock all external dependencies (database, network, filesystem)\n"
        "- Run in milliseconds, execute thousands per minute\n"
        "- Example: `assert calculate_tax(100, 0.08) == 8.0`\n"
        "- Catch: Logic errors, edge cases, regressions in individual components\n\n"
        "**Integration Tests** (middle — moderate count, moderate speed):\n"
        "- Test how components work together with real dependencies\n"
        "- Use a real database (test instance), real HTTP calls (to local services)\n"
        "- Run in seconds, may need setup/teardown\n"
        "- Example: Create a user via API → verify it appears in the database\n"
        "- Catch: Configuration errors, serialization mismatches, query bugs\n\n"
        "**End-to-End Tests** (top — few, slow):\n"
        "- Test the entire system from the user's perspective\n"
        "- Use a real browser (Playwright/Selenium), hit real endpoints\n"
        "- Run in minutes, are flaky by nature (network, timing, rendering)\n"
        "- Example: Log in → add item to cart → checkout → verify confirmation email\n"
        "- Catch: Workflow failures, UI regressions, cross-service integration issues\n\n"
        "**Recommended ratio**: ~70% unit, ~20% integration, ~10% E2E. Invest most in fast, reliable unit tests. Use E2E sparingly for critical user journeys."),
]

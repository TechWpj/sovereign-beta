"""Round 5 — Complex Reasoning SFT Examples (Batch 04).

Nums 6060-6079 (20 examples).
Focus: DevOps, cloud computing, data engineering, advanced programming concepts.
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

    # 6060: blue/green deployments
    _tc(6060, "What is a blue-green deployment and when should I use it?",
        "THOUGHT: G:blue-green deployment pattern | deployment strategy\n"
        "ANSWER: **Blue-green deployment** runs two identical production environments — Blue (current live) and Green (new version). When you deploy:\n\n"
        "1. Deploy the new version to Green (while Blue handles all traffic)\n"
        "2. Test Green in production (smoke tests, health checks)\n"
        "3. Switch the load balancer/router from Blue → Green\n"
        "4. Green is now live; Blue becomes the standby\n"
        "5. If anything goes wrong, switch back to Blue in seconds\n\n"
        "**Advantages**: Zero-downtime deployment, instant rollback (just switch the router back), full production testing before going live.\n\n"
        "**Disadvantages**: Requires double the infrastructure, database migrations need careful handling (both versions must work with the same schema during transition), long-running sessions may be interrupted.\n\n"
        "**When to use**: Mission-critical applications where downtime is unacceptable and instant rollback is essential. Don't use for: small apps where rolling updates suffice, or when database schema changes are tightly coupled to code changes.\n\n"
        "**Alternatives**: Canary deployments (gradual traffic shift, 1% → 5% → 25% → 100%), rolling updates (replace instances one at a time), feature flags (deploy code dark, enable via config)."),

    # 6061: MapReduce and distributed computing
    _tc(6061, "Explain MapReduce and why it was revolutionary",
        "THOUGHT: G:MapReduce explained | distributed computing paradigm\n"
        "ANSWER: **MapReduce** is a programming model for processing massive datasets across thousands of machines, introduced by Google in 2004.\n\n"
        "**The two phases**:\n"
        "1. **Map**: Take input data, split it across workers, each worker applies a function and emits key-value pairs. Example: count words in a book → each worker processes pages and emits `(word, 1)` pairs.\n"
        "2. **Reduce**: Group all values by key, apply a reduction function. All `(\"hello\", [1, 1, 1, 1])` → `(\"hello\", 4)`.\n\n"
        "**Why revolutionary**:\n"
        "- **Abstraction**: Programmers write simple Map and Reduce functions; the framework handles distribution, fault tolerance, and scheduling across 1,000+ machines\n"
        "- **Fault tolerance**: If a worker dies, its tasks are automatically reassigned. Intermediate results are stored on disk.\n"
        "- **Scalability**: Add more machines = process more data. Linear scaling for embarrassingly parallel problems.\n"
        "- **Commodity hardware**: Designed to run on cheap, failure-prone machines instead of expensive supercomputers\n\n"
        "**Modern context**: MapReduce itself is largely superseded by Apache Spark (which keeps data in memory between stages, 10-100x faster) and cloud-native services (BigQuery, Snowflake, Databricks). But the principles — data locality, partition-aggregate, fault tolerance — remain foundational to all distributed data processing."),

    # 6062: immutability in programming
    _tc(6062, "Why is immutability important in programming?",
        "THOUGHT: G:immutability benefits | programming paradigm\n"
        "ANSWER: An **immutable** value cannot be changed after creation. Instead of modifying, you create a new value with the desired changes.\n\n"
        "**Why it matters**:\n\n"
        "1. **Thread safety for free**: If data never changes, multiple threads can read it simultaneously without locks. No race conditions possible.\n\n"
        "2. **Predictable code**: When you pass an immutable object to a function, you know it won't be silently modified. No defensive copying needed.\n\n"
        "3. **Debugging simplicity**: If a value was wrong, it was wrong from creation. You don't need to trace through every function that might have mutated it.\n\n"
        "4. **Caching and memoization**: Immutable inputs guarantee the same output. Safe to cache `f(x)` forever.\n\n"
        "5. **Structural sharing**: Persistent data structures (used in Clojure, Elm, React) share unchanged parts between old and new versions, making immutable updates efficient — changing one element in a 1-million-element collection only copies ~20 nodes (tree depth).\n\n"
        "**Practical examples**:\n"
        "- Python: `tuple` (immutable) vs `list` (mutable), `frozenset` vs `set`\n"
        "- JavaScript: `Object.freeze()`, spread operator `{...obj, key: newValue}`\n"
        "- Rust: Variables are immutable by default (`let x = 5`); mutability is opt-in (`let mut x = 5`)\n"
        "- React: State updates must return new objects, not mutate existing ones\n\n"
        "**Trade-off**: Immutability uses more memory (new copies) and can be slower for frequent small updates. Use mutable data for performance-critical inner loops; use immutable data for shared state, APIs, and public interfaces."),

    # 6063: service mesh
    _tc(6063, "What is a service mesh and do I need one?",
        "THOUGHT: G:service mesh explained | microservices infrastructure\n"
        "ANSWER: A **service mesh** is an infrastructure layer that handles service-to-service communication in a microservices architecture. It sits as a transparent proxy (sidecar) next to each service, intercepting all network traffic.\n\n"
        "**What it provides**:\n"
        "- **Traffic management**: Load balancing, circuit breaking, retries, timeouts — without changing application code\n"
        "- **Observability**: Distributed tracing, metrics, and logging for every request between services\n"
        "- **Security**: Mutual TLS (mTLS) between all services automatically, access control policies\n"
        "- **Resilience**: Automatic retries, fault injection for chaos testing, canary deployments\n\n"
        "**Popular implementations**: Istio (most feature-rich, complex), Linkerd (simpler, lighter), Consul Connect (HashiCorp ecosystem).\n\n"
        "**Do you need one?** Probably not unless:\n"
        "- You have **20+ microservices** with complex inter-service communication\n"
        "- You need **mTLS** between all services for compliance\n"
        "- You're struggling with **observability** across service boundaries\n"
        "- You want **traffic policies** (A/B testing, canary) without code changes\n\n"
        "**If you have fewer than 10 services**: A service mesh adds significant operational complexity (resource overhead, debugging difficulty, learning curve). Use simpler alternatives: a reverse proxy (Traefik, Nginx), built-in retry logic (tenacity, resilience4j), and centralized logging (ELK, Grafana)."),

    # 6064: data lake vs data warehouse
    _tc(6064, "What's the difference between a data lake and a data warehouse?",
        "THOUGHT: G:data lake vs warehouse | data architecture\n"
        "ANSWER: **Data Warehouse** (structured, schema-on-write):\n"
        "- Stores **structured, processed data** in a predefined schema\n"
        "- Data is cleaned, transformed, and organized before loading (ETL)\n"
        "- Optimized for SQL queries and business intelligence\n"
        "- Examples: Snowflake, BigQuery, Redshift, Azure Synapse\n"
        "- Best for: Dashboards, reports, KPIs, business analysts\n\n"
        "**Data Lake** (raw, schema-on-read):\n"
        "- Stores **raw data in any format** — JSON, CSV, Parquet, images, logs\n"
        "- Schema is applied when you read the data, not when you store it\n"
        "- Optimized for large-scale processing and ML training\n"
        "- Examples: S3 + Athena, Azure Data Lake, Delta Lake, Apache Hudi\n"
        "- Best for: Data scientists, ML pipelines, exploratory analysis\n\n"
        "**Data Lakehouse** (modern hybrid):\n"
        "- Combines both: raw storage with warehouse-like query performance\n"
        "- ACID transactions on data lakes, schema enforcement optional\n"
        "- Examples: Databricks Delta Lake, Apache Iceberg, Apache Hudi\n"
        "- The direction the industry is heading\n\n"
        "**Decision guide**: If your team is mostly business analysts running SQL reports → warehouse. If you're building ML models on diverse data → data lake. If you want both → lakehouse."),

    # 6065: observability pillars
    _tc(6065, "What are the three pillars of observability?",
        "THOUGHT: G:observability pillars | DevOps monitoring\n"
        "ANSWER: The three pillars of observability are **Logs**, **Metrics**, and **Traces**. Together, they let you understand what's happening inside a running system.\n\n"
        "**1. Logs** (events):\n"
        "Timestamped records of discrete events: `2026-03-07 10:15:32 ERROR: Connection refused to database at 10.0.0.5:5432`\n"
        "- Detailed but voluminous — structured logging (JSON) beats plain text\n"
        "- Tools: ELK Stack (Elasticsearch, Logstash, Kibana), Grafana Loki, Datadog Logs\n"
        "- Best for: Debugging specific errors, auditing, compliance\n\n"
        "**2. Metrics** (measurements):\n"
        "Numerical values over time: CPU at 78%, 2,340 requests/second, p99 latency 120ms\n"
        "- Compact, aggregated, cheap to store — ideal for alerting and dashboards\n"
        "- Tools: Prometheus + Grafana, Datadog, CloudWatch\n"
        "- Best for: Alerting, trend analysis, capacity planning\n\n"
        "**3. Traces** (request paths):\n"
        "Follow a single request as it flows through multiple services: Frontend → API Gateway → Auth Service → Database → Cache\n"
        "- Each span shows timing, helping identify which service is the bottleneck\n"
        "- Tools: Jaeger, Zipkin, OpenTelemetry, Datadog APM\n"
        "- Best for: Finding latency bottlenecks, understanding service dependencies\n\n"
        "**The key insight**: Metrics tell you *something is wrong*, logs tell you *what went wrong*, traces tell you *where it went wrong*. Use all three together — OpenTelemetry provides a unified framework for collecting all of them."),

    # 6066: dependency injection
    _tc(6066, "Explain dependency injection and why it improves testability",
        "THOUGHT: G:dependency injection for testability | design pattern\n"
        "ANSWER: **Dependency injection** (DI) means passing dependencies to a component from the outside instead of creating them internally.\n\n"
        "**Without DI** (hard to test):\n"
        "```python\nclass OrderService:\n    def __init__(self):\n        self.db = PostgresDatabase()  # creates its own dependency\n        self.emailer = SMTPEmailer()  # creates its own dependency\n```\n"
        "Testing `OrderService` requires a real Postgres database and SMTP server.\n\n"
        "**With DI** (testable):\n"
        "```python\nclass OrderService:\n    def __init__(self, db: Database, emailer: Emailer):\n        self.db = db        # injected from outside\n        self.emailer = emailer  # injected from outside\n```\n"
        "Testing: pass a `FakeDatabase()` and `MockEmailer()` — no real infrastructure needed.\n\n"
        "**Why it improves testability**:\n"
        "1. **Swap implementations**: Replace real services with mocks/stubs in tests\n"
        "2. **Isolate the unit**: Test `OrderService` logic without testing the database\n"
        "3. **Explicit dependencies**: The constructor signature tells you exactly what the class needs\n"
        "4. **No hidden state**: No global singletons accessed from deep inside methods\n\n"
        "**In practice**: FastAPI's `Depends()`, Python's constructor injection, pytest fixtures, Java Spring's `@Autowired`. The pattern is simple — make dependencies parameters instead of hardcoded internal creations."),

    # 6067: QUIC protocol
    _tc(6067, "What is QUIC and how does it improve on TCP?",
        "THOUGHT: G:QUIC protocol vs TCP | networking evolution\n"
        "ANSWER: **QUIC** (Quick UDP Internet Connections) is a transport protocol built on UDP, designed by Google and now standardized as HTTP/3's transport layer.\n\n"
        "**Problems with TCP that QUIC solves**:\n\n"
        "1. **Connection setup latency**: TCP requires a 3-way handshake (1 RTT) + TLS handshake (1-2 RTT) = 2-3 round trips before data flows. QUIC combines transport and crypto handshake into **1 RTT** (0 RTT for repeat connections).\n\n"
        "2. **Head-of-line blocking**: In TCP, if one packet is lost, all subsequent packets wait for retransmission — even packets for unrelated streams. QUIC multiplexes independent streams; a loss in stream A doesn't block stream B.\n\n"
        "3. **Connection migration**: TCP connections are identified by (IP, port) tuples. Switching from WiFi to cellular breaks the connection. QUIC uses connection IDs, so connections survive network changes seamlessly.\n\n"
        "4. **Middlebox ossification**: TCP headers are parsed (and sometimes modified) by middleboxes (firewalls, NATs). Deploying TCP improvements is nearly impossible. QUIC encrypts all headers except the connection ID, preventing middlebox interference.\n\n"
        "**Current adoption**: Google (YouTube, Search), Cloudflare, Facebook, and most modern CDNs support HTTP/3 (QUIC). Chrome, Firefox, and Safari support it. It's already carrying ~30% of global web traffic."),

    # 6068: error handling strategies
    _tc(6068, "What are the best practices for error handling in production applications?",
        "THOUGHT: G:production error handling | software reliability\n"
        "ANSWER: **1. Fail fast, fail loudly**: Detect errors at the earliest point and surface them immediately. A silent `except: pass` is worse than a crash — it hides bugs.\n\n"
        "**2. Use specific exception types**: Catch `FileNotFoundError` or `ConnectionError`, not bare `except Exception`. Each exception type should have a specific handler with a specific recovery action.\n\n"
        "**3. Structured error responses**: APIs should return consistent error formats: `{\"error\": \"not_found\", \"message\": \"User 42 not found\", \"status\": 404}`. Clients can programmatically handle known error codes.\n\n"
        "**4. Retry with backoff**: Transient failures (network timeouts, rate limits) should be retried with exponential backoff and jitter: 1s → 2s → 4s + random. Use circuit breakers (tenacity, resilience4j) to stop retrying after repeated failures.\n\n"
        "**5. Centralized error tracking**: Sentry, Bugsnag, or Datadog Error Tracking — not just logs. These group duplicate errors, track frequency, and alert on new error types.\n\n"
        "**6. Graceful degradation**: If a recommendation engine fails, show popular items instead. If a cache is unavailable, hit the database directly. Degrade functionality rather than failing completely.\n\n"
        "**7. Don't swallow context**: When re-raising, preserve the original traceback: `raise NewError('context') from original_error`. Stack traces are the single most valuable debugging tool.\n\n"
        "**8. Test your error paths**: Write tests that simulate failures. If you've never tested what happens when the database is down, you'll find out in production at 3 AM."),

    # 6069: vector databases
    _tc(6069, "What is a vector database and why are they popular now?",
        "THOUGHT: G:vector databases explained | AI/ML infrastructure\n"
        "ANSWER: A **vector database** stores and queries high-dimensional vectors (embeddings) — numerical representations of text, images, or other data produced by ML models.\n\n"
        "**How it works**:\n"
        "1. An embedding model (OpenAI, sentence-transformers) converts text → vector: `\"machine learning\"` → `[0.12, -0.45, 0.89, ...]` (768+ dimensions)\n"
        "2. Store vectors in the database with metadata\n"
        "3. Query: convert search text → vector, find the most similar vectors using distance metrics (cosine similarity, L2 distance)\n\n"
        "**Why now**: LLMs need **retrieval-augmented generation (RAG)** — instead of fine-tuning, embed your documents, store in a vector DB, and retrieve relevant context for each query. This gives LLMs access to your private data without retraining.\n\n"
        "**Use cases**: Semantic search (\"find documents about server outages\" matches even if they say \"downtime\"), recommendation engines, image similarity, duplicate detection, chatbot knowledge bases.\n\n"
        "**Popular options**:\n"
        "- **Pinecone**: Fully managed, production-ready, scales well\n"
        "- **Weaviate**: Open-source, supports hybrid search (vector + keyword)\n"
        "- **ChromaDB**: Simple, embedded, great for prototyping\n"
        "- **pgvector**: PostgreSQL extension — use your existing database\n"
        "- **Qdrant**: Rust-based, high performance, good for self-hosting\n\n"
        "**When you don't need one**: If you have < 100K vectors, a NumPy array with cosine similarity is sufficient. Don't over-engineer."),

    # 6070: infrastructure as code
    _tc(6070, "Explain Infrastructure as Code and compare Terraform vs Pulumi",
        "THOUGHT: G:IaC comparison | DevOps tools\n"
        "ANSWER: **Infrastructure as Code (IaC)** manages cloud resources (servers, databases, networks) through code files instead of manual console clicks. Changes are version-controlled, reviewable, and reproducible.\n\n"
        "**Terraform** (HashiCorp):\n"
        "- Uses HCL (HashiCorp Configuration Language) — a declarative DSL\n"
        "- State file tracks what's deployed (critical — must be stored securely)\n"
        "- Massive provider ecosystem (AWS, GCP, Azure, Cloudflare, everything)\n"
        "- Plan → Apply workflow shows exactly what will change before executing\n"
        "- Weakness: HCL is not a real programming language — loops, conditionals, and dynamic logic are clunky\n\n"
        "**Pulumi**:\n"
        "- Uses real programming languages (Python, TypeScript, Go, C#)\n"
        "- Full language features: loops, functions, classes, unit testing\n"
        "- Same plan/apply workflow as Terraform\n"
        "- Smaller community and fewer examples than Terraform\n"
        "- Can import existing Terraform modules\n\n"
        "**Choose Terraform if**: Your team is ops-focused, you want maximum community support and examples, or you prefer declarative config.\n\n"
        "**Choose Pulumi if**: Your team is developer-focused, you want real language features, or you need complex dynamic infrastructure logic.\n\n"
        "**Either way**: IaC is non-negotiable for any serious deployment. Manual infrastructure = undocumented, unreproducible, and unauditable."),

    # 6071: write-ahead logging
    _tc(6071, "How does write-ahead logging (WAL) prevent data loss in databases?",
        "THOUGHT: G:WAL in databases | data durability mechanism\n"
        "ANSWER: **Write-Ahead Logging (WAL)** ensures durability by writing changes to a log file **before** modifying the actual data pages.\n\n"
        "**The problem**: If the database crashes mid-write (power failure, kernel panic), data pages on disk may be partially written — a corrupted, inconsistent state.\n\n"
        "**How WAL works**:\n"
        "1. **Write**: Transaction changes are first written sequentially to the WAL file (append-only, very fast)\n"
        "2. **Flush**: The WAL entry is fsynced to disk (guaranteed durable)\n"
        "3. **Acknowledge**: Transaction is confirmed to the client (data is safe in WAL even if crash occurs now)\n"
        "4. **Checkpoint**: Periodically, WAL changes are applied to the actual data files (\"dirty pages flushed\")\n\n"
        "**After a crash**:\n"
        "The database replays the WAL from the last checkpoint. Committed transactions are reapplied; uncommitted transactions are rolled back. The data files reach a consistent state.\n\n"
        "**Why append-only is fast**: Sequential disk writes are 100-1000x faster than random writes. Writing to the WAL (sequential) is much cheaper than updating scattered data pages (random).\n\n"
        "**Used by**: PostgreSQL (pg_wal), SQLite (WAL mode), MySQL/InnoDB (redo log), etcd, LevelDB, RocksDB. It's the universal foundation for database durability."),

    # 6072: idempotency
    _tc(6072, "What is idempotency and why is it critical for APIs?",
        "THOUGHT: G:idempotency in APIs | distributed systems concept\n"
        "ANSWER: An operation is **idempotent** if performing it multiple times has the same effect as performing it once. `DELETE /users/42` is idempotent — deleting the same user twice leaves the system in the same state (user gone). `POST /orders` is NOT idempotent — sending it twice creates two orders.\n\n"
        "**Why it's critical**:\n"
        "In distributed systems, failures are common: network timeouts, client retries, message queue redelivery. If a payment API isn't idempotent:\n"
        "- Client sends `POST /charge` → network timeout\n"
        "- Client retries `POST /charge` → customer charged twice\n\n"
        "**How to implement**:\n"
        "1. **Idempotency keys**: Client sends a unique ID with each request (`Idempotency-Key: abc123`). Server stores the key and returns the cached response on retry.\n"
        "2. **Natural idempotency**: Use `PUT /orders/123` (replace entire resource) instead of `POST /orders` (create new). PUT is naturally idempotent.\n"
        "3. **Database constraints**: Use `INSERT ... ON CONFLICT DO NOTHING` or `UPSERT` to prevent duplicates.\n"
        "4. **State machines**: Only allow valid transitions. If an order is already \"shipped\", ignore duplicate \"ship\" requests.\n\n"
        "**HTTP methods by idempotency**:\n"
        "- Idempotent: GET, PUT, DELETE, HEAD, OPTIONS\n"
        "- NOT idempotent: POST, PATCH (sometimes)\n\n"
        "**Rule**: Every state-changing API that can be retried must be idempotent. This is especially critical for payments, order processing, and messaging systems."),

    # 6073: process isolation and sandboxing
    _tc(6073, "How do modern browsers isolate tabs from each other?",
        "THOUGHT: G:browser process isolation | security architecture\n"
        "ANSWER: Modern browsers (Chrome, Edge, Firefox) use **multi-process architecture** where each tab runs in a separate OS process:\n\n"
        "**Chrome's architecture**:\n"
        "- **Browser process**: UI, navigation, network requests, storage\n"
        "- **Renderer processes**: One per tab (or per site in \"site isolation\" mode). Parses HTML, runs JavaScript, paints pixels.\n"
        "- **GPU process**: Handles all GPU operations across tabs\n"
        "- **Utility processes**: Extensions, plugins, service workers\n\n"
        "**Site Isolation** (Chrome's strongest defense):\n"
        "Each site (`example.com`) gets its own renderer process. Even iframes from different origins run in separate processes. This means:\n"
        "- A Spectre/Meltdown attack in one tab can't read another site's memory\n"
        "- A crash in one tab doesn't affect others\n"
        "- A compromised renderer can't access another site's data\n\n"
        "**Sandbox layers**:\n"
        "1. **OS process isolation**: Each renderer has its own address space\n"
        "2. **Reduced privileges**: Renderer processes can't access the filesystem, network, or other processes directly — they must ask the browser process\n"
        "3. **Seccomp-BPF** (Linux) / **Win32k lockdown** (Windows): Limits which system calls the renderer can make\n"
        "4. **Same-Origin Policy**: JavaScript in one origin can't access DOM/cookies of another origin\n\n"
        "**Cost**: Memory usage. Each process has overhead (~30-80 MB per tab). This is why Chrome uses more RAM than older single-process browsers — it's a deliberate security/memory trade-off."),

    # 6074: data serialization formats
    _tc(6074, "Compare JSON, Protocol Buffers, and MessagePack for API serialization",
        "THOUGHT: G:serialization format comparison | data interchange\n"
        "ANSWER: **JSON** (text-based):\n"
        "- Human-readable, universally supported, schema-less\n"
        "- Size: Verbose (field names repeated, no compression)\n"
        "- Speed: Moderate — parsing text is slower than binary\n"
        "- Use: REST APIs, configuration files, logging, browser communication\n"
        "- Limitations: No native date, binary, or integer distinction (all numbers are floats)\n\n"
        "**Protocol Buffers** (binary, Google):\n"
        "- Binary format with strict schema (.proto files)\n"
        "- Size: 3-10x smaller than JSON (field tags instead of names, varint encoding)\n"
        "- Speed: 5-100x faster serialization/deserialization than JSON\n"
        "- Use: gRPC APIs, inter-service communication, ML model formats\n"
        "- Limitations: Not human-readable, requires code generation, schema evolution rules are strict\n\n"
        "**MessagePack** (binary, schema-less):\n"
        "- Binary JSON — same data model, binary encoding\n"
        "- Size: 30-50% smaller than JSON\n"
        "- Speed: 2-5x faster than JSON\n"
        "- Use: Caching (Redis), real-time communication, embedded systems\n"
        "- Limitations: Less tooling support than JSON or Protobuf\n\n"
        "**Decision**: External APIs → JSON (universal). High-performance internal services → Protobuf with gRPC. Need binary JSON without schema overhead → MessagePack. The choice depends on whether you prioritize human readability, performance, or ecosystem support."),

    # 6075: concurrency models
    _tc(6075, "Compare threads, processes, and async/await for concurrency in Python",
        "THOUGHT: G:Python concurrency models | performance patterns\n"
        "ANSWER: Python offers three concurrency models, each suited to different workloads:\n\n"
        "**Threading** (`threading`):\n"
        "- Multiple threads share memory within one process\n"
        "- **GIL limitation**: Only one thread executes Python bytecode at a time\n"
        "- Good for: **I/O-bound** tasks (HTTP requests, file I/O, database queries)\n"
        "- Bad for: CPU-bound computation (GIL prevents parallel execution)\n"
        "- Memory: Light (~8MB stack per thread)\n\n"
        "**Multiprocessing** (`multiprocessing`):\n"
        "- Multiple processes, each with its own Python interpreter and GIL\n"
        "- True parallelism on multiple CPU cores\n"
        "- Good for: **CPU-bound** tasks (data processing, image manipulation, ML inference)\n"
        "- Bad for: Tasks requiring shared state (IPC is expensive)\n"
        "- Memory: Heavy (~50-100MB per process, copies of the interpreter)\n\n"
        "**Async/Await** (`asyncio`):\n"
        "- Single thread, cooperative multitasking using coroutines\n"
        "- Event loop switches between tasks at `await` points\n"
        "- Good for: **High-concurrency I/O** (10,000+ simultaneous connections)\n"
        "- Bad for: CPU-bound work (blocks the event loop)\n"
        "- Memory: Very light (~1KB per coroutine)\n\n"
        "**Decision matrix**:\n"
        "| Workload | Best choice |\n"
        "|----------|-------------|\n"
        "| 100 HTTP requests | `asyncio` with `httpx` |\n"
        "| Image processing batch | `multiprocessing.Pool` |\n"
        "| Web scraping 10K pages | `asyncio` + `aiohttp` |\n"
        "| ML model training | `multiprocessing` or GPU |\n"
        "| Web server | `asyncio` (FastAPI/uvicorn) |"),

    # 6076: rate limiting algorithms
    _tc(6076, "Explain different rate limiting algorithms for APIs",
        "THOUGHT: G:rate limiting algorithms | API protection\n"
        "ANSWER: **1. Fixed Window Counter**:\n"
        "Count requests in fixed time windows (e.g., 100 requests per minute). At minute boundaries, counter resets. Simple but has a burst problem: 100 requests at 0:59 + 100 at 1:00 = 200 requests in 2 seconds.\n\n"
        "**2. Sliding Window Log**:\n"
        "Store timestamp of every request. Count requests in the last N seconds. Perfectly accurate but memory-intensive (stores every timestamp).\n\n"
        "**3. Sliding Window Counter** (recommended):\n"
        "Combines fixed windows with weighted averaging. If the current minute is 30% elapsed and the previous minute had 80 requests (limit: 100), remaining budget = 100 - (80 × 0.7) = 44 requests. Good balance of accuracy and efficiency.\n\n"
        "**4. Token Bucket**:\n"
        "A bucket holds tokens; tokens are added at a fixed rate. Each request consumes one token. When the bucket is empty, requests are rejected. Allows controlled bursts (bucket can accumulate tokens during quiet periods). Used by AWS, Stripe.\n\n"
        "**5. Leaky Bucket**:\n"
        "Requests enter a queue (bucket) and are processed at a constant rate. Excess requests overflow (rejected). Smooths traffic to a fixed output rate. Used when downstream services need steady traffic.\n\n"
        "**Implementation tips**:\n"
        "- Use Redis for distributed rate limiting (`INCR` + `EXPIRE` for fixed window, sorted sets for sliding window)\n"
        "- Return `429 Too Many Requests` with `Retry-After` header\n"
        "- Rate limit by API key, not IP (IPs are shared behind NATs)\n"
        "- Use different limits per endpoint (login = strict, read = generous)"),

    # 6077: CAP alternatives (PACELC)
    _tc(6077, "What is the PACELC theorem and how does it extend CAP?",
        "THOUGHT: G:PACELC theorem | advanced distributed systems\n"
        "ANSWER: **PACELC** extends CAP by addressing what happens when there is **no partition** — a gap CAP ignores.\n\n"
        "**The theorem**: If there is a **P**artition, choose between **A**vailability and **C**onsistency (same as CAP). **E**lse (normal operation), choose between **L**atency and **C**onsistency.\n\n"
        "**Why this matters**: CAP only describes behavior during network failures — which are rare. Most of the time, the system is running normally. The real design decision is: during normal operation, do you optimize for low latency or strong consistency?\n\n"
        "**Examples**:\n"
        "- **DynamoDB** — PA/EL: During partition, prioritize availability. During normal operation, prioritize latency (eventual consistency by default). Can opt into consistency per-request.\n"
        "- **MongoDB** — PA/EC: During partition, prioritize availability (can read from secondaries). During normal operation, prioritize consistency (reads from primary by default).\n"
        "- **Spanner** (Google) — PC/EC: Always prioritize consistency, even at the cost of availability during partitions and latency during normal operation. Uses synchronized clocks (TrueTime) to achieve external consistency.\n"
        "- **Cassandra** — PA/EL: Eventual consistency everywhere, designed for maximum throughput and availability.\n\n"
        "**Practical impact**: When evaluating databases, ask not just \"what happens during a network partition?\" but also \"what's the latency/consistency trade-off during normal operation?\" — because that's what affects your users 99.99% of the time."),

    # 6078: memory-mapped files
    _tc(6078, "What are memory-mapped files and when should I use them?",
        "THOUGHT: G:memory-mapped files | systems programming technique\n"
        "ANSWER: **Memory-mapped files** (mmap) map a file's contents directly into a process's virtual address space. Instead of `read()` and `write()` system calls, you access file data through memory pointers.\n\n"
        "**How it works**:\n"
        "```python\nimport mmap\nwith open('large_file.bin', 'r+b') as f:\n    mm = mmap.mmap(f.fileno(), 0)  # map entire file\n    data = mm[1000:2000]  # read bytes 1000-2000 like an array\n    mm[500] = 65  # write byte directly\n```\n\n"
        "The OS handles paging — only the accessed portions are loaded into RAM. No explicit read/write calls needed.\n\n"
        "**Advantages**:\n"
        "- **Performance**: Eliminates copy overhead. Traditional I/O copies data: disk → kernel buffer → user buffer. mmap maps directly: disk → user address space.\n"
        "- **Large file handling**: A 100GB file can be mapped even with 16GB RAM — the OS pages in/out as needed.\n"
        "- **Shared memory**: Multiple processes can mmap the same file for efficient IPC.\n"
        "- **Random access**: Jump to any offset instantly, no seeking.\n\n"
        "**When to use**: Database engines (SQLite, LMDB), search indexes (Lucene), processing files larger than RAM, shared memory between processes.\n\n"
        "**When NOT to use**: Sequential processing of small files (regular I/O is simpler), network filesystems (latency defeats the purpose), when you need precise control over I/O timing (mmap delegates to the OS page cache)."),

    # 6079: chaos engineering
    _tc(6079, "What is chaos engineering and how do I get started?",
        "THOUGHT: G:chaos engineering introduction | reliability engineering\n"
        "ANSWER: **Chaos engineering** is the practice of deliberately injecting failures into production systems to verify that they handle failures gracefully. Netflix pioneered it with Chaos Monkey (randomly kills production instances).\n\n"
        "**The philosophy**: If your system is supposed to survive a database failure, **prove it** by killing the database. Hope is not a reliability strategy.\n\n"
        "**Getting started** (progressive approach):\n\n"
        "**Level 1 — Game Days** (manual):\n"
        "Schedule a team exercise: \"What happens if we lose the Redis cache?\" Manually stop Redis in staging, observe behavior, document gaps.\n\n"
        "**Level 2 — Automated experiments** (staging):\n"
        "- Define steady state: \"API latency < 200ms, error rate < 0.1%\"\n"
        "- Inject failure: Kill a service instance, add 500ms network latency, fill a disk\n"
        "- Observe: Did the system maintain steady state?\n"
        "- Tools: Chaos Monkey, Gremlin, Litmus Chaos, Chaos Toolkit\n\n"
        "**Level 3 — Production chaos** (advanced):\n"
        "- Run experiments in production during business hours with small blast radius\n"
        "- Requires: excellent observability, automated rollback, team confidence\n"
        "- Netflix, Google, Amazon do this daily\n\n"
        "**Common experiments**:\n"
        "- Kill random instances → tests auto-scaling and load balancing\n"
        "- Add network latency → tests timeouts and circuit breakers\n"
        "- Fail DNS → tests fallback mechanisms\n"
        "- Fill disk → tests alerting and log rotation\n"
        "- Clock skew → tests time-dependent logic\n\n"
        "**Prerequisites**: You need monitoring and alerting before chaos. Injecting failures without observability is just causing outages."),
]

"""Round 5 — Complex Reasoning SFT Examples (Batch 03).

Nums 6040-6059 (20 examples).
Focus: ML/AI concepts, security, networking, performance optimization.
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

    # 6040: batch normalization
    _tc(6040, "What does batch normalization do and why does it help training?",
        "THOUGHT: G:batch normalization explained | neural network training technique\n"
        "ANSWER: **Batch normalization** normalizes each layer's inputs by subtracting the batch mean and dividing by the batch standard deviation, then applies learned scale (γ) and shift (β) parameters.\n\n"
        "**Why it helps**:\n"
        "1. **Internal covariate shift**: Without BatchNorm, the distribution of each layer's inputs shifts as the previous layer's weights update, forcing later layers to constantly readjust. BatchNorm stabilizes these distributions.\n"
        "2. **Higher learning rates**: Stable gradients mean you can use larger learning rates without divergence, dramatically speeding up convergence.\n"
        "3. **Regularization**: The noise from batch statistics (each mini-batch has slightly different mean/variance) acts as a mild regularizer, reducing overfitting.\n"
        "4. **Gradient flow**: By keeping activations in a well-behaved range, BatchNorm reduces vanishing/exploding gradient problems.\n\n"
        "**Placement**: Typically after the linear transformation and before the activation function: `Linear → BatchNorm → ReLU`. During inference, running averages of mean/variance replace batch statistics for deterministic output.\n\n"
        "**Alternatives**: Layer Normalization (preferred for transformers and RNNs since it doesn't depend on batch size), Group Normalization (works with small batches), RMSNorm (simpler, used in LLaMA)."),

    # 6041: TCP handshake
    _tc(6041, "Walk me through the TCP three-way handshake",
        "THOUGHT: G:TCP three-way handshake | networking fundamentals\n"
        "ANSWER: The TCP three-way handshake establishes a reliable connection before data transfer:\n\n"
        "**Step 1 — SYN** (Client → Server):\nClient sends a segment with the SYN flag set and an initial sequence number (ISN), say `seq=1000`. This says: \"I want to connect, and I'll start counting my bytes from 1000.\"\n\n"
        "**Step 2 — SYN-ACK** (Server → Client):\nServer responds with both SYN and ACK flags set. It acknowledges the client's ISN (`ack=1001`, meaning \"I received up to 1000, send me 1001 next\") and provides its own ISN (`seq=5000`). This says: \"Connection accepted, and I'll start counting from 5000.\"\n\n"
        "**Step 3 — ACK** (Client → Server):\nClient sends ACK (`ack=5001`), confirming receipt of the server's ISN. The connection is now **ESTABLISHED** on both sides.\n\n"
        "**Why three steps?** Both sides need to: (1) propose their sequence numbers, and (2) confirm they received the other's sequence number. Two messages can't accomplish both for both parties. The three-way handshake ensures both sides agree on sequence numbers for reliable, ordered delivery.\n\n"
        "**Security note**: SYN flood attacks exploit this by sending millions of SYNs without completing the handshake, exhausting server resources. Mitigations include SYN cookies and rate limiting."),

    # 6042: gradient descent variants
    _tc(6042, "Explain the difference between SGD, Adam, and AdamW optimizers",
        "THOUGHT: G:optimizer comparison SGD vs Adam vs AdamW | ML training\n"
        "ANSWER: **SGD (Stochastic Gradient Descent)**:\n"
        "Updates weights by `w = w - lr * gradient`. Simple and memory-efficient. With momentum (`w = w - lr * gradient + beta * velocity`), it smooths updates and escapes shallow local minima. Often generalizes better than adaptive methods for large-scale vision tasks.\n\n"
        "**Adam (Adaptive Moment Estimation)**:\n"
        "Maintains two moving averages per parameter: first moment (mean of gradients, like momentum) and second moment (mean of squared gradients, like RMSProp). Adapts the learning rate per-parameter — parameters with sparse gradients get larger updates. Great default optimizer, converges faster than SGD, but can generalize slightly worse.\n\n"
        "**AdamW (Adam with Decoupled Weight Decay)**:\n"
        "Adam's original weight decay implementation was incorrect — it applied L2 regularization inside the adaptive learning rate, weakening its effect for parameters with large gradients. AdamW decouples weight decay from the gradient update, applying it directly to weights. This is the standard for transformer training (GPT, BERT, LLaMA).\n\n"
        "**When to use which**:\n"
        "- **SGD + momentum**: Vision models (ResNet, EfficientNet), when you can afford longer training for better generalization\n"
        "- **Adam**: Quick experiments, GANs, reinforcement learning\n"
        "- **AdamW**: Transformers, NLP, any model where you'd use Adam (it's strictly better)"),

    # 6043: SQL query optimization
    _tc(6043, "How do I optimize a slow SQL query?",
        "THOUGHT: G:SQL query optimization strategies | database performance\n"
        "ANSWER: **Step 1 — Analyze the execution plan**: Run `EXPLAIN ANALYZE` (PostgreSQL) or `EXPLAIN` (MySQL) to see how the database executes your query. Look for sequential scans on large tables, nested loops on unindexed joins, and sort operations.\n\n"
        "**Step 2 — Add targeted indexes**:\n"
        "- Index columns in `WHERE`, `JOIN`, and `ORDER BY` clauses\n"
        "- Composite indexes for multi-column filters: `CREATE INDEX idx ON orders(customer_id, created_at)`\n"
        "- Don't over-index — each index slows down writes\n\n"
        "**Step 3 — Rewrite the query**:\n"
        "- Replace `SELECT *` with specific columns — reduces I/O\n"
        "- Use `EXISTS` instead of `IN` for subqueries — can be orders of magnitude faster\n"
        "- Avoid functions on indexed columns: `WHERE YEAR(created_at) = 2025` can't use an index; use `WHERE created_at >= '2025-01-01' AND created_at < '2026-01-01'`\n"
        "- Use `LIMIT` early to reduce working set\n\n"
        "**Step 4 — Structural changes**:\n"
        "- Denormalize hot paths (materialized views, summary tables)\n"
        "- Partition large tables by date or region\n"
        "- Use connection pooling to avoid connection overhead\n\n"
        "**Common killers**: N+1 queries (fetch list, then loop to fetch details — use JOIN instead), missing indexes on foreign keys, and SELECT DISTINCT on large result sets."),

    # 6044: containerization concepts
    _tc(6044, "How do containers achieve isolation without a hypervisor?",
        "THOUGHT: G:container isolation mechanisms | OS-level virtualization\n"
        "ANSWER: Containers use **Linux kernel features** for isolation, not hardware virtualization:\n\n"
        "**1. Namespaces** (what a process can see):\n"
        "- **PID namespace**: Container sees its own PID 1, isolated from host processes\n"
        "- **Network namespace**: Own IP address, routing table, port space\n"
        "- **Mount namespace**: Own filesystem view (the container image)\n"
        "- **User namespace**: UID 0 inside the container maps to an unprivileged user on the host\n"
        "- **IPC/UTS namespaces**: Isolated shared memory and hostname\n\n"
        "**2. cgroups** (what a process can use):\n"
        "- Limit CPU time, memory, disk I/O, network bandwidth per container\n"
        "- Prevent one container from starving others\n"
        "- Enable resource accounting and monitoring\n\n"
        "**3. Union filesystems** (efficient storage):\n"
        "- Layers are stacked read-only; writes go to a thin writable layer on top\n"
        "- Multiple containers sharing the same base image don't duplicate storage\n\n"
        "**Key difference from VMs**: Containers share the host kernel. A VM runs its own kernel on emulated hardware. This makes containers faster to start (milliseconds vs seconds) and lighter (MBs vs GBs), but provides weaker isolation — a kernel exploit in a container could affect the host. For untrusted workloads, use gVisor or Kata Containers for additional isolation."),

    # 6045: CAP theorem deep dive
    _tc(6045, "Give me a practical example of the CAP theorem trade-off",
        "THOUGHT: G:CAP theorem practical example | distributed systems\n"
        "ANSWER: **CAP theorem**: A distributed system can provide at most two of three guarantees: **Consistency** (all nodes see the same data), **Availability** (every request gets a response), and **Partition tolerance** (system works despite network splits).\n\n"
        "Since network partitions are unavoidable in practice, you really choose between **CP** and **AP**:\n\n"
        "**CP Example — Banking (ZooKeeper, HBase)**:\n"
        "You have $100 in your account, replicated across two data centers. A network partition occurs between them.\n"
        "- CP choice: Both data centers refuse withdrawals until they can verify the balance is consistent → **Available: NO, Consistent: YES**\n"
        "- Why: Allowing both sides to process withdrawals independently could lead to overdrawing (spending $100 from each side = $200 spent on a $100 balance)\n\n"
        "**AP Example — Social Media Feed (Cassandra, DynamoDB)**:\n"
        "Your Instagram feed is replicated globally. A partition occurs between US and EU data centers.\n"
        "- AP choice: Both continue serving feeds, even if EU users don't see the latest US posts for a few minutes → **Available: YES, Consistent: NO**\n"
        "- Why: Showing a slightly stale feed is infinitely better than showing a loading spinner for minutes\n\n"
        "**The real lesson**: CAP isn't binary — it's a spectrum. DynamoDB lets you choose per-request: eventual reads (AP) or strongly consistent reads (CP). Design each feature based on its tolerance for staleness."),

    # 6046: cross-site scripting
    _tc(6046, "How do XSS attacks work and how do I prevent them?",
        "THOUGHT: G:XSS attacks and prevention | web security\n"
        "ANSWER: **Cross-Site Scripting (XSS)** injects malicious JavaScript into web pages viewed by other users.\n\n"
        "**Types**:\n"
        "1. **Stored XSS**: Attacker saves a script in the database (e.g., a forum comment: `<script>document.cookie</script>`). Every user who views that page executes the script.\n"
        "2. **Reflected XSS**: Malicious script is in the URL: `site.com/search?q=<script>steal()</script>`. The server includes the parameter in the response without sanitization.\n"
        "3. **DOM-based XSS**: Client-side JavaScript reads from `window.location` or `document.referrer` and writes it to the page unsafely.\n\n"
        "**Impact**: Session hijacking (steal cookies), keylogging, phishing overlays, cryptocurrency mining, defacement.\n\n"
        "**Prevention**:\n"
        "1. **Output encoding**: HTML-encode all user data before rendering: `<` becomes `&lt;`, `\"` becomes `&quot;`. Framework-specific: React auto-escapes by default, Django's `{{ var }}` auto-escapes.\n"
        "2. **Content Security Policy (CSP)**: HTTP header that blocks inline scripts and restricts script sources: `Content-Security-Policy: script-src 'self'`\n"
        "3. **HttpOnly cookies**: Prevents JavaScript from reading session cookies even if XSS succeeds\n"
        "4. **Input validation**: Reject or sanitize HTML tags in user input (use allowlists, not blocklists)\n"
        "5. **Sanitization libraries**: DOMPurify for client-side, Bleach for Python server-side\n\n"
        "**Rule**: Never trust user input. Encode on output, validate on input, and deploy CSP as defense-in-depth."),

    # 6047: database connection pooling
    _tc(6047, "Why should I use database connection pooling?",
        "THOUGHT: G:connection pooling rationale | database performance\n"
        "ANSWER: Creating a database connection is **expensive**: TCP handshake, TLS negotiation, authentication, session setup — typically 50-200ms. Without pooling, each web request creates and destroys a connection.\n\n"
        "**Connection pooling** maintains a set of pre-established connections that requests borrow and return:\n\n"
        "**Without pooling** (100 concurrent requests):\n"
        "- 100 TCP connections opened simultaneously\n"
        "- 100 × 100ms setup = significant latency\n"
        "- Database may hit `max_connections` limit and reject new ones\n"
        "- Each connection consumes ~5-10MB of database server memory\n\n"
        "**With pooling** (pool size: 20):\n"
        "- 20 connections shared across all requests\n"
        "- Requests wait briefly if all connections are busy (queue, not fail)\n"
        "- Setup cost paid once at startup, amortized forever\n"
        "- Database memory: 20 × 10MB = 200MB vs 100 × 10MB = 1GB\n\n"
        "**Implementation**: SQLAlchemy uses `create_engine(pool_size=20, max_overflow=10)`. For async: `asyncpg.create_pool(min_size=5, max_size=20)`. PgBouncer is a standalone pooler for PostgreSQL that sits between your app and the database.\n\n"
        "**Pool sizing rule**: Start with `pool_size = (2 × CPU cores) + number_of_disks`. Monitor connection wait times and adjust. More connections ≠ more throughput — contention on locks and I/O becomes the bottleneck."),

    # 6048: attention mechanisms
    _tc(6048, "What's the difference between self-attention, cross-attention, and multi-head attention?",
        "THOUGHT: G:attention mechanism variants | transformer architecture\n"
        "ANSWER: **Self-Attention** (intra-attention):\n"
        "Each token attends to all other tokens in the **same sequence**. In the sentence \"The cat sat on the mat\", \"sat\" can attend to \"cat\" (who sat?) and \"mat\" (where?). Query, Key, and Value all come from the same input. Used in both encoder and decoder.\n\n"
        "**Cross-Attention** (encoder-decoder attention):\n"
        "Tokens in one sequence attend to tokens in a **different sequence**. In translation, a French decoder token attends to English encoder tokens to decide which source words are relevant. Query comes from the decoder; Key and Value come from the encoder. Used in encoder-decoder models (T5, BART) and vision-language models.\n\n"
        "**Multi-Head Attention**:\n"
        "Not a different type — it's running self-attention or cross-attention **multiple times in parallel** with different learned projections. Each \"head\" learns to attend to different aspects:\n"
        "- Head 1 might learn syntactic relationships (subject-verb)\n"
        "- Head 2 might learn positional proximity\n"
        "- Head 3 might learn semantic similarity\n\n"
        "The outputs are concatenated and linearly projected: `MultiHead(Q,K,V) = Concat(head_1, ..., head_h) × W_O`\n\n"
        "**Efficiency variants**: Grouped Query Attention (GQA, used in Llama 2+) shares Key-Value heads across multiple Query heads, reducing KV cache memory by 4-8x with minimal quality loss. Multi-Query Attention (MQA) takes this further with a single KV head."),

    # 6049: DNS security
    _tc(6049, "What are DNS security threats and how to mitigate them?",
        "THOUGHT: G:DNS security threats and mitigations | network security\n"
        "ANSWER: **DNS Spoofing/Cache Poisoning**: Attacker injects fake DNS records into a resolver's cache, redirecting users to malicious IPs. Mitigation: **DNSSEC** (digitally signs DNS records, allowing resolvers to verify authenticity).\n\n"
        "**DNS Tunneling**: Encodes data in DNS queries to exfiltrate information through firewalls (since DNS traffic is rarely blocked). Mitigation: Monitor for unusually long DNS queries, high query volume, or queries to suspicious domains.\n\n"
        "**DDoS via DNS Amplification**: Attacker sends small DNS queries with a spoofed source IP. The DNS server responds with much larger replies to the victim. Amplification factor: 28-54x. Mitigation: Disable open resolvers, implement response rate limiting.\n\n"
        "**Domain Hijacking**: Attacker gains control of domain registration (social engineering the registrar, compromised email). Mitigation: Registrar lock, 2FA on domain accounts, DNSSEC.\n\n"
        "**Practical defenses**:\n"
        "1. Use DNS-over-HTTPS (DoH) or DNS-over-TLS (DoT) to encrypt queries\n"
        "2. Run a local recursive resolver (Unbound) to avoid relying on third-party DNS\n"
        "3. Deploy DNSSEC for your domains\n"
        "4. Monitor DNS logs for anomalies (spikes, new domains, TXT record abuse)\n"
        "5. Use Pi-hole or NextDNS for DNS-level ad/malware blocking"),

    # 6050: memory alignment and padding
    _tc(6050, "Why do compilers add padding to structs?",
        "THOUGHT: G:struct padding and memory alignment | systems programming\n"
        "ANSWER: CPUs access memory most efficiently when data is **aligned** to its natural boundary — a 4-byte `int` should start at an address divisible by 4, an 8-byte `double` at an address divisible by 8.\n\n"
        "**Why alignment matters**: On most architectures, misaligned access either:\n"
        "- Requires two memory reads instead of one (the data spans a cache line boundary)\n"
        "- Triggers a hardware exception (ARM, some RISC-V)\n"
        "- Silently works but at 2-10x slower speed (x86 handles it in hardware)\n\n"
        "**Example** (64-bit system):\n"
        "```\nstruct Bad {     // 24 bytes with padding\n  char a;       // 1 byte + 7 bytes padding\n  double b;     // 8 bytes (must align to 8)\n  char c;       // 1 byte + 7 bytes padding\n};\n\nstruct Good {    // 16 bytes — no wasted space\n  double b;     // 8 bytes\n  char a;       // 1 byte\n  char c;       // 1 byte + 6 bytes padding\n};\n```\n\n"
        "**Rules**:\n"
        "1. Each member is aligned to its size (or the struct's largest member, whichever is smaller)\n"
        "2. The struct's total size is padded to a multiple of its largest member's alignment\n"
        "3. Order members from largest to smallest to minimize padding\n\n"
        "In Rust: `#[repr(C)]` preserves layout for FFI; without it, the compiler reorders fields for optimal packing. In Python: `struct.pack` handles alignment with format specifiers."),

    # 6051: tokenization in LLMs
    _tc(6051, "How does tokenization work in large language models?",
        "THOUGHT: G:LLM tokenization | NLP preprocessing\n"
        "ANSWER: Tokenization converts text into numeric tokens that the model processes. Modern LLMs use **subword tokenization** — a middle ground between character-level (too granular) and word-level (vocabulary too large).\n\n"
        "**BPE (Byte Pair Encoding)** — used by GPT, LLaMA:\n"
        "1. Start with individual bytes/characters as the vocabulary\n"
        "2. Find the most frequent pair of adjacent tokens in the training corpus\n"
        "3. Merge them into a new token and add to vocabulary\n"
        "4. Repeat until vocabulary reaches target size (32K-128K tokens)\n\n"
        "Result: Common words like \"the\" become single tokens. Rare words like \"tokenization\" split into \"token\" + \"ization\". Unknown words decompose into known subwords — no OOV (out-of-vocabulary) problem.\n\n"
        "**Why it matters for performance**:\n"
        "- Fewer tokens = faster inference (each token requires a full forward pass)\n"
        "- Context window is measured in tokens, not characters — efficient tokenization fits more text\n"
        "- \"Hello\" might be 1 token, but \"こんにちは\" might be 3-5 tokens — non-English languages are less efficient\n\n"
        "**SentencePiece** (used by T5, Qwen): Language-agnostic, works directly on raw text without pre-tokenization rules. Treats the input as a sequence of Unicode characters.\n\n"
        "**Special tokens**: `<|im_start|>`, `<|endoftext|>`, `[PAD]` — control tokens that structure the input for chat formatting, padding, and sequence boundaries."),

    # 6052: WebSockets internals
    _tc(6052, "How do WebSockets work under the hood?",
        "THOUGHT: G:WebSocket protocol internals | real-time communication\n"
        "ANSWER: **Handshake** (HTTP → WebSocket upgrade):\n"
        "The client sends a normal HTTP request with special headers:\n"
        "```\nGET /chat HTTP/1.1\nUpgrade: websocket\nConnection: Upgrade\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\nSec-WebSocket-Version: 13\n```\n\n"
        "The server responds with `101 Switching Protocols` and the connection upgrades from HTTP to a persistent, bidirectional WebSocket connection.\n\n"
        "**Frame structure**: Data is sent in frames, not raw TCP streams:\n"
        "- **Opcode**: text (0x1), binary (0x2), close (0x8), ping (0x9), pong (0xA)\n"
        "- **Masking**: Client-to-server frames must be masked (XOR with a random key) to prevent cache poisoning attacks on proxies\n"
        "- **Payload length**: 7 bits for small frames, extended for larger payloads\n\n"
        "**Key properties**:\n"
        "- **Full-duplex**: Both sides send simultaneously without waiting\n"
        "- **Low overhead**: After handshake, frame headers are 2-14 bytes (vs HTTP's hundreds of bytes per request)\n"
        "- **Persistent**: One TCP connection for the entire session\n"
        "- **Heartbeats**: Ping/pong frames keep the connection alive through proxies and NATs\n\n"
        "**When to use**: Chat applications, live dashboards, multiplayer games, collaborative editing, stock tickers — anywhere you need server-pushed updates with low latency. For infrequent updates, Server-Sent Events (SSE) is simpler and sufficient."),

    # 6053: SOLID principles
    _tc(6053, "Explain the SOLID principles with examples",
        "THOUGHT: G:SOLID principles explained | software design\n"
        "ANSWER: **S — Single Responsibility**: A class should have one reason to change. A `UserService` that handles authentication AND email sending has two reasons to change. Split into `AuthService` and `EmailService`.\n\n"
        "**O — Open/Closed**: Open for extension, closed for modification. Instead of adding `if shape == 'circle'` branches to a `calculate_area()` function, define a `Shape` base class with an `area()` method and let each shape implement it. Adding a new shape doesn't modify existing code.\n\n"
        "**L — Liskov Substitution**: Subclasses must be usable wherever the parent class is expected. A `Square` that inherits from `Rectangle` but breaks when you set width and height independently violates LSP. If `resize(rect)` assumes width and height are independent, a Square will misbehave.\n\n"
        "**I — Interface Segregation**: Don't force classes to implement interfaces they don't use. A `Printer` interface with `print()`, `scan()`, and `fax()` forces a basic printer to implement `scan()` and `fax()` as no-ops. Split into `Printable`, `Scannable`, `Faxable`.\n\n"
        "**D — Dependency Inversion**: High-level modules shouldn't depend on low-level modules; both should depend on abstractions. Instead of `OrderService` directly importing `MySQLDatabase`, it should depend on a `Database` interface. Swap MySQL for PostgreSQL without touching OrderService.\n\n"
        "**Pragmatic note**: SOLID is a guideline, not a law. Over-applying it leads to over-engineering (20 interfaces for a CRUD app). Apply it when you feel the pain of rigid, hard-to-test code — not preemptively."),

    # 6054: floating point precision
    _tc(6054, "Why does 0.1 + 0.2 not equal 0.3 in most programming languages?",
        "THOUGHT: G:floating point precision | computer science fundamentals\n"
        "ANSWER: Computers represent decimal numbers in **binary (base-2)**, and just as 1/3 = 0.333... is infinite in base-10, the value 0.1 = 0.0001100110011... is infinite in base-2. Since floating-point numbers have finite bits (64 bits in a `double`), the value is truncated.\n\n"
        "**What actually happens**:\n"
        "- `0.1` is stored as `0.1000000000000000055511151231257827021181583404541015625`\n"
        "- `0.2` is stored as `0.2000000000000000111022302462515654042363166809082031250`\n"
        "- Their sum: `0.30000000000000004` (the accumulated error becomes visible)\n\n"
        "**IEEE 754**: The standard defines how floats are stored: 1 sign bit, 11 exponent bits, 52 mantissa bits (for double). This gives ~15-17 significant decimal digits of precision.\n\n"
        "**Solutions**:\n"
        "- **Comparison**: Never use `==` for floats. Use `abs(a - b) < epsilon` or `math.isclose(a, b)`\n"
        "- **Financial math**: Use `decimal.Decimal` (Python) or integer cents (store $1.50 as 150 cents)\n"
        "- **Scientific computing**: Be aware of error accumulation; use compensated summation (Kahan) for long sums\n\n"
        "This isn't a bug — it's a fundamental trade-off. Floating-point gives enormous range (10^-308 to 10^308) with fast hardware operations, at the cost of exact decimal representation."),

    # 6055: API versioning strategies
    _tc(6055, "What are the different API versioning strategies and which should I use?",
        "THOUGHT: G:API versioning strategies | API design\n"
        "ANSWER: **URL Path Versioning**: `/api/v1/users`, `/api/v2/users`\n"
        "- Pros: Obvious, easy to route, cacheable, easy to deprecate\n"
        "- Cons: URL changes break bookmarks, forces different endpoints for each version\n"
        "- Used by: GitHub, Stripe, Twitter\n\n"
        "**Query Parameter**: `/api/users?version=2`\n"
        "- Pros: Optional parameter, easy default\n"
        "- Cons: Easy to forget, less visible, caching complications\n"
        "- Used by: Google APIs, Amazon\n\n"
        "**Header-Based**: `Accept: application/vnd.myapi.v2+json` or custom `X-API-Version: 2`\n"
        "- Pros: Clean URLs, flexible content negotiation\n"
        "- Cons: Not visible in browser, harder to test, requires explicit header management\n"
        "- Used by: GitHub (also offers URL versioning)\n\n"
        "**No Versioning (Evolve)**: Add fields freely, never remove or rename. Use feature flags for breaking changes.\n"
        "- Pros: Simplest for clients, no migration needed\n"
        "- Cons: Accumulates cruft, hard to make breaking changes when truly needed\n"
        "- Used by: GraphQL APIs (add fields, deprecate old ones)\n\n"
        "**Recommendation**: **URL path versioning** for REST APIs. It's the most explicit, easiest to implement and test, and works naturally with documentation and API gateways. Save header-based versioning for internal APIs where you control all clients."),

    # 6056: why Rust is memory-safe
    _tc(6056, "How does Rust achieve memory safety without a garbage collector?",
        "THOUGHT: G:Rust memory safety model | ownership system\n"
        "ANSWER: Rust enforces memory safety at **compile time** through three rules:\n\n"
        "**1. Ownership**: Every value has exactly one owner variable. When the owner goes out of scope, the value is dropped (freed). No garbage collector needed — deallocation is deterministic.\n"
        "```rust\nlet s1 = String::from(\"hello\");\nlet s2 = s1;  // s1 is MOVED to s2\n// s1 is no longer valid — compile error if used\n```\n\n"
        "**2. Borrowing**: You can reference a value without owning it. Two rules:\n"
        "- Multiple immutable references (`&T`) allowed simultaneously\n"
        "- Exactly ONE mutable reference (`&mut T`) allowed, and no immutable references during that time\n"
        "This prevents data races at compile time — if you can mutate it, nobody else can read it.\n\n"
        "**3. Lifetimes**: The compiler tracks how long references are valid, ensuring you never use a reference after the data it points to has been freed (dangling pointer). Lifetimes are usually inferred but can be annotated: `fn longest<'a>(x: &'a str, y: &'a str) -> &'a str`.\n\n"
        "**What this prevents** (at compile time, zero runtime cost):\n"
        "- Use-after-free\n"
        "- Double-free\n"
        "- Dangling pointers\n"
        "- Data races\n"
        "- Buffer overflows (via bounds checking)\n\n"
        "**Escape hatch**: `unsafe {}` blocks let you opt out of these checks when needed (FFI, hardware access, performance-critical code), but contain the unsafety to explicitly marked regions."),

    # 6057: distributed transactions
    _tc(6057, "How do you handle transactions across multiple microservices?",
        "THOUGHT: G:distributed transactions in microservices | architecture challenge\n"
        "ANSWER: Traditional ACID transactions don't work across services (each has its own database). Two main patterns:\n\n"
        "**Saga Pattern** (preferred):\n"
        "A saga is a sequence of local transactions, each followed by a compensating transaction for rollback:\n"
        "```\n1. Order Service: Create order (compensate: cancel order)\n2. Payment Service: Charge card (compensate: refund)\n3. Inventory Service: Reserve stock (compensate: release stock)\n4. Shipping Service: Schedule delivery (compensate: cancel shipment)\n```\n\n"
        "If step 3 fails (out of stock), execute compensations in reverse: refund payment, cancel order.\n\n"
        "**Two variants**:\n"
        "- **Choreography**: Each service emits events; the next service reacts. Simple but hard to track the overall flow.\n"
        "- **Orchestration**: A central coordinator directs each step. Easier to understand and debug.\n\n"
        "**Two-Phase Commit (2PC)** (traditional, rarely used in microservices):\n"
        "A coordinator asks all participants to prepare (lock resources), then commits or aborts atomically. Works but is slow, blocking, and a single point of failure.\n\n"
        "**Practical advice**:\n"
        "1. Use sagas with an orchestrator for complex workflows\n"
        "2. Make operations idempotent (safe to retry)\n"
        "3. Use outbox pattern (write event + database change in one local transaction, then publish)\n"
        "4. Accept eventual consistency — design UIs to handle intermediate states (\"Order processing...\")"),

    # 6058: profiling and performance
    _tc(6058, "How do I profile a Python application to find performance bottlenecks?",
        "THOUGHT: G:Python profiling techniques | performance optimization\n"
        "ANSWER: **Level 1 — Quick timing**:\n"
        "`time.perf_counter()` around suspicious code blocks. Fast, no overhead, good for spot checks.\n\n"
        "**Level 2 — cProfile** (function-level):\n"
        "```python\npython -m cProfile -s cumulative my_script.py\n```\n"
        "Shows total time and call count per function. Use `snakeviz` to visualize: `pip install snakeviz && python -m cProfile -o profile.prof my_script.py && snakeviz profile.prof`.\n\n"
        "**Level 3 — line_profiler** (line-level):\n"
        "```python\n@profile\ndef slow_function():\n    ...\n```\n"
        "Run with `kernprof -l -v script.py`. Shows time per line — reveals which line inside a function is the actual bottleneck.\n\n"
        "**Level 4 — py-spy** (sampling profiler, production-safe):\n"
        "```bash\npy-spy record -o profile.svg --pid 12345\n```\n"
        "Attaches to a running process without modifying code. Generates flame graphs. Minimal overhead (<5%).\n\n"
        "**Level 5 — memory_profiler**:\n"
        "`@profile` decorator + `python -m memory_profiler script.py` — shows memory usage per line.\n\n"
        "**Common bottlenecks**:\n"
        "- String concatenation in loops (use `''.join()` or `io.StringIO`)\n"
        "- N+1 database queries (use eager loading/JOINs)\n"
        "- Blocking I/O in async code\n"
        "- Unnecessary copies of large data structures\n"
        "- Using Python loops where NumPy vectorization works"),

    # 6059: consensus algorithms
    _tc(6059, "Explain the Paxos algorithm in simple terms",
        "THOUGHT: G:Paxos consensus algorithm | distributed systems\n"
        "ANSWER: **Paxos** solves the problem of getting multiple servers to agree on a single value, even if some servers crash or messages are lost.\n\n"
        "**Three roles** (a server can play multiple):\n"
        "- **Proposer**: Suggests a value to be agreed upon\n"
        "- **Acceptor**: Votes on proposals\n"
        "- **Learner**: Learns the decided value\n\n"
        "**Phase 1 — Prepare** (\"Can I propose?\"):\n"
        "1. Proposer picks a unique proposal number `n` and sends `Prepare(n)` to a majority of acceptors\n"
        "2. Each acceptor: if `n` is the highest it's seen, it promises to reject any proposal with a lower number and replies with any value it previously accepted\n\n"
        "**Phase 2 — Accept** (\"Here's my value\"):\n"
        "1. If the proposer gets promises from a majority, it sends `Accept(n, value)` — using the value from the highest-numbered previous acceptance (if any), otherwise its own value\n"
        "2. Each acceptor: if it hasn't made a higher promise since, it accepts the proposal\n\n"
        "**Consensus reached**: When a majority of acceptors accept the same proposal. Learners are notified.\n\n"
        "**Why it's hard to understand**: Paxos handles edge cases elegantly but abstractly. Two proposers can compete, causing livelock (each invalidates the other's proposals). Multi-Paxos optimizes this with a stable leader.\n\n"
        "**In practice**: Most systems use Raft instead (equivalent guarantees, much easier to understand and implement). etcd, Consul, and CockroachDB all use Raft."),
]

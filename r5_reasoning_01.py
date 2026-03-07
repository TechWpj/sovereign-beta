"""Round 5 — Complex Reasoning SFT Examples (Batch 01).

Deep explanations, architectural analysis, and abstract thought WITHOUT tool invocation.
The model reasons through complex topics and provides ANSWER directly.

Nums 6000-6019 (20 examples).
"""

from typing import Dict, List

_SYS_REASONING = (
    "You are Sovereign Titan, an AI operating system running on local hardware.\n"
    "You are a knowledgeable assistant capable of deep technical analysis, "
    "architectural reasoning, and thoughtful explanations.\n\n"
    "FORMAT:\n"
    "THOUGHT: [your reasoning process]\n"
    "ANSWER: [your detailed response]\n\n"
    "For questions that require only knowledge and reasoning (no tools), "
    "go directly to THOUGHT then ANSWER."
)


def _r(num: int, user: str, trace: str) -> Dict:
    return {"num": num, "cat": 2, "trace": (
        f"<|im_start|>system\n{_SYS_REASONING}<|im_end|>\n"
        f"<|im_start|>user\n{user}<|im_end|>\n"
        f"<|im_start|>assistant\n{trace}<|im_end|>"
    )}


EXAMPLES: List[Dict] = [

    # 6000: explain transformer architecture
    _r(6000, "Explain how transformer attention works at a low level",
        "THOUGHT: G:explain transformer attention mechanism | deep technical explanation, no tools needed\n"
        "ANSWER: The core of a transformer is **scaled dot-product attention**. Given input tokens, three linear projections create **Query (Q)**, **Key (K)**, and **Value (V)** matrices.\n\n"
        "The attention score is computed as:\n"
        "```\n"
        "Attention(Q, K, V) = softmax(QK^T / sqrt(d_k)) * V\n"
        "```\n\n"
        "Here's the step-by-step:\n"
        "1. **QK^T** computes a similarity score between every pair of tokens — each query asks \"how relevant is each key to me?\"\n"
        "2. **/ sqrt(d_k)** scales the scores to prevent the softmax from saturating into one-hot vectors when dimensions are large.\n"
        "3. **softmax** normalizes the scores into a probability distribution — each token now has an attention weight over all other tokens.\n"
        "4. **Multiply by V** produces a weighted sum of value vectors — each token's output is a blend of information from all positions it attended to.\n\n"
        "**Multi-head attention** runs this process multiple times in parallel with different learned projections (typically 8-32 heads), letting the model attend to different types of relationships simultaneously — one head might track syntax, another tracks semantic similarity, another tracks positional proximity."),

    # 6001: explain LoRA fine-tuning
    _r(6001, "How does LoRA fine-tuning work and why is it efficient?",
        "THOUGHT: G:explain LoRA | technical deep-dive, no tools needed\n"
        "ANSWER: **LoRA (Low-Rank Adaptation)** freezes the pretrained model weights and injects small trainable matrices into specific layers.\n\n"
        "For a weight matrix W (d×d), instead of fine-tuning all d² parameters, LoRA adds a decomposed update: **ΔW = BA**, where B is d×r and A is r×d, with r << d (typically r=8 to 64). This means:\n\n"
        "- **Parameter efficiency**: A 14B model has ~14 billion weights. Full fine-tuning updates all of them. With LoRA at r=32 targeting 7 modules, you train ~50M parameters — less than 0.4% of the model.\n"
        "- **Memory efficiency**: You only store gradients and optimizer states for the LoRA matrices, not the full model. This cuts GPU memory by 60-80%.\n"
        "- **Mergeability**: After training, ΔW = BA can be folded directly into the original W, producing a single model with zero inference overhead.\n\n"
        "The key insight is that the weight updates during fine-tuning have **low intrinsic rank** — the model isn't learning fundamentally new capabilities, it's steering existing knowledge toward specific behaviors. A rank-32 approximation captures this steering signal almost perfectly."),

    # 6002: explain CAP theorem
    _r(6002, "Explain the CAP theorem and its practical implications for database design",
        "THOUGHT: G:CAP theorem explanation | distributed systems theory, no tools needed\n"
        "ANSWER: The **CAP theorem** states that a distributed data store can guarantee at most two of three properties:\n\n"
        "- **Consistency (C)**: Every read receives the most recent write — all nodes see the same data at the same time.\n"
        "- **Availability (A)**: Every request receives a response (not an error), even if some nodes are down.\n"
        "- **Partition tolerance (P)**: The system continues operating despite network partitions (message loss between nodes).\n\n"
        "**Practical reality**: Network partitions *will* happen in any distributed system, so P is non-negotiable. The real choice is between C and A during a partition:\n\n"
        "- **CP systems** (MongoDB, HBase, Redis Cluster): During a partition, reject writes to maintain consistency. Banking systems choose this — you'd rather get an error than process a stale balance.\n"
        "- **AP systems** (Cassandra, DynamoDB, CouchDB): During a partition, accept writes on both sides and reconcile later. Social media feeds choose this — showing a slightly stale post is better than going offline.\n\n"
        "Modern systems like CockroachDB and Spanner blur these lines with techniques like consensus algorithms (Raft, Paxos) that provide strong consistency with high availability under normal conditions, only sacrificing availability during extreme partition scenarios."),

    # 6003: explain how GPUs accelerate ML
    _r(6003, "Why are GPUs better than CPUs for machine learning?",
        "THOUGHT: G:GPU vs CPU for ML | hardware architecture explanation, no tools needed\n"
        "ANSWER: GPUs dominate ML because of **architectural parallelism**:\n\n"
        "A CPU has 8-64 powerful cores optimized for sequential, branching logic — great for if/else chains, OS scheduling, and diverse workloads. A GPU has **thousands of simple cores** (5,120 on an RX 7900 XT) optimized for the same operation across massive arrays of data.\n\n"
        "Neural network training is fundamentally **matrix multiplication** — forward passes multiply weight matrices by input tensors, backpropagation computes gradients via more matrix ops. A single training step on a 14B model involves trillions of multiply-add operations on large, regular data structures.\n\n"
        "This maps perfectly to GPU architecture:\n"
        "- **SIMD parallelism**: One instruction, thousands of data elements processed simultaneously\n"
        "- **High memory bandwidth**: GPUs move data 5-10x faster than CPUs (HBM3 vs DDR5)\n"
        "- **Tensor cores**: Dedicated hardware units that compute 4×4 matrix multiplies in a single clock cycle\n"
        "- **Large VRAM**: 20-80GB of dedicated memory keeps the entire model on-chip, avoiding CPU-GPU data transfers\n\n"
        "The result: a task that takes a CPU hours completes in minutes on a GPU. Training a 14B model on CPU would take months; on an H100, it takes hours."),

    # 6004: explain Docker vs VMs
    _r(6004, "What's the difference between Docker containers and virtual machines?",
        "THOUGHT: G:Docker vs VMs | conceptual comparison, no tools needed\n"
        "ANSWER: The fundamental difference is **what gets virtualized**:\n\n"
        "**Virtual Machines** run a complete operating system on emulated hardware. Each VM has its own kernel, init system, device drivers, and full OS stack. A hypervisor (VMware, Hyper-V) provides hardware abstraction. Overhead: GBs of memory per VM, minutes to boot, significant CPU overhead for hardware emulation.\n\n"
        "**Docker containers** share the host OS kernel and isolate only the application layer. Each container bundles the app, its dependencies, and a minimal filesystem (often just a few MB of Alpine Linux), but uses the host's kernel for system calls. Overhead: MBs of memory, milliseconds to start, near-native CPU performance.\n\n"
        "**When to use each**:\n"
        "- VMs: When you need a different OS (Linux on Windows), hardware-level isolation (security-critical workloads), or legacy software that requires specific kernel versions.\n"
        "- Containers: When you need fast, lightweight, reproducible deployments. Microservices, CI/CD pipelines, development environments.\n\n"
        "They're complementary, not competing — in production, containers often run inside VMs for defense-in-depth security."),

    # 6005: explain RLHF
    _r(6005, "How does RLHF work in training large language models?",
        "THOUGHT: G:explain RLHF pipeline | ML training methodology, no tools needed\n"
        "ANSWER: **RLHF (Reinforcement Learning from Human Feedback)** aligns LLMs to human preferences through three stages:\n\n"
        "**Stage 1: Supervised Fine-Tuning (SFT)**\n"
        "Start with a pretrained base model. Fine-tune it on high-quality instruction-response pairs so it learns the format of helpful, structured answers.\n\n"
        "**Stage 2: Reward Model Training**\n"
        "Generate multiple responses to the same prompt. Human annotators rank them from best to worst. A reward model (typically a smaller LLM) is trained on these preference pairs to predict a scalar reward score — \"how much would a human prefer this response?\"\n\n"
        "**Stage 3: PPO Optimization**\n"
        "Use Proximal Policy Optimization (a stable RL algorithm) to fine-tune the SFT model. For each prompt, the model generates a response, the reward model scores it, and PPO updates the model weights to maximize that score — with a KL divergence penalty to prevent the model from drifting too far from the SFT baseline.\n\n"
        "**DPO (Direct Preference Optimization)** simplifies this by skipping the reward model entirely. It reformulates the RL objective into a supervised loss function that directly optimizes on preference pairs (chosen vs. rejected). This is mathematically equivalent to RLHF but more stable and cheaper to train — which is why we use it for Sovereign Titan."),

    # 6006: explain git branching strategies
    _r(6006, "What are the main git branching strategies and when should I use each one?",
        "THOUGHT: G:git branching strategies comparison | development workflow, no tools needed\n"
        "ANSWER: The three major branching strategies:\n\n"
        "**1. Git Flow** (complex, release-oriented)\n"
        "- Branches: main, develop, feature/*, release/*, hotfix/*\n"
        "- Features branch from develop, get merged back via PRs\n"
        "- Release branches freeze features, allow only bugfixes, then merge to both main and develop\n"
        "- Best for: Software with versioned releases (desktop apps, mobile apps, SDKs)\n"
        "- Downside: Heavy overhead, slow cycle times\n\n"
        "**2. GitHub Flow** (simple, continuous deployment)\n"
        "- Branches: main + short-lived feature branches\n"
        "- Branch from main, make changes, open PR, merge to main, deploy immediately\n"
        "- Best for: Web apps and services with continuous deployment\n"
        "- Downside: No staging area, requires robust CI/CD and feature flags\n\n"
        "**3. Trunk-Based Development** (fastest, highest discipline)\n"
        "- Everyone commits to main (trunk) directly or via very short-lived branches (<1 day)\n"
        "- Feature flags control what's visible to users\n"
        "- Best for: High-performance teams with strong testing and CI\n"
        "- Downside: Requires excellent test coverage and disciplined developers\n\n"
        "**My recommendation**: Start with GitHub Flow. It's the best balance of simplicity and safety for most teams. Move to trunk-based when your CI pipeline and test suite are mature enough to catch regressions before they hit production."),

    # 6007: explain memory management
    _r(6007, "Explain the difference between stack and heap memory allocation",
        "THOUGHT: G:stack vs heap memory | computer science fundamentals, no tools needed\n"
        "ANSWER: **Stack** and **heap** are two regions of memory with fundamentally different allocation strategies:\n\n"
        "**Stack memory**:\n"
        "- Allocated/deallocated automatically in LIFO (last-in-first-out) order\n"
        "- Stores local variables, function arguments, return addresses\n"
        "- Extremely fast — allocation is just moving a pointer\n"
        "- Fixed size per thread (typically 1-8 MB)\n"
        "- Scoped: variables are automatically freed when their function returns\n\n"
        "**Heap memory**:\n"
        "- Allocated/deallocated manually (malloc/free in C, new/delete in C++, garbage-collected in Python/Java)\n"
        "- Stores dynamically-sized data: objects, arrays, strings of unknown length\n"
        "- Slower — requires finding free blocks, managing fragmentation\n"
        "- Limited only by available system memory\n"
        "- Persists until explicitly freed or garbage-collected\n\n"
        "**The tradeoff**: Stack is fast but rigid. Heap is flexible but slower and error-prone. In practice, stack overflows happen when recursion is too deep or local arrays are too large. Heap bugs (use-after-free, memory leaks, double-free) are the source of most C/C++ security vulnerabilities. Modern languages like Rust solve this with ownership semantics that give you stack-like safety with heap-like flexibility."),

    # 6008: explain DNS resolution
    _r(6008, "Walk me through what happens when I type google.com into my browser",
        "THOUGHT: G:DNS resolution + HTTP request lifecycle | networking, no tools needed\n"
        "ANSWER: Here's the complete chain from keystroke to rendered page:\n\n"
        "**1. DNS Resolution** (URL → IP address)\n"
        "- Browser checks its DNS cache → OS cache → router cache\n"
        "- If not cached, your OS queries the configured DNS resolver (e.g., 1.1.1.1)\n"
        "- The resolver does recursive lookups: root servers → .com TLD servers → google.com authoritative nameserver\n"
        "- Returns the IP address (e.g., 142.250.80.46), cached with a TTL\n\n"
        "**2. TCP Connection**\n"
        "- Browser initiates a TCP 3-way handshake (SYN → SYN-ACK → ACK) to port 443\n"
        "- TLS handshake follows: negotiate cipher suite, verify server certificate, generate session keys\n"
        "- This establishes an encrypted channel (~100-200ms total)\n\n"
        "**3. HTTP Request**\n"
        "- Browser sends `GET / HTTP/2` with headers (User-Agent, Accept, cookies)\n"
        "- Google's load balancer routes to a nearby server\n"
        "- Server processes the request, generates HTML\n\n"
        "**4. Response & Rendering**\n"
        "- Server returns HTML, headers (Content-Type, Cache-Control)\n"
        "- Browser parses HTML, discovers CSS/JS/image URLs, fires parallel requests\n"
        "- CSS parsed → render tree built → layout computed → pixels painted\n"
        "- JavaScript executes, potentially modifying the DOM\n\n"
        "Total time: ~200-500ms for a well-optimized site. The DNS lookup is often the slowest part, which is why browsers aggressively pre-fetch DNS for links on the current page."),

    # 6009: explain Rust ownership
    _r(6009, "Explain Rust's ownership model and why it matters",
        "THOUGHT: G:Rust ownership system | programming languages, no tools needed\n"
        "ANSWER: Rust's ownership system eliminates entire categories of bugs at compile time — no garbage collector needed.\n\n"
        "**Three rules**:\n"
        "1. Every value has exactly one **owner** (the variable that holds it)\n"
        "2. When the owner goes out of scope, the value is **dropped** (memory freed)\n"
        "3. Ownership can be **moved** (transferred) or **borrowed** (referenced)\n\n"
        "**Borrowing rules**:\n"
        "- You can have unlimited **immutable references** (&T) OR exactly one **mutable reference** (&mut T) — never both\n"
        "- References must always be valid (no dangling pointers)\n\n"
        "**Why this matters**:\n"
        "- **No use-after-free**: Once ownership moves, the original variable is invalidated at compile time\n"
        "- **No data races**: The borrowing rules make concurrent read-write access impossible\n"
        "- **No memory leaks** (in practice): Drop is deterministic and automatic\n"
        "- **No null pointer dereferences**: Rust uses `Option<T>` instead of null\n"
        "- **Zero runtime cost**: All checks happen at compile time, so the generated code is as fast as C\n\n"
        "The tradeoff: steeper learning curve. The compiler rejects valid-looking code that *might* have a bug. But once it compiles, you have very strong correctness guarantees — which is why Rust is adopted by Mozilla, Microsoft, Google, and the Linux kernel."),

    # 6010: explain microservices vs monolith
    _r(6010, "When should I use microservices vs a monolithic architecture?",
        "THOUGHT: G:microservices vs monolith decision framework | software architecture, no tools needed\n"
        "ANSWER: The answer depends on your team size, scale, and operational maturity.\n\n"
        "**Start with a monolith when**:\n"
        "- Team is small (< 10 developers)\n"
        "- Domain boundaries are unclear\n"
        "- You need to iterate quickly on a new product\n"
        "- You don't have DevOps infrastructure for container orchestration\n"
        "- Latency between services would hurt your use case\n\n"
        "**Migrate to microservices when**:\n"
        "- Different parts of your system need to scale independently (e.g., search handles 100x more traffic than checkout)\n"
        "- Multiple teams need to deploy independently without coordination\n"
        "- Different services need different tech stacks (ML in Python, real-time in Go)\n"
        "- You have the operational maturity for service discovery, distributed tracing, circuit breakers\n\n"
        "**The hidden costs of microservices**:\n"
        "- Network latency replaces function calls\n"
        "- Distributed transactions are hard (no ACID across services)\n"
        "- Debugging requires distributed tracing (Jaeger, Zipkin)\n"
        "- Each service needs its own CI/CD, monitoring, and on-call rotation\n"
        "- Version compatibility between services becomes a constant concern\n\n"
        "**The pragmatic path**: Build a well-structured monolith with clear module boundaries. When specific modules need independent scaling or deployment, extract them into services one at a time. This is what Shopify, GitHub, and Basecamp do — and they serve millions of users."),

    # 6011: explain ACID properties
    _r(6011, "What are ACID properties in databases?",
        "THOUGHT: G:ACID database properties | database theory, no tools needed\n"
        "ANSWER: **ACID** guarantees that database transactions are reliable even under crashes, power failures, and concurrent access:\n\n"
        "**Atomicity**: A transaction is all-or-nothing. If any part fails, the entire transaction is rolled back. Transferring $100 between accounts either debits AND credits, or neither happens — you never end up with money vanishing.\n\n"
        "**Consistency**: Every transaction moves the database from one valid state to another. All constraints (foreign keys, unique indexes, check constraints) must hold before and after. You can't insert an order referencing a customer that doesn't exist.\n\n"
        "**Isolation**: Concurrent transactions don't interfere with each other. Even if two users simultaneously buy the last item in stock, isolation ensures only one succeeds. SQL defines four isolation levels (READ UNCOMMITTED → SERIALIZABLE), trading performance for strictness.\n\n"
        "**Durability**: Once committed, a transaction survives crashes. Data is written to non-volatile storage (disk) and often replicated before the commit is acknowledged. Even if the server loses power one millisecond after commit, the data persists.\n\n"
        "NoSQL databases often relax ACID for performance — DynamoDB offers eventual consistency, MongoDB had no multi-document transactions until v4.0. The choice depends on whether your domain tolerates temporary inconsistency (social media likes) or demands strict correctness (banking, inventory)."),

    # 6012: explain how HTTPS works
    _r(6012, "How does HTTPS actually protect my data?",
        "THOUGHT: G:HTTPS/TLS security explanation | cryptography + networking, no tools needed\n"
        "ANSWER: HTTPS wraps HTTP in a **TLS (Transport Layer Security)** tunnel that provides three guarantees:\n\n"
        "**1. Authentication** — You're talking to the real server\n"
        "- The server presents a digital certificate signed by a trusted Certificate Authority (CA)\n"
        "- Your browser verifies the signature chain back to a root CA in its trust store\n"
        "- This prevents man-in-the-middle attacks where an attacker impersonates the server\n\n"
        "**2. Encryption** — Nobody can read the traffic\n"
        "- TLS handshake uses asymmetric crypto (RSA/ECDHE) to securely exchange a symmetric session key\n"
        "- All subsequent data is encrypted with AES-256-GCM using that session key\n"
        "- Even if someone captures every packet, they can't decrypt without the session key\n\n"
        "**3. Integrity** — Nobody can tamper with the data\n"
        "- Every message includes an HMAC (Hash-based Message Authentication Code)\n"
        "- If even one bit is modified in transit, the HMAC check fails and the connection is terminated\n"
        "- This prevents attackers from injecting malicious content into legitimate pages\n\n"
        "**What HTTPS does NOT protect**:\n"
        "- Which domains you visit (DNS queries are unencrypted unless you use DoH/DoT)\n"
        "- The SNI field in the TLS handshake reveals the hostname (unless using ECH)\n"
        "- Data at rest on the server — HTTPS only protects data in transit"),

    # 6013: explain event-driven architecture
    _r(6013, "What is event-driven architecture and when should I use it?",
        "THOUGHT: G:event-driven architecture patterns | software architecture, no tools needed\n"
        "ANSWER: **Event-driven architecture (EDA)** is a design pattern where components communicate by producing and consuming events rather than direct API calls.\n\n"
        "**Core components**:\n"
        "- **Producers** emit events (\"OrderPlaced\", \"UserRegistered\") without knowing who consumes them\n"
        "- **Event broker** (Kafka, RabbitMQ, Redis Streams) stores and routes events\n"
        "- **Consumers** subscribe to event types and react independently\n\n"
        "**Benefits**:\n"
        "- **Loose coupling**: Producers and consumers are independent — adding a new consumer requires zero changes to the producer\n"
        "- **Scalability**: Consumers can scale independently based on their event backlog\n"
        "- **Resilience**: If a consumer is down, events queue up and are processed when it recovers\n"
        "- **Audit trail**: The event log is a complete history of everything that happened\n\n"
        "**When to use EDA**:\n"
        "- Multiple systems need to react to the same business event\n"
        "- You need eventual consistency rather than immediate (e.g., send confirmation email after order)\n"
        "- Workloads are bursty and need to be smoothed via queuing\n"
        "- You want a clean separation between the \"what happened\" and \"what to do about it\"\n\n"
        "**When NOT to use EDA**:\n"
        "- You need synchronous, immediate responses (use REST/gRPC)\n"
        "- Simple CRUD with one consumer\n"
        "- Debugging distributed event chains is significantly harder than tracing a synchronous call stack"),

    # 6014: explain how KV caches work in LLM inference
    _r(6014, "What is a KV cache and why does it speed up LLM inference?",
        "THOUGHT: G:KV cache in transformer inference | LLM optimization, no tools needed\n"
        "ANSWER: The **KV cache** is the single most important optimization for autoregressive LLM generation.\n\n"
        "**The problem without KV cache**:\n"
        "When generating token N, the self-attention layer needs to attend to all previous tokens (1 through N-1). Without caching, this means recomputing Q, K, V projections for every previous token at every generation step. Generating a 1000-token response would recompute the first token's K and V values 999 times — O(N²) total compute.\n\n"
        "**The solution**:\n"
        "After computing K and V for each token, store them in a cache. When generating the next token, only compute Q, K, V for the *new* token, then look up the cached K and V values for all previous tokens. This reduces each generation step from O(N) to O(1) for the KV computation.\n\n"
        "**The tradeoff — VRAM**:\n"
        "KV cache memory = 2 × num_layers × num_heads × head_dim × seq_len × bytes_per_element. For a 14B model with 40 layers at fp16, a 4096-token context uses ~2.5 GB of VRAM just for the KV cache. This is why context length is limited by GPU memory, not model architecture.\n\n"
        "**Optimizations**:\n"
        "- **Quantized KV cache** (q8_0, q4_0): Reduces memory by 2-4x at slight quality cost\n"
        "- **Sliding window attention**: Only cache the last N tokens (Mistral uses 4096)\n"
        "- **GQA (Grouped Query Attention)**: Share K,V heads across multiple Q heads, reducing cache size proportionally"),

    # 6015: explain CI/CD
    _r(6015, "What is CI/CD and how should I set it up for a Python project?",
        "THOUGHT: G:CI/CD explanation + Python setup | DevOps, no tools needed\n"
        "ANSWER: **CI (Continuous Integration)** automatically builds and tests code on every push. **CD (Continuous Delivery/Deployment)** automatically deploys passing builds to production.\n\n"
        "**A solid Python CI/CD pipeline**:\n\n"
        "1. **Linting** (pre-commit or CI): `ruff` or `flake8` catches style issues and common bugs\n"
        "2. **Type checking**: `mypy` verifies type annotations\n"
        "3. **Unit tests**: `pytest` runs your test suite with coverage reporting\n"
        "4. **Integration tests**: Test against real databases/APIs in Docker containers\n"
        "5. **Security scan**: `bandit` or `safety` checks for known vulnerabilities\n"
        "6. **Build**: Package with `pip wheel` or build Docker image\n"
        "7. **Deploy**: Push to staging, run smoke tests, promote to production\n\n"
        "**GitHub Actions example** (`.github/workflows/ci.yml`):\n"
        "```yaml\n"
        "on: [push, pull_request]\n"
        "jobs:\n"
        "  test:\n"
        "    runs-on: ubuntu-latest\n"
        "    steps:\n"
        "      - uses: actions/checkout@v4\n"
        "      - uses: actions/setup-python@v5\n"
        "        with: {python-version: '3.12'}\n"
        "      - run: pip install -e '.[dev]'\n"
        "      - run: ruff check .\n"
        "      - run: pytest --cov -x\n"
        "```\n\n"
        "**Key principles**: Fail fast (run cheapest checks first), keep the pipeline under 10 minutes, never deploy a red build, and make rollback trivial."),

    # 6016: explain consensus algorithms
    _r(6016, "How does the Raft consensus algorithm work?",
        "THOUGHT: G:Raft consensus algorithm | distributed systems, no tools needed\n"
        "ANSWER: **Raft** is a consensus algorithm that allows a cluster of servers to agree on a sequence of values even if some servers crash. It's designed to be understandable (unlike Paxos).\n\n"
        "**Three roles**: Leader, Follower, Candidate\n\n"
        "**Leader election**:\n"
        "1. All nodes start as Followers. Each has a randomized election timeout (150-300ms).\n"
        "2. If a Follower doesn't hear from the Leader before its timeout, it becomes a Candidate and requests votes.\n"
        "3. A Candidate wins if it gets votes from a majority. The randomized timeouts prevent split votes.\n"
        "4. The Leader sends periodic heartbeats to prevent new elections.\n\n"
        "**Log replication**:\n"
        "1. Client sends a write to the Leader.\n"
        "2. Leader appends the entry to its log and sends AppendEntries RPCs to all Followers.\n"
        "3. Once a majority acknowledge, the entry is **committed** — the Leader applies it to its state machine and responds to the client.\n"
        "4. Followers apply committed entries to their state machines on the next heartbeat.\n\n"
        "**Safety guarantee**: Once an entry is committed by a majority, no future Leader can overwrite it. This ensures all nodes eventually have the same log in the same order.\n\n"
        "Raft is used by etcd (Kubernetes), CockroachDB, TiKV, and HashiCorp Consul."),

    # 6017: explain WebSockets vs REST
    _r(6017, "When should I use WebSockets instead of REST APIs?",
        "THOUGHT: G:WebSockets vs REST comparison | web architecture, no tools needed\n"
        "ANSWER: **REST** is request-response: client asks, server answers, connection closes. **WebSocket** is a persistent, bidirectional channel: either side can send messages at any time.\n\n"
        "**Use REST when**:\n"
        "- CRUD operations (create/read/update/delete resources)\n"
        "- Requests are infrequent and independent\n"
        "- You want HTTP caching, CDN support, and standard tooling\n"
        "- Stateless operations where each request is self-contained\n\n"
        "**Use WebSockets when**:\n"
        "- **Real-time data**: Live dashboards, stock tickers, sports scores\n"
        "- **Bidirectional communication**: Chat applications, collaborative editing\n"
        "- **High-frequency updates**: Gaming, live notifications, streaming telemetry\n"
        "- **Server-pushed events**: When the server needs to push data without the client polling\n\n"
        "**SSE (Server-Sent Events)** is the middle ground — server-to-client only, over standard HTTP, with automatic reconnection. It's perfect for cases where you only need one-way streaming (like Sovereign Titan's consciousness updates to the frontend).\n\n"
        "**Cost comparison**: A REST endpoint polled every second for 1000 users = 86.4 million HTTP requests/day. One WebSocket connection per user = 1000 persistent connections with negligible overhead."),

    # 6018: explain hash tables
    _r(6018, "How do hash tables actually work under the hood?",
        "THOUGHT: G:hash table internals | data structures, no tools needed\n"
        "ANSWER: A hash table (dict in Python, HashMap in Java/Rust) provides O(1) average-case lookup by converting keys into array indices.\n\n"
        "**Core mechanism**:\n"
        "1. Allocate an array of N \"buckets\" (typically a power of 2)\n"
        "2. To insert key K: compute `hash(K) % N` to get the bucket index, store the key-value pair there\n"
        "3. To lookup key K: compute `hash(K) % N`, go directly to that bucket\n\n"
        "**Collision handling** (when two keys hash to the same bucket):\n"
        "- **Chaining**: Each bucket is a linked list. Collisions append to the list. Worst case: all keys in one bucket → O(N) lookup.\n"
        "- **Open addressing** (Python's approach): If the bucket is occupied, probe the next one (linear probing, quadratic probing, or Robin Hood hashing). Better cache performance than chaining.\n\n"
        "**Resizing**: When the **load factor** (items/buckets) exceeds a threshold (typically 0.7), the table doubles in size and rehashes all entries. This is O(N) but happens infrequently, so the amortized cost is O(1).\n\n"
        "**Python-specific**: CPython dicts use open addressing with a perturbation-based probe sequence. Since Python 3.7, dicts preserve insertion order by maintaining a separate dense array of entries and a sparse hash table of indices. This uses less memory than the pre-3.6 implementation while guaranteeing order."),

    # 6019: explain zero-knowledge proofs
    _r(6019, "What are zero-knowledge proofs in simple terms?",
        "THOUGHT: G:zero-knowledge proofs explanation | cryptography, no tools needed\n"
        "ANSWER: A **zero-knowledge proof (ZKP)** lets you prove you know a secret without revealing the secret itself.\n\n"
        "**The classic analogy** — Ali Baba's cave:\n"
        "Imagine a circular cave with a door in the middle that requires a password. I claim I know the password. You stand at the entrance, I walk in and go left or right (you don't see which). You then shout \"come out the left side\" or \"come out the right side.\" If I know the password, I can always exit from the side you request (by going through the door if needed). After 20 rounds, you're 99.9999% confident I know the password — but you learned nothing about the password itself.\n\n"
        "**Three properties of ZKPs**:\n"
        "1. **Completeness**: If the statement is true, an honest prover can convince the verifier\n"
        "2. **Soundness**: A cheating prover cannot convince the verifier of a false statement\n"
        "3. **Zero-knowledge**: The verifier learns nothing beyond the truth of the statement\n\n"
        "**Real-world applications**:\n"
        "- **zk-SNARKs/zk-STARKs** in blockchain: Prove a transaction is valid without revealing sender, receiver, or amount (Zcash, zkSync)\n"
        "- **Authentication**: Prove you know a password without sending it over the network\n"
        "- **Compliance**: Prove your age is ≥ 18 without revealing your birthdate\n"
        "- **Voting**: Prove your vote was counted correctly without revealing who you voted for"),
]

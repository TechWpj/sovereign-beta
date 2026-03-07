"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 36).

Nums 3700-3719 (20 examples).
Focus: claude_code delegation, complex multi-file tasks, IDS scan, mixed tool chains.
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

    # 3700: delegate refactoring to claude_code
    _tc(3700, "Refactor the authentication module to use JWT tokens",
        "THOUGHT: G:refactor auth to JWT | complex multi-file | T:claude_code\n"
        "ACTION: claude_code\n"
        "ACTION_INPUT: {\"task\": \"Refactor sovereign_titan/auth/ to use JWT tokens instead of session-based auth. Install PyJWT, create token_utils.py with create_token() and verify_token(), update login/logout endpoints, add middleware for token validation.\"}\n"
        "OBSERVATION: Completed refactoring:\n- Created auth/token_utils.py with create_token() and verify_token()\n- Updated auth/endpoints.py to issue JWTs on login\n- Added JWTMiddleware in auth/middleware.py\n- Updated 3 test files\n- All 12 tests passing\n"
        "ANSWER: Auth module refactored to JWT:\n\n- **New:** `auth/token_utils.py` — create/verify JWT tokens\n- **Updated:** `auth/endpoints.py` — login returns JWT instead of session cookie\n- **New:** `auth/middleware.py` — JWT validation middleware\n- All 12 tests passing"),

    # 3701: delegate test writing to claude_code
    _tc(3701, "Write comprehensive tests for the file upload module",
        "THOUGHT: G:write tests for file upload | complex test suite | T:claude_code\n"
        "ACTION: claude_code\n"
        "ACTION_INPUT: {\"task\": \"Write comprehensive pytest tests for sovereign_titan/tools/file_upload.py. Cover: valid uploads (various file types, sizes), invalid uploads (too large, bad extension, empty file), edge cases (unicode filenames, concurrent uploads, disk full), and mock filesystem operations.\"}\n"
        "OBSERVATION: Created tests/test_file_upload.py with 28 tests:\n- TestValidUpload: 8 tests (jpg, png, pdf, txt, large file, small file, zip, csv)\n- TestInvalidUpload: 7 tests (oversized, bad extension, empty, null bytes, path traversal, no filename, binary as text)\n- TestEdgeCases: 8 tests (unicode names, spaces in names, concurrent uploads, very long filename, duplicate names, case sensitivity, special chars, nested dirs)\n- TestCleanup: 5 tests (temp file cleanup, failed upload cleanup, orphan detection, age-based cleanup, disk space check)\nAll 28 tests passing.\n"
        "ANSWER: Created **28 tests** in `tests/test_file_upload.py`:\n\n| Class | Tests | Coverage |\n|-------|-------|----------|\n| TestValidUpload | 8 | Various file types and sizes |\n| TestInvalidUpload | 7 | Oversized, bad ext, path traversal |\n| TestEdgeCases | 8 | Unicode, concurrent, long names |\n| TestCleanup | 5 | Temp files, orphan detection |\n\nAll passing."),

    # 3702: delegate bug fix to claude_code
    _tc(3702, "Fix the race condition in the WebSocket handler",
        "THOUGHT: G:fix WebSocket race condition | complex concurrency bug | T:claude_code\n"
        "ACTION: claude_code\n"
        "ACTION_INPUT: {\"task\": \"Fix the race condition in sovereign_titan/api/websocket.py where multiple clients can write to shared state simultaneously. Add proper async locks, ensure message ordering, and add a test that reproduces the race condition.\"}\n"
        "OBSERVATION: Fixed race condition:\n- Added asyncio.Lock() to WebSocketManager._connections and _state\n- Wrapped all state mutations in async with self._lock:\n- Added message queue for ordered delivery\n- Created test_websocket_race.py with concurrent client test (10 clients, 100 messages each)\n- Test reproduces the bug without fix, passes with fix\n"
        "ANSWER: Race condition fixed in `websocket.py`:\n\n- Added `asyncio.Lock()` for shared state protection\n- Message queue ensures ordered delivery\n- New test: 10 concurrent clients × 100 messages — passes consistently"),

    # 3703: delegate API endpoint creation
    _tc(3703, "Create a REST API for managing bookmarks",
        "THOUGHT: G:create bookmarks REST API | complex multi-file feature | T:claude_code\n"
        "ACTION: claude_code\n"
        "ACTION_INPUT: {\"task\": \"Create a REST API for bookmarks in sovereign_titan/api/bookmarks.py. Endpoints: GET /bookmarks (list, paginated), POST /bookmarks (create), GET /bookmarks/{id}, PUT /bookmarks/{id}, DELETE /bookmarks/{id}. Use SQLite storage, add Pydantic models, include tests.\"}\n"
        "OBSERVATION: Created bookmarks API:\n- api/bookmarks.py: 5 CRUD endpoints with pagination\n- models/bookmark.py: Pydantic models (BookmarkCreate, BookmarkResponse)\n- db/bookmarks_repo.py: SQLite repository with CRUD operations\n- tests/test_bookmarks_api.py: 15 integration tests\n- Added to router in api/__init__.py\nAll tests passing.\n"
        "ANSWER: Bookmarks REST API created:\n\n| Endpoint | Method | Description |\n|----------|--------|-------------|\n| `/bookmarks` | GET | List (paginated) |\n| `/bookmarks` | POST | Create |\n| `/bookmarks/{id}` | GET | Get one |\n| `/bookmarks/{id}` | PUT | Update |\n| `/bookmarks/{id}` | DELETE | Remove |\n\n4 new files + 15 tests, all passing."),

    # 3704: IDS scan
    _tc(3704, "Run an intrusion detection scan on my network",
        "THOUGHT: G:intrusion detection scan | H:none | N:IDS scan | T:ids_scan\n"
        "ACTION: ids_scan\n"
        "ACTION_INPUT: {\"action\": \"quick_scan\", \"interface\": \"Ethernet\"}\n"
        "OBSERVATION: IDS Quick Scan Results (Ethernet):\n  Scan duration: 30 seconds\n  Packets analyzed: 12,450\n  Alerts: 0 critical, 1 warning, 3 info\n  \n  [WARN] Unusual outbound traffic to 45.33.32.156:8080 (non-standard port)\n  [INFO] mDNS broadcast from 192.168.1.50\n  [INFO] ARP broadcast from 192.168.1.1 (router)\n  [INFO] SSDP discovery from 192.168.1.102\n"
        "ANSWER: **IDS Scan Results:**\n\n| Severity | Count | Details |\n|----------|-------|---------|\n| Critical | 0 | — |\n| Warning | 1 | Outbound traffic to 45.33.32.156:8080 |\n| Info | 3 | mDNS, ARP, SSDP (normal) |\n\nThe warning about port 8080 traffic to 45.33.32.156 might be worth investigating — that's Nmap's scanme.nmap.org. Otherwise, your network looks clean."),

    # 3705: IDS full scan
    _tc(3705, "Do a thorough security scan of my system",
        "THOUGHT: G:thorough IDS scan | H:none | N:full IDS scan | T:ids_scan\n"
        "ACTION: ids_scan\n"
        "ACTION_INPUT: {\"action\": \"full_scan\", \"interface\": \"Ethernet\"}\n"
        "OBSERVATION: IDS Full Scan Results (Ethernet):\n  Scan duration: 5 minutes\n  Packets analyzed: 245,000\n  Connections tracked: 342\n  \n  Alerts: 0 critical, 0 warning, 5 info\n  \n  [INFO] 3 DNS queries to non-standard resolvers\n  [INFO] TLS 1.2 connections detected (2 of 342) — consider TLS 1.3\n  [INFO] ICMP echo requests from 192.168.1.1\n  [INFO] NTP sync with time.windows.com\n  [INFO] Windows Update check (HTTPS to windowsupdate.com)\n  \n  No suspicious patterns detected.\n  No known malware signatures matched.\n  No port scan attempts detected.\n"
        "ANSWER: **Full IDS Scan — All Clear**\n\n| Metric | Value |\n|--------|-------|\n| Duration | 5 minutes |\n| Packets analyzed | 245,000 |\n| Connections | 342 |\n| Critical alerts | 0 |\n| Warnings | 0 |\n\n**Minor notes:**\n- 2 connections still using TLS 1.2 (could upgrade to 1.3)\n- All traffic patterns are normal (DNS, NTP, Windows Update)\n- No malware signatures or port scan attempts detected"),

    # 3706: delegate database migration
    _tc(3706, "Create a database migration to add a tags table",
        "THOUGHT: G:create DB migration for tags | complex schema change | T:claude_code\n"
        "ACTION: claude_code\n"
        "ACTION_INPUT: {\"task\": \"Create an Alembic migration to add a 'tags' table (id, name, color, created_at) and a 'bookmark_tags' junction table for many-to-many relationship with bookmarks. Include upgrade and downgrade functions. Update the ORM models.\"}\n"
        "OBSERVATION: Created migration and models:\n- migrations/versions/003_add_tags.py: upgrade() creates tags + bookmark_tags tables, downgrade() drops them\n- models/tag.py: Tag model with name, color, created_at\n- Updated models/bookmark.py: added tags relationship\n- tests/test_tags_migration.py: 6 tests (create tag, link to bookmark, cascade delete, duplicate tag name, migration up/down)\nAll tests passing.\n"
        "ANSWER: Database migration created:\n\n**New tables:**\n- `tags` (id, name, color, created_at)\n- `bookmark_tags` (bookmark_id, tag_id) — many-to-many junction\n\n**Files:** migration script, Tag model, updated Bookmark model, 6 tests — all passing."),

    # 3707: delegate documentation generation
    _tc(3707, "Generate API documentation for all our endpoints",
        "THOUGHT: G:generate API docs | multi-file documentation | T:claude_code\n"
        "ACTION: claude_code\n"
        "ACTION_INPUT: {\"task\": \"Generate OpenAPI documentation for all endpoints in sovereign_titan/api/. Scan all route files, extract endpoints, parameters, request/response models. Output as openapi.yaml in the project root. Include descriptions, examples, and error responses.\"}\n"
        "OBSERVATION: Generated openapi.yaml:\n- 24 endpoints documented across 6 route files\n- Request/response schemas for all endpoints\n- Example values for all parameters\n- Error response schemas (400, 401, 403, 404, 500)\n- File size: 4.2 KB\n"
        "ANSWER: Generated `openapi.yaml` with documentation for **24 endpoints** across 6 route files. Includes request/response schemas, examples, and error responses. View at Swagger UI: `http://localhost:8000/docs`"),

    # 3708: multi-step: security audit with multiple tools
    _mt(3708, "Check my system for security vulnerabilities",
        "<|im_start|>assistant\n"
        "THOUGHT: G:system security audit | H:none | N:multiple checks | T:ids_scan S:1/3\n"
        "ACTION: ids_scan\n"
        "ACTION_INPUT: {\"action\": \"quick_scan\", \"interface\": \"Ethernet\"}\n"
        "OBSERVATION: IDS Quick Scan: 0 critical, 0 warning, 2 info alerts. Network looks clean.\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: network clean | S:2/3 check open ports\n"
        "ACTION: port_scanner\n"
        "ACTION_INPUT: {\"target\": \"127.0.0.1\", \"ports\": \"1-1024,3000,3306,5432,6379,8000,8080,27017\"}\n"
        "OBSERVATION: Open ports: 135 (RPC), 445 (SMB), 8000 (python)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: only expected ports open | S:3/3 check for outdated software\n"
        "ACTION: software_control\n"
        "ACTION_INPUT: {\"action\": \"upgrade\", \"package\": \"--all\"}\n"
        "OBSERVATION: 2 packages have updates: Git 2.44.0 -> 2.45.0, Python 3.10.10 -> 3.10.14\n"
        "ANSWER: **Security Audit Summary:**\n\n| Check | Result | Status |\n|-------|--------|--------|\n| Network IDS scan | 0 threats | Pass |\n| Open ports | 3 (all expected) | Pass |\n| Software updates | 2 pending | Warning |\n\n**Action needed:**\n- Update Git (2.44.0 → 2.45.0) — security patches\n- Update Python (3.10.10 → 3.10.14) — security patches\n\nOverall your system is in good shape. The pending updates should be installed for security patches.\n"
        "<|im_end|>"),

    # 3709: delegate performance optimization
    _tc(3709, "Optimize the database queries in the user service",
        "THOUGHT: G:optimize DB queries | complex performance work | T:claude_code\n"
        "ACTION: claude_code\n"
        "ACTION_INPUT: {\"task\": \"Profile and optimize database queries in sovereign_titan/services/user_service.py. Add proper indexes, use batch queries instead of N+1, add query caching with TTL, and benchmark before/after performance.\"}\n"
        "OBSERVATION: Optimizations applied:\n1. Added composite index on (user_id, created_at) — 3x faster listing\n2. Replaced 3 N+1 query patterns with batch queries (JOINs)\n3. Added LRU cache with 60s TTL for frequently accessed user profiles\n4. Benchmarks:\n   - get_user_list: 450ms → 85ms (5.3x improvement)\n   - get_user_with_roles: 120ms → 15ms (8x improvement)\n   - search_users: 890ms → 210ms (4.2x improvement)\n"
        "ANSWER: Database queries optimized:\n\n| Query | Before | After | Improvement |\n|-------|--------|-------|-------------|\n| get_user_list | 450ms | 85ms | 5.3x |\n| get_user_with_roles | 120ms | 15ms | 8x |\n| search_users | 890ms | 210ms | 4.2x |\n\nChanges: composite index, batch queries (fixed N+1), LRU cache with 60s TTL."),

    # 3710: open a game
    _tc(3710, "Launch Star Citizen",
        "THOUGHT: G:launch Star Citizen | H:none | N:open game | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"RSI Launcher\"}\n"
        "OBSERVATION: Launched RSI Launcher (PID: 25600)\n"
        "ANSWER: RSI Launcher is open — Star Citizen should start loading."),

    # 3711: open a website
    _tc(3711, "Open YouTube",
        "THOUGHT: G:open YouTube | H:none | N:browser navigate | T:browser_interact\n"
        "ACTION: browser_interact\n"
        "ACTION_INPUT: {\"action\": \"navigate\", \"url\": \"https://youtube.com\"}\n"
        "OBSERVATION: Navigated to https://youtube.com (title: YouTube)\n"
        "ANSWER: YouTube is open in your browser."),

    # 3712: open file manager
    _tc(3712, "Open my Downloads folder",
        "THOUGHT: G:open Downloads folder | H:none | N:file explorer | T:system_control\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"explorer\", \"args\": \"C:\\\\Users\\\\treyd\\\\Downloads\"}\n"
        "OBSERVATION: Launched explorer.exe (PID: 26100) at C:\\Users\\treyd\\Downloads\n"
        "ANSWER: Downloads folder is open in File Explorer."),

    # 3713: delegate CI/CD setup
    _tc(3713, "Set up GitHub Actions for CI/CD",
        "THOUGHT: G:set up GitHub Actions CI/CD | complex config + multiple files | T:claude_code\n"
        "ACTION: claude_code\n"
        "ACTION_INPUT: {\"task\": \"Create GitHub Actions CI/CD pipeline in .github/workflows/ci.yml. Steps: checkout, install Python 3.10+, install dependencies, run ruff linter, run pytest with coverage, upload coverage to Codecov. Add badge to README. Run on push to main and PRs.\"}\n"
        "OBSERVATION: Created CI/CD pipeline:\n- .github/workflows/ci.yml: Full pipeline (lint, test, coverage)\n- Updated README.md with CI badge\n- Pipeline triggers on push to main and all PRs\n- Matrix testing: Python 3.10, 3.11, 3.12\n- Coverage threshold: 80%\n"
        "ANSWER: GitHub Actions CI/CD set up:\n\n**Pipeline steps:**\n1. Checkout code\n2. Set up Python (3.10, 3.11, 3.12 matrix)\n3. Install dependencies\n4. Run Ruff linter\n5. Run pytest with coverage\n6. Upload to Codecov\n\n**Triggers:** Push to main, all PRs. CI badge added to README."),

    # 3714: delegate logging setup
    _tc(3714, "Add structured logging to the application",
        "THOUGHT: G:add structured logging | complex multi-module change | T:claude_code\n"
        "ACTION: claude_code\n"
        "ACTION_INPUT: {\"task\": \"Add structured JSON logging to sovereign_titan. Create logging/config.py with structlog setup, add request_id tracking, log format: {timestamp, level, message, request_id, module, extra}. Replace all print() calls with proper logger calls. Add log rotation (10MB, 5 backups).\"}\n"
        "OBSERVATION: Implemented structured logging:\n- logging/config.py: structlog configuration with JSON output\n- logging/middleware.py: request_id injection middleware\n- Replaced 47 print() calls across 12 files with logger calls\n- Log rotation: 10MB per file, 5 backups\n- Log format: {\"timestamp\": \"...\", \"level\": \"INFO\", \"message\": \"...\", \"request_id\": \"abc123\", \"module\": \"react\"}\n"
        "ANSWER: Structured logging implemented:\n\n- **47 print() calls** replaced with proper logging across 12 files\n- JSON format with timestamp, level, message, request_id, module\n- Log rotation: 10 MB per file, 5 backups\n- Request ID tracking across the request lifecycle"),

    # 3715: encrypted traffic certificate chain
    _tc(3715, "Check the full certificate chain for microsoft.com",
        "THOUGHT: G:certificate chain for microsoft.com | H:domain | N:TLS cert chain | T:encrypted_traffic\n"
        "ACTION: encrypted_traffic\n"
        "ACTION_INPUT: {\"target\": \"microsoft.com\", \"action\": \"cert_chain\"}\n"
        "OBSERVATION: Certificate chain for microsoft.com:\n  [0] CN=microsoft.com (leaf)\n      Issuer: Microsoft Azure RSA TLS Issuing CA 07\n      Valid: 2024-10-08 to 2025-10-03\n      Key: RSA 2048\n  [1] CN=Microsoft Azure RSA TLS Issuing CA 07 (intermediate)\n      Issuer: DigiCert Global Root G2\n      Valid: 2023-06-08 to 2027-06-06\n      Key: RSA 4096\n  [2] CN=DigiCert Global Root G2 (root)\n      Self-signed\n      Valid: 2013-08-01 to 2038-01-15\n      Key: RSA 2048\n  Chain valid: YES\n  OCSP stapling: YES\n"
        "ANSWER: Certificate chain for **microsoft.com** (valid):\n\n| Level | Certificate | Issuer | Expires |\n|-------|------------|--------|---------|\n| Leaf | microsoft.com | Azure RSA CA 07 | Oct 2025 |\n| Intermediate | Azure RSA CA 07 | DigiCert G2 | Jun 2027 |\n| Root | DigiCert Global Root G2 | Self-signed | Jan 2038 |\n\nChain is valid with OCSP stapling enabled."),

    # 3716: multi-step: launch app then configure it
    _mt(3716, "Open Steam and check if there are any game updates",
        "<|im_start|>assistant\n"
        "THOUGHT: G:open Steam check updates | H:none | N:launch then inspect | T:system_control S:1/2\n"
        "ACTION: system_control\n"
        "ACTION_INPUT: {\"action\": \"launch\", \"target\": \"Steam\"}\n"
        "OBSERVATION: Launched Steam (PID: 27200)\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: Steam launched | S:2/2 check for updates via screen\n"
        "ACTION: verify_screen\n"
        "ACTION_INPUT: {\"question\": \"Is Steam showing any game updates available or downloads in progress?\"}\n"
        "OBSERVATION: Steam is open showing the Library view. There are 2 games with update badges: 'Cyberpunk 2077' shows 'Update required (2.1 GB)' and 'Baldur's Gate 3' shows 'Update queued (450 MB)'. No active downloads.\n"
        "ANSWER: Steam is open. You have **2 game updates**:\n\n| Game | Update Size |\n|------|------------|\n| Cyberpunk 2077 | 2.1 GB |\n| Baldur's Gate 3 | 450 MB |\n\nNo downloads running yet. Want me to start them?\n"
        "<|im_end|>"),

    # 3717: delegate error handling improvement
    _tc(3717, "Improve error handling across the API endpoints",
        "THOUGHT: G:improve API error handling | complex cross-cutting concern | T:claude_code\n"
        "ACTION: claude_code\n"
        "ACTION_INPUT: {\"task\": \"Improve error handling in sovereign_titan/api/ endpoints. Add: global exception handler middleware, custom exception classes (NotFoundError, ValidationError, AuthError), consistent error response format {error: {code, message, details}}, proper HTTP status codes, and request ID in error responses.\"}\n"
        "OBSERVATION: Error handling improved:\n- api/exceptions.py: Custom exception classes (NotFound, Validation, Auth, RateLimit)\n- api/error_handler.py: Global middleware catching all exceptions\n- Error format: {\"error\": {\"code\": \"NOT_FOUND\", \"message\": \"...\", \"details\": {...}, \"request_id\": \"...\"}}\n- Updated 18 endpoints to raise proper exceptions\n- Added 10 error handling tests\n"
        "ANSWER: API error handling overhauled:\n\n**New exception classes:** NotFound, Validation, Auth, RateLimit\n\n**Consistent error format:**\n```json\n{\"error\": {\"code\": \"NOT_FOUND\", \"message\": \"...\", \"request_id\": \"abc123\"}}\n```\n\n18 endpoints updated, 10 new tests — all passing."),

    # 3718: open multiple browser tabs
    _mt(3718, "Open my three most used sites",
        "<|im_start|>assistant\n"
        "THOUGHT: G:open top 3 sites | H:none | N:memory + browser | T:memory_search S:1/2\n"
        "ACTION: memory_search\n"
        "ACTION_INPUT: {\"query\": \"most used websites frequently visited\"}\n"
        "OBSERVATION: Memories found:\n1. [2025-03-01] Most visited: github.com, chatgpt.com, youtube.com\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: found top 3 sites | S:2/2 open them all\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"Start-Process 'https://github.com'; Start-Process 'https://chatgpt.com'; Start-Process 'https://youtube.com'\"}\n"
        "OBSERVATION: \n"
        "ANSWER: Opened your top 3 sites:\n1. GitHub\n2. ChatGPT\n3. YouTube\n"
        "<|im_end|>"),

    # 3719: delegate code review
    _tc(3719, "Review the recent changes in the react agent for potential issues",
        "THOUGHT: G:code review react agent | complex analysis task | T:claude_code\n"
        "ACTION: claude_code\n"
        "ACTION_INPUT: {\"task\": \"Review sovereign_titan/agents/react.py for potential issues: race conditions in async code, memory leaks (unbounded caches/lists), error handling gaps, type safety issues, and performance bottlenecks. Focus on the run() and run_streaming() methods.\"}\n"
        "OBSERVATION: Code review findings:\n\nHIGH:\n1. _conversation_history list is unbounded — could grow indefinitely in long sessions. Add max_history limit.\n2. _tool_call_cache dict never evicts entries. Add TTL or LRU eviction.\n\nMEDIUM:\n3. run_streaming() doesn't handle CancelledError — could leave partial state.\n4. _parse_response() uses broad except — should catch specific exceptions.\n\nLOW:\n5. Several magic numbers (timeout=30, max_retries=3) — extract to constants.\n6. Missing type hints on 4 private methods.\n\nNo critical security issues found.\n"
        "ANSWER: Code review of `react.py`:\n\n| Severity | Issue | Location |\n|----------|-------|----------|\n| HIGH | Unbounded conversation history | _conversation_history |\n| HIGH | No cache eviction | _tool_call_cache |\n| MEDIUM | Missing CancelledError handling | run_streaming() |\n| MEDIUM | Broad except clause | _parse_response() |\n| LOW | Magic numbers | Multiple locations |\n| LOW | Missing type hints | 4 private methods |\n\nNo critical security issues. The unbounded history is the most important fix."),
]

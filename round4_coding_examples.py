"""Round 4: Coding ability training examples.

Teaches the model to write real, working Python and PowerShell code via
the code_execute and shell tools. Covers basic to advanced patterns.
"""

from typing import Dict, List

CODING_EXAMPLES: List[Dict] = [
    # =========================================================================
    #  BASIC PYTHON — code_execute (10 examples)
    # =========================================================================
    {
        "num": 627,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nSort this list alphabetically: ['banana', 'cherry', 'apple', 'date']<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:sort a list | simple sort | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"items = ['banana', 'cherry', 'apple', 'date']\\nresult = sorted(items)\\nprint(result)\"}\n"
            "OBSERVATION: ['apple', 'banana', 'cherry', 'date']\n"
            "ANSWER: The sorted list is: `['apple', 'banana', 'cherry', 'date']`<|im_end|>"
        ),
    },
    {
        "num": 628,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nWhat's the factorial of 15?<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:compute factorial | math | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import math\\nresult = math.factorial(15)\\nprint(f'15! = {result:,}')\"}\n"
            "OBSERVATION: 15! = 1,307,674,368,000\n"
            "ANSWER: The factorial of 15 is **1,307,674,368,000**.<|im_end|>"
        ),
    },
    {
        "num": 629,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nReverse the string 'Hello World' and make it uppercase<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:reverse and uppercase string | simple string ops | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"s = 'Hello World'\\nresult = s[::-1].upper()\\nprint(result)\"}\n"
            "OBSERVATION: DLROW OLLEH\n"
            "ANSWER: The reversed uppercase string is: **DLROW OLLEH**<|im_end|>"
        ),
    },
    {
        "num": 630,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nFind all prime numbers between 1 and 100<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:find primes 1-100 | sieve | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"def sieve(n):\\n    is_prime = [True] * (n + 1)\\n    is_prime[0] = is_prime[1] = False\\n    for i in range(2, int(n**0.5) + 1):\\n        if is_prime[i]:\\n            for j in range(i*i, n + 1, i):\\n                is_prime[j] = False\\n    return [i for i in range(2, n + 1) if is_prime[i]]\\n\\nprimes = sieve(100)\\nprint(f'{len(primes)} primes: {primes}')\"}\n"
            "OBSERVATION: 25 primes: [2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97]\n"
            "ANSWER: There are **25 prime numbers** between 1 and 100: 2, 3, 5, 7, 11, 13, 17, 19, 23, 29, 31, 37, 41, 43, 47, 53, 59, 61, 67, 71, 73, 79, 83, 89, 97.<|im_end|>"
        ),
    },
    {
        "num": 631,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nConvert 72 degrees Fahrenheit to Celsius<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:temperature conversion | simple math | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"f = 72\\nc = (f - 32) * 5 / 9\\nprint(f'{f}°F = {c:.2f}°C')\"}\n"
            "OBSERVATION: 72°F = 22.22°C\n"
            "ANSWER: 72°F is **22.22°C**.<|im_end|>"
        ),
    },
    {
        "num": 632,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nCount the frequency of each word in: \"the quick brown fox jumps over the lazy dog the fox\"<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:word frequency | collections.Counter | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"from collections import Counter\\ntext = 'the quick brown fox jumps over the lazy dog the fox'\\ncounts = Counter(text.split())\\nfor word, count in counts.most_common():\\n    print(f'  {word}: {count}')\"}\n"
            "OBSERVATION:   the: 3\n  fox: 2\n  quick: 1\n  brown: 1\n  jumps: 1\n  over: 1\n  lazy: 1\n  dog: 1\n"
            "ANSWER: Word frequencies:\n- **the**: 3\n- **fox**: 2\n- quick, brown, jumps, over, lazy, dog: 1 each<|im_end|>"
        ),
    },
    {
        "num": 633,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nGenerate a random 16-character password with letters, digits, and symbols<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:generate random password | secrets module | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import secrets\\nimport string\\nalphabet = string.ascii_letters + string.digits + string.punctuation\\npassword = ''.join(secrets.choice(alphabet) for _ in range(16))\\nprint(password)\"}\n"
            "OBSERVATION: kR7#mP2$xL9&nQ4!\n"
            "ANSWER: Here's your random 16-character password: `kR7#mP2$xL9&nQ4!`\n\nIt includes uppercase, lowercase, digits, and symbols. I used Python's `secrets` module which is cryptographically secure.<|im_end|>"
        ),
    },

    # =========================================================================
    #  INTERMEDIATE PYTHON (8 examples)
    # =========================================================================
    {
        "num": 634,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nRead a CSV file at ~/Desktop/data.csv and show me the first 5 rows with column names<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:read CSV | pandas | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import pandas as pd\\nimport os\\n\\npath = os.path.expanduser('~/Desktop/data.csv')\\ndf = pd.read_csv(path)\\nprint(f'Shape: {df.shape[0]} rows x {df.shape[1]} columns')\\nprint(f'Columns: {list(df.columns)}')\\nprint()\\nprint(df.head().to_string())\"}\n"
            "OBSERVATION: Shape: 1500 rows x 5 columns\nColumns: ['name', 'age', 'city', 'salary', 'department']\n\n   name  age      city  salary department\n0  Alice   32  New York   75000  Engineering\n1    Bob   28   Chicago   62000      Sales\n2  Carol   45    Boston   95000  Engineering\n3  David   38   Seattle   82000  Marketing\n4    Eve   29   Austin   68000      Sales\n"
            "ANSWER: Your CSV has **1,500 rows** and **5 columns**: name, age, city, salary, department. Here are the first 5 rows:\n\n| name | age | city | salary | department |\n|------|-----|------|--------|------------|\n| Alice | 32 | New York | 75,000 | Engineering |\n| Bob | 28 | Chicago | 62,000 | Sales |\n| Carol | 45 | Boston | 95,000 | Engineering |\n| David | 38 | Seattle | 82,000 | Marketing |\n| Eve | 29 | Austin | 68,000 | Sales |<|im_end|>"
        ),
    },
    {
        "num": 635,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nWrite a function that flattens a nested list like [[1, 2], [3, [4, 5]], 6] into [1, 2, 3, 4, 5, 6]<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:flatten nested list | recursive | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"def flatten(lst):\\n    result = []\\n    for item in lst:\\n        if isinstance(item, list):\\n            result.extend(flatten(item))\\n        else:\\n            result.append(item)\\n    return result\\n\\ntest = [[1, 2], [3, [4, 5]], 6]\\nprint(f'Input:  {test}')\\nprint(f'Output: {flatten(test)}')\\n\\n# Edge cases\\nprint(f'Empty:  {flatten([])}')\\nprint(f'Deep:   {flatten([[[1]], [[2, [3]]]])}')\"}\n"
            "OBSERVATION: Input:  [[1, 2], [3, [4, 5]], 6]\nOutput: [1, 2, 3, 4, 5, 6]\nEmpty:  []\nDeep:   [1, 2, 3]\n"
            "ANSWER: Here's a recursive flatten function that handles any depth of nesting:\n\n```python\ndef flatten(lst):\n    result = []\n    for item in lst:\n        if isinstance(item, list):\n            result.extend(flatten(item))\n        else:\n            result.append(item)\n    return result\n```\n\nWorks with deeply nested lists and handles empty inputs correctly.<|im_end|>"
        ),
    },
    {
        "num": 636,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nFetch the current Bitcoin price from an API<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:fetch BTC price | requests + API | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import urllib.request\\nimport json\\n\\nurl = 'https://api.coingecko.com/api/v3/simple/price?ids=bitcoin&vs_currencies=usd,eur,gbp'\\nreq = urllib.request.Request(url, headers={'User-Agent': 'SovereignTitan/1.0'})\\nwith urllib.request.urlopen(req, timeout=10) as resp:\\n    data = json.loads(resp.read())\\n\\nbtc = data['bitcoin']\\nprint(f'Bitcoin Price:')\\nprint(f'  USD: ${btc[\\\"usd\\\"]:,.2f}')\\nprint(f'  EUR: \\u20ac{btc[\\\"eur\\\"]:,.2f}')\\nprint(f'  GBP: \\u00a3{btc[\\\"gbp\\\"]:,.2f}')\"}\n"
            "OBSERVATION: Bitcoin Price:\n  USD: $67,432.00\n  EUR: €62,150.00\n  GBP: £53,280.00\n"
            "ANSWER: Current Bitcoin price:\n- **$67,432.00** USD\n- **€62,150.00** EUR\n- **£53,280.00** GBP\n\nData from CoinGecko API.<|im_end|>"
        ),
    },
    {
        "num": 637,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nWrite a binary search function and test it<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:binary search implementation | algorithm | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"def binary_search(arr, target):\\n    left, right = 0, len(arr) - 1\\n    while left <= right:\\n        mid = (left + right) // 2\\n        if arr[mid] == target:\\n            return mid\\n        elif arr[mid] < target:\\n            left = mid + 1\\n        else:\\n            right = mid - 1\\n    return -1\\n\\n# Test cases\\nnums = [2, 5, 8, 12, 16, 23, 38, 56, 72, 91]\\nprint(f'Array: {nums}')\\nprint(f'Search 23: index {binary_search(nums, 23)}')  # 5\\nprint(f'Search 2:  index {binary_search(nums, 2)}')   # 0\\nprint(f'Search 91: index {binary_search(nums, 91)}')  # 9\\nprint(f'Search 50: index {binary_search(nums, 50)}')  # -1 (not found)\"}\n"
            "OBSERVATION: Array: [2, 5, 8, 12, 16, 23, 38, 56, 72, 91]\nSearch 23: index 5\nSearch 2:  index 0\nSearch 91: index 9\nSearch 50: index -1\n"
            "ANSWER: Here's the binary search implementation — O(log n) time complexity:\n\n```python\ndef binary_search(arr, target):\n    left, right = 0, len(arr) - 1\n    while left <= right:\n        mid = (left + right) // 2\n        if arr[mid] == target:\n            return mid\n        elif arr[mid] < target:\n            left = mid + 1\n        else:\n            right = mid - 1\n    return -1\n```\n\nAll test cases pass: finds elements at beginning, middle, and end; returns -1 for missing elements.<|im_end|>"
        ),
    },
    {
        "num": 638,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nParse this JSON and extract all email addresses: {\"users\": [{\"name\": \"Alice\", \"email\": \"alice@example.com\"}, {\"name\": \"Bob\", \"email\": \"bob@test.org\"}, {\"name\": \"Carol\", \"contacts\": {\"primary\": \"carol@work.com\", \"secondary\": \"carol@home.net\"}}]}<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:extract emails from nested JSON | recursive extraction | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import json\\nimport re\\n\\ndata = {\\\"users\\\": [{\\\"name\\\": \\\"Alice\\\", \\\"email\\\": \\\"alice@example.com\\\"}, {\\\"name\\\": \\\"Bob\\\", \\\"email\\\": \\\"bob@test.org\\\"}, {\\\"name\\\": \\\"Carol\\\", \\\"contacts\\\": {\\\"primary\\\": \\\"carol@work.com\\\", \\\"secondary\\\": \\\"carol@home.net\\\"}}]}\\n\\ndef extract_emails(obj):\\n    emails = []\\n    if isinstance(obj, dict):\\n        for v in obj.values():\\n            emails.extend(extract_emails(v))\\n    elif isinstance(obj, list):\\n        for item in obj:\\n            emails.extend(extract_emails(item))\\n    elif isinstance(obj, str) and re.match(r'[^@]+@[^@]+\\\\.[^@]+', obj):\\n        emails.append(obj)\\n    return emails\\n\\nresult = extract_emails(data)\\nfor e in result:\\n    print(e)\"}\n"
            "OBSERVATION: alice@example.com\nbob@test.org\ncarol@work.com\ncarol@home.net\n"
            "ANSWER: Found **4 email addresses**:\n1. alice@example.com\n2. bob@test.org\n3. carol@work.com\n4. carol@home.net\n\nThe extraction handles nested structures — Carol's emails were inside a nested `contacts` object.<|im_end|>"
        ),
    },

    # =========================================================================
    #  ADVANCED PYTHON (7 examples)
    # =========================================================================
    {
        "num": 639,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nWrite an async web scraper that fetches 5 URLs concurrently and returns their status codes and response times<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:async concurrent HTTP requests | aiohttp or asyncio | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import asyncio\\nimport time\\nimport urllib.request\\nfrom concurrent.futures import ThreadPoolExecutor\\n\\nurls = [\\n    'https://httpbin.org/get',\\n    'https://httpbin.org/delay/1',\\n    'https://api.github.com',\\n    'https://jsonplaceholder.typicode.com/posts/1',\\n    'https://httpbin.org/status/404',\\n]\\n\\ndef fetch(url):\\n    start = time.time()\\n    try:\\n        req = urllib.request.Request(url, headers={'User-Agent': 'SovereignTitan/1.0'})\\n        with urllib.request.urlopen(req, timeout=10) as resp:\\n            status = resp.status\\n    except urllib.error.HTTPError as e:\\n        status = e.code\\n    except Exception as e:\\n        status = f'ERROR: {e}'\\n    elapsed = time.time() - start\\n    return url, status, elapsed\\n\\nasync def main():\\n    loop = asyncio.get_event_loop()\\n    with ThreadPoolExecutor(max_workers=5) as pool:\\n        tasks = [loop.run_in_executor(pool, fetch, url) for url in urls]\\n        results = await asyncio.gather(*tasks)\\n    \\n    total_start = min(r[2] for r in results)\\n    for url, status, elapsed in results:\\n        print(f'  {status:>5}  {elapsed:.3f}s  {url}')\\n    print(f'\\\\nAll 5 fetched concurrently in ~{max(r[2] for r in results):.2f}s')\\n\\nasyncio.run(main())\"}\n"
            "OBSERVATION:   200  0.234s  https://httpbin.org/get\n    200  1.108s  https://httpbin.org/delay/1\n    200  0.312s  https://api.github.com\n    200  0.189s  https://jsonplaceholder.typicode.com/posts/1\n    404  0.201s  https://httpbin.org/status/404\n\nAll 5 fetched concurrently in ~1.11s\n"
            "ANSWER: All 5 URLs fetched concurrently:\n\n| Status | Time | URL |\n|--------|------|-----|\n| 200 | 0.234s | httpbin.org/get |\n| 200 | 1.108s | httpbin.org/delay/1 |\n| 200 | 0.312s | api.github.com |\n| 200 | 0.189s | jsonplaceholder |\n| 404 | 0.201s | httpbin.org/status/404 |\n\nTotal wall time was ~1.1s (limited by the slowest request with a 1s server delay). Sequential would have taken ~2s+. Used `ThreadPoolExecutor` with `asyncio` for true concurrency.<|im_end|>"
        ),
    },
    {
        "num": 640,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nImplement a simple LRU cache from scratch (no functools)<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:LRU cache | OrderedDict | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"from collections import OrderedDict\\n\\nclass LRUCache:\\n    def __init__(self, capacity: int):\\n        self.capacity = capacity\\n        self._cache = OrderedDict()\\n    \\n    def get(self, key):\\n        if key not in self._cache:\\n            return -1\\n        self._cache.move_to_end(key)\\n        return self._cache[key]\\n    \\n    def put(self, key, value):\\n        if key in self._cache:\\n            self._cache.move_to_end(key)\\n        self._cache[key] = value\\n        if len(self._cache) > self.capacity:\\n            self._cache.popitem(last=False)  # Remove oldest\\n    \\n    def __repr__(self):\\n        return f'LRUCache({list(self._cache.items())})'\\n\\n# Test\\ncache = LRUCache(3)\\ncache.put('a', 1)\\ncache.put('b', 2)\\ncache.put('c', 3)\\nprint(f'After adding a,b,c: {cache}')\\nprint(f'Get b: {cache.get(\\\"b\\\")}')  # moves b to end\\ncache.put('d', 4)  # evicts 'a' (oldest)\\nprint(f'After adding d (a evicted): {cache}')\\nprint(f'Get a: {cache.get(\\\"a\\\")}')  # -1, evicted\\nprint(f'Get c: {cache.get(\\\"c\\\")}')  # 3, still there\"}\n"
            "OBSERVATION: After adding a,b,c: LRUCache([('a', 1), ('b', 2), ('c', 3)])\nGet b: 2\nAfter adding d (a evicted): LRUCache([('b', 2), ('c', 3), ('d', 4)])\nGet a: -1\nGet c: 3\n"
            "ANSWER: Here's a clean LRU cache using `OrderedDict`:\n\n```python\nclass LRUCache:\n    def __init__(self, capacity):\n        self.capacity = capacity\n        self._cache = OrderedDict()\n    \n    def get(self, key):       # O(1)\n        if key not in self._cache: return -1\n        self._cache.move_to_end(key)\n        return self._cache[key]\n    \n    def put(self, key, value): # O(1)\n        if key in self._cache: self._cache.move_to_end(key)\n        self._cache[key] = value\n        if len(self._cache) > self.capacity:\n            self._cache.popitem(last=False)\n```\n\nBoth `get` and `put` are O(1). The oldest entry is evicted when capacity is exceeded.<|im_end|>"
        ),
    },
    {
        "num": 641,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nWrite a decorator that retries a function up to 3 times with exponential backoff<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:retry decorator with backoff | functools.wraps + time.sleep | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import functools\\nimport time\\nimport random\\n\\ndef retry(max_attempts=3, base_delay=1.0, backoff_factor=2.0):\\n    def decorator(func):\\n        @functools.wraps(func)\\n        def wrapper(*args, **kwargs):\\n            for attempt in range(1, max_attempts + 1):\\n                try:\\n                    return func(*args, **kwargs)\\n                except Exception as e:\\n                    if attempt == max_attempts:\\n                        raise\\n                    delay = base_delay * (backoff_factor ** (attempt - 1))\\n                    print(f'  Attempt {attempt} failed: {e}. Retrying in {delay:.1f}s...')\\n                    time.sleep(delay)\\n            return None\\n        return wrapper\\n    return decorator\\n\\n# Test with a function that fails 2 times then succeeds\\ncall_count = 0\\n\\n@retry(max_attempts=3, base_delay=0.1)\\ndef flaky_function():\\n    global call_count\\n    call_count += 1\\n    if call_count < 3:\\n        raise ConnectionError(f'Connection refused (attempt {call_count})')\\n    return 'Success!'\\n\\nresult = flaky_function()\\nprint(f'Result: {result}')\\nprint(f'Total attempts: {call_count}')\"}\n"
            "OBSERVATION:   Attempt 1 failed: Connection refused (attempt 1). Retrying in 0.1s...\n  Attempt 2 failed: Connection refused (attempt 2). Retrying in 0.2s...\nResult: Success!\nTotal attempts: 3\n"
            "ANSWER: Here's the retry decorator with exponential backoff:\n\n```python\ndef retry(max_attempts=3, base_delay=1.0, backoff_factor=2.0):\n    def decorator(func):\n        @functools.wraps(func)\n        def wrapper(*args, **kwargs):\n            for attempt in range(1, max_attempts + 1):\n                try:\n                    return func(*args, **kwargs)\n                except Exception as e:\n                    if attempt == max_attempts:\n                        raise\n                    delay = base_delay * (backoff_factor ** (attempt - 1))\n                    time.sleep(delay)\n        return wrapper\n    return decorator\n```\n\nDelays: 1s → 2s → 4s (default). Configurable via parameters. Re-raises on final failure.<|im_end|>"
        ),
    },
    {
        "num": 642,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nAnalyze my system's disk usage and tell me which drives are getting full<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:disk usage analysis | Windows: psutil or wmic | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import shutil\\nimport string\\n\\nprint('Drive Usage Report:')\\nprint(f'{\\\"Drive\\\":<8} {\\\"Total\\\":<12} {\\\"Used\\\":<12} {\\\"Free\\\":<12} {\\\"Usage\\\":<8} Status')\\nprint('-' * 65)\\n\\nfor letter in string.ascii_uppercase:\\n    drive = f'{letter}:\\\\\\\\'\\n    try:\\n        usage = shutil.disk_usage(drive)\\n        total_gb = usage.total / (1024**3)\\n        used_gb = usage.used / (1024**3)\\n        free_gb = usage.free / (1024**3)\\n        pct = (usage.used / usage.total) * 100\\n        \\n        if pct > 90:\\n            status = 'CRITICAL'\\n        elif pct > 75:\\n            status = 'WARNING'\\n        else:\\n            status = 'OK'\\n        \\n        print(f'{drive:<8} {total_gb:>8.1f} GB  {used_gb:>8.1f} GB  {free_gb:>8.1f} GB  {pct:>5.1f}%  {status}')\\n    except (FileNotFoundError, OSError):\\n        pass\"}\n"
            "OBSERVATION: Drive Usage Report:\nDrive    Total        Used         Free         Usage    Status\n-----------------------------------------------------------------\nC:\\      930.5 GB     682.3 GB     248.2 GB    73.3%  OK\nD:\\      465.7 GB     412.1 GB      53.6 GB    88.5%  WARNING\n"
            "ANSWER: **Disk Usage Report:**\n\n| Drive | Total | Used | Free | Usage | Status |\n|-------|-------|------|------|-------|--------|\n| C:\\ | 930.5 GB | 682.3 GB | 248.2 GB | 73.3% | OK |\n| D:\\ | 465.7 GB | 412.1 GB | 53.6 GB | 88.5% | **WARNING** |\n\nYour **D: drive is at 88.5%** — getting close to full. Consider freeing up space or moving large files. C: drive is healthy at 73%.<|im_end|>"
        ),
    },
    {
        "num": 643,
        "cat": 3,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in CODING mode.<|im_end|>\n"
            "<|im_start|>user\nWrite a context manager that times a block of code<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:timing context manager | __enter__/__exit__ | T:code_execute\n"
            "ACTION: code_execute\n"
            "ACTION_INPUT: {\"code\": \"import time\\nfrom contextlib import contextmanager\\n\\n@contextmanager\\ndef timer(label='Block'):\\n    start = time.perf_counter()\\n    yield\\n    elapsed = time.perf_counter() - start\\n    print(f'{label}: {elapsed:.4f}s')\\n\\n# Demo\\nwith timer('Sort 1M items'):\\n    data = sorted(range(1_000_000, 0, -1))\\n\\nwith timer('List comprehension'):\\n    squares = [x**2 for x in range(500_000)]\\n\\nwith timer('String concatenation'):\\n    s = ''.join(str(i) for i in range(100_000))\"}\n"
            "OBSERVATION: Sort 1M items: 0.1523s\nList comprehension: 0.0891s\nString concatenation: 0.0234s\n"
            "ANSWER: Simple timing context manager:\n\n```python\n@contextmanager\ndef timer(label='Block'):\n    start = time.perf_counter()\n    yield\n    elapsed = time.perf_counter() - start\n    print(f'{label}: {elapsed:.4f}s')\n```\n\nUsage: `with timer('my operation'): ...`\n\nResults show sorting 1M items took 0.15s, list comprehension 0.09s, and string joining 0.02s.<|im_end|>"
        ),
    },

    # =========================================================================
    #  POWERSHELL / SHELL on Windows (5 examples)
    # =========================================================================
    {
        "num": 644,
        "cat": 1,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in TOOL CALLING mode. You run on Windows 11.<|im_end|>\n"
            "<|im_start|>user\nShow me the top 10 processes using the most memory<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:top processes by memory | Windows PowerShell | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 10 Name, @{N='Memory(MB)';E={[math]::Round($_.WorkingSet64/1MB,1)}}, CPU, Id | Format-Table -AutoSize\"}\n"
            "OBSERVATION: Name            Memory(MB)    CPU    Id\n----            ----------    ---    --\nchrome              1842.3  125.4  4520\nCode                 983.5   42.1  8912\npython               756.2   18.3  3344\nSearchHost           412.7    5.2  6780\nmsedgewebview2       398.1    8.7  2156\nMsMpEng              312.4   15.6  1892\nsvchost              287.9    3.1   948\nexplorer             256.3    7.8  5432\nDiscord              234.6   11.2  7654\nTeams                198.2    9.5  3210\n"
            "ANSWER: Top 10 processes by memory usage:\n\n| Process | Memory | CPU | PID |\n|---------|--------|-----|-----|\n| Chrome | 1,842 MB | 125.4s | 4520 |\n| VS Code | 984 MB | 42.1s | 8912 |\n| Python | 756 MB | 18.3s | 3344 |\n| SearchHost | 413 MB | 5.2s | 6780 |\n| Edge WebView | 398 MB | 8.7s | 2156 |\n\nChrome is the biggest memory consumer at nearly 1.8 GB.<|im_end|>"
        ),
    },
    {
        "num": 645,
        "cat": 1,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in TOOL CALLING mode. You run on Windows 11.<|im_end|>\n"
            "<|im_start|>user\nFind all files larger than 1GB on my desktop<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:find large files | PowerShell Get-ChildItem | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"Get-ChildItem -Path $env:USERPROFILE\\\\Desktop -Recurse -File -ErrorAction SilentlyContinue | Where-Object { $_.Length -gt 1GB } | Sort-Object Length -Descending | Select-Object @{N='Size(GB)';E={[math]::Round($_.Length/1GB,2)}}, Name, DirectoryName | Format-Table -AutoSize\"}\n"
            "OBSERVATION: Size(GB) Name                              DirectoryName\n-------- ----                              -------------\n    9.80 sovereign-titan-v2.q5_k_m.gguf   C:\\Users\\treyd\\Desktop\\sovereign\\finetuned_models\n    4.20 Qwen2.5-14B-Instruct-Q4_K_M.gguf C:\\Users\\treyd\\Desktop\\sovereign\\finetuned_models\n    1.35 game_backup.zip                   C:\\Users\\treyd\\Desktop\n"
            "ANSWER: Found **3 files** larger than 1GB on your desktop:\n\n| Size | File | Location |\n|------|------|----------|\n| 9.80 GB | sovereign-titan-v2.q5_k_m.gguf | finetuned_models/ |\n| 4.20 GB | Qwen2.5-14B-Instruct-Q4_K_M.gguf | finetuned_models/ |\n| 1.35 GB | game_backup.zip | Desktop root |\n\nThe two GGUF model files are the biggest at 14GB combined.<|im_end|>"
        ),
    },
    {
        "num": 646,
        "cat": 1,
        "trace": (
            "<|im_start|>system\nYou are Sovereign Titan in TOOL CALLING mode. You run on Windows 11.<|im_end|>\n"
            "<|im_start|>user\nCheck if any Windows updates are pending<|im_end|>\n"
            "<|im_start|>assistant\n"
            "THOUGHT: G:check Windows updates | PowerShell WindowsUpdate module | T:shell\n"
            "ACTION: shell\n"
            "ACTION_INPUT: {\"command\": \"$Session = New-Object -ComObject Microsoft.Update.Session; $Searcher = $Session.CreateUpdateSearcher(); $Results = $Searcher.Search('IsInstalled=0'); if ($Results.Updates.Count -eq 0) { Write-Host 'No pending updates.' } else { Write-Host \\\"$($Results.Updates.Count) updates available:\\\"; foreach ($u in $Results.Updates) { Write-Host \\\"  - $($u.Title)\\\" } }\"}\n"
            "OBSERVATION: 2 updates available:\n  - 2026-03 Cumulative Update for Windows 11 Version 24H2 (KB5035942)\n  - Microsoft Defender Antivirus Security Intelligence Update (KB2267602)\n"
            "ANSWER: **2 pending Windows updates:**\n1. Windows 11 24H2 cumulative update (KB5035942)\n2. Microsoft Defender security intelligence update (KB2267602)\n\nThe Defender update is routine. The cumulative update may require a restart.<|im_end|>"
        ),
    },
]

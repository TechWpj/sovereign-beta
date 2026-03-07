"""Round 5 — Tool Calling Happy Path SFT Examples (Batch 41).

Nums 3800-3819 (20 examples).
Focus: advanced code execution, data transformation, API interactions.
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

    # 3800: fetch and parse JSON API
    _tc(3800, "Get the current ISS position",
        "THOUGHT: G:ISS position | H:none | N:API call | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, json\\ndata = json.loads(urllib.request.urlopen('http://api.open-notify.org/iss-now.json').read())\\npos = data['iss_position']\\nf'ISS Position: {pos[\\\"latitude\\\"]}°N, {pos[\\\"longitude\\\"]}°E\\\\nTimestamp: {data[\\\"timestamp\\\"]}'\"}\n"
        "OBSERVATION: ISS Position: 42.3°N, -71.1°E\\nTimestamp: 1709838600\n"
        "ANSWER: The ISS is currently at **42.3°N, 71.1°W** — that's roughly over Boston, Massachusetts."),

    # 3801: data format conversion
    _tc(3801, "Convert the users.json file to CSV format",
        "THOUGHT: G:JSON to CSV conversion | H:JSON file | N:format transform | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json, csv\\nwith open('users.json') as f:\\n    data = json.load(f)\\nwith open('users.csv', 'w', newline='') as f:\\n    writer = csv.DictWriter(f, fieldnames=data[0].keys())\\n    writer.writeheader()\\n    writer.writerows(data)\\nf'Converted {len(data)} records to users.csv'\"}\n"
        "OBSERVATION: Converted 150 records to users.csv\n"
        "ANSWER: Converted `users.json` → `users.csv` (150 records)."),

    # 3802: web scrape extraction
    _tc(3802, "Get the top headlines from Hacker News",
        "THOUGHT: G:Hacker News headlines | H:none | N:fetch API | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, json\\ntop_ids = json.loads(urllib.request.urlopen('https://hacker-news.firebaseio.com/v0/topstories.json').read())[:10]\\nheadlines = []\\nfor sid in top_ids:\\n    story = json.loads(urllib.request.urlopen(f'https://hacker-news.firebaseio.com/v0/item/{sid}.json').read())\\n    headlines.append(f'{story.get(\\\"score\\\",0):>4}pts | {story[\\\"title\\\"]}')\\n'\\\\n'.join(headlines)\"}\n"
        "OBSERVATION:  423pts | Show HN: I built a local AI assistant that actually works\\n 387pts | The end of Moore's Law is greatly exaggerated\\n 312pts | Rust 2025 Edition announced\\n 298pts | PostgreSQL 17.2 released\\n 276pts | Why SQLite is the most deployed database\\n 245pts | Apple M4 Ultra benchmarks show 30% improvement\\n 231pts | Open source LLMs are catching up to closed models\\n 198pts | The unreasonable effectiveness of simple tokenizers\\n 187pts | Git internals: how objects actually work\\n 165pts | A comprehensive guide to async Python\n"
        "ANSWER: **Top 10 Hacker News stories:**\n\n| Score | Title |\n|-------|-------|\n| 423 | Show HN: I built a local AI assistant that actually works |\n| 387 | The end of Moore's Law is greatly exaggerated |\n| 312 | Rust 2025 Edition announced |\n| 298 | PostgreSQL 17.2 released |\n| 276 | Why SQLite is the most deployed database |\n| 245 | Apple M4 Ultra benchmarks |\n| 231 | Open source LLMs catching up |\n| 198 | Unreasonable effectiveness of simple tokenizers |\n| 187 | Git internals: how objects work |\n| 165 | Comprehensive guide to async Python |"),

    # 3803: text processing pipeline
    _tc(3803, "Count word frequencies in the README file",
        "THOUGHT: G:word frequency analysis | H:text file | N:counter | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from collections import Counter\\nimport re\\nwith open('README.md') as f:\\n    text = f.read().lower()\\nwords = re.findall(r'[a-z]+', text)\\nstop = {'the','a','an','is','in','to','of','and','for','with','on','this','that','it','be','as','or','by','at','from','are','was','not','but','have','has','had','will','can','do','if'}\\nfiltered = [w for w in words if w not in stop and len(w) > 2]\\ntop = Counter(filtered).most_common(10)\\n'\\\\n'.join(f'{w}: {c}' for w, c in top)\"}\n"
        "OBSERVATION: model: 42\\ntool: 38\\nagent: 35\\nreact: 28\\ntitan: 25\\nsovereign: 22\\ngrammar: 18\\ntraining: 16\\nphase: 15\\nrouting: 14\n"
        "ANSWER: Top 10 words in README:\n\n| Word | Count |\n|------|-------|\n| model | 42 |\n| tool | 38 |\n| agent | 35 |\n| react | 28 |\n| titan | 25 |\n| sovereign | 22 |\n| grammar | 18 |\n| training | 16 |\n| phase | 15 |\n| routing | 14 |"),

    # 3804: cron/scheduled task creation
    _tc(3804, "Set up a daily backup at 2 AM",
        "THOUGHT: G:schedule daily backup at 2 AM | H:none | N:scheduled task | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$action = New-ScheduledTaskAction -Execute 'powershell' -Argument '-File C:\\\\backup_script.ps1'\\n$trigger = New-ScheduledTaskTrigger -Daily -At '2:00AM'\\n$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable\\nRegister-ScheduledTask -TaskName 'DailyBackup' -Action $action -Trigger $trigger -Settings $settings\"}\n"
        "OBSERVATION: TaskPath TaskName    State\n-------- --------    -----\n\\        DailyBackup Ready\n"
        "ANSWER: Scheduled **DailyBackup** — runs every day at 2:00 AM. It will start even if the computer was asleep at the scheduled time."),

    # 3805: generate random test data
    _tc(3805, "Generate 100 fake user records for testing",
        "THOUGHT: G:generate fake test data | H:none | N:random data gen | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import random, json, string\\nfirst_names = ['Alice','Bob','Charlie','Diana','Eve','Frank','Grace','Henry','Ivy','Jack']\\nlast_names = ['Smith','Johnson','Williams','Brown','Jones','Garcia','Miller','Davis','Wilson','Taylor']\\ndomains = ['gmail.com','yahoo.com','outlook.com','company.org']\\nusers = []\\nfor i in range(100):\\n    fn = random.choice(first_names)\\n    ln = random.choice(last_names)\\n    users.append({\\n        'id': i+1,\\n        'name': f'{fn} {ln}',\\n        'email': f'{fn.lower()}.{ln.lower()}{random.randint(1,99)}@{random.choice(domains)}',\\n        'age': random.randint(18,65),\\n        'active': random.random() > 0.2\\n    })\\nwith open('test_users.json', 'w') as f:\\n    json.dump(users, f, indent=2)\\nf'Generated {len(users)} users → test_users.json'\"}\n"
        "OBSERVATION: Generated 100 users → test_users.json\n"
        "ANSWER: Generated **100 fake user records** in `test_users.json`. Each has id, name, email, age, and active status."),

    # 3806: pretty print JSON
    _tc(3806, "Format the API response JSON nicely",
        "THOUGHT: G:pretty print JSON | H:JSON file | N:format | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json\\nwith open('api_response.json') as f:\\n    data = json.load(f)\\nformatted = json.dumps(data, indent=2, sort_keys=True)\\nwith open('api_response_formatted.json', 'w') as f:\\n    f.write(formatted)\\nf'Formatted JSON ({len(formatted)} chars) → api_response_formatted.json'\"}\n"
        "OBSERVATION: Formatted JSON (4520 chars) → api_response_formatted.json\n"
        "ANSWER: Formatted `api_response.json` → `api_response_formatted.json` (pretty-printed with 2-space indentation, sorted keys)."),

    # 3807: validate JSON schema
    _tc(3807, "Validate the config.json against a schema",
        "THOUGHT: G:validate JSON schema | H:config file | N:schema validation | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json, jsonschema\\nschema = {\\n    'type': 'object',\\n    'required': ['server', 'model'],\\n    'properties': {\\n        'server': {'type': 'object', 'required': ['host', 'port']},\\n        'model': {'type': 'object', 'required': ['path']}\\n    }\\n}\\nwith open('config.json') as f:\\n    config = json.load(f)\\ntry:\\n    jsonschema.validate(config, schema)\\n    'Config is valid!'\\nexcept jsonschema.ValidationError as e:\\n    f'Validation error: {e.message}'\"}\n"
        "OBSERVATION: Config is valid!\n"
        "ANSWER: `config.json` **passes schema validation** — all required fields (server.host, server.port, model.path) are present."),

    # 3808: SQL query via Python
    _tc(3808, "Query the SQLite database for active users",
        "THOUGHT: G:query SQLite for active users | H:database file | N:SQL query | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import sqlite3\\nconn = sqlite3.connect('app.db')\\ncursor = conn.execute('SELECT name, email, last_login FROM users WHERE active = 1 ORDER BY last_login DESC LIMIT 5')\\nrows = cursor.fetchall()\\nconn.close()\\nresult = 'Active users (most recent):\\\\n'\\nfor name, email, login in rows:\\n    result += f'  {name} <{email}> — {login}\\\\n'\\nresult\"}\n"
        "OBSERVATION: Active users (most recent):\\n  Sarah Chen <sarah@company.com> — 2025-03-07 15:30\\n  Mike Davis <mike@company.com> — 2025-03-07 14:45\\n  Alex Kim <alex@company.com> — 2025-03-07 12:00\\n  Lisa Wang <lisa@company.com> — 2025-03-06 18:30\\n  Tom Brown <tom@company.com> — 2025-03-06 16:15\n"
        "ANSWER: 5 most recently active users:\n\n| Name | Email | Last Login |\n|------|-------|------------|\n| Sarah Chen | sarah@company.com | Today 3:30 PM |\n| Mike Davis | mike@company.com | Today 2:45 PM |\n| Alex Kim | alex@company.com | Today 12:00 PM |\n| Lisa Wang | lisa@company.com | Yesterday 6:30 PM |\n| Tom Brown | tom@company.com | Yesterday 4:15 PM |"),

    # 3809: image metadata extraction
    _tc(3809, "Show me the EXIF data from photo.jpg",
        "THOUGHT: G:extract EXIF data | H:image file | N:metadata | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PIL import Image\\nfrom PIL.ExifTags import TAGS\\nimg = Image.open('photo.jpg')\\nexif = img._getexif()\\nif exif:\\n    data = {TAGS.get(k, k): v for k, v in exif.items() if TAGS.get(k, k) in ['Make','Model','DateTime','ExposureTime','FNumber','ISOSpeedRatings','FocalLength','ImageWidth','ImageLength']}\\n    '\\\\n'.join(f'{k}: {v}' for k, v in data.items())\\nelse:\\n    'No EXIF data found'\"}\n"
        "OBSERVATION: Make: Canon\\nModel: EOS R5\\nDateTime: 2025:03:05 14:30:22\\nExposureTime: (1, 250)\\nFNumber: (28, 10)\\nISOSpeedRatings: 400\\nFocalLength: (70, 1)\n"
        "ANSWER: EXIF data from `photo.jpg`:\n\n| Field | Value |\n|-------|-------|\n| Camera | Canon EOS R5 |\n| Date | March 5, 2025 2:30 PM |\n| Exposure | 1/250s |\n| Aperture | f/2.8 |\n| ISO | 400 |\n| Focal Length | 70mm |"),

    # 3810: environment setup
    _tc(3810, "Set up a .env.example file from my .env",
        "THOUGHT: G:create .env.example from .env | H:.env file | N:strip values | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"lines = []\\nwith open('.env') as f:\\n    for line in f:\\n        line = line.strip()\\n        if '=' in line and not line.startswith('#'):\\n            key = line.split('=')[0]\\n            lines.append(f'{key}=')\\n        else:\\n            lines.append(line)\\nwith open('.env.example', 'w') as f:\\n    f.write('\\\\n'.join(lines) + '\\\\n')\\nf'Created .env.example with {len([l for l in lines if \\\"=\\\" in l])} keys (values stripped)'\"}\n"
        "OBSERVATION: Created .env.example with 8 keys (values stripped)\n"
        "ANSWER: Created `.env.example` with 8 keys — all values stripped. Safe to commit to git."),

    # 3811: network request with auth
    _tc(3811, "Check my GitHub API rate limit",
        "THOUGHT: G:GitHub API rate limit | H:none | N:API call | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, json\\nreq = urllib.request.Request('https://api.github.com/rate_limit')\\nreq.add_header('User-Agent', 'SovereignTitan')\\ndata = json.loads(urllib.request.urlopen(req).read())\\ncore = data['resources']['core']\\nsearch = data['resources']['search']\\nf'Core API: {core[\\\"remaining\\\"]}/{core[\\\"limit\\\"]} remaining\\\\nSearch API: {search[\\\"remaining\\\"]}/{search[\\\"limit\\\"]} remaining'\"}\n"
        "OBSERVATION: Core API: 57/60 remaining\\nSearch API: 9/10 remaining\n"
        "ANSWER: GitHub API rate limits:\n\n| API | Remaining | Limit |\n|-----|-----------|-------|\n| Core | 57 | 60/hr |\n| Search | 9 | 10/min |\n\nYou're within limits. Authenticate with a token to get 5,000 core requests/hr."),

    # 3812: log analysis
    _tc(3812, "Analyze the server log for response time patterns",
        "THOUGHT: G:analyze server response times | H:log file | N:pattern analysis | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import re\\nfrom statistics import mean, median, stdev\\ntimes = []\\nwith open('server_log.txt') as f:\\n    for line in f:\\n        m = re.search(r'response_time=(\\\\d+\\\\.?\\\\d*)ms', line)\\n        if m:\\n            times.append(float(m.group(1)))\\np95 = sorted(times)[int(len(times)*0.95)] if times else 0\\nf'Requests: {len(times)}\\\\nMean: {mean(times):.1f}ms\\\\nMedian: {median(times):.1f}ms\\\\nP95: {p95:.1f}ms\\\\nStd Dev: {stdev(times):.1f}ms\\\\nMin: {min(times):.1f}ms\\\\nMax: {max(times):.1f}ms'\"}\n"
        "OBSERVATION: Requests: 5420\\nMean: 145.3ms\\nMedian: 89.2ms\\nP95: 520.1ms\\nStd Dev: 210.5ms\\nMin: 12.0ms\\nMax: 3200.0ms\n"
        "ANSWER: Server response time analysis (5,420 requests):\n\n| Metric | Value |\n|--------|-------|\n| Mean | 145ms |\n| Median | 89ms |\n| P95 | 520ms |\n| Min | 12ms |\n| Max | 3,200ms |\n\nThe median (89ms) is good, but the P95 (520ms) is high. The max of 3.2s suggests some endpoints are very slow — likely database queries or external API calls."),

    # 3813: XML parsing
    _tc(3813, "Parse the sitemap.xml and list all URLs",
        "THOUGHT: G:parse XML sitemap | H:XML file | N:XML parsing | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import xml.etree.ElementTree as ET\\ntree = ET.parse('sitemap.xml')\\nroot = tree.getroot()\\nns = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}\\nurls = [url.find('sm:loc', ns).text for url in root.findall('sm:url', ns)]\\nf'Found {len(urls)} URLs:\\\\n' + '\\\\n'.join(urls[:10])\"}\n"
        "OBSERVATION: Found 24 URLs:\\nhttps://mysite.com/\\nhttps://mysite.com/about\\nhttps://mysite.com/blog\\nhttps://mysite.com/blog/post-1\\nhttps://mysite.com/blog/post-2\\nhttps://mysite.com/contact\\nhttps://mysite.com/pricing\\nhttps://mysite.com/docs\\nhttps://mysite.com/docs/getting-started\\nhttps://mysite.com/docs/api-reference\n"
        "ANSWER: Found **24 URLs** in sitemap.xml. First 10:\n\n1. `/` (home)\n2. `/about`\n3. `/blog`\n4. `/blog/post-1`\n5. `/blog/post-2`\n6. `/contact`\n7. `/pricing`\n8. `/docs`\n9. `/docs/getting-started`\n10. `/docs/api-reference`"),

    # 3814: environment variable check
    _tc(3814, "What ROCm version is installed?",
        "THOUGHT: G:check ROCm version | H:none | N:env/path check | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"hipconfig --version 2>$null; if (Test-Path 'C:\\\\Program Files\\\\AMD\\\\ROCm') { Get-ChildItem 'C:\\\\Program Files\\\\AMD\\\\ROCm' | Select-Object Name }\"}\n"
        "OBSERVATION: 7.1.0-0\n\nName\n----\n7.1\n"
        "ANSWER: **ROCm 7.1** is installed at `C:\\Program Files\\AMD\\ROCm\\7.1\\`."),

    # 3815: cURL equivalent in PowerShell
    _tc(3815, "Make a POST request to my API with some JSON data",
        "THOUGHT: G:POST request with JSON | H:API endpoint | N:HTTP request | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, json\\ndata = json.dumps({'name': 'test', 'value': 42}).encode()\\nreq = urllib.request.Request('http://localhost:8000/api/items', data=data, method='POST')\\nreq.add_header('Content-Type', 'application/json')\\nresp = urllib.request.urlopen(req)\\nresult = json.loads(resp.read())\\nf'Status: {resp.status}\\\\nResponse: {json.dumps(result, indent=2)}'\"}\n"
        "OBSERVATION: Status: 201\\nResponse: {\\n  \"id\": 15,\\n  \"name\": \"test\",\\n  \"value\": 42,\\n  \"created_at\": \"2025-03-07T15:45:00Z\"\\n}\n"
        "ANSWER: POST request successful:\n\n- Status: **201 Created**\n- Item created with ID 15\n- Server assigned timestamp: 2025-03-07T15:45:00Z"),

    # 3816: diff two directories
    _tc(3816, "Compare the src and src_backup directories",
        "THOUGHT: G:compare two directories | H:two dirs | N:diff | T:shell\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$diff = Compare-Object (Get-ChildItem src -Recurse -File) (Get-ChildItem src_backup -Recurse -File) -Property Name, Length; $diff | Format-Table Name, @{N='Status';E={if ($_.SideIndicator -eq '<=') {'Only in src'} else {'Only in backup'}}}\"}\n"
        "OBSERVATION: Name              Status\n----              ------\nnew_feature.py    Only in src\nold_helper.py     Only in backup\nutils.py          Only in src\nutils.py          Only in backup\n"
        "ANSWER: Differences between `src/` and `src_backup/`:\n\n| File | Status |\n|------|--------|\n| new_feature.py | New (only in src) |\n| old_helper.py | Deleted (only in backup) |\n| utils.py | Modified (different sizes) |"),

    # 3817: generate a QR code
    _tc(3817, "Generate a QR code for my website URL",
        "THOUGHT: G:generate QR code | H:URL | N:QR image | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import qrcode\\nqr = qrcode.make('https://sovereign-titan.dev')\\nqr.save('website_qr.png')\\nimport os\\nf'QR code saved: website_qr.png ({os.path.getsize(\\\"website_qr.png\\\")//1024} KB)'\"}\n"
        "OBSERVATION: QR code saved: website_qr.png (4 KB)\n"
        "ANSWER: Created `website_qr.png` — a QR code linking to https://sovereign-titan.dev. Scan it with any phone camera."),

    # 3818: multi-step: ETL pipeline
    _mt(3818, "Read the raw CSV, clean it, and export as JSON",
        "<|im_start|>assistant\n"
        "THOUGHT: G:ETL pipeline CSV to clean JSON | H:raw CSV | N:read, clean, export | T:code_execute S:1/2\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import pandas as pd\\ndf = pd.read_csv('raw_data.csv')\\nprint(f'Raw: {len(df)} rows, {len(df.columns)} cols')\\nprint(f'Nulls: {df.isnull().sum().to_dict()}')\\nprint(f'Dupes: {df.duplicated().sum()}')\"}\n"
        "OBSERVATION: Raw: 1200 rows, 8 cols\\nNulls: {'name': 0, 'email': 15, 'age': 32, 'city': 5, 'signup_date': 0, 'plan': 8, 'revenue': 12, 'active': 0}\\nDupes: 23\n"
        "<|im_end|>\n"
        "<|im_start|>assistant\n"
        "THOUGHT: 23 dupes, nulls in email/age/city/plan/revenue | S:2/2 clean and export\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import pandas as pd, json\\ndf = pd.read_csv('raw_data.csv')\\ndf = df.drop_duplicates()\\ndf['email'] = df['email'].fillna('unknown@example.com')\\ndf['age'] = df['age'].fillna(df['age'].median())\\ndf['city'] = df['city'].fillna('Unknown')\\ndf['plan'] = df['plan'].fillna('free')\\ndf['revenue'] = df['revenue'].fillna(0)\\ndf.to_json('clean_data.json', orient='records', indent=2)\\nf'Cleaned: {len(df)} rows (removed {1200-len(df)} dupes/nulls) → clean_data.json'\"}\n"
        "OBSERVATION: Cleaned: 1177 rows (removed 23 dupes/nulls) → clean_data.json\n"
        "ANSWER: **ETL complete:**\n\n| Step | Result |\n|------|--------|\n| Raw input | 1,200 rows, 8 columns |\n| Removed duplicates | -23 rows |\n| Filled nulls | email, age, city, plan, revenue |\n| Clean output | 1,177 rows → `clean_data.json` |\n"
        "<|im_end|>"),

    # 3819: benchmark code performance
    _tc(3819, "Benchmark list comprehension vs map() for a million items",
        "THOUGHT: G:benchmark list comp vs map | H:none | N:timing comparison | T:code_execute\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import timeit\\nn = 1_000_000\\nt1 = timeit.timeit('[x*2 for x in range(n)]', globals={'n': n}, number=10)\\nt2 = timeit.timeit('list(map(lambda x: x*2, range(n)))', globals={'n': n}, number=10)\\nwinner = 'list comp' if t1 < t2 else 'map()'\\nf'List comprehension: {t1/10*1000:.1f}ms avg\\\\nmap(): {t2/10*1000:.1f}ms avg\\\\nWinner: {winner} ({abs(t1-t2)/max(t1,t2)*100:.0f}% faster)'\"}\n"
        "OBSERVATION: List comprehension: 45.2ms avg\\nmap(): 62.8ms avg\\nWinner: list comp (28% faster)\n"
        "ANSWER: Benchmark (1M items, 10 iterations):\n\n| Method | Avg Time | Result |\n|--------|----------|--------|\n| List comprehension | 45.2ms | **Winner** |\n| map() + lambda | 62.8ms | 28% slower |\n\nList comprehensions are faster in CPython because they avoid the lambda call overhead."),
]

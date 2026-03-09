"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 41).

Nums 3800-3819 (20 examples).
Focus: advanced code execution, data transformation, API interactions.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt

EXAMPLES: List[Dict] = [

    # 3800: fetch and parse JSON API
    _tc(3800, "Get the current ISS position",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- ISS position is real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with urllib to hit open-notify API. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch on the API URL. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- code_execute can parse JSON and format the response directly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns latitude and longitude of the ISS.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, json\\ndata = json.loads(urllib.request.urlopen('http://api.open-notify.org/iss-now.json').read())\\npos = data['iss_position']\\nf'ISS Position: {pos[\\\"latitude\\\"]}\\u00b0N, {pos[\\\"longitude\\\"]}\\u00b0E\\\\nTimestamp: {data[\\\"timestamp\\\"]}'\"}\n"),

    # 3801: data format conversion
    _tc(3801, "Convert the users.json file to CSV format",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- JSON/CSV conversion is standard, but file structure is unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with json + csv modules. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with pandas. (Risk: Low, heavier dependency)\n"
        "Selection: Option A --- stdlib modules handle flat JSON-to-CSV cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "Assumes JSON is a flat array of objects with consistent keys.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Reads JSON array, writes CSV with headers from first object's keys.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json, csv\\nwith open('users.json') as f:\\n    data = json.load(f)\\nwith open('users.csv', 'w', newline='') as f:\\n    writer = csv.DictWriter(f, fieldnames=data[0].keys())\\n    writer.writeheader()\\n    writer.writerows(data)\\nf'Converted {len(data)} records to users.csv'\"}"),

    # 3802: web scrape extraction
    _tc(3802, "Get the top headlines from Hacker News",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- HN headlines are real-time data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute using HN Firebase API. (Risk: Low, Time: Medium)\n"
        "Option B: web_search for Hacker News top stories. (Risk: Low, less structured)\n"
        "Selection: Option A --- the Firebase API returns structured JSON with scores and titles.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 10 stories with scores and titles.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, json\\ntop_ids = json.loads(urllib.request.urlopen('https://hacker-news.firebaseio.com/v0/topstories.json').read())[:10]\\nheadlines = []\\nfor sid in top_ids:\\n    story = json.loads(urllib.request.urlopen(f'https://hacker-news.firebaseio.com/v0/item/{sid}.json').read())\\n    headlines.append(f'{story.get(\\\"score\\\",0):>4}pts | {story[\\\"title\\\"]}')\\n'\\\\n'.join(headlines)\"}"),

    # 3803: text processing pipeline
    _tc(3803, "Count word frequencies in the README file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- file contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with Counter for word frequency. (Risk: Low, Time: Fast)\n"
        "Option B: shell with awk/sort/uniq pipeline. (Risk: Low, less portable on Windows)\n"
        "Selection: Option A --- Python Counter with stop-word filtering is precise.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 10 non-stop-word frequencies from README.md.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from collections import Counter\\nimport re\\nwith open('README.md') as f:\\n    text = f.read().lower()\\nwords = re.findall(r'[a-z]+', text)\\nstop = {'the','a','an','is','in','to','of','and','for','with','on','this','that','it','be','as','or','by','at','from','are','was','not','but','have','has','had','will','can','do','if'}\\nfiltered = [w for w in words if w not in stop and len(w) > 2]\\ntop = Counter(filtered).most_common(10)\\n'\\\\n'.join(f'{w}: {c}' for w, c in top)\"}"),

    # 3804: cron/scheduled task creation
    _tc(3804, "Set up a daily backup at 2 AM",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- Task Scheduler API is stable\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Register-ScheduledTask. (Risk: Low, Time: Fast)\n"
        "Option B: shell with schtasks /create. (Risk: Low, less structured)\n"
        "Selection: Option A --- PowerShell cmdlets give full control over action, trigger, and settings.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates scheduled task 'DailyBackup' running at 2:00 AM daily.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$action = New-ScheduledTaskAction -Execute 'powershell' -Argument '-File C:\\\\backup_script.ps1'\\n$trigger = New-ScheduledTaskTrigger -Daily -At '2:00AM'\\n$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable\\nRegister-ScheduledTask -TaskName 'DailyBackup' -Action $action -Trigger $trigger -Settings $settings\"}"),

    # 3805: generate random test data
    _tc(3805, "Generate 100 fake user records for testing",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- random data generation is a deterministic coding task\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with random module for custom generation. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with Faker library. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- stdlib random with curated name lists avoids external dependencies.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Generates 100 JSON records with id, name, email, age, active fields.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import random, json, string\\nfirst_names = ['Alice','Bob','Charlie','Diana','Eve','Frank','Grace','Henry','Ivy','Jack']\\nlast_names = ['Smith','Johnson','Williams','Brown','Jones','Garcia','Miller','Davis','Wilson','Taylor']\\ndomains = ['gmail.com','yahoo.com','outlook.com','company.org']\\nusers = []\\nfor i in range(100):\\n    fn = random.choice(first_names)\\n    ln = random.choice(last_names)\\n    users.append({\\n        'id': i+1,\\n        'name': f'{fn} {ln}',\\n        'email': f'{fn.lower()}.{ln.lower()}{random.randint(1,99)}@{random.choice(domains)}',\\n        'age': random.randint(18,65),\\n        'active': random.random() > 0.2\\n    })\\nwith open('test_users.json', 'w') as f:\\n    json.dump(users, f, indent=2)\\nf'Generated {len(users)} users \\u2192 test_users.json'\"}"),

    # 3806: pretty print JSON
    _tc(3806, "Format the API response JSON nicely",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- JSON formatting is stable, but file contents are unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with json.dumps indent=2 sort_keys=True. (Risk: Low, Time: Fast)\n"
        "Option B: shell with python -m json.tool. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- code_execute gives sorted keys and writes to new file.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Reads JSON, pretty-prints with indentation, writes to new file.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json\\nwith open('api_response.json') as f:\\n    data = json.load(f)\\nformatted = json.dumps(data, indent=2, sort_keys=True)\\nwith open('api_response_formatted.json', 'w') as f:\\n    f.write(formatted)\\nf'Formatted JSON ({len(formatted)} chars) \\u2192 api_response_formatted.json'\"}"),

    # 3807: validate JSON schema
    _tc(3807, "Validate the config.json against a schema",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- jsonschema validation is standard, but config structure is unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with jsonschema.validate. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with manual key checks. (Risk: Low, less thorough)\n"
        "Selection: Option A --- jsonschema gives precise validation errors.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 'valid' or a specific validation error message.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import json, jsonschema\\nschema = {\\n    'type': 'object',\\n    'required': ['server', 'model'],\\n    'properties': {\\n        'server': {'type': 'object', 'required': ['host', 'port']},\\n        'model': {'type': 'object', 'required': ['path']}\\n    }\\n}\\nwith open('config.json') as f:\\n    config = json.load(f)\\ntry:\\n    jsonschema.validate(config, schema)\\n    'Config is valid!'\\nexcept jsonschema.ValidationError as e:\\n    f'Validation error: {e.message}'\"}"),

    # 3808: SQL query via Python
    _tc(3808, "Query the SQLite database for active users",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- database contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with sqlite3 module. (Risk: Low, Time: Fast)\n"
        "Option B: shell with sqlite3 CLI tool. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- Python sqlite3 is stdlib and allows formatted output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns active users sorted by last_login descending.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import sqlite3\\nconn = sqlite3.connect('app.db')\\ncursor = conn.execute('SELECT name, email, last_login FROM users WHERE active = 1 ORDER BY last_login DESC LIMIT 5')\\nrows = cursor.fetchall()\\nconn.close()\\nresult = 'Active users (most recent):\\\\n'\\nfor name, email, login in rows:\\n    result += f'  {name} <{email}> \\u2014 {login}\\\\n'\\nresult\"}"),

    # 3809: image metadata extraction
    _tc(3809, "Show me the EXIF data from photo.jpg",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- image metadata is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with PIL EXIF extraction. (Risk: Low, Time: Fast)\n"
        "Option B: shell with exiftool. (Risk: Medium, may not be installed)\n"
        "Selection: Option A --- PIL is likely installed and handles common EXIF tags.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns camera make/model, date, exposure, aperture, ISO, focal length.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"from PIL import Image\\nfrom PIL.ExifTags import TAGS\\nimg = Image.open('photo.jpg')\\nexif = img._getexif()\\nif exif:\\n    data = {TAGS.get(k, k): v for k, v in exif.items() if TAGS.get(k, k) in ['Make','Model','DateTime','ExposureTime','FNumber','ISOSpeedRatings','FocalLength','ImageWidth','ImageLength']}\\n    '\\\\n'.join(f'{k}: {v}' for k, v in data.items())\\nelse:\\n    'No EXIF data found'\"}"),

    # 3810: environment setup
    _tc(3810, "Set up a .env.example file from my .env",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- .env parsing is straightforward, but file contents are unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute to strip values from .env keys. (Risk: Low, Time: Fast)\n"
        "Option B: shell with sed to blank out values. (Risk: Low, sed varies on Windows)\n"
        "Selection: Option A --- Python gives precise control over which lines to strip.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates .env.example with keys only, values stripped.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"lines = []\\nwith open('.env') as f:\\n    for line in f:\\n        line = line.strip()\\n        if '=' in line and not line.startswith('#'):\\n            key = line.split('=')[0]\\n            lines.append(f'{key}=')\\n        else:\\n            lines.append(line)\\nwith open('.env.example', 'w') as f:\\n    f.write('\\\\n'.join(lines) + '\\\\n')\\nf'Created .env.example with {len([l for l in lines if \\\"=\\\" in l])} keys (values stripped)'\"}"),

    # 3811: network request with auth
    _tc(3811, "Check my GitHub API rate limit",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- rate limit usage is runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with urllib to hit /rate_limit endpoint. (Risk: Low, Time: Fast)\n"
        "Option B: shell with gh api rate_limit. (Risk: Low, needs gh auth)\n"
        "Selection: Option A --- urllib works without gh CLI authentication.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns remaining/limit for core and search API.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, json\\nreq = urllib.request.Request('https://api.github.com/rate_limit')\\nreq.add_header('User-Agent', 'SovereignTitan')\\ndata = json.loads(urllib.request.urlopen(req).read())\\ncore = data['resources']['core']\\nsearch = data['resources']['search']\\nf'Core API: {core[\\\"remaining\\\"]}/{core[\\\"limit\\\"]} remaining\\\\nSearch API: {search[\\\"remaining\\\"]}/{search[\\\"limit\\\"]} remaining'\"}"),

    # 3812: log analysis
    _tc(3812, "Analyze the server log for response time patterns",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- log contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with regex + statistics for response time analysis. (Risk: Low, Time: Fast)\n"
        "Option B: shell with awk for pattern extraction. (Risk: Low, awk less portable on Windows)\n"
        "Selection: Option A --- Python statistics module gives mean, median, p95, stdev natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns request count, mean, median, p95, min, max response times.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import re\\nfrom statistics import mean, median, stdev\\ntimes = []\\nwith open('server_log.txt') as f:\\n    for line in f:\\n        m = re.search(r'response_time=(\\\\d+\\\\.?\\\\d*)ms', line)\\n        if m:\\n            times.append(float(m.group(1)))\\np95 = sorted(times)[int(len(times)*0.95)] if times else 0\\nf'Requests: {len(times)}\\\\nMean: {mean(times):.1f}ms\\\\nMedian: {median(times):.1f}ms\\\\nP95: {p95:.1f}ms\\\\nStd Dev: {stdev(times):.1f}ms\\\\nMin: {min(times):.1f}ms\\\\nMax: {max(times):.1f}ms'\"}"),

    # 3813: XML parsing
    _tc(3813, "Parse the sitemap.xml and list all URLs",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- sitemap contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with xml.etree.ElementTree. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Select-Xml. (Risk: Low, PowerShell XML is verbose)\n"
        "Selection: Option A --- Python ElementTree handles namespaced XML cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns total URL count and first 10 URLs from sitemap.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import xml.etree.ElementTree as ET\\ntree = ET.parse('sitemap.xml')\\nroot = tree.getroot()\\nns = {'sm': 'http://www.sitemaps.org/schemas/sitemap/0.9'}\\nurls = [url.find('sm:loc', ns).text for url in root.findall('sm:url', ns)]\\nf'Found {len(urls)} URLs:\\\\n' + '\\\\n'.join(urls[:10])\"}"),

    # 3814: environment variable check
    _tc(3814, "What ROCm version is installed?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- installed software versions are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with hipconfig --version and directory listing. (Risk: Low, Time: Fast)\n"
        "Option B: shell with rocm-smi --version. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- hipconfig + directory listing confirms both version and install path.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns ROCm version number and installation directory.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"hipconfig --version 2>$null; if (Test-Path 'C:\\\\Program Files\\\\AMD\\\\ROCm') { Get-ChildItem 'C:\\\\Program Files\\\\AMD\\\\ROCm' | Select-Object Name }\"}"),

    # 3815: cURL equivalent in PowerShell
    _tc(3815, "Make a POST request to my API with some JSON data",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.5 --- API endpoint behavior is unknown runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with urllib POST request. (Risk: Low, Time: Fast)\n"
        "Option B: shell with Invoke-RestMethod. (Risk: Low, Time: Fast)\n"
        "Selection: Option A --- Python urllib handles JSON encoding and response parsing cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns HTTP status code and JSON response body.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import urllib.request, json\\ndata = json.dumps({'name': 'test', 'value': 42}).encode()\\nreq = urllib.request.Request('http://localhost:8000/api/items', data=data, method='POST')\\nreq.add_header('Content-Type', 'application/json')\\nresp = urllib.request.urlopen(req)\\nresult = json.loads(resp.read())\\nf'Status: {resp.status}\\\\nResponse: {json.dumps(result, indent=2)}'\"}"),

    # 3816: diff two directories
    _tc(3816, "Compare the src and src_backup directories",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- directory contents are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: shell with Compare-Object on directory listings. (Risk: Low, Time: Fast)\n"
        "Option B: shell with robocopy /L for dry-run diff. (Risk: Low, verbose output)\n"
        "Selection: Option A --- Compare-Object gives clean side-by-side comparison.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns files that differ between src/ and src_backup/ with side indicators.\n\n"
        "ACTION: shell\n"
        "ACTION_INPUT: {\"command\": \"$diff = Compare-Object (Get-ChildItem src -Recurse -File) (Get-ChildItem src_backup -Recurse -File) -Property Name, Length; $diff | Format-Table Name, @{N='Status';E={if ($_.SideIndicator -eq '<=') {'Only in src'} else {'Only in backup'}}}\"}"),

    # 3817: generate a QR code
    _tc(3817, "Generate a QR code for my website URL",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- qrcode library API is stable and well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with qrcode library. (Risk: Low, Time: Fast)\n"
        "Option B: web_fetch a QR code API. (Risk: Medium, external dependency)\n"
        "Selection: Option A --- local generation is faster and works offline.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Creates website_qr.png with QR code encoding the URL.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import qrcode\\nqr = qrcode.make('https://sovereign-titan.dev')\\nqr.save('website_qr.png')\\nimport os\\nf'QR code saved: website_qr.png ({os.path.getsize(\\\"website_qr.png\\\")//1024} KB)'\"}"),

    # 3818: multi-step: ETL pipeline
    _mt(3818, "Read the raw CSV, clean it, and export as JSON",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- CSV contents and data quality are unknown\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Read CSV first to assess data quality, then clean and export. (Risk: Low, Time: Medium)\n"
        "Option B: One-shot clean and export. (Risk: Medium, may miss data issues)\n"
        "Selection: Option A --- inspect first to understand nulls and duplicates before cleaning.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns row count, column count, null counts per column, and duplicate count.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import pandas as pd\\ndf = pd.read_csv('raw_data.csv')\\nprint(f'Raw: {len(df)} rows, {len(df.columns)} cols')\\nprint(f'Nulls: {df.isnull().sum().to_dict()}')\\nprint(f'Dupes: {df.duplicated().sum()}')\"}<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: Raw: 1200 rows, 8 cols\nNulls: {'name': 0, 'email': 15, 'age': 32, 'city': 5, 'signup_date': 0, 'plan': 8, 'revenue': 12, 'active': 0}\nDupes: 23<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.85 --- data quality issues identified, cleaning strategy is clear\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: Drop duplicates, fill nulls with sensible defaults, export to JSON. (Risk: Low, Time: Fast)\n"
        "Option B: Drop rows with any nulls. (Risk: High, loses 72 rows of data)\n"
        "Selection: Option A --- filling with defaults preserves data while handling missing values.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Outputs 1177 rows (1200 - 23 dupes) to clean_data.json.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import pandas as pd, json\\ndf = pd.read_csv('raw_data.csv')\\ndf = df.drop_duplicates()\\ndf['email'] = df['email'].fillna('unknown@example.com')\\ndf['age'] = df['age'].fillna(df['age'].median())\\ndf['city'] = df['city'].fillna('Unknown')\\ndf['plan'] = df['plan'].fillna('free')\\ndf['revenue'] = df['revenue'].fillna(0)\\ndf.to_json('clean_data.json', orient='records', indent=2)\\nf'Cleaned: {len(df)} rows (removed {1200-len(df)} dupes/nulls) \\u2192 clean_data.json'\"}<|im_end|>\n"
        "<|im_start|>user\n"
        "OBSERVATION: Cleaned: 1177 rows (removed 23 dupes/nulls) -> clean_data.json<|im_end|>\n"
        "<|im_start|>assistant\n"
        "ANSWER: **ETL complete:**\n\n| Step | Result |\n|------|--------|\n| Raw input | 1,200 rows, 8 columns |\n| Removed duplicates | -23 rows |\n| Filled nulls | email, age, city, plan, revenue |\n| Clean output | 1,177 rows -> `clean_data.json` |\n"
        "<|im_end|>"),

    # 3819: benchmark code performance
    _tc(3819, "Benchmark list comprehension vs map() for a million items",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- benchmark timings are runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with timeit for both approaches. (Risk: Low, Time: Medium)\n"
        "Option B: code_execute with time.time manual measurement. (Risk: Low, less precise)\n"
        "Selection: Option A --- timeit averages multiple runs for reliable comparison.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: List comprehension will be faster due to avoiding lambda overhead.\n\n"
        "ACTION: code_execute\n"
        "ACTION_INPUT: {\"code\": \"import timeit\\nn = 1_000_000\\nt1 = timeit.timeit('[x*2 for x in range(n)]', globals={'n': n}, number=10)\\nt2 = timeit.timeit('list(map(lambda x: x*2, range(n)))', globals={'n': n}, number=10)\\nwinner = 'list comp' if t1 < t2 else 'map()'\\nf'List comprehension: {t1/10*1000:.1f}ms avg\\\\nmap(): {t2/10*1000:.1f}ms avg\\\\nWinner: {winner} ({abs(t1-t2)/max(t1,t2)*100:.0f}% faster)'\"}"),
]

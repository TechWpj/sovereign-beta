"""Round 5 --- Tool Calling Happy Path SFT Examples (Batch 33).

Nums 3640-3659 (20 examples).
Focus: calculator, code execution, data processing, Python computation.
"""

from typing import Dict, List

from r5_common import _SYS_TOOL_CALLING as _SYS, tc as _tc, mt as _mt


EXAMPLES: List[Dict] = [

    # 3640: simple math
    _tc(3640, "What's 15% tip on a $78.50 bill?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- percentage calculation is basic arithmetic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator 78.50 * 0.15. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer directly from mental math. (Risk: Low, but calculator is exact)\n"
        "Selection: Option A --- calculator guarantees precision.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns 11.775.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "78.50 * 0.15"}'),

    # 3641: unit conversion
    _tc(3641, "Convert 72 kilograms to pounds",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- kg-to-lbs conversion factor is a constant (2.20462)\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator 72 * 2.20462. (Risk: Zero, Time: Instant)\n"
        "Option B: Answer from mental math. (Risk: Low, but calculator avoids rounding errors)\n"
        "Selection: Option A --- calculator is exact.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns approximately 158.73.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "72 * 2.20462"}'),

    # 3642: compound interest
    _tc(3642, "How much will $10,000 grow to in 5 years at 7% annual interest compounded monthly?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- compound interest formula is well-known\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with compound interest formula P*(1+r/n)^(n*t). (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute with detailed breakdown. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- single expression handles this cleanly.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns approximately 14176.25.\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "10000 * (1 + 0.07/12)**(12*5)"}'),

    # 3643: statistics with code
    _tc(3643, "Calculate the standard deviation of these numbers: 4, 8, 15, 16, 23, 42",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- standard deviation formula is deterministic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with statistics module for mean, median, and stdev. (Risk: Zero, Time: Fast)\n"
        "Option B: calculator with manual formula. (Risk: Low, but more complex expression)\n"
        "Selection: Option A --- statistics module is purpose-built and gives multiple metrics.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns mean ~18, stdev ~13.3, median 15.5.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import statistics\\ndata = [4, 8, 15, 16, 23, 42]\\nmean = statistics.mean(data)\\nstdev = statistics.stdev(data)\\nmedian = statistics.median(data)\\nf\'Mean: {mean:.2f}\\\\nMedian: {median:.1f}\\\\nStd Dev: {stdev:.2f}\\\\nVariance: {stdev**2:.2f}\'"}'),

    # 3644: mortgage calculation
    _tc(3644, "What's the monthly payment on a $350,000 mortgage at 6.5% for 30 years?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- amortization formula is deterministic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with amortization formula for payment, total, and interest. (Risk: Zero, Time: Fast)\n"
        "Option B: calculator with single expression. (Risk: Low, but less readable)\n"
        "Selection: Option A --- code_execute can show breakdown of total paid vs interest.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Monthly payment approximately $2,212, total interest approximately $446K.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "P = 350000\\nr = 0.065 / 12  # monthly rate\\nn = 30 * 12  # total payments\\npayment = P * (r * (1 + r)**n) / ((1 + r)**n - 1)\\ntotal_paid = payment * n\\ntotal_interest = total_paid - P\\nf\'Monthly payment: ${payment:,.2f}\\\\nTotal paid over 30 years: ${total_paid:,.2f}\\\\nTotal interest: ${total_interest:,.2f}\'"}'),

    # 3645: data analysis with pandas
    _tc(3645, "Analyze this CSV data: sales by region",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- pandas groupby is standard but CSV schema is unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with pandas groupby for aggregated stats. (Risk: Low, Time: Fast)\n"
        "Option B: file_read then manual analysis. (Risk: Low, Time: Slower, two steps)\n"
        "Selection: Option A --- pandas handles groupby aggregation in one step.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns per-region totals, averages, and order counts sorted descending.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'sales_data.csv\')\\nsummary = df.groupby(\'region\').agg(\\n    total_sales=(\'amount\', \'sum\'),\\n    avg_sale=(\'amount\', \'mean\'),\\n    num_orders=(\'amount\', \'count\')\\n).sort_values(\'total_sales\', ascending=False)\\nsummary.to_string()"}'),

    # 3646: generate a chart
    _tc(3646, "Create a bar chart of the top 5 programming languages",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.8 --- matplotlib charting is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with matplotlib horizontal bar chart. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with plotly for interactive chart. (Risk: Medium, plotly may not be installed)\n"
        "Selection: Option A --- matplotlib is guaranteed available and produces clean static charts.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Saves a PNG bar chart with 5 languages ranked by popularity.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import matplotlib.pyplot as plt\\nlanguages = [\'Python\', \'JavaScript\', \'TypeScript\', \'Java\', \'C++\']\\nscores = [100, 95, 82, 78, 68]\\nplt.figure(figsize=(10, 6))\\nbars = plt.barh(languages[::-1], scores[::-1], color=[\'#306998\', \'#F7DF1E\', \'#3178C6\', \'#ED8B00\', \'#00599C\'])\\nplt.xlabel(\'Popularity Score\')\\nplt.title(\'Top 5 Programming Languages (2025)\')\\nfor bar in bars:\\n    plt.text(bar.get_width() + 1, bar.get_y() + bar.get_height()/2, f\'{bar.get_width():.0f}\', va=\'center\')\\nplt.tight_layout()\\nplt.savefig(\'languages_chart.png\', dpi=150)\\n\'Chart saved as languages_chart.png\'"}'),

    # 3647: regex processing
    _tc(3647, "Extract all email addresses from this text file",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- regex email extraction is standard but file contents are unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with re.findall email regex. (Risk: Low, Time: Fast)\n"
        "Option B: file_read then manual inspection. (Risk: Low, Time: Slower, error-prone)\n"
        "Selection: Option A --- code_execute handles read + regex in one step.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns a deduplicated sorted list of email addresses found in the file.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import re\\nwith open(\'contacts.txt\') as f:\\n    text = f.read()\\nemails = list(set(re.findall(r\'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\\\\.[a-zA-Z]{2,}\', text)))\\nemails.sort()\\nf\'Found {len(emails)} unique emails:\\\\n\' + \'\\\\n\'.join(emails)"}'),

    # 3648: JSON processing
    _tc(3648, "Parse the API response and extract the user names",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- JSON parsing is standard but file schema is unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with json.load and list comprehension. (Risk: Low, Time: Fast)\n"
        "Option B: file_read then manual extraction. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- code_execute parses and extracts in one step.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns list of user names from the users array in the JSON.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import json\\nwith open(\'api_response.json\') as f:\\n    data = json.load(f)\\nusers = [u[\'name\'] for u in data[\'users\']]\\nf\'Found {len(users)} users: {users}\'"}'),

    # 3649: date calculation
    _tc(3649, "How many days until Christmas?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- date arithmetic is deterministic given current date\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with datetime delta. (Risk: Zero, Time: Instant)\n"
        "Option B: calculator with manual day count. (Risk: Medium, error-prone)\n"
        "Selection: Option A --- datetime module handles leap years and month lengths.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns the number of days between today and December 25.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import date\\ntoday = date.today()\\nchristmas = date(today.year, 12, 25)\\nif today > christmas:\\n    christmas = date(today.year + 1, 12, 25)\\ndelta = (christmas - today).days\\nf\'{delta} days until Christmas ({christmas})\'"}'),

    # 3650: currency conversion
    _tc(3650, "Convert $500 USD to Euros",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.1 --- exchange rates fluctuate by the minute\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: web_search for current USD/EUR rate. (Risk: Low, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: High, rate is stale)\n"
        "Selection: Option A --- live exchange rate requires web_search.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current conversion of 500 USD to EUR with exchange rate.\n\n"
        "ACTION: web_search\n"
        'ACTION_INPUT: {"query": "500 USD to EUR exchange rate today"}'),

    # 3651: sort and filter data
    _tc(3651, "Sort the employees.csv by salary descending and show top 5",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- pandas sort is standard but CSV schema is unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with pandas sort_values and head. (Risk: Low, Time: Fast)\n"
        "Option B: shell with sort command. (Risk: Medium, less structured output)\n"
        "Selection: Option A --- pandas gives formatted tabular output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns top 5 employees with name, department, and salary descending.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'employees.csv\')\\ntop5 = df.sort_values(\'salary\', ascending=False).head(5)\\ntop5[[\'name\', \'department\', \'salary\']].to_string(index=False)"}'),

    # 3652: BMI calculation
    _tc(3652, "Calculate my BMI. I'm 5'10\" and 170 lbs",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- BMI formula is a fixed equation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: calculator with BMI formula (weight / height^2) * 703. (Risk: Zero, Time: Instant)\n"
        "Option B: code_execute for detailed breakdown. (Risk: Low, Time: Slightly slower)\n"
        "Selection: Option A --- single expression handles this cleanly. 5'10\" = 70 inches.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Calculator returns approximately 24.4 (normal weight range).\n\n"
        "ACTION: calculator\n"
        'ACTION_INPUT: {"expression": "(170 / (70 * 70)) * 703"}'),

    # 3653: scientific calculation
    _tc(3653, "What's the escape velocity of Earth?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- gravitational constants and Earth parameters are fixed\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with physics formula sqrt(2GM/R). (Risk: Zero, Time: Fast)\n"
        "Option B: Answer from parametric knowledge. (Risk: Low, value is well-known)\n"
        "Selection: Option A --- code_execute computes exact value with unit conversions.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns approximately 11.19 km/s with conversions to km/h and mph.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import math\\nG = 6.674e-11  # gravitational constant\\nM = 5.972e24   # Earth mass (kg)\\nR = 6.371e6    # Earth radius (m)\\nv_escape = math.sqrt(2 * G * M / R)\\nf\'Escape velocity: {v_escape:.0f} m/s = {v_escape/1000:.2f} km/s = {v_escape*3.6:.0f} km/h = {v_escape*2.237:.0f} mph\'"}'),

    # 3654: hash a string
    _tc(3654, "Generate the SHA256 hash of 'Sovereign Titan'",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- SHA256 is a deterministic function\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with hashlib SHA256 and MD5. (Risk: Zero, Time: Instant)\n"
        "Option B: shell with certutil. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- code_execute with hashlib is clean and portable.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns deterministic SHA256 and MD5 hex digests of the input string.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import hashlib\\ntext = \'Sovereign Titan\'\\nsha256 = hashlib.sha256(text.encode()).hexdigest()\\nmd5 = hashlib.md5(text.encode()).hexdigest()\\nf\'SHA256: {sha256}\\\\nMD5: {md5}\'"}'),

    # 3655: encode/decode base64
    _tc(3655, "Encode this text in base64: API_KEY=sk-secret-12345",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- base64 encoding is deterministic\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with base64 module. (Risk: Zero, Time: Instant)\n"
        "Option B: shell with certutil or PowerShell. (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- Python base64 module is clean and cross-platform.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns base64-encoded string of the input.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import base64\\ntext = \'API_KEY=sk-secret-12345\'\\nencoded = base64.b64encode(text.encode()).decode()\\nf\'Base64: {encoded}\'"}'),

    # 3656: generate UUIDs
    _tc(3656, "Generate 5 UUIDs",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- UUID generation is a deterministic library call\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with uuid.uuid4() in a loop. (Risk: Zero, Time: Instant)\n"
        "Option B: shell with PowerShell [guid]::NewGuid(). (Risk: Low, Time: Similar)\n"
        "Selection: Option A --- Python uuid module is clean and produces standard v4 UUIDs.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns 5 unique UUID v4 strings.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import uuid\\nuuids = [str(uuid.uuid4()) for _ in range(5)]\\n\'\\\\n\'.join(uuids)"}'),

    # 3657: time zone conversion
    _tc(3657, "What time is it in Tokyo right now?",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.0 --- current time is live runtime data\n"
        "TEMPORAL VARIANCE: HIGH\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with zoneinfo for multi-timezone display. (Risk: Low, Time: Fast)\n"
        "Option B: web_search for current Tokyo time. (Risk: Low, Time: Slower)\n"
        "Selection: Option A --- code_execute with zoneinfo is instant and precise.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns current time in Tokyo JST plus comparison cities.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "from datetime import datetime\\nimport zoneinfo\\nzones = {\'Tokyo\': \'Asia/Tokyo\', \'London\': \'Europe/London\', \'New York\': \'America/New_York\', \'Local\': None}\\nresults = {}\\nfor name, tz in zones.items():\\n    if tz:\\n        t = datetime.now(zoneinfo.ZoneInfo(tz))\\n    else:\\n        t = datetime.now()\\n    results[name] = t.strftime(\'%I:%M %p %Z\')\\nresults"}'),

    # 3658: matrix operations
    _tc(3658, "Multiply these two matrices: [[1,2],[3,4]] and [[5,6],[7,8]]",
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.99 --- matrix multiplication is a deterministic operation\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with numpy matmul. (Risk: Zero, Time: Instant)\n"
        "Option B: calculator with manual element computation. (Risk: Medium, tedious and error-prone)\n"
        "Selection: Option A --- numpy handles matrix math natively.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns [[19,22],[43,50]] with determinant 2.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import numpy as np\\nA = np.array([[1,2],[3,4]])\\nB = np.array([[5,6],[7,8]])\\nresult = A @ B\\nf\'A \\u00d7 B = \\\\n{result}\\\\n\\\\nDeterminant of result: {np.linalg.det(result):.0f}\'"}'),

    # 3659: multi-step: data pipeline
    _mt(3659, "Read the sales CSV, find the best month, and create a chart",
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.7 --- pandas analysis is standard but CSV contents are unknown\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute to read and analyze, then code_execute to chart. (Risk: Low, Time: Moderate)\n"
        "Option B: file_read first, then code_execute. (Risk: Low, Time: Slower, three steps)\n"
        "Selection: Option A --- two-step pipeline: analyze then visualize.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Returns monthly revenue totals with best month identified.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import pandas as pd\\ndf = pd.read_csv(\'monthly_sales.csv\')\\ndf[\'month\'] = pd.to_datetime(df[\'date\']).dt.strftime(\'%B\')\\nmonthly = df.groupby(\'month\')[\'revenue\'].sum().sort_values(ascending=False)\\nf\'Best month: {monthly.index[0]} (${monthly.iloc[0]:,.0f})\\\\n\\\\nAll months:\\\\n{monthly.to_string()}\'"}<|im_end|>\n'
        "<|im_start|>user\n"
        "OBSERVATION: Best month: December ($89,500)\n\nAll months:\nDecember     89500\nNovember     72300\nOctober      61200\nSeptember    58900\nAugust       55400\nJuly         52100\nJune         48700\nMay          45200\nApril        42800\nMarch        39600\nFebruary     35100\nJanuary      31400<|im_end|>\n"
        "<|im_start|>assistant\n"
        "[SYSTEM 2: EPISTEMIC CONFIDENCE ENGINE]\n"
        "PARAMETRIC CONFIDENCE: 0.9 --- have the data, matplotlib charting is standard\n"
        "TEMPORAL VARIANCE: LOW\n\n"
        "[SYSTEM 2: TEST-TIME COMPUTE]\n"
        "Option A: code_execute with matplotlib bar chart highlighting December. (Risk: Low, Time: Fast)\n"
        "Option B: code_execute with plotly interactive chart. (Risk: Medium, plotly may not be installed)\n"
        "Selection: Option A --- matplotlib is guaranteed and produces clean output.\n\n"
        "[INTEGRITY CHECK]\n"
        "No omissions detected.\n\n"
        "[PREDICTIVE ANCHOR]\n"
        "PREDICTION: Saves a bar chart PNG with December highlighted in red.\n\n"
        "ACTION: code_execute\n"
        'ACTION_INPUT: {"code": "import matplotlib.pyplot as plt\\nimport pandas as pd\\nmonths = [\'Jan\',\'Feb\',\'Mar\',\'Apr\',\'May\',\'Jun\',\'Jul\',\'Aug\',\'Sep\',\'Oct\',\'Nov\',\'Dec\']\\nrevenue = [31400,35100,39600,42800,45200,48700,52100,55400,58900,61200,72300,89500]\\nplt.figure(figsize=(12,6))\\nbars = plt.bar(months, revenue, color=\'#4CAF50\')\\nbars[-1].set_color(\'#FF5722\')  # highlight December\\nplt.ylabel(\'Revenue ($)\')\\nplt.title(\'Monthly Revenue \\u2014 2024\')\\nfor i, v in enumerate(revenue):\\n    plt.text(i, v + 1000, f\'${v//1000}K\', ha=\'center\', fontsize=9)\\nplt.tight_layout()\\nplt.savefig(\'revenue_chart.png\', dpi=150)\\n\'Chart saved: revenue_chart.png\'"}<|im_end|>'),
]

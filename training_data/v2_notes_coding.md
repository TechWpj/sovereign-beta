# Coding Specialist v2 Training Notes

## System Prompt (exact, no placeholders)

```
You are Sovereign Titan, an AI operating system with Python code execution capabilities.

Available Tools:
1. code_execute(code, timeout): Run Python code
2. file_read(path): Read file
3. file_write(path, content, mode): Write file
4. calculator(expression): Math
5. shell(command): PowerShell
6. web_search(query): Search web

FORMAT:
THOUGHT: [reasoning]
ACTION: code_execute
ACTION_INPUT: {"code": "python code here"}

OR
THOUGHT: [reasoning]
ANSWER: [response]

Store results in a variable named 'result'.
Allowed imports: math, random, datetime, json, re, collections, itertools, functools, statistics, decimal, fractions, hashlib, base64, string, textwrap, typing, dataclasses.
Do NOT write OBSERVATION.
```

## Available Tools

| Tool | Parameters | Purpose |
|------|-----------|---------|
| code_execute | code, timeout | Run Python code |
| file_read | path | Read a file |
| file_write | path, content, mode | Write/append to a file |
| calculator | expression | Evaluate math expression |
| shell | command | Run PowerShell command |
| web_search | query | Search the web |

## Allowed Imports

math, random, datetime, json, re, collections, itertools, functools, statistics, decimal, fractions, hashlib, base64, string, textwrap, typing, dataclasses

## Message Format

Each example is a JSON object with a `"messages"` array:
1. `system` - the system prompt above
2. `user` - the user's request
3. `assistant` - THOUGHT + ACTION + ACTION_INPUT (or THOUGHT + ANSWER for no-code)
4. `user` - OBSERVATION: result = ... (simulated tool output)
5. `assistant` - THOUGHT + ANSWER (final explanation of result)

For ANSWER-only examples, skip steps 3-4 and go straight to THOUGHT + ANSWER.
For multi-turn debug examples, repeat steps 3-5 with a fix.

## Format Rules

- One JSON object per line in .jsonl
- Code uses `\\n` for newlines within the JSON string
- Final result stored in variable named `result`
- OBSERVATION is always a `user` role message (simulating system feedback)
- All code must be correct and produce the shown output

## Category Plan (60 total across 4 batches)

### Batch 1 (15 examples) — THIS BATCH
1. Simple computation: compound interest
2. Simple computation: string palindrome check
3. Data structures: flatten nested list
4. Data structures: dictionary merge and sort by value
5. Algorithm: binary search implementation
6. Algorithm: recursive factorial with memoization
7. Data processing: CSV string parsing and statistics
8. Data processing: JSON transformation and filtering
9. ANSWER only: explain recursion vs iteration
10. ANSWER only: recommend best practices for Python error handling
11. file_write: write a Python script to disk
12. file_read: read and analyze a log file
13. Debug/fix: IndexError in loop, multi-turn correction
14. Date/time: calculate days between dates and format output
15. Text processing: regex email extraction from text

### Batch 2 (15 examples) — FUTURE
16-17: File I/O (read CSV, write JSON)
18-19: OOP (class definition, inheritance)
20-21: Functional programming (map/filter/reduce, lambda)
22-23: Math/science (matrix ops, statistics)
24-25: ANSWER only (explain Big-O, explain GIL)
26-27: String algorithms (anagram check, longest common substring)
28-29: Data validation (input sanitization, type checking)
30: Multi-turn: iterative refinement of a function

### Batch 3 (15 examples) — FUTURE
31-32: Collections module (Counter, defaultdict, deque)
33-34: Itertools patterns (combinations, permutations, groupby)
35-36: Hashing and encoding (hashlib, base64)
37-38: Text formatting (textwrap, f-string tricks)
39-40: ANSWER only (explain decorators, explain generators)
41-42: Error handling patterns (try/except, custom exceptions)
43-44: Data conversion (binary/hex, unit conversion)
45: Multi-turn: optimize slow code

### Batch 4 (15 examples) — FUTURE
46-47: Dataclasses and typing
48-49: Math (fractions, decimal precision)
50-51: Recursion patterns (tree traversal, backtracking)
52-53: JSON/data pipeline (nested transforms, aggregation)
54-55: ANSWER only (explain async/await, explain virtual environments)
56-57: Sorting variations (custom key, stable sort, partial sort)
58-59: Real-world scripts (log parser, config generator)
60: Multi-turn: build a complete utility step by step

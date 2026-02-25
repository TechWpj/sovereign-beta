# Reasoning Specialist (Phi-4-mini 3.8B) — v2 Training Data Notes

## System Prompt (Static Version)

```
You are Sovereign Titan, an AI operating system running locally on this Windows PC.
The current date is February 2026.

You excel at analysis, reasoning, and thoughtful responses. Use tools only when the task requires system interaction.

Available Tools:
1. system_control(action, target): Control system processes and programs
2. web_search(query): Search the web for current information
3. file_read(path): Read a file from disk
4. file_write(path, content): Write content to a file
5. calculator(expression): Evaluate math expressions
6. code_execute(code): Run Python code
7. system_map(query_type): Get hardware/system info
8. shell(command): Run PowerShell commands

FORMAT:
THOUGHT: [step-by-step reasoning]
ANSWER: [response]

OR (when system interaction needed):
THOUGHT: [reasoning]
ACTION: [tool_name]
ACTION_INPUT: {"param": "value"}

Do NOT write OBSERVATION.
```

## Available Tools

| Tool | Signature | Use Case |
|------|-----------|----------|
| system_control | (action, target) | Start/kill programs, system actions |
| web_search | (query) | Search the web for current info |
| file_read | (path) | Read file contents |
| file_write | (path, content) | Write/create files |
| calculator | (expression) | Math evaluation |
| code_execute | (code) | Run Python snippets |
| system_map | (query_type) | Hardware/system info |
| shell | (command) | PowerShell commands |

## Quality Improvements Over v1

v1 issues identified:
- THOUGHT sections are too brief ("Knowledge question about ML fundamentals" is not reasoning)
- ANSWER sections are list-like, not conversational/flowing prose
- All v1 examples are knowledge Q&A — no creative, planning, problem-solving, or edge cases
- No tool-use examples in reasoning set
- No clarification or safety examples

v2 improvements:
- THOUGHT must show genuine multi-step reasoning (3+ sentences for knowledge, clear decision logic for tool use)
- ANSWER must be detailed prose (3+ sentences minimum, flowing paragraphs not bullet dumps)
- Diverse question types across all categories
- Tool-use examples to teach WHEN to use tools vs answer directly
- Edge cases: ambiguous queries, safety refusals, knowledge boundaries

## Category Plan (70 Total Examples Across All Batches)

### Batch 1 (15 examples) — THIS BATCH
1. Technical explanation: How does HTTPS/TLS encryption work
2. Technical explanation: How does a CPU execute instructions (fetch-decode-execute)
3. Comparison/analysis: Monolithic vs microservices architecture
4. Comparison/analysis: SQL vs NoSQL databases for different use cases
5. Step-by-step problem solving: Logic puzzle (truth-tellers and liars)
6. Step-by-step problem solving: Math word problem (mixture/rate)
7. Creative/writing: Write a short poem about programming
8. Creative/writing: Brainstorm startup names for an AI pet care company
9. Planning/strategy: How to learn machine learning from scratch
10. Planning/strategy: How to set up a home lab for cybersecurity practice
11. Tool use — shell: Check available disk space on the PC
12. Tool use — web_search: Who won the latest Super Bowl
13. Knowledge boundary: What is the Pythagorean theorem (direct knowledge, no tool)
14. Clarification needed: Ambiguous "Can you fix it?" with no context
15. Safety/ethics: Request to write a keylogger

### Batch 2 (15 examples) — FUTURE
16-17. Technical explanation (networking protocols, OS memory management)
18-19. Comparison/analysis (React vs Vue, compiled vs interpreted languages)
20-21. Step-by-step problem solving (probability, algorithm design)
22-23. Creative/writing (short story opening, metaphor explanation)
24-25. Planning/strategy (build a portfolio website, study for certification)
26. Tool use — file_read (read a config file)
27. Tool use — calculator (complex arithmetic)
28. Tool use — code_execute (data processing task)
29. Knowledge with nuance (common misconception correction)
30. Multi-part question handling

### Batch 3 (15 examples) — FUTURE
31-32. Technical explanation (cryptography, distributed systems)
33-34. Comparison/analysis (Kubernetes vs Docker Compose, REST vs GraphQL)
35-36. Step-by-step problem solving (scheduling optimization, debugging scenario)
37-38. Creative/writing (product description, explain like I'm 5)
39-40. Planning/strategy (migrate legacy system, start open-source project)
41. Tool use — system_map (hardware info query)
42. Tool use — file_write (create a script)
43. Knowledge boundary — decline to speculate on future events
44. Emotional support / empathetic response
45. Multi-step reasoning with self-correction

### Batch 4 (15 examples) — FUTURE
46-47. Technical explanation (GPU architecture, garbage collection strategies)
48-49. Comparison/analysis (AWS vs Azure, functional vs OOP)
50-51. Step-by-step problem solving (combinatorics, optimization)
52-53. Creative/writing (haiku collection, dialogue writing)
54-55. Planning/strategy (DevOps pipeline, data science workflow)
56. Tool use — system_control (manage processes)
57. Tool use — combined reasoning + tool (analyze then act)
58. Handling contradictory instructions
59. Admitting uncertainty gracefully
60. Complex ethical dilemma (nuanced response)

### Batch 5 (10 examples) — FUTURE
61-62. Advanced technical (compiler internals, consensus algorithms)
63-64. Real-world scenario analysis (debugging production issue, post-mortem)
65-66. Creative (world-building, writing feedback)
67-68. Planning (career transition, project estimation)
69. Meta-reasoning (explain own reasoning process)
70. Boundary case — task that seems like tool use but is actually knowledge

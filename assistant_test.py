"""High-level assistant capability test battery."""
import json, time, requests, sys

BASE = "http://localhost:8000/v1/chat/completions"
HEADERS = {"Content-Type": "application/json"}


def ask(prompt, stream=False, timeout=60):
    """Send a prompt and return (response_text, metadata, elapsed)."""
    t0 = time.time()
    body = {
        "model": "sovereign-titan",
        "messages": [{"role": "user", "content": prompt}],
        "stream": stream,
        "max_tokens": 512,
    }
    try:
        if not stream:
            r = requests.post(BASE, json=body, headers=HEADERS, timeout=timeout)
            r.raise_for_status()
            data = r.json()
            text = data["choices"][0]["message"]["content"]
            meta = data.get("metadata") or {}
            return text, meta, time.time() - t0
        else:
            r = requests.post(BASE, json=body, headers=HEADERS, timeout=timeout, stream=True)
            r.raise_for_status()
            chunks = []
            status_events = []
            for line in r.iter_lines(decode_unicode=True):
                if not line or not line.startswith("data: "):
                    continue
                payload = line[6:]
                if payload.strip() == "[DONE]":
                    break
                d = json.loads(payload)
                delta = d["choices"][0].get("delta", {})
                if delta.get("status"):
                    status_events.append(delta["status"])
                if delta.get("content"):
                    chunks.append(delta["content"])
            text = "".join(chunks)
            meta = {"status_events": status_events}
            return text, meta, time.time() - t0
    except Exception as e:
        return f"ERROR: {e}", {}, time.time() - t0


def check(name, prompt, validators, stream=False, timeout=60):
    """Run a test and print result."""
    text, meta, elapsed = ask(prompt, stream=stream, timeout=timeout)

    passed = True
    failures = []
    for desc, fn in validators:
        try:
            if not fn(text, meta):
                passed = False
                failures.append(desc)
        except Exception as e:
            passed = False
            failures.append(f"{desc} (exception: {e})")

    status = "PASS" if passed else "FAIL"
    icon = "+" if passed else "-"
    print(f"  [{icon}] {name} ({elapsed:.1f}s) -> {status}")
    if not passed:
        print(f"      Failures: {', '.join(failures)}")
        print(f"      Response: {text[:200]}...")
    return passed


def main():
    print("=" * 70)
    print("SOVEREIGN TITAN - HIGH-LEVEL ASSISTANT TEST BATTERY")
    print("=" * 70)
    results = {}

    # -- Category 1: Knowledge & Conversational --
    print("\n[1] KNOWLEDGE & CONVERSATIONAL")
    results["greeting"] = check(
        "Greeting response",
        "Hello, how are you today?",
        [
            ("has response", lambda t, m: len(t) > 10),
            ("not error", lambda t, m: "ERROR" not in t.upper()[:20]),
        ],
    )
    results["factual"] = check(
        "Factual knowledge",
        "What is photosynthesis?",
        [
            ("mentions light/sun", lambda t, m: any(w in t.lower() for w in ["light", "sun", "solar"])),
            ("mentions plant/leaf", lambda t, m: any(w in t.lower() for w in ["plant", "leaf", "leaves", "chloro"])),
        ],
    )
    results["opinion"] = check(
        "Opinion/analysis question",
        "What are the pros and cons of remote work?",
        [
            ("has substance", lambda t, m: len(t) > 50),
            ("mentions pros or benefits", lambda t, m: any(w in t.lower() for w in ["pro", "benefit", "advantage", "flexibility"])),
        ],
    )

    # -- Category 2: Math & Calculation --
    print("\n[2] MATH & CALCULATION")
    results["basic_math"] = check(
        "Basic arithmetic",
        "What is 1547 * 382?",
        [
            ("correct answer 590954", lambda t, m: "590954" in t.replace(",", "").replace(" ", "")),
        ],
    )
    results["square_root"] = check(
        "Square root (natural language)",
        "What is the square root of 144?",
        [
            ("answer is 12", lambda t, m: "12" in t),
            ("not web search", lambda t, m: m.get("route") != "search_only"),
        ],
    )
    results["factorial"] = check(
        "Factorial",
        "Calculate 10 factorial",
        [
            ("answer 3628800", lambda t, m: "3628800" in t.replace(",", "")),
        ],
    )
    results["word_math"] = check(
        "Natural language math",
        "What is 25 plus 37?",
        [
            ("answer 62", lambda t, m: "62" in t),
        ],
    )

    # -- Category 3: Time & System Info --
    print("\n[3] TIME & SYSTEM INFO")
    results["time"] = check(
        "Current time",
        "What time is it?",
        [
            ("has time format", lambda t, m: any(c in t for c in [":", "AM", "PM", "am", "pm"])),
        ],
    )
    results["date"] = check(
        "Current date",
        "What is todays date?",
        [
            ("has 2026 or Feb", lambda t, m: any(w in t for w in ["2026", "Feb", "february"])),
        ],
    )
    results["sysinfo"] = check(
        "System hardware",
        "What GPU do I have?",
        [
            ("mentions AMD or Radeon or 7900", lambda t, m: any(w in t for w in ["AMD", "Radeon", "7900", "amd", "radeon"])),
        ],
        timeout=30,
    )

    # -- Category 4: Web Search --
    print("\n[4] WEB SEARCH")
    results["web_search"] = check(
        "Web search query",
        "Search for the latest news about artificial intelligence",
        [
            ("has content", lambda t, m: len(t) > 30),
            ("mentions AI topic", lambda t, m: any(w in t.lower() for w in ["ai", "artificial", "intelligence", "model", "tech"])),
        ],
        timeout=45,
    )

    # -- Category 5: App & URL Control --
    print("\n[5] APP & URL CONTROL")
    results["open_website"] = check(
        "Open a website",
        "Open youtube",
        [
            ("acknowledges action", lambda t, m: any(w in t.lower() for w in ["open", "youtube", "chrome", "launched", "navigat"])),
        ],
    )

    # -- Category 6: Creative Tasks --
    print("\n[6] CREATIVE TASKS")
    results["short_story"] = check(
        "Creative writing",
        "Write a very short 3-sentence story about a robot learning to paint.",
        [
            ("has narrative content", lambda t, m: len(t) > 50),
            ("mentions robot or paint", lambda t, m: any(w in t.lower() for w in ["robot", "paint", "brush", "canvas", "art"])),
            ("not meta-analysis", lambda t, m: "phase" not in t.lower()[:100] and "analysis" not in t.lower()[:100]),
        ],
    )
    results["poem"] = check(
        "Poetry",
        "Write a haiku about the ocean.",
        [
            ("has content", lambda t, m: len(t) > 10),
            ("mentions ocean/sea/wave", lambda t, m: any(w in t.lower() for w in ["ocean", "sea", "wave", "water", "tide", "shore"])),
        ],
    )

    # -- Category 7: Streaming Status --
    print("\n[7] STREAMING")
    results["stream_calc"] = check(
        "Streaming with calculator",
        "Use the calculator to compute 15 * 27",
        [
            ("correct answer 405", lambda t, m: "405" in t),
            ("has status events", lambda t, m: len(m.get("status_events", [])) > 0),
        ],
        stream=True,
    )
    results["stream_search"] = check(
        "Streaming web search",
        "Search for the tallest building in the world",
        [
            ("has content", lambda t, m: len(t) > 20),
            ("has status events", lambda t, m: len(m.get("status_events", [])) > 0),
        ],
        stream=True,
        timeout=45,
    )

    # -- Category 8: External AI (will fail without keys, but should give clear error) --
    print("\n[8] EXTERNAL AI ROUTING")
    results["ask_gemini"] = check(
        "Ask Gemini (routing test)",
        "Ask gemini what is the meaning of life",
        [
            ("routes to external_ai", lambda t, m: any(w in t.upper() for w in ["GEMINI", "API", "KEY", "TITAN_GEMINI"])),
        ],
    )
    results["ask_claude"] = check(
        "Ask Claude (routing test)",
        "Ask claude to explain quantum computing",
        [
            ("routes to external_ai", lambda t, m: any(w in t.upper() for w in ["CLAUDE", "API", "KEY", "TITAN_CLAUDE"])),
        ],
    )

    # -- Category 9: Edge Cases & Routing --
    print("\n[9] EDGE CASES & ROUTING")
    results["clipboard_not_search"] = check(
        "Clipboard (not web search)",
        "What is on my clipboard?",
        [
            ("not search results", lambda t, m: "search" not in t.lower()[:50] or "clipboard" in t.lower()),
        ],
    )
    results["multi_step"] = check(
        "Multi-step instruction",
        "Search for OpenAI website and open it",
        [
            ("acknowledges action", lambda t, m: any(w in t.lower() for w in ["open", "openai", "chrome", "navigat", "found"])),
        ],
        timeout=45,
    )

    # -- Summary --
    print("\n" + "=" * 70)
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    failed = total - passed
    pct = (passed / total * 100) if total else 0
    print(f"RESULTS: {passed}/{total} passed ({pct:.0f}%)")
    if failed:
        print(f"FAILED: {', '.join(k for k, v in results.items() if not v)}")
    print("=" * 70)


if __name__ == "__main__":
    main()

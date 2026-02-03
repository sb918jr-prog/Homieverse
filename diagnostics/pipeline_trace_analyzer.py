import re
import sys
import json
from datetime import datetime
from collections import defaultdict

BANNER = """
===========================================================
        HOMIEVERSE OS — PIPELINE TRACE ANALYZER
===========================================================
"""

# Clean, correct regex patterns (your pasted version had broken newlines)
EVENT_PATTERNS = {
    "register": re.compile(r"

\[WS\]

\s+Registered:\s+(\w+)"),
    "task_sent": re.compile(r"

\[WS\]

\s+TASK\s+→\s+(\w+)"),
    "response": re.compile(r"

\[WS\]

\s+RESPONSE\s+←\s+(\w+)"),
    "commander_send": re.compile(r"COMMANDER\s+→\s+BOT"),
    "commander_recv": re.compile(r"BOT\s+→\s+COMMANDER"),
    "planner_plan": re.compile(r"\"action\":\s*\"plan_goal\""),
    "architect_exec": re.compile(r"\"bot\":\s*\"architect\""),
    "synth_summary": re.compile(r"\"action\":\s*\"synthesize_results\""),
    "self_heal": re.compile(r"

\[SELF-?HEAL\]

\s+(\w+)\s+crashed"),
}

def parse_timestamp(line: str):
    """Extract ISO timestamp prefix."""
    match = re.match(r"(\d{4}-\d{2}-\d{2}[^[]+)", line)
    if match:
        raw = match.group(1).strip().replace(",", ".")
        try:
            return datetime.fromisoformat(raw)
        except:
            return None
    return None

def classify_event(line: str):
    for evt, pattern in EVENT_PATTERNS.items():
        m = pattern.search(line)
        if m:
            return evt, m.groups()
    return None, None

def load_trace(path: str):
    events = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            ts = parse_timestamp(line)
            evt, data = classify_event(line)
            events.append({
                "timestamp": ts,
                "event": evt,
                "data": data,
                "raw": line.strip()
            })
    return events

def build_pipeline_graph(events):
    graph = []
    current_task = None

    for e in events:
        if e["event"] == "task_sent":
            current_task = {
                "target": e["data"][0],
                "start": e["timestamp"],
                "responses": [],
                "raw": []
            }
            graph.append(current_task)

        if current_task:
            current_task["raw"].append(e["raw"])

        if e["event"] == "response" and current_task:
            current_task["responses"].append({
                "bot": e["data"][0],
                "timestamp": e["timestamp"],
                "raw": e["raw"]
            })

    return graph

def detect_failures(events):
    failures = []
    for e in events:
        if e["event"] == "self_heal":
            failures.append({
                "bot": e["data"][0],
                "timestamp": e["timestamp"],
                "raw": e["raw"]
            })
    return failures

def export_signature(events, graph, failures):
    """Generate current_signature.json for the dashboard."""
    signature = {
        "task_order": [t["target"] for t in graph],
        "response_order": [
            r["bot"] for t in graph for r in t["responses"]
        ],
        "registrations": sorted({
            e["data"][0] for e in events if e["event"] == "register"
        }),
        "crashes": {}
    }

    # Count crashes per bot
    crash_counts = defaultdict(int)
    for f in failures:
        crash_counts[f["bot"]] += 1

    signature["crashes"] = dict(crash_counts)

    with open("current_signature.json", "w") as f:
        json.dump(signature, f, indent=4)

def print_summary(events, graph, failures):
    print(BANNER)

    print("REGISTERED BOTS:")
    bots = sorted({e["data"][0] for e in events if e["event"] == "register"})
    for b in bots:
        print(f"  • {b}")
    print()

    print("PIPELINE TASKS:")
    for task in graph:
        print(f"  → Task sent to: {task['target']}")
        print(f"    Started: {task['start']}")
        if task["responses"]:
            for r in task["responses"]:
                print(f"      ← Response from {r['bot']} at {r['timestamp']}")
        else:
            print("      ⚠ No responses recorded")
        print()

    print("BOT FAILURES (SELF‑HEAL EVENTS):")
    if not failures:
        print("  None detected.")
    else:
        for f in failures:
            print(f"  ⚠ {f['bot']} crashed at {f['timestamp']}")
    print()

    print("RAW TIMELINE (EVENT ORDER):")
    for e in events:
        ts = e["timestamp"] or "NO‑TS"
        evt = e["event"] or "unknown"
        print(f"  [{ts}] {evt}: {e['raw']}")
    print()

def main():
    if len(sys.argv) < 2:
        print("Usage: python pipeline_trace_analyzer.py <path_to_log>")
        sys.exit(1)

    path = sys.argv[1]
    events = load_trace(path)
    graph = build_pipeline_graph(events)
    failures = detect_failures(events)

    print_summary(events, graph, failures)
    export_signature(events, graph, failures)

if __name__ == "__main__":
    main()

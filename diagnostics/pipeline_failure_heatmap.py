
import re
import sys
import json
from datetime import datetime
from collections import defaultdict

# Clean regex — your pasted version had broken newlines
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
    "self_heal": re.compile(r"

\[SELF.?HEAL\]

\s+(\w+)"),
}

def parse_timestamp(line: str):
    m = re.match(r"(\d{4}-\d{2}-\d{2}[^[]+)", line)
    if not m:
        return None
    raw = m.group(1).strip().replace(",", ".")
    try:
        return datetime.fromisoformat(raw)
    except:
        return None

def classify_event(line: str):
    for evt, pattern in EVENT_PATTERNS.items():
        m = pattern.search(line)
        if m:
            return evt, m.group(1)
    return None, None

def load_events(path: str):
    events = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.rstrip("\n")
            ts = parse_timestamp(line)
            evt, actor = classify_event(line)
            events.append({
                "timestamp": ts,
                "event": evt,
                "actor": actor,
                "raw": line,
            })
    events.sort(key=lambda e: e["timestamp"] or datetime.max)
    return events

def analyze_failures(events):
    registered = set()
    tasks_sent = defaultdict(int)
    responses = defaultdict(int)
    crashes = defaultdict(int)

    for e in events:
        evt = e["event"]
        actor = e["actor"]

        if evt == "register" and actor:
            registered.add(actor)

        if evt == "task_sent" and actor:
            tasks_sent[actor] += 1

        if evt == "response" and actor:
            responses[actor] += 1

        if evt == "self_heal" and actor:
            crashes[actor] += 1

    # Missing responses
    missing = {}
    for bot, count in tasks_sent.items():
        r = responses.get(bot, 0)
        missing[bot] = max(0, count - r)

    # Build heatmap
    heatmap = {}
    all_bots = sorted(registered | set(tasks_sent.keys()) | set(crashes.keys()))
    for bot in all_bots:
        c = crashes.get(bot, 0)
        m = missing.get(bot, 0)
        t = tasks_sent.get(bot, 0)
        score = c * 3 + m * 2
        heatmap[bot] = {
            "registered": bot in registered,
            "tasks": t,
            "responses": responses.get(bot, 0),
            "missing_responses": m,
            "crashes": c,
            "failure_score": score,
        }

    return heatmap

def bar(score, max_score, width=20):
    if max_score <= 0:
        return ""
    filled = int((score / max_score) * width)
    return "█" * filled + " " * (width - filled)

def print_heatmap(heatmap):
    print("\n===========================================================")
    print("        HOMIEVERSE OS — PIPELINE FAILURE HEATMAP")
    print("===========================================================\n")

    if not heatmap:
        print("No data found.")
        return

    max_score = max(v["failure_score"] for v in heatmap.values()) or 1

    print(f"{'BOT':<15} {'REG':<4} {'TASKS':<6} {'RESP':<6} {'MISS':<6} {'CRASH':<6} {'SCORE':<6} HEAT")
    print("-" * 80)

    for bot, stats in sorted(heatmap.items(), key=lambda x: x[1]["failure_score"], reverse=True):
        reg = "Y" if stats["registered"] else "N"
        line = (
            f"{bot:<15} "
            f"{reg:<4} "
            f"{stats['tasks']:<6} "
            f"{stats['responses']:<6} "
            f"{stats['missing_responses']:<6} "
            f"{stats['crashes']:<6} "
            f"{stats['failure_score']:<6} "
            f"{bar(stats['failure_score'], max_score)}"
        )
        print(line)

    print("\nLegend:")
    print("  REG   = Registered with WebSocket server")
    print("  TASKS = Tasks sent to this bot")
    print("  RESP  = Responses received from this bot")
    print("  MISS  = Tasks with no matching response")
    print("  CRASH = Self‑healing crash/restart events")
    print("  SCORE = 3*CRASH + 2*MISS (higher = worse)")
    print()

def export_json(heatmap):
    with open("failure_heatmap.json", "w") as f:
        json.dump(heatmap, f, indent=4)

def main():
    if len(sys.argv) < 2:
        print("Usage: python pipeline_failure_heatmap.py <path_to_pipeline_trace.log>")
        sys.exit(1)

    path = sys.argv[1]
    events = load_events(path)
    heatmap = analyze_failures(events)

    print_heatmap(heatmap)
    export_json(heatmap)

if __name__ == "__main__":
    main()

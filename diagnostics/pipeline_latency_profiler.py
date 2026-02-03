import re
import sys
import json
from datetime import datetime
from statistics import mean, median

# Clean regex (your pasted version had broken newlines)
EVENT_PATTERNS = {
    "task_sent": re.compile(r"

\[WS\]

\s+TASK\s+→\s+(\w+)"),
    "response": re.compile(r"

\[WS\]

\s+RESPONSE\s+←\s+(\w+)"),
}

def parse_timestamp(line: str):
    # ISO-like prefix: "2026-02-02 10:34:12,345 [WS] ..."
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
            ts = parse_timestamp(line)
            evt, actor = classify_event(line)
            events.append({
                "timestamp": ts,
                "event": evt,
                "actor": actor,
                "raw": line.strip()
            })
    events.sort(key=lambda e: e["timestamp"] or datetime.max)
    return events

def compute_latencies(events):
    """
    Match TASK → bot with RESPONSE ← bot
    """
    pending = {}
    latencies = []

    for e in events:
        if e["event"] == "task_sent":
            pending[e["actor"]] = e["timestamp"]

        if e["event"] == "response":
            bot = e["actor"]
            if bot in pending and pending[bot]:
                start = pending[bot]
                end = e["timestamp"]
                if start and end:
                    delta = (end - start).total_seconds()
                    latencies.append({
                        "bot": bot,
                        "start": start,
                        "end": end,
                        "latency": delta,
                        "raw_start": start.isoformat(sep=" "),
                        "raw_end": end.isoformat(sep=" "),
                    })
                pending[bot] = None

    return latencies

def summarize(latencies):
    if not latencies:
        return None

    per_bot = {}
    for entry in latencies:
        bot = entry["bot"]
        per_bot.setdefault(bot, []).append(entry["latency"])

    summary = {
        "overall": {
            "count": len(latencies),
            "avg": mean(l["latency"] for l in latencies),
            "median": median(l["latency"] for l in latencies),
            "max": max(l["latency"] for l in latencies),
            "min": min(l["latency"] for l in latencies),
        },
        "per_bot": {
            bot: {
                "count": len(vals),
                "avg": mean(vals),
                "median": median(vals),
                "max": max(vals),
                "min": min(vals),
            }
            for bot, vals in per_bot.items()
        },
        "slowest_events": sorted(latencies, key=lambda x: x["latency"], reverse=True)[:5],
    }

    return summary

def print_report(summary):
    print("\n===========================================================")
    print("        HOMIEVERSE OS — PIPELINE LATENCY PROFILER")
    print("===========================================================\n")

    overall = summary["overall"]
    print("OVERALL LATENCY:")
    print(f"  Count:   {overall['count']}")
    print(f"  Avg:     {overall['avg']:.3f}s")
    print(f"  Median:  {overall['median']:.3f}s")
    print(f"  Max:     {overall['max']:.3f}s")
    print(f"  Min:     {overall['min']:.3f}s")
    print()

    print("PER‑BOT LATENCY:")
    for bot, stats in summary["per_bot"].items():
        print(f"  {bot}:")
        print(f"    Count:   {stats['count']}")
        print(f"    Avg:     {stats['avg']:.3f}s")
        print(f"    Median:  {stats['median']:.3f}s")
        print(f"    Max:     {stats['max']:.3f}s")
        print(f"    Min:     {stats['min']:.3f}s")
    print()

    print("SLOWEST EVENTS:")
    for e in summary["slowest_events"]:
        print(f"  {e['bot']} — {e['latency']:.3f}s")
        print(f"    Start: {e['raw_start']}")
        print(f"    End:   {e['raw_end']}")
        print()

def export_json(summary):
    """Write latency_summary.json for the Unified Diagnostics Dashboard."""
    with open("latency_summary.json", "w") as f:
        json.dump(summary, f, indent=4)

def main():
    if len(sys.argv) < 2:
        print("Usage: python pipeline_latency_profiler.py <path_to_pipeline_trace.log>")
        sys.exit(1)

    path = sys.argv[1]
    events = load_events(path)
    latencies = compute_latencies(events)

    if not latencies:
        print("No latency events detected.")
        return

    summary = summarize(latencies)
    print_report(summary)
    export_json(summary)

if __name__ == "__main__":
    main()

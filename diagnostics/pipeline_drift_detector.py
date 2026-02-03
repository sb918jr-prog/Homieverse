
import re
import sys
import json
from datetime import datetime
from collections import defaultdict

# Clean regex — your pasted version had broken newlines
EVENT_PATTERNS = {
    "task_sent": re.compile(r"

\[WS\]

\s+TASK\s+→\s+(\w+)"),
    "response": re.compile(r"

\[WS\]

\s+RESPONSE\s+←\s+(\w+)"),
    "self_heal": re.compile(r"

\[SELF.?HEAL\]

\s+(\w+)"),
    "register": re.compile(r"

\[WS\]

\s+Registered:\s+(\w+)"),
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
            ts = parse_timestamp(line)
            evt, actor = classify_event(line)
            events.append({
                "timestamp": ts,
                "event": evt,
                "actor": actor,
                "raw": line.strip(),
            })
    events.sort(key=lambda e: e["timestamp"] or datetime.max)
    return events

def extract_pipeline_signature(events):
    signature = {
        "task_order": [],
        "response_order": [],
        "registrations": [],
        "crashes": defaultdict(int),
    }

    for e in events:
        if e["event"] == "register":
            signature["registrations"].append(e["actor"])

        if e["event"] == "task_sent":
            signature["task_order"].append(e["actor"])

        if e["event"] == "response":
            signature["response_order"].append(e["actor"])

        if e["event"] == "self_heal":
            signature["crashes"][e["actor"]] += 1

    signature["crashes"] = dict(signature["crashes"])
    return signature

def compare_signatures(baseline, current):
    drift = {
        "task_order_drift": [],
        "response_order_drift": [],
        "registration_drift": [],
        "crash_drift": [],
        "has_drift": False,
    }

    if baseline["task_order"] != current["task_order"]:
        drift["task_order_drift"] = {
            "baseline": baseline["task_order"],
            "current": current["task_order"],
        }
        drift["has_drift"] = True

    if baseline["response_order"] != current["response_order"]:
        drift["response_order_drift"] = {
            "baseline": baseline["response_order"],
            "current": current["response_order"],
        }
        drift["has_drift"] = True

    if baseline["registrations"] != current["registrations"]:
        drift["registration_drift"] = {
            "baseline": baseline["registrations"],
            "current": current["registrations"],
        }
        drift["has_drift"] = True

    for bot in set(baseline["crashes"]) | set(current["crashes"]):
        b = baseline["crashes"].get(bot, 0)
        c = current["crashes"].get(bot, 0)
        if b != c:
            drift["crash_drift"].append({
                "bot": bot,
                "baseline": b,
                "current": c,
            })
            drift["has_drift"] = True

    return drift

def export_json(drift):
    with open("drift_summary.json", "w") as f:
        json.dump(drift, f, indent=4)

def main():
    if len(sys.argv) < 3:
        print("Usage: python pipeline_drift_detector.py <trace.log> <baseline.json>")
        sys.exit(1)

    trace_path = sys.argv[1]
    baseline_path = sys.argv[2]

    events = load_events(trace_path)
    current_sig = extract_pipeline_signature(events)

    try:
        with open(baseline_path, "r") as f:
            baseline_sig = json.load(f)
    except FileNotFoundError:
        with open(baseline_path, "w") as f:
            json.dump(current_sig, f, indent=4)
        print("Baseline created. No drift detected on first run.")
        export_json({
            "task_order_drift": [],
            "response_order_drift": [],
            "registration_drift": [],
            "crash_drift": [],
            "has_drift": False,
        })
        return

    drift = compare_signatures(baseline_sig, current_sig)

    print("\n===========================================================")
    print("        HOMIEVERSE OS — PIPELINE DRIFT DETECTOR")
    print("===========================================================\n")

    if not drift["has_drift"]:
        print("No drift detected. Pipeline matches baseline.")
        export_json(drift)
        return

    print("⚠ DRIFT DETECTED:\n")

    if drift["task_order_drift"]:
        print("TASK ORDER DRIFT:")
        print("  Baseline:", drift["task_order_drift"]["baseline"])
        print("  Current: ", drift["task_order_drift"]["current"])
        print()

    if drift["response_order_drift"]:
        print("RESPONSE ORDER DRIFT:")
        print("  Baseline:", drift["response_order_drift"]["baseline"])
        print("  Current: ", drift["response_order_drift"]["current"])
        print()

    if drift["registration_drift"]:
        print("REGISTRATION ORDER DRIFT:")
        print("  Baseline:", drift["registration_drift"]["baseline"])
        print("  Current: ", drift["registration_drift"]["current"])
        print()

    if drift["crash_drift"]:
        print("CRASH COUNT DRIFT:")
        for c in drift["crash_drift"]:
            print(f"  {c['bot']}: baseline={c['baseline']} current={c['current']}")
        print()

    print("===========================================================")
    print("Drift detected. Review pipeline_trace.log for details.")
    print("===========================================================\n")

    export_json(drift)

if __name__ == "__main__":
    main()

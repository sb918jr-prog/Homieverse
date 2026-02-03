import re
import sys
import json
import html
from datetime import datetime
from collections import defaultdict

EVENT_PATTERNS = {
    "task_sent": re.compile(r"

\[WS\]

 TASK → (\w+)"),
    "response": re.compile(r"

\[WS\]

 RESPONSE ← (\w+)"),
    "self_heal": re.compile(r"

\[SELF.?HEAL\]

 (\w+)"),
    "register": re.compile(r"

\[WS\]

 Registered: (\w+)"),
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

def extract_signature(events):
    sig = {
        "task_order": [],
        "response_order": [],
        "registrations": [],
        "crashes": defaultdict(int),
    }

    for e in events:
        if e["event"] == "register":
            sig["registrations"].append(e["actor"])
        if e["event"] == "task_sent":
            sig["task_order"].append(e["actor"])
        if e["event"] == "response":
            sig["response_order"].append(e["actor"])
        if e["event"] == "self_heal":
            sig["crashes"][e["actor"]] += 1

    sig["crashes"] = dict(sig["crashes"])
    return sig

def diff_list(baseline, current):
    out = []
    max_len = max(len(baseline), len(current))
    for i in range(max_len):
        b = baseline[i] if i < len(baseline) else ""
        c = current[i] if i < len(current) else ""
        out.append((b, c, b == c))
    return out

def diff_dict(baseline, current):
    keys = sorted(set(baseline.keys()) | set(current.keys()))
    out = []
    for k in keys:
        b = baseline.get(k, 0)
        c = current.get(k, 0)
        out.append((k, b, c, b == c))
    return out

def generate_html(baseline, current, out_path):
    def section(title, content):
        return f"""
        <div class="section">
            <h2>{html.escape(title)}</h2>
            {content}
        </div>
        """

    def list_diff(title, baseline_list, current_list):
        rows = diff_list(baseline_list, current_list)
        html_rows = []
        for b, c, same in rows:
            cls = "same" if same else "diff"
            html_rows.append(f"""
            <tr class="{cls}">
                <td>{html.escape(str(b))}</td>
                <td>{html.escape(str(c))}</td>
            </tr>
            """)
        return section(title, f"""
        <table>
            <tr><th>Baseline</th><th>Current</th></tr>
            {''.join(html_rows)}
        </table>
        """)

    def dict_diff(title, baseline_dict, current_dict):
        rows = diff_dict(baseline_dict, current_dict)
        html_rows = []
        for k, b, c, same in rows:
            cls = "same" if same else "diff"
            html_rows.append(f"""
            <tr class="{cls}">
                <td>{html.escape(k)}</td>
                <td>{html.escape(str(b))}</td>
                <td>{html.escape(str(c))}</td>
            </tr>
            """)
        return section(title, f"""
        <table>
            <tr><th>Bot</th><th>Baseline</th><th>Current</th></tr>
            {''.join(html_rows)}
        </table>
        """)

    html_doc = f"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<title>Pipeline Drift Visualizer</title>
<style>
body {{
    background: #0b0c10;
    color: #e5e5e5;
    font-family: system-ui, sans-serif;
    margin: 0;
    padding: 0;
}}
header {{
    background: #11131a;
    padding: 20px;
    border-bottom: 1px solid #222633;
}}
h1 {{
    margin: 0;
    font-size: 22px;
}}
.section {{
    padding: 20px;
}}
h2 {{
    margin-top: 0;
    color: #9fa4b5;
}}
table {{
    width: 100%;
    border-collapse: collapse;
    margin-top: 10px;
}}
th, td {{
    padding: 8px;
    border-bottom: 1px solid #222633;
}}
.diff {{
    background: #3a1f1f;
}}
.same {{
    background: #1c2a1f;
}}
</style>
</head>
<body>
<header>
    <h1>Pipeline Drift Visualizer</h1>
</header>

{list_diff("Task Order Drift", baseline["task_order"], current["task_order"])}
{list_diff("Response Order Drift", baseline["response_order"], current["response_order"])}
{list_diff("Registration Drift", baseline["registrations"], current["registrations"])}
{dict_diff("Crash Count Drift", baseline["crashes"], current["crashes"])}

</body>
</html>
"""

    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_doc)

def main():
    if len(sys.argv) < 3:
        print("Usage: python pipeline_drift_visualizer.py <trace.log> <baseline.json>")
        sys.exit(1)

    trace_path = sys.argv[1]
    baseline_path = sys.argv[2]

    events = load_events(trace_path)
    current_sig = extract_signature(events)

    try:
        with open(baseline_path, "r") as f:
            baseline_sig = json.load(f)
    except FileNotFoundError:
        print("Baseline not found. Run drift detector first.")
        return

    out_path = "pipeline_drift.html"
    generate_html(baseline_sig, current_sig, out_path)

    print("Pipeline drift HTML written to:")
    print(f"  {out_path}")

if __name__ == "__main__":
    main()

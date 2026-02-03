import re
import sys
import html
from datetime import datetime

EVENT_PATTERNS = {
    "register": re.compile(r"

\[WS\]

 Registered: (\w+)"),
    "task_sent": re.compile(r"

\[WS\]

 TASK → (\w+)"),
    "response": re.compile(r"

\[WS\]

 RESPONSE ← (\w+)"),
    "self_heal": re.compile(r"

\[SELF.?HEAL\]

 (\w+)"),
}

def parse_timestamp(line: str):
    # Optional ISO‑style prefix: "2026-02-02 10:34:12,345 [WS] ..."
    m = re.match(r"(\d{4}-\d{2}-\d{2}[^[]+)", line)
    if not m:
        return None
    raw = m.group(1).strip().replace(",", ".")
    try:
        return datetime.fromisoformat(raw)
    except Exception:
        return None

def classify_event(line: str):
    for evt, pattern in EVENT_PATTERNS.items():
        m = pattern.search(line)
        if m:
            return evt, m.group(1)
    return "log", None

def load_events(path: str):
    events = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            line = line.rstrip("\n")
            ts = parse_timestamp(line)
            evt_type, actor = classify_event(line)
            events.append({
                "timestamp": ts,
                "type": evt_type,
                "actor": actor,
                "raw": line,
            })
    # Sort by timestamp when available
    events.sort(key=lambda e: e["timestamp"] or datetime.max)
    return events

def color_for_type(evt_type: str):
    return {
        "register": "#4caf50",
        "task_sent": "#2196f3",
        "response": "#ff9800",
        "self_heal": "#f44336",
        "log": "#9e9e9e",
    }.get(evt_type, "#9e9e9e")

def label_for_type(evt_type: str):
    return {
        "register": "REGISTER",
        "task_sent": "TASK →",
        "response": "RESPONSE ←",
        "self_heal": "SELF‑HEAL",
        "log": "LOG",
    }.get(evt_type, evt_type.upper())

def generate_html(events, out_path: str):
    rows = []
    for e in events:
        ts = e["timestamp"].isoformat(sep=" ") if e["timestamp"] else "NO‑TIMESTAMP"
        etype = e["type"]
        actor = e["actor"] or ""
        raw = e["raw"]

        color = color_for_type(etype)
        label = label_for_type(etype)

        rows.append(f"""
        <div class="event">
            <div class="time">{html.escape(ts)}</div>
            <div class="badge" style="background:{color}">{html.escape(label)}</div>
            <div class="actor">{html.escape(actor)}</div>
            <div class="raw">{html.escape(raw)}</div>
        </div>
        """)

    html_doc = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Homieverse Pipeline Trace</title>
<style>
body {{
    font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
    background: #0b0c10;
    color: #e5e5e5;
    margin: 0;
    padding: 0;
}}
header {{
    padding: 16px 24px;
    background: #11131a;
    border-bottom: 1px solid #222633;
}}
header h1 {{
    margin: 0;
    font-size: 20px;
}}
header p {{
    margin: 4px 0 0;
    font-size: 13px;
    color: #9fa4b5;
}}
.container {{
    padding: 16px 24px 32px;
}}
.event {{
    border-left: 3px solid #2b2f3a;
    padding: 8px 12px 8px 16px;
    margin-bottom: 8px;
    position: relative;
}}
.event::before {{
    content: "";
    position: absolute;
    left: -6px;
    top: 14px;
    width: 10px;
    height: 10px;
    border-radius: 50%;
    background: #2b2f3a;
}}
.time {{
    font-size: 11px;
    color: #8b90a0;
    margin-bottom: 2px;
}}
.badge {{
    display: inline-block;
    padding: 2px 8px;
    border-radius: 999px;
    font-size: 11px;
    font-weight: 600;
    margin-right: 8px;
    color: #fff;
}}
.actor {{
    display: inline-block;
    font-size: 12px;
    font-weight: 500;
    color: #cfd3e6;
}}
.raw {{
    margin-top: 4px;
    font-family: "JetBrains Mono", Consolas, monospace;
    font-size: 11px;
    color: #aeb3c7;
    white-space: pre-wrap;
    word-break: break-all;
}}
</style>
</head>
<body>
<header>
  <h1>Homieverse Pipeline Trace</h1>
  <p>Chronological view of WebSocket events, bot activity, and self‑healing cycles.</p>
</header>
<div class="container">
  {''.join(rows)}
</div>
</body>
</html>
"""
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html_doc)

def main():
    if len(sys.argv) < 2:
        print("Usage: python pipeline_trace_visualizer.py <path_to_pipeline_trace.log>")
        sys.exit(1)

    log_path = sys.argv[1]
    out_path = log_path + ".html"

    events = load_events(log_path)
    generate_html(events, out_path)

    print("Pipeline trace HTML written to:")
    print(f"  {out_path}")

if __name__ == "__main__":
    main()

import re
import sys
import imageio
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime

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

def parse_timestamp(line):
    m = re.match(r"(\d{4}-\d{2}-\d{2}[^[]+)", line)
    if not m:
        return None
    raw = m.group(1).strip().replace(",", ".")
    try:
        return datetime.fromisoformat(raw)
    except:
        return None

def classify_event(line):
    for evt, pattern in EVENT_PATTERNS.items():
        m = pattern.search(line)
        if m:
            return evt, m.group(1)
    return None, None

def load_events(path):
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

def draw_frame(events_so_far, width=900, height=600):
    img = Image.new("RGB", (width, height), (11, 12, 16))
    draw = ImageDraw.Draw(img)

    font = ImageFont.load_default()

    y = 20
    draw.text((20, y), "Homieverse Pipeline Drift Animation", fill=(255,255,255), font=font)
    y += 30

    for e in events_so_far:
        color = (160,160,160)

        if e["event"] == "task_sent":
            color = (33,150,243)   # blue
        elif e["event"] == "response":
            color = (255,152,0)    # orange
        elif e["event"] == "self_heal":
            color = (244,67,54)    # red
        elif e["event"] == "register":
            color = (76,175,80)    # green

        ts = e["timestamp"].isoformat(sep=" ") if e["timestamp"] else "NO‑TS"
        text = f"[{ts}] {e['event']} — {e['actor']}"
        draw.text((20, y), text, fill=color, font=font)
        y += 18
        if y > height - 40:
            break

    return img

def main():
    if len(sys.argv) < 3:
        print("Usage: python pipeline_drift_gif_animator.py <trace.log> <output.gif>")
        sys.exit(1)

    trace_path = sys.argv[1]
    out_path = sys.argv[2]

    events = load_events(trace_path)

    frames = []
    for i in range(1, len(events) + 1):
        frame = draw_frame(events[:i])
        frames.append(frame)

    # Save GIF
    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=150,
        loop=0
    )

    print(f"GIF animation written to: {out_path}")

if __name__ == "__main__":
    main()

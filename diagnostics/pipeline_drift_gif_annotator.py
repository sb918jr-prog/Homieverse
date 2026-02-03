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

# Fixed pipeline lane (tune to your real flow if needed)
PIPELINE_NODES = ["hud", "commander", "planner", "architect", "synthesizer"]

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
            return evt, m.group(1).lower()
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

def node_positions(width, height):
    margin = 80
    usable_width = width - 2 * margin
    step = usable_width // (len(PIPELINE_NODES) - 1 or 1)
    y = height // 2
    positions = {}
    for i, node in enumerate(PIPELINE_NODES):
        x = margin + i * step
        positions[node] = (x, y)
    return positions

def draw_pipeline(draw, positions, active_node=None, event_type=None):
    # Draw arrows between nodes
    nodes = PIPELINE_NODES
    for i in range(len(nodes) - 1):
        x1, y1 = positions[nodes[i]]
        x2, y2 = positions[nodes[i+1]]
        draw.line((x1, y1, x2, y2), fill=(80, 80, 120), width=3)
        # arrow head
        ahx = x2 - 10
        draw.polygon([(ahx, y2 - 5), (x2, y2), (ahx, y2 + 5)], fill=(80, 80, 120))

    # Draw nodes
    for node, (x, y) in positions.items():
        r = 18
        base_color = (60, 60, 90)
        if node == active_node:
            if event_type == "task_sent":
                base_color = (33, 150, 243)   # blue
            elif event_type == "response":
                base_color = (255, 152, 0)    # orange
            elif event_type == "self_heal":
                base_color = (244, 67, 54)    # red
            elif event_type == "register":
                base_color = (76, 175, 80)    # green
        draw.ellipse((x - r, y - r, x + r, y + r), fill=base_color, outline=(200, 200, 255))
        w, h = draw.textsize(node)
        draw.text((x - w // 2, y - h // 2), node, fill=(255, 255, 255))

def draw_frame(events_so_far, width=900, height=600):
    img = Image.new("RGB", (width, height), (11, 12, 16))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()

    # Header
    draw.text((20, 20), "Homieverse Pipeline Drift — Annotated", fill=(255, 255, 255), font=font)

    # Determine current event
    current = events_so_far[-1]
    evt_type = current["event"]
    actor = current["actor"]
    ts = current["timestamp"].isoformat(sep=" ") if current["timestamp"] else "NO‑TS"

    # Pipeline lane
    positions = node_positions(width, height)
    draw_pipeline(draw, positions, active_node=actor, event_type=evt_type)

    # Status box
    status_y = height - 140
    draw.rectangle((20, status_y, width - 20, status_y + 110), outline=(60, 60, 90), width=2)
    draw.text((30, status_y + 10), f"Event: {evt_type or 'unknown'}", fill=(200, 200, 200), font=font)
    draw.text((30, status_y + 30), f"Actor: {actor or 'n/a'}", fill=(200, 200, 200), font=font)
    draw.text((30, status_y + 50), f"Time:  {ts}", fill=(200, 200, 200), font=font)
    draw.text((30, status_y + 70), f"Raw:   {current['raw'][:80]}...", fill=(160, 160, 160), font=font)

    return img

def main():
    if len(sys.argv) < 3:
        print("Usage: python pipeline_drift_gif_annotator.py <trace.log> <output.gif>")
        sys.exit(1)

    trace_path = sys.argv[1]
    out_path = sys.argv[2]

    events = load_events(trace_path)
    events = [e for e in events if e["event"] is not None]

    if not events:
        print("No recognizable events found.")
        return

    frames = []
    for i in range(1, len(events) + 1):
        frame = draw_frame(events[:i])
        frames.append(frame)

    frames[0].save(
        out_path,
        save_all=True,
        append_images=frames[1:],
        duration=200,
        loop=0
    )

    print(f"Annotated GIF written to: {out_path}")

if __name__ == "__main__":
    main()

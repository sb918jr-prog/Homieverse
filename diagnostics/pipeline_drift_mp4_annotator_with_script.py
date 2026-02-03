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
    return [e for e in events if e["event"] is not None]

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

def draw_pipeline(draw, positions, active_node=None, event_type=None, pulse=0):
    nodes = PIPELINE_NODES

    for i in range(len(nodes) - 1):
        x1, y1 = positions[nodes[i]]
        x2, y2 = positions[nodes[i+1]]
        draw.line((x1, y1, x2, y2), fill=(80, 80, 120), width=3)
        ahx = x2 - 10
        draw.polygon([(ahx, y2 - 5), (x2, y2), (ahx, y2 + 5)], fill=(80, 80, 120))

    for node, (x, y) in positions.items():
        r = 20
        base_color = (60, 60, 90)

        if node == active_node:
            if event_type == "task_sent":
                base_color = (33, 150, 243)
            elif event_type == "response":
                base_color = (255, 152, 0)
            elif event_type == "self_heal":
                base_color = (244, 67, 54)
            elif event_type == "register":
                base_color = (76, 175, 80)
            r += int(6 * pulse)

        draw.ellipse((x - r, y - r, x + r, y + r), fill=base_color, outline=(200, 200, 255))

def draw_frame(event, width=1280, height=720, pulse=0):
    img = Image.new("RGB", (width, height), (11, 12, 16))
    draw = ImageDraw.Draw(img)
    font = ImageFont.load_default()

    evt_type = event["event"]
    actor = event["actor"]
    ts = event["timestamp"].isoformat(sep=" ") if event["timestamp"] else "NO‑TS"

    positions = node_positions(width, height)
    draw_pipeline(draw, positions, active_node=actor, event_type=evt_type, pulse=pulse)

    draw.text((20, 20), "Homieverse Pipeline Drift — Annotated MP4", fill=(255, 255, 255), font=font)

    status_y = height - 160
    draw.rectangle((20, status_y, width - 20, status_y + 130), outline=(60, 60, 90), width=2)
    draw.text((30, status_y + 10), f"Event: {evt_type}", fill=(200, 200, 200), font=font)
    draw.text((30, status_y + 30), f"Actor: {actor}", fill=(200, 200, 200), font=font)
    draw.text((30, status_y + 50), f"Time:  {ts}", fill=(200, 200, 200), font=font)
    draw.text((30, status_y + 70), f"Raw:   {event['raw'][:100]}...", fill=(160, 160, 160), font=font)

    return img

def narration_line(idx, event, seconds):
    evt = event["event"]
    actor = event["actor"]
    ts = event["timestamp"].isoformat(sep=" ") if event["timestamp"] else "no timestamp"
    if evt == "task_sent":
        text = f"At {ts}, a task is sent to {actor}."
    elif evt == "response":
        text = f"At {ts}, {actor} responds back into the pipeline."
    elif evt == "self_heal":
        text = f"At {ts}, {actor} crashes and the self-healing loop restarts it."
    elif evt == "register":
        text = f"At {ts}, {actor} registers with the WebSocket server."
    else:
        text = f"At {ts}, event {evt} occurs on {actor}."
    return f"[{seconds:05.2f}s] Step {idx+1}: {text}"

def main():
    if len(sys.argv) < 4:
        print("Usage: python pipeline_drift_mp4_annotator_with_script.py <trace.log> <output.mp4> <narration.txt>")
        sys.exit(1)

    trace_path = sys.argv[1]
    out_path = sys.argv[2]
    script_path = sys.argv[3]

    events = load_events(trace_path)
    if not events:
        print("No recognizable events found.")
        return

    fps = 30
    frames_per_event = 15  # 0.5s per event
    writer = imageio.get_writer(out_path, fps=fps)

    narration_lines = []
    current_time = 0.0

    for i, event in enumerate(events):
        for f in range(frames_per_event):
            pulse = f / frames_per_event
            frame = draw_frame(event, pulse=pulse)
            writer.append_data(frame)
        narration_lines.append(narration_line(i, event, current_time))
        current_time += frames_per_event / fps

    writer.close()

    with open(script_path, "w", encoding="utf-8") as f:
        f.write("Homieverse Pipeline Drift — Narration Script\n")
        f.write("===========================================\n\n")
        for line in narration_lines:
            f.write(line + "\n")

    print(f"MP4 written to: {out_path}")
    print(f"Narration script written to: {script_path}")

if __name__ == "__main__":
    main()

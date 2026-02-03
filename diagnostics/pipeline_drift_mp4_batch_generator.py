import os
import sys
import imageio
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime

ROOT = r"F:\HomieverseAI\JarvisProject"
DIAG_DIR = os.path.join(ROOT, "diagnostics")

EVENT_PATTERNS = {
    "task_sent": "[WS] TASK → ",
    "response": "[WS] RESPONSE ← ",
    "self_heal": "[SELF",
    "register": "[WS] Registered: ",
}

PIPELINE_NODES = ["hud", "commander", "planner", "architect", "synthesizer"]

def parse_timestamp(line):
    # "2026-02-02 10:34:12,345 [WS] ..."
    try:
        prefix = line.split("[", 1)[0].strip().replace(",", ".")
        return datetime.fromisoformat(prefix)
    except Exception:
        return None

def classify_event(line):
    for evt, marker in EVENT_PATTERNS.items():
        if marker in line:
            # crude actor extraction
            if "TASK →" in line or "RESPONSE ←" in line or "Registered:" in line:
                parts = line.split(marker, 1)[1].strip().split()
                actor = parts[0].lower().strip(",:")
            else:
                # self-heal line: "[SELF-HEAL] bot crashed..."
                after = line.split("]", 1)[1].strip()
                actor = after.split()[0].lower().strip(",:")
            return evt, actor
    return None, None

def load_events(path):
    events = []
    with open(path, "r", encoding="utf-8", errors="ignore") as f:
        for line in f:
            ts = parse_timestamp(line)
            evt, actor = classify_event(line)
            if evt is None:
                continue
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

    draw.text((20, 20), "Homieverse Pipeline Drift — Batch MP4", fill=(255, 255, 255), font=font)

    status_y = height - 160
    draw.rectangle((20, status_y, width - 20, status_y + 130), outline=(60, 60, 90), width=2)
    draw.text((30, status_y + 10), f"Event: {evt_type}", fill=(200, 200, 200), font=font)
    draw.text((30, status_y + 30), f"Actor: {actor}", fill=(200, 200, 200), font=font)
    draw.text((30, status_y + 50), f"Time:  {ts}", fill=(200, 200, 200), font=font)
    draw.text((30, status_y + 70), f"Raw:   {event['raw'][:100]}...", fill=(160, 160, 160), font=font)

    return img

def render_mp4_for_log(log_path, out_path):
    events = load_events(log_path)
    if not events:
        print(f"[SKIP] No events in {log_path}")
        return

    fps = 30
    frames_per_event = 10

    writer = imageio.get_writer(out_path, fps=fps)
    for event in events:
        for f in range(frames_per_event):
            pulse = f / frames_per_event
            frame = draw_frame(event, pulse=pulse)
            writer.append_data(frame)
    writer.close()
    print(f"[OK] MP4 written: {out_path}")

def find_logs():
    logs = []
    for root, dirs, files in os.walk(DIAG_DIR):
        for name in files:
            if name == "pipeline_trace.log":
                logs.append(os.path.join(root, name))
    return sorted(logs)

def main():
    logs = find_logs()
    if not logs:
        print("No pipeline_trace.log files found.")
        return

    for log in logs:
        folder = os.path.dirname(log)
        mp4_path = os.path.join(folder, "pipeline_drift.mp4")
        if os.path.exists(mp4_path):
            print(f"[SKIP] Already exists: {mp4_path}")
            continue
        render_mp4_for_log(log, mp4_path)

if __name__ == "__main__":
    main()

import sys
sys.path.insert(0, r"F:\\HomieverseAI\\JarvisProject")

import asyncio
import websockets
import json
import uuid
import time
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "memory"

print(">>> MEMORY-5 BOT LOADED (Central Memory Spine) <<<")

# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id():
    return str(uuid.uuid4())

def now():
    return time.time()

def ensure_memory(ctx):
    if "memory" not in ctx:
        ctx["memory"] = {}
    ctx["memory"].setdefault("missions", [])
    ctx["memory"].setdefault("bot_profiles", {})
    ctx["memory"].setdefault("events", [])
    return ctx

# ------------------------------------------------------------
# ACTIONS
# ------------------------------------------------------------
async def store_event(args):
    ctx = ensure_memory(args.get("context", {}))
    event = {
        "id": new_id(),
        "timestamp": now(),
        "type": args.get("event_type", "generic"),
        "data": args.get("data", {})
    }
    ctx["memory"]["events"].append(event)
    return {"status": "ok", "stored_event": event, "memory": ctx["memory"]}

async def store_mission(args):
    ctx = ensure_memory(args.get("context", {}))
    mission = {
        "id": new_id(),
        "timestamp": now(),
        "mission_name": args.get("mission_name"),
        "result": args.get("result", {}),
        "risk": args.get("risk", 0)
    }
    ctx["memory"]["missions"].append(mission)
    return {"status": "ok", "stored_mission": mission, "memory": ctx["memory"]}

async def get_recent_missions(args):
    ctx = ensure_memory(args.get("context", {}))
    limit = int(args.get("limit", 10))
    return {
        "status": "ok",
        "missions": ctx["memory"]["missions"][-limit:]
    }

async def update_bot_profile(args):
    ctx = ensure_memory(args.get("context", {}))
    bot = args.get("bot_name")
    profile = ctx["memory"]["bot_profiles"].setdefault(bot, {})
    profile.update(args.get("data", {}))
    return {"status": "ok", "bot_profile": profile}

async def get_bot_profile(args):
    ctx = ensure_memory(args.get("context", {}))
    bot = args.get("bot_name")
    return {
        "status": "ok",
        "bot_profile": ctx["memory"]["bot_profiles"].get(bot, {})
    }

# ------------------------------------------------------------
# DISPATCHER
# ------------------------------------------------------------
async def perform_action(action, args):
    if action == "store_event":
        return await store_event(args)
    if action == "store_mission":
        return await store_mission(args)
    if action == "get_recent_missions":
        return await get_recent_missions(args)
    if action == "update_bot_profile":
        return await update_bot_profile(args)
    if action == "get_bot_profile":
        return await get_bot_profile(args)

    return {"status": "error", "error": f"Unknown action '{action}'"}

# ------------------------------------------------------------
# MAIN LOOP
# ------------------------------------------------------------
async def memory_bot():
    print(f"[{BOT_NAME}] Connecting…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION
        }))

        while True:
            raw = await ws.recv()
            try:
                msg = json.loads(raw)
            except:
                continue

            if msg.get("type") != "task":
                continue
            if msg.get("agent") != BOT_NAME:
                continue
            if not validate_message(msg):
                continue

            task_id = msg["task_id"]
            action = msg["action"]
            args = msg.get("args", {})

            try:
                result = await perform_action(action, args)
                status = "success" if result.get("status") == "ok" else "failed"
            except Exception as e:
                result = {"status": "error", "error": str(e)}
                status = "failed"

            response = {
                "type": "response",
                "bot_name": BOT_NAME,
                "status": status,
                "result": result,
                "task_id": task_id,
                "protocol_version": PROTOCOL_VERSION
            }

            await ws.send(json.dumps(response))

if __name__ == "__main__":
    asyncio.run(memory_bot())

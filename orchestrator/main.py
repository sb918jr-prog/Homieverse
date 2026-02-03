import sys
import os
import asyncio
import websockets
import json
import time

# ------------------------------------------------------------
# FIX: Ensure project root is on Python path
# ------------------------------------------------------------
ROOT = os.path.dirname(os.path.dirname(__file__))
sys.path.append(ROOT)

from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "orchestrator"

print(">>> ORCHESTRATOR BOT LOADED (Freeze‑Compliant + HUD/Broadcast) <<<")


# ------------------------------------------------------------
# CAPABILITY MAP
# ------------------------------------------------------------

CAPABILITIES = {
    "architect": ["plan", "design", "analyze", "architecture", "strategy"],
    "engineer": ["implement", "code", "build", "develop", "logic"],
    "debugger": ["debug", "error", "issue", "fix", "validate"],
    "evaluator": ["evaluate", "score", "rate", "quality"],
    "memory": ["store", "learn", "knowledge", "insight"],
    "api": ["api", "endpoint", "integration", "schema"],
    "ui": ["ui", "interface", "screen", "component"],
    "automation": ["execute", "simulate", "run", "action"],
    "deployment": ["deploy", "manifest", "release", "ops"],
}


# ------------------------------------------------------------
# ORCHESTRATION LOGIC
# ------------------------------------------------------------

def classify_task(description: str) -> str:
    desc = description.lower()
    best_bot = "architect"
    best_score = 0

    for bot, keywords in CAPABILITIES.items():
        score = sum(1 for k in keywords if k in desc)
        if score > best_score:
            best_score = score
            best_bot = bot

    return best_bot


def prevent_loops(task: dict) -> bool:
    history = task.get("history", [])
    return len(history) > 10


def route_task(task: dict) -> str:
    explicit = task.get("target_bot")
    if explicit:
        return explicit
    return classify_task(task.get("description", ""))


def orchestrate(task: dict) -> dict:
    if prevent_loops(task):
        return {
            "status": "error",
            "error": "Routing loop detected.",
        }

    next_bot = route_task(task)

    history = task.get("history", [])
    history.append({"bot": BOT_NAME, "timestamp": time.time()})
    task["history"] = history

    task["target_bot"] = next_bot

    return {
        "status": "ok",
        "next_bot": next_bot,
        "routed_task": task,
    }


# ------------------------------------------------------------
# TASK HANDLER
# ------------------------------------------------------------

async def handle_orchestrator_task(action: str, args: dict):
    if action == "route":
        task = args.get("task", {})
        return orchestrate(task)

    return {
        "status": "error",
        "error": f"Unknown action '{action}'",
    }


# ------------------------------------------------------------
# HUD / BROADCAST HELPERS
# ------------------------------------------------------------

async def send_broadcast(ws, event: str, payload: dict):
    message = {
        "type": "broadcast",
        "source": BOT_NAME,
        "event": event,
        "payload": payload,
        "protocol_version": PROTOCOL_VERSION,
    }
    await ws.send(json.dumps(message))


async def send_snapshot(ws, snapshot: dict):
    message = {
        "type": "snapshot",
        "payload": snapshot,
        "protocol_version": PROTOCOL_VERSION,
    }
    await ws.send(json.dumps(message))


# ------------------------------------------------------------
# MAIN LOOP (FREEZE‑COMPLIANT + HUD/BROADCAST)
# ------------------------------------------------------------

async def orchestrator_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION,
        }))

        while True:
            raw = await ws.recv()

            try:
                msg = json.loads(raw)
            except Exception:
                continue

            if msg.get("type") != "task":
                continue
            if msg.get("agent") != BOT_NAME:
                continue
            if not validate_message(msg):
                print("[orchestrator] Invalid message rejected:", msg)
                continue

            task_id = msg["task_id"]
            action = msg["action"]
            args = msg.get("args", {})

            try:
                result = await handle_orchestrator_task(action, args)
                status = "success" if result.get("status") == "ok" else "failed"
            except Exception as e:
                status = "failed"
                result = {"status": "error", "error": str(e)}

            response = {
                "type": "response",
                "bot_name": BOT_NAME,
                "status": status,
                "result": result,
                "task_id": task_id,
                "protocol_version": PROTOCOL_VERSION,
            }

            await ws.send(json.dumps(response))

            # ------------------------------------------------
            # HUD EVENTS + BROADCASTS
            # ------------------------------------------------
            if action == "route":
                routed_task = result.get("routed_task") if isinstance(result, dict) else None
                next_bot = result.get("next_bot") if isinstance(result, dict) else None

                description = ""
                history_len = 0
                if isinstance(routed_task, dict):
                    description = routed_task.get("description", "")
                    history = routed_task.get("history", [])
                    history_len = len(history)

                await send_broadcast(ws, "routing_decision", {
                    "task_id": task_id,
                    "status": status,
                    "next_bot": next_bot,
                    "description": description,
                    "history_length": history_len,
                })

                await send_snapshot(ws, {
                    "source": BOT_NAME,
                    "task_id": task_id,
                    "next_bot": next_bot,
                    "description": description,
                    "timestamp": time.time(),
                })


if __name__ == "__main__":
    asyncio.run(orchestrator_bot())

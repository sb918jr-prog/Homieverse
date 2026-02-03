import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import asyncio
import websockets
import json
import uuid
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "api"

print(">>> API BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------

def new_id():
    return str(uuid.uuid4())


# ------------------------------------------------------------
# BOT-SPECIFIC ACTION LOGIC (YOUR ORIGINAL STUBS)
# ------------------------------------------------------------

async def perform_action(action: str, args: dict) -> dict:
    """
    Supported stub actions:
      - call_api
      - fetch_data
      - send_payload
    """

    if action == "call_api":
        endpoint = args.get("endpoint", "unknown")
        payload = args.get("payload", {})
        return {
            "status": "ok",
            "endpoint": endpoint,
            "payload_received": payload,
            "response": {
                "message": "Stub API call successful.",
                "data": {"example": True}
            }
        }

    if action == "fetch_data":
        source = args.get("source", "unknown")
        return {
            "status": "ok",
            "source": source,
            "data": {
                "stub_value": 123,
                "stub_message": "Fetched placeholder data."
            }
        }

    if action == "send_payload":
        destination = args.get("destination", "unknown")
        payload = args.get("payload", {})
        return {
            "status": "ok",
            "destination": destination,
            "payload_received": payload,
            "confirmation": "Stub payload delivery acknowledged."
        }

    return {
        "status": "error",
        "error": f"Unknown action '{action}'"
    }


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL HANDLER)
# ------------------------------------------------------------

async def api_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        # Register with router
        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION
        }))

        while True:
            raw = await ws.recv()

            # Try to parse JSON
            try:
                msg = json.loads(raw)

                # RAW LOGGER
                print(f"\n================ RAW → {BOT_NAME.upper()} ==================")
                print(json.dumps(msg, indent=4))
                print("===========================================================\n")

            except Exception:
                continue

            # Only handle tasks
            if msg.get("type") != "task":
                continue

            # Accept both "agent" and "role"
            target = msg.get("agent") or msg.get("role")
            if target != BOT_NAME:
                continue

            # Freeze protocol validation
            if not validate_message(msg):
                print(f"[{BOT_NAME}] Invalid message rejected:", msg)
                continue

            task_id = msg["task_id"]
            action = msg["action"]
            args = msg.get("args", {})

            # Execute action
            try:
                result = await perform_action(action, args)
                status = "success" if result.get("status") == "ok" else "failed"
            except Exception as e:
                status = "failed"
                result = {"status": "error", "error": str(e)}

            # Build response
            response = {
                "type": "response",
                "bot_name": BOT_NAME,
                "status": status,
                "result": result,
                "task_id": task_id,
                "protocol_version": PROTOCOL_VERSION
            }

            # OUTBOUND LOGGER
            print(f"\n================ {BOT_NAME.upper()} → COMMANDER =================")
            print(json.dumps(response, indent=4))
            print("===========================================================\n")

            await ws.send(json.dumps(response))


if __name__ == "__main__":
    asyncio.run(api_bot())

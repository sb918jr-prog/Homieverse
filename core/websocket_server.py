import asyncio
import json
import websockets
from websockets.exceptions import ConnectionClosedOK, ConnectionClosedError

# ------------------------------------------------------------
# Configuration
# ------------------------------------------------------------
HOST = "localhost"
PORT = 8000

ALLOWED_ROLES = {
    "hud",
    "orchestrator",
    "commander",
    "planner",
    "architect",
    "autonomy",
    "memory",
    "historian",
    "guardian",
    "engineer",
    "debugger",
    "deployment",
    "evaluator",
    "forecaster",
    "librarian",
    "security",
    "simulation",
    "strategist",
    "synthesizer",
    "ui",
    "api",
    "archive",
    "utility_ops",
    "automation",
    "config",
    "negotiator",
}

# Global mapping role -> websocket
clients: dict[str, websockets.WebSocketServerProtocol] = {}

# ------------------------------------------------------------
# Helper utilities
# ------------------------------------------------------------
def tag_source(message: dict, role: str) -> dict:
    """Add a 'source' field if missing."""
    if "source" not in message:
        message["source"] = role
    return message


async def send_safe(ws: websockets.WebSocketServerProtocol, payload: dict):
    """JSON‑encode and send; silently drop broken connections."""
    try:
        await ws.send(json.dumps(payload))
    except Exception:
        # Remove dead connection from registry
        for r, conn in list(clients.items()):
            if conn is ws:
                del clients[r]
                break


async def mirror_to_hud(message: dict):
    """Send a copy of the message to the HUD client, if connected."""
    hud_ws = clients.get("hud")
    if hud_ws:
        await send_safe(hud_ws, message)


# ------------------------------------------------------------
# Registration
# ------------------------------------------------------------
async def register_client(ws: websockets.WebSocketServerProtocol, msg: dict) -> str | None:
    role = msg.get("role")
    if isinstance(role, str) and role in ALLOWED_ROLES:
        clients[role] = ws
        print(f"[WS] Registered: {role}")
        return role
    return None


# ------------------------------------------------------------
# Routing
# ------------------------------------------------------------
async def forward_message(message: dict, source_role: str):
    """Route the message according to the specification."""
    # Ensure source tagging
    message = tag_source(message, source_role)

    # Mirror every message to HUD first
    await mirror_to_hud(message)

    msg_type = message.get("type")

    if msg_type == "command":
        target = clients.get("orchestrator")
        if target:
            await send_safe(target, message)

    elif msg_type == "task":
        agent = message.get("agent")
        target = clients.get(agent)
        if target:
            await send_safe(target, message)

    elif msg_type == "response":
        # Always send to commander
        commander_ws = clients.get("commander")
        if commander_ws:
            await send_safe(commander_ws, message)
        # Also forward to orchestrator if present
        orchestrator_ws = clients.get("orchestrator")
        if orchestrator_ws:
            await send_safe(orchestrator_ws, message)

    elif msg_type == "broadcast":
        for ws in clients.values():
            await send_safe(ws, message)

    elif msg_type == "snapshot":
        # Already mirrored to HUD; no additional forwarding needed
        pass

    # Unknown types are ignored (already mirrored)


# ------------------------------------------------------------
# Client handler
# ------------------------------------------------------------
async def handle_client(ws: websockets.WebSocketServerProtocol):
    role: str | None = None
    try:
        async for raw in ws:
            try:
                msg = json.loads(raw)
            except Exception:
                continue  # ignore malformed JSON

            if msg.get("type") == "register":
                role = await register_client(ws, msg)
                if role:
                    await mirror_to_hud(tag_source(msg, role))
                continue

            if role is None:
                continue  # ignore messages from unregistered connections

            await forward_message(msg, role)

    except (ConnectionClosedOK, ConnectionClosedError):
        pass
    finally:
        # Cleanup on disconnect
        for r, conn in list(clients.items()):
            if conn is ws:
                del clients[r]
                print(f"[WS] Disconnected: {r}")
                break


# ------------------------------------------------------------
# Server entry point
# ------------------------------------------------------------
async def main():
    print(f"WebSocket server listening on ws://{HOST}:{PORT}")
    async with websockets.serve(handle_client, HOST, PORT):
        await asyncio.Future()  # run forever


if __name__ == "__main__":
    asyncio.run(main())

import asyncio
import websockets
import json
import uuid

async def main():
    ws = await websockets.connect("ws://localhost:8000")

    await ws.send(json.dumps({
        "type": "task",
        "agent": "commander",
        "role": "commander",
        "action": "interpret",
        "args": {"text": "diagnostic test"},
        "task_id": str(uuid.uuid4()),
        "protocol_version": "1.0"
    }))

    await ws.close()

asyncio.run(main())

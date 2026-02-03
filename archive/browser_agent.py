
import asyncio
import json
import websockets

# ------------------------------------------------------------
# BROWSER AGENT DISABLED
# ------------------------------------------------------------
# This module previously emitted browser_context events to the
# HUD. The Homieverse protocol no longer uses browser metadata,
# tab snapshots, or active_changed events.
#
# This file remains only as a compatibility stub so that any
# legacy imports do not break. No WebSocket messages are sent.
# ------------------------------------------------------------

# Empty placeholder for legacy references
edge_all_open_tabs = []

def build_snapshot():
    """Deprecated: returns an empty snapshot structure."""
    return {
        "type": "browser_context",
        "payload": {
            "kind": "snapshot",
            "tabs": [],
            "activeTab": None,
        },
    }

def build_active_changed():
    """Deprecated: returns an empty active_changed structure."""
    return {
        "type": "browser_context",
        "payload": {
            "kind": "active_changed",
            "activeTab": None,
        },
    }

async def run_browser_agent():
    """
    Deprecated no-op agent.
    This function intentionally does nothing.
    It connects to nothing, sends nothing, and emits nothing.
    """
    print("[browser_agent] Disabled — no browser_context events will be sent.")
    while True:
        await asyncio.sleep(3600)  # Sleep forever without doing anything


if __name__ == "__main__":
    # Browser agent fully disabled
    print("[browser_agent] Module invoked directly, but the agent is disabled.")
    pass

import json
import time
from pathlib import Path
from statistics import mean

BOT_NAME = "telemetry"


# ---------------------------------------------------------
# STORAGE
# ---------------------------------------------------------

def _telemetry_root():
    base = Path(".").resolve()
    root = base / "telemetry_store"
    root.mkdir(parents=True, exist_ok=True)
    return root

def _telemetry_file():
    return _telemetry_root() / "telemetry.json"

def _load_state():
    path = _telemetry_file()
    if not path.exists():
        return {
            "events": [],
            "bot_stats": {},
            "system_health": {},
            "anomalies": [],
            "latency": {}
        }
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except:
        return {
            "events": [],
            "bot_stats": {},
            "system_health": {},
            "anomalies": [],
            "latency": {}
        }

def _save_state(state):
    path = _telemetry_file()
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------
# INGESTION
# ---------------------------------------------------------

def ingest_insight(insight: dict):
    """
    Called by knowledge_sync from every bot.
    """
    state = _load_state()

    timestamp = time.time()
    bot = insight.get("bot")
    event = insight.get("event")
    task_id = insight.get("task_id")
    success = insight.get("success")

    # Log event
    state["events"].append({
        "timestamp": timestamp,
        "bot": bot,
        "event": event,
        "task_id": task_id,
        "success": success
    })

    # Keep last 1000 events
    state["events"] = state["events"][-1000:]

    # Update bot stats
    if bot not in state["bot_stats"]:
        state["bot_stats"][bot] = {
            "tasks": 0,
            "successes": 0,
            "failures": 0,
            "latency_samples": []
        }

    if event == "task_completed":
        state["bot_stats"][bot]["tasks"] += 1
        if success:
            state["bot_stats"][bot]["successes"] += 1
        else:
            state["bot_stats"][bot]["failures"] += 1

    # Detect anomalies
    if success is False:
        state["anomalies"].append({
            "timestamp": timestamp,
            "bot": bot,
            "task_id": task_id,
            "type": "failure"
        })

    # Compute system health
    state["system_health"] = _compute_system_health(state)

    _save_state(state)


# ---------------------------------------------------------
# HEALTH + METRICS
# ---------------------------------------------------------

def _compute_system_health(state):
    """
    Compute global health metrics.
    """
    stats = state["bot_stats"]
    health = {}

    for bot, s in stats.items():
        total = s["tasks"]
        if total == 0:
            success_rate = None
        else:
            success_rate = s["successes"] / total

        health[bot] = {
            "tasks": total,
            "success_rate": success_rate,
            "failures": s["failures"]
        }

    return health


def get_dashboard():
    """
    Returns a full telemetry snapshot.
    """
    state = _load_state()

    return {
        "timestamp": time.time(),
        "events_last_50": state["events"][-50:],
        "bot_stats": state["bot_stats"],
        "system_health": state["system_health"],
        "anomalies": state["anomalies"][-20:],
        "latency": state["latency"]
    }


# ---------------------------------------------------------
# AUTONOMY v3 API
# ---------------------------------------------------------

def handle_request(request: dict) -> dict:
    action = request.get("action")

    if action == "ingest_insight":
        ingest_insight(request.get("insight", {}))
        return {"success": True}

    if action == "dashboard":
        return get_dashboard()

    if action == "bot_stats":
        state = _load_state()
        return {"bot_stats": state["bot_stats"]}

    if action == "system_health":
        state = _load_state()
        return {"system_health": state["system_health"]}

    if action == "anomalies":
        state = _load_state()
        return {"anomalies": state["anomalies"][-50:]}

    return {"error": "unknown_action"}

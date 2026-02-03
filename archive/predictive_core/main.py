import json
import time
from pathlib import Path
from statistics import mean

BOT_NAME = "predictive_core"


# ---------------------------------------------------------
# INTERNAL STATE
# ---------------------------------------------------------

def _state_root():
    base = Path(".").resolve()
    root = base / "predictive_state"
    root.mkdir(parents=True, exist_ok=True)
    return root

def _load_state():
    path = _state_root() / "state.json"
    if not path.exists():
        return {"history": [], "anomalies": [], "trend": None}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except:
        return {"history": [], "anomalies": [], "trend": None}

def _save_state(state):
    path = _state_root() / "state.json"
    path.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------
# CORE FUNCTIONS
# ---------------------------------------------------------

def ingest_insight(insight: dict):
    """
    Called by bots via knowledge_sync.
    Stores insights and updates predictive state.
    """
    state = _load_state()

    # Append insight to history
    state["history"].append({
        "timestamp": time.time(),
        "bot": insight.get("bot"),
        "event": insight.get("event"),
        "task_id": insight.get("task_id"),
        "success": insight.get("success")
    })

    # Keep history manageable
    state["history"] = state["history"][-500:]

    # Update trend
    state["trend"] = _compute_trend(state["history"])

    # Detect anomalies
    anomaly = _detect_anomaly(insight)
    if anomaly:
        state["anomalies"].append(anomaly)

    _save_state(state)


def _compute_trend(history: list):
    """
    Compute a simple trend score based on recent success/failure.
    """
    if not history:
        return None

    recent = history[-20:]
    successes = [1 for h in recent if h.get("success")]
    failures = [0 for h in recent if not h.get("success")]

    if not recent:
        return None

    return round(mean(successes + failures), 3)


def _detect_anomaly(insight: dict):
    """
    Detect anomalies based on bot behavior or repeated failures.
    """
    if insight.get("success") is False:
        return {
            "timestamp": time.time(),
            "bot": insight.get("bot"),
            "task_id": insight.get("task_id"),
            "type": "failure",
            "detail": "Bot reported failure."
        }

    if insight.get("event") == "task_completed" and insight.get("success") is None:
        return {
            "timestamp": time.time(),
            "bot": insight.get("bot"),
            "task_id": insight.get("task_id"),
            "type": "unknown_state",
            "detail": "Task completed without success flag."
        }

    return None


# ---------------------------------------------------------
# PREDICTION ENGINE
# ---------------------------------------------------------

def predict_next_bot(task: dict) -> str:
    """
    Predict which bot is most likely needed next.
    """
    desc = task.get("description", "").lower()

    if any(k in desc for k in ["design", "plan", "architecture"]):
        return "architect"
    if any(k in desc for k in ["code", "implement", "build"]):
        return "engineer"
    if any(k in desc for k in ["debug", "error", "fix"]):
        return "debugger"
    if any(k in desc for k in ["evaluate", "score", "quality"]):
        return "evaluator"
    if any(k in desc for k in ["deploy", "release"]):
        return "deployment"
    if any(k in desc for k in ["api", "endpoint"]):
        return "api"
    if any(k in desc for k in ["ui", "screen", "interface"]):
        return "ui"

    return "architect"


def predict_risk(task: dict) -> float:
    """
    Predict risk score based on description complexity.
    """
    desc = task.get("description", "")
    length = len(desc.split())

    if length < 5:
        return 0.1
    if length < 15:
        return 0.3
    if length < 30:
        return 0.5
    return 0.7


def should_simulate(task: dict) -> bool:
    """
    Decide whether Simulation Bot should run.
    """
    risk = predict_risk(task)
    return risk >= 0.5


def build_conflict_context(task: dict) -> dict:
    """
    Provide context for Negotiator Bot.
    """
    return {
        "task_id": task.get("id"),
        "predicted_risk": predict_risk(task),
        "should_simulate": should_simulate(task),
        "predicted_next_bot": predict_next_bot(task)
    }


# ---------------------------------------------------------
# API CONTRACT FOR AUTONOMY v3
# ---------------------------------------------------------

def handle_request(request: dict) -> dict:
    """
    Main entry point for Autonomy v3.
    """
    action = request.get("action")

    if action == "ingest_insight":
        ingest_insight(request.get("insight", {}))
        return {"success": True}

    if action == "predict_next_bot":
        return {"bot": predict_next_bot(request.get("task", {}))}

    if action == "predict_risk":
        return {"risk": predict_risk(request.get("task", {}))}

    if action == "should_simulate":
        return {"simulate": should_simulate(request.get("task", {}))}

    if action == "conflict_context":
        return build_conflict_context(request.get("task", {}))

    return {"error": "unknown_action"}


# ---------------------------------------------------------
# END OF MODULE
# ---------------------------------------------------------

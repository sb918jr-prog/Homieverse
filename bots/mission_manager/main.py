import sys
sys.path.insert(0, r"F:\\HomieverseAI\\JarvisProject")

import asyncio
import websockets
import json
import uuid
import time
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "mission_manager"

print(">>> MISSION MANAGER BOT LOADED (Universal, Freeze‑Compliant, Logged, Level‑5) <<<")


# ------------------------------------------------------------
# UTILITIES & CONTEXT
# ------------------------------------------------------------
def new_id() -> str:
    return str(uuid.uuid4())


def _now() -> float:
    return time.time()


def _clone_context(context: dict) -> dict:
    ctx = dict(context) if isinstance(context, dict) else {}

    ctx.setdefault("predictions", {})
    ctx.setdefault("memory", {})
    ctx["memory"].setdefault("mission_history", [])

    return ctx


def _record_history(context: dict, entry: dict) -> None:
    ctx = _clone_context(context)
    ctx["memory"]["mission_history"].append(entry)


def _compute_reliability(history: list) -> dict:
    total = len(history)
    if total == 0:
        return {
            "success_rate": 0.0,
            "failure_rate": 0.0,
            "average_duration": 0.0,
        }

    successes = sum(1 for e in history if e.get("status") == "ok")
    failures = total - successes
    total_duration = sum(
        e.get("metrics", {}).get("total_duration", 0.0) for e in history
    )

    return {
        "success_rate": successes / total,
        "failure_rate": failures / total,
        "average_duration": total_duration / total if total else 0.0,
    }


def _apply_risk_notes(risk: int, notes: list) -> list:
    if risk > 70:
        notes.append("High risk – mission steps should be validated before execution.")
    elif risk > 30:
        notes.append("Medium risk – mission should include checkpoints and review steps.")
    return notes


# ------------------------------------------------------------
# MISSION EXECUTION ENGINE (CONTROLLED AUTONOMY)
# ------------------------------------------------------------
async def _run_mission_action(args: dict) -> dict:
    """
    Controlled mission execution:
    - NO background loops
    - NO self-triggering
    - NO free autonomy
    - Only runs when Commander or user calls it
    """

    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    mission_name = args.get("mission_name", "Unnamed Mission")
    steps = args.get("steps", [])

    mission_log = []
    failures = 0

    for step in steps:
        mission_log.append(
            {
                "step": step,
                "status": "pending",
            }
        )

    # Controlled execution: we DO NOT call other bots automatically.
    # We only prepare the mission structure.
    # Commander will execute steps manually.
    result = {
        "status": "ok",
        "mission_name": mission_name,
        "steps": mission_log,
        "risk": risk,
        "notes": _apply_risk_notes(risk, notes),
        "handoff": {
            "recommended_next_bot": "commander",
            "reason": "Commander should now execute mission steps in order.",
        },
    }

    duration = _now() - start
    metrics = {"total_duration": duration}

    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "mission_name": mission_name,
            "risk": risk,
            "metrics": metrics,
        },
    )

    reliability = _compute_reliability(ctx["memory"]["mission_history"])
    result["mission_memory"] = ctx["memory"]["mission_history"]
    result["mission_reliability"] = reliability

    return result


# ------------------------------------------------------------
# MISSION SUMMARY
# ------------------------------------------------------------
async def _mission_summary_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    history = ctx["memory"]["mission_history"]
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    if not history:
        summary = {
            "total_missions": 0,
            "average_risk": 0.0,
            "recent_missions": [],
        }
    else:
        risks = [e.get("risk", 0) for e in history]
        avg_risk = sum(risks) / len(risks) if risks else 0.0
        recent = [e.get("mission_name") for e in history[-10:]]

        summary = {
            "total_missions": len(history),
            "average_risk": round(avg_risk, 3),
            "recent_missions": recent,
        }

    duration = _now() - start
    metrics = {"total_duration": duration}

    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "analysis_type": "mission_summary",
            "risk": risk,
            "metrics": metrics,
        },
    )

    reliability = _compute_reliability(ctx["memory"]["mission_history"])

    return {
        "status": "ok",
        "summary": summary,
        "risk": risk,
        "notes": _apply_risk_notes(risk, notes),
        "mission_memory": ctx["memory"]["mission_history"],
        "mission_reliability": reliability,
    }


# ------------------------------------------------------------
# REGRESSION SCAN
# ------------------------------------------------------------
async def _regression_scan_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    history = ctx["memory"]["mission_history"]
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    window = int(args.get("window", 20))

    if len(history) < 2 * window:
        regressions = ["Not enough mission data for regression scan."]
    else:
        recent = history[-window:]
        prior = history[-2 * window : -window]

        def avg_risk(events):
            vals = [e.get("risk", 0) for e in events]
            return sum(vals) / len(vals) if vals else 0.0

        recent_risk = avg_risk(recent)
        prior_risk = avg_risk(prior)

        regressions = []
        if recent_risk > prior_risk * 1.1:
            regressions.append(
                f"Mission risk increased: {prior_risk:.3f} → {recent_risk:.3f}"
            )

        if not regressions:
            regressions.append("No mission regressions detected.")

    duration = _now() - start
    metrics = {"total_duration": duration}

    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "analysis_type": "regression_scan",
            "risk": risk,
            "metrics": metrics,
        },
    )

    reliability = _compute_reliability(ctx["memory"]["mission_history"])

    return {
        "status": "ok",
        "regressions": regressions,
        "risk": risk,
        "notes": _apply_risk_notes(risk, notes),
        "mission_memory": ctx["memory"]["mission_history"],
        "mission_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    if action == "run_mission":
        return await _run_mission_action(args)
    if action == "mission_summary":
        return await _mission_summary_action(args)
    if action == "regression_scan":
        return await _regression_scan_action(args)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def mission_manager_bot():
    print(f"[{BOT_NAME}] Connecting to server…")

    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        await ws.send(
            json.dumps(
                {
                    "type": "register",
                    "role": BOT_NAME,
                    "protocol_version": PROTOCOL_VERSION,
                }
            )
        )

        while True:
            raw = await ws.recv()

            try:
                msg = json.loads(raw)
                print(f"\n================ RAW → {BOT_NAME.upper()} =================")
                print(json.dumps(msg, indent=4))
                print("==========================================================\n")
            except Exception:
                continue

            if msg.get("type") != "task":
                continue

            target = msg.get("agent") or msg.get("role")
            if target != BOT_NAME:
                continue

            if not validate_message(msg):
                print(f"[{BOT_NAME}] Invalid message rejected:", msg)
                continue

            task_id = msg["task_id"]
            action = msg["action"]
            args = msg.get("args", {})

            print(f"[{BOT_NAME}] Task received:", action, args)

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
                "protocol_version": PROTOCOL_VERSION,
            }

            print(f"\n================ {BOT_NAME.upper()} → COMMANDER =================")
            print(json.dumps(response, indent=4))
            print("==========================================================\n")

            await ws.send(json.dumps(response))


if __name__ == "__main__":
    asyncio.run(mission_manager_bot())

import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import asyncio
import websockets
import json
import uuid
import time
from collections import Counter
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "simulation"

print(">>> SIMULATION BOT LOADED (Universal, Freeze‑Compliant, Logged, Level‑5) <<<")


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
    ctx["memory"].setdefault("simulation_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    ctx = _clone_context(context)
    ctx["memory"]["simulation_history"].append(entry)


def _compute_reliability(history: list) -> dict:
    total = len(history)
    if total == 0:
        return {"success_rate": 0.0, "failure_rate": 0.0, "average_duration": 0.0}
    successes = sum(1 for e in history if e.get("status") == "ok")
    failures = total - successes
    total_duration = sum(e.get("metrics", {}).get("total_duration", 0.0) for e in history)
    return {
        "success_rate": successes / total,
        "failure_rate": failures / total,
        "average_duration": total_duration / total if total else 0.0,
    }


def _apply_risk_notes(risk: int, notes: list) -> list:
    if risk > 70:
        notes.append("High risk – favor conservative scenarios and defensive next steps.")
    elif risk > 30:
        notes.append("Medium risk – validate assumptions before acting on simulations.")
    return notes


# ------------------------------------------------------------
# CORE SCENARIO ENGINE (ORIGINAL LOGIC, REFACTORED)
# ------------------------------------------------------------
def _parse_input(raw):
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except Exception:
            return {}
    return raw or {}


def _generate_base_scenarios(parsed):
    description = (
        parsed.get("description")
        or parsed.get("goal")
        or "task"
    )

    return [
        {
            "type": "best_case",
            "summary": f"Optimal outcome for {description}.",
            "probability": 0.2,
            "impacts": ["High success", "Low risk", "Fast execution"],
        },
        {
            "type": "expected_case",
            "summary": f"Most likely outcome for {description}.",
            "probability": 0.6,
            "impacts": ["Moderate success", "Manageable risk", "Normal execution time"],
        },
        {
            "type": "worst_case",
            "summary": f"Negative outcome for {description}.",
            "probability": 0.2,
            "impacts": ["Low success", "High risk", "Delays or failures"],
        },
    ]


def _score_scenarios(scenarios):
    score = 0.0
    for s in scenarios:
        if s["type"] == "best_case":
            score += s["probability"] * 1.0
        elif s["type"] == "expected_case":
            score += s["probability"] * 0.7
        elif s["type"] == "worst_case":
            score += s["probability"] * 0.2

    return {
        "risk_score": round(1 - score, 3),
        "confidence_score": round(score, 3),
    }


def _recommend_next(scores):
    if scores["risk_score"] > 0.5:
        return "architect"
    if scores["confidence_score"] > 0.7:
        return "deployment"
    return "evaluator"


# ------------------------------------------------------------
# RISK‑AWARE ADJUSTMENTS
# ------------------------------------------------------------
def _adjust_scenarios_for_risk(scenarios, risk: int):
    # Simple risk‑aware probability skew
    if risk > 70:
        # Increase worst_case probability, reduce best_case
        for s in scenarios:
            if s["type"] == "best_case":
                s["probability"] = max(0.05, s["probability"] * 0.5)
            elif s["type"] == "worst_case":
                s["probability"] = min(0.5, s["probability"] * 1.5)
    elif risk > 30:
        # Slightly reduce best_case, slightly increase worst_case
        for s in scenarios:
            if s["type"] == "best_case":
                s["probability"] = max(0.1, s["probability"] * 0.8)
            elif s["type"] == "worst_case":
                s["probability"] = min(0.3, s["probability"] * 1.2)

    # Normalize probabilities to sum to ~1
    total = sum(s["probability"] for s in scenarios)
    if total > 0:
        for s in scenarios:
            s["probability"] = round(s["probability"] / total, 3)
    return scenarios


# ------------------------------------------------------------
# ACTION: SIMULATE (LEVEL‑5)
# ------------------------------------------------------------
async def _simulate_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    raw = args.get("input", {})
    parsed = _parse_input(raw)

    scenarios = _generate_base_scenarios(parsed)
    scenarios = _adjust_scenarios_for_risk(scenarios, risk)
    scores = _score_scenarios(scenarios)
    next_bot = _recommend_next(scores)

    duration = _now() - start
    metrics = {"total_duration": duration}
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "scores": scores,
        "next_bot": next_bot,
    }
    _record_history(ctx, entry)

    reliability = _compute_reliability(ctx["memory"]["simulation_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "scenarios": scenarios,
        "scores": scores,
        "handoff": {"recommended_next_bot": next_bot},
        "risk": risk,
        "notes": notes,
        "simulation_memory": ctx["memory"]["simulation_history"],
        "simulation_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION: SCENARIO_BREAKDOWN
# ------------------------------------------------------------
async def _scenario_breakdown_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    raw = args.get("input", {})
    parsed = _parse_input(raw)
    scenarios = _generate_base_scenarios(parsed)
    scenarios = _adjust_scenarios_for_risk(scenarios, risk)
    scores = _score_scenarios(scenarios)

    impacts_counter = Counter()
    for s in scenarios:
        for imp in s.get("impacts", []):
            impacts_counter[imp] += 1

    breakdown = {
        "scenario_count": len(scenarios),
        "probabilities": {s["type"]: s["probability"] for s in scenarios},
        "impact_frequency": dict(impacts_counter),
        "scores": scores,
    }

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
            "analysis_type": "scenario_breakdown",
        },
    )

    reliability = _compute_reliability(ctx["memory"]["simulation_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "breakdown": breakdown,
        "risk": risk,
        "notes": notes,
        "simulation_memory": ctx["memory"]["simulation_history"],
        "simulation_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION: RISK_PROJECTION
# ------------------------------------------------------------
async def _risk_projection_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    raw = args.get("input", {})
    parsed = _parse_input(raw)
    scenarios = _generate_base_scenarios(parsed)
    scenarios = _adjust_scenarios_for_risk(scenarios, risk)
    scores = _score_scenarios(scenarios)

    projected_risk = scores["risk_score"]
    projected_confidence = scores["confidence_score"]

    projection = {
        "projected_risk_score": projected_risk,
        "projected_confidence_score": projected_confidence,
        "risk_band": (
            "high" if projected_risk > 0.7
            else "medium" if projected_risk > 0.4
            else "low"
        ),
    }

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
            "analysis_type": "risk_projection",
        },
    )

    reliability = _compute_reliability(ctx["memory"]["simulation_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "projection": projection,
        "risk": risk,
        "notes": notes,
        "simulation_memory": ctx["memory"]["simulation_history"],
        "simulation_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION: SIMULATION_SUMMARY
# ------------------------------------------------------------
async def _simulation_summary_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    history = ctx["memory"]["simulation_history"]
    total = len(history)

    if total == 0:
        summary = {
            "total_simulations": 0,
            "average_risk_score": 0.0,
            "average_confidence_score": 0.0,
            "next_bot_frequency": {},
        }
    else:
        risk_scores = []
        conf_scores = []
        next_bots = Counter()
        for ev in history:
            scores = ev.get("scores", {})
            if "risk_score" in scores:
                risk_scores.append(scores["risk_score"])
            if "confidence_score" in scores:
                conf_scores.append(scores["confidence_score"])
            if ev.get("next_bot"):
                next_bots[ev["next_bot"]] += 1

        avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0.0
        avg_conf = sum(conf_scores) / len(conf_scores) if conf_scores else 0.0

        summary = {
            "total_simulations": total,
            "average_risk_score": round(avg_risk, 3),
            "average_confidence_score": round(avg_conf, 3),
            "next_bot_frequency": dict(next_bots),
        }

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
            "analysis_type": "simulation_summary",
        },
    )

    reliability = _compute_reliability(ctx["memory"]["simulation_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "summary": summary,
        "risk": risk,
        "notes": notes,
        "simulation_memory": ctx["memory"]["simulation_history"],
        "simulation_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION: REGRESSION_SCAN
# ------------------------------------------------------------
async def _regression_scan_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    window = int(args.get("window", 20))
    history = ctx["memory"]["simulation_history"]

    if len(history) < 2 * window:
        regressions = ["Not enough data for regression scan."]
    else:
        recent = history[-window:]
        prior = history[-2 * window : -window]

        def avg_risk(events):
            vals = [e.get("scores", {}).get("risk_score", 0.0) for e in events]
            return sum(vals) / len(vals) if vals else 0.0

        recent_risk = avg_risk(recent)
        prior_risk = avg_risk(prior)

        regressions = []
        if recent_risk > prior_risk * 1.1:
            regressions.append(
                f"Average risk increased: {prior_risk:.3f} → {recent_risk:.3f}"
            )
        if not regressions:
            regressions.append("No simulation regressions detected.")

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
            "analysis_type": "regression_scan",
        },
    )

    reliability = _compute_reliability(ctx["memory"]["simulation_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "regressions": regressions,
        "risk": risk,
        "notes": notes,
        "simulation_memory": ctx["memory"]["simulation_history"],
        "simulation_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatch simulation actions to Level‑5 implementations.
    """
    if action == "simulate":
        return await _simulate_action(args)
    if action == "scenario_breakdown":
        return await _scenario_breakdown_action(args)
    if action == "risk_projection":
        return await _risk_projection_action(args)
    if action == "simulation_summary":
        return await _simulation_summary_action(args)
    if action == "regression_scan":
        return await _regression_scan_action(args)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def simulation_bot():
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
            except Exception as e:  # pragma: no cover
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

            print(f"\n================ {BOT_NAME.upper()} → COMMANDER =================")
            print(json.dumps(response, indent=4))
            print("==========================================================\n")

            await ws.send(json.dumps(response))


if __name__ == "__main__":
    asyncio.run(simulation_bot())

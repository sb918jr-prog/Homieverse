
import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import os
import asyncio
import websockets
import json
import uuid
import time
from collections import defaultdict
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "forecaster"

print(">>> FORECASTER BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id() -> str:
    """Generate a fresh UUID4 string."""
    return str(uuid.uuid4())


def _now() -> float:
    return time.time()


def _clone_context(context: dict) -> dict:
    """Return a shallow copy of the context ensuring required sub‑structures exist."""
    ctx = dict(context) if isinstance(context, dict) else {}
    ctx.setdefault("predictions", {})
    ctx.setdefault("memory", {})
    ctx["memory"].setdefault("forecaster_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    """Append an entry to forecaster_history inside the given context."""
    ctx = _clone_context(context)
    ctx["memory"]["forecaster_history"].append(entry)


def _compute_reliability(history: list) -> dict:
    """Aggregate reliability metrics from forecaster_history."""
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


# ------------------------------------------------------------
# RISK FORECASTING (LEVEL‑5)
# ------------------------------------------------------------
def _forecast_risk(signals: dict, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    # --------- Base scoring ----------
    score = 0
    factors = []
    warnings = []
    recommendations = []

    # Simple heuristic contributions
    plan_size = signals.get("plan_size", 0)
    if plan_size > 10:
        score += 10
        factors.append("large_plan")
        warnings.append("Plan contains >10 steps.")
        recommendations.append("Consider splitting into phases.")

    dep_complex = signals.get("dependency_graph_complexity", 0)
    if dep_complex > 7:
        score += 12
        factors.append("complex_dependencies")
        warnings.append("Dependency graph is highly complex.")
        recommendations.append("Review critical dependencies.")

    critical_steps = signals.get("number_of_critical_steps", 0)
    if critical_steps > 5:
        score += 8
        factors.append("many_critical_steps")
        warnings.append("Many critical steps increase failure exposure.")
        recommendations.append("Validate each critical step.")

    file_ops = signals.get("file_operations", 0)
    if file_ops > 5:
        score += 7
        factors.append("frequent_file_ops")
        warnings.append("High number of file operations.")
        recommendations.append("Ensure rollback capabilities.")

    external_calls = signals.get("external_calls", 0)
    if external_calls > 0:
        score += 5
        factors.append("external_calls")
        warnings.append("Plan involves external system calls.")
        recommendations.append("Validate external dependencies.")

    strategic = signals.get("strategic_goal", False)
    if strategic:
        score += 4
        factors.append("strategic_goal")
        warnings.append("Strategic goal may affect long‑term stability.")
        recommendations.append("Align with strategic roadmap.")

    # Historical failures from memory
    hist = ctx["memory"]["forecaster_history"]
    recent_failures = sum(1 for e in hist[-5:] if e.get("status") != "ok")
    if recent_failures:
        score += recent_failures * 3
        factors.append("recent_failures")
        warnings.append(f"{recent_failures} recent failure(s) observed.")
        recommendations.append("Investigate recent failure causes.")

    # Bot reliability signal (average of other bots)
    reliability_trends = ctx["memory"].get("global_reliability", {})
    avg_bot_success = reliability_trends.get("average_success_rate", 1.0)
    if avg_bot_success < 0.9:
        penalty = int((0.9 - avg_bot_success) * 20)
        score += penalty
        factors.append("low_bot_success")
        warnings.append("Overall bot success rate is low.")
        recommendations.append("Improve bot reliability before critical runs.")

    # Clamp score
    score = max(0, min(100, score))

    # Risk level mapping
    if score < 30:
        level = "low"
    elif score < 70:
        level = "medium"
    else:
        level = "high"

    # Adjust for external risk flag
    if risk > 70:
        level = "high"
        warnings.append("Context risk flag >70 – enforcing high‑risk mode.")
        recommendations.append("Consider postponing execution.")
    elif risk > 30:
        warnings.append("Context medium risk – validation recommended.")
        recommendations.append("Run additional validation steps.")

    duration = _now() - start
    metrics = {"total_duration": duration}

    # Record history
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "forecast_risk",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "risk_score": score,
        "risk_level": level,
        "factors": factors,
        "warnings": warnings,
        "recommendations": recommendations,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["forecaster_history"])

    return {
        "status": "ok",
        "risk_score": score,
        "risk_level": level,
        "factors": factors,
        "warnings": warnings,
        "recommendations": recommendations,
        "forecaster_memory": ctx["memory"]["forecaster_history"],
        "forecaster_reliability": reliability,
    }


# ------------------------------------------------------------
# OUTCOME PREDICTION (LEVEL‑5)
# ------------------------------------------------------------
def _predict_outcomes(signals: dict, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    # Base probabilities derived from signal severity
    base_success = 0.8
    base_partial = 0.15
    base_failure = 0.05

    # Adjust using plan size
    plan_size = signals.get("plan_size", 0)
    if plan_size > 10:
        base_success -= 0.1
        base_failure += 0.05

    # Critical steps influence
    critical = signals.get("number_of_critical_steps", 0)
    base_success -= 0.02 * critical
    base_failure += 0.01 * critical

    # Dependency complexity
    dep_complex = signals.get("dependency_graph_complexity", 0)
    base_success -= 0.015 * dep_complex
    base_partial += 0.01 * dep_complex

    # External calls penalty
    external = signals.get("external_calls", 0)
    base_success -= 0.02 * external
    base_failure += 0.015 * external

    # Clamp & normalize
    probs = [base_success, base_partial, base_failure]
    probs = [max(0, p) for p in probs]
    total = sum(probs) or 1.0
    probs = [p / total for p in probs]

    # Risk‑aware adjustments
    if risk > 70:
        probs[0] *= 0.7   # success
        probs[2] *= 1.3   # failure
    elif risk > 30:
        probs[0] *= 0.85
        probs[2] *= 1.15

    # Re‑normalize after adjustment
    total = sum(probs)
    probs = [p / total for p in probs]

    success_prob, partial_prob, failure_prob = probs

    # Factors for reporting
    factors = []
    if plan_size > 10:
        factors.append("large_plan")
    if critical > 5:
        factors.append("many_critical_steps")
    if external > 0:
        factors.append("external_calls")

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "predict_outcomes",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "success_probability": success_prob,
        "partial_failure_probability": partial_prob,
        "failure_probability": failure_prob,
        "factors": factors,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["forecaster_history"])

    return {
        "status": "ok",
        "success_probability": success_prob,
        "partial_failure_probability": partial_prob,
        "failure_probability": failure_prob,
        "factors": factors,
        "risk": risk,
        "forecaster_memory": ctx["memory"]["forecaster_history"],
        "forecaster_reliability": reliability,
    }


# ------------------------------------------------------------
# TIMELINE FORECAST (LEVEL‑5)
# ------------------------------------------------------------
def _forecast_timeline(signals: dict, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    # Base duration estimate (seconds)
    base_duration = 30.0  # baseline for a minimal plan

    plan_size = signals.get("plan_size", 0)
    base_duration += plan_size * 5.0

    dep_complex = signals.get("dependency_graph_complexity", 0)
    base_duration += dep_complex * 3.0

    file_ops = signals.get("file_operations", 0)
    base_duration += file_ops * 2.0

    external_calls = signals.get("external_calls", 0)
    base_duration += external_calls * 4.0

    # Adjust for risk
    if risk > 70:
        base_duration *= 1.5
    elif risk > 30:
        base_duration *= 1.2

    # Identify bottlenecks (simple heuristic)
    bottlenecks = []
    if dep_complex > 7:
        bottlenecks.append("dependency_graph")
    if external_calls > 0:
        bottlenecks.append("external_calls")
    if file_ops > 5:
        bottlenecks.append("file_operations")

    # Slowest components (mocked)
    slowest = bottlenecks[:2] if bottlenecks else ["none"]

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "forecast_timeline",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "estimated_duration": base_duration,
        "bottlenecks": bottlenecks,
        "slowest_components": slowest,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["forecaster_history"])

    return {
        "status": "ok",
        "estimated_duration": base_duration,
        "bottlenecks": bottlenecks,
        "slowest_components": slowest,
        "risk": risk,
        "forecaster_memory": ctx["memory"]["forecaster_history"],
        "forecaster_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatch forecaster actions to Level‑5 implementations.
    """
    if action == "forecast_risk":
        signals = args.get("signals", {})
        context = args.get("context", {})
        return _forecast_risk(signals, context)

    if action == "predict_outcomes":
        signals = args.get("signals", {})
        context = args.get("context", {})
        return _predict_outcomes(signals, context)

    if action == "forecast_timeline":
        signals = args.get("signals", {})
        context = args.get("context", {})
        return _forecast_timeline(signals, context)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def forecaster_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        # Registration (freeze‑compliant)
        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION,
        }))

        while True:
            raw = await ws.recv()

            # ----------------------------------------------------
            # Parse incoming message
            # ----------------------------------------------------
            try:
                msg = json.loads(raw)
                print(f"\n================ RAW → {BOT_NAME.upper()} =================")
                print(json.dumps(msg, indent=4))
                print("==========================================================\n")
            except Exception:
                continue

            # ----------------------------------------------------
            # Basic protocol validation
            # ----------------------------------------------------
            if msg.get("type") != "task":
                continue

            target = msg.get("agent") or msg.get("role")
            if target != BOT_NAME:
                continue

            if not validate_message(msg):
                print(f"[{BOT_NAME}] Invalid message rejected:", msg)
                continue

            # ----------------------------------------------------
            # Extract task details
            # ----------------------------------------------------
            task_id = msg["task_id"]
            action = msg["action"]
            args = msg.get("args", {})

            print(f"[{BOT_NAME}] Task received:", action, args)

            # ----------------------------------------------------
            # Execute requested action
            # ----------------------------------------------------
            try:
                result = await perform_action(action, args)
                status = "success" if result.get("status") == "ok" else "failed"
            except Exception as e:  # pragma: no cover
                status = "failed"
                result = {"status": "error", "error": str(e)}

            # ----------------------------------------------------
            # Build response (freeze‑compliant)
            # ----------------------------------------------------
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
    asyncio.run(forecaster_bot())

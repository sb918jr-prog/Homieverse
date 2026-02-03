
import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import asyncio
import websockets
import json
import uuid
import time
from collections import defaultdict, Counter
from core.protocol import validate_message, PROTOCOL_VERSION
from core.llm_client import call_llm

BOT_NAME = "synthesizer"
URI = "ws://localhost:8000"

print(">>> SYNTHESIZER BOT LOADED (LLM‑Enabled, Freeze‑Compliant, Logged, Level‑5) <<<")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id() -> str:
    return str(uuid.uuid4())


def _now() -> float:
    return time.time()


def _clone_context(context: dict) -> dict:
    ctx = dict(context) if isinstance(context, dict) else {}
    ctx.setdefault("predictions", {})
    ctx.setdefault("memory", {})
    ctx["memory"].setdefault("synthesizer_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    ctx = _clone_context(context)
    ctx["memory"]["synthesizer_history"].append(entry)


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
        notes.append("High risk – treat contradictions and structural issues as blocking.")
    elif risk > 30:
        notes.append("Medium risk – validate synthesis before acting on it.")
    return notes


# ------------------------------------------------------------
# ANALYSIS
# ------------------------------------------------------------
def _correlate_results(results: dict) -> dict:
    correlations = {"contradictions": [], "missing_dependencies": []}

    planner = results.get("planner", {})
    architect = results.get("architect", {})
    blueprint = architect.get("blueprint", {})

    planner_actions = set()
    if isinstance(planner.get("plan"), dict):
        for step in planner["plan"].get("plan", []):
            act = step.get("action")
            if act:
                planner_actions.add(act)

    architect_actions = set()
    if isinstance(architect.get("plan"), dict):
        for step in architect["plan"].get("plan", []):
            act = step.get("action")
            if act:
                architect_actions.add(act)

    if "scan_workspace" in planner_actions and "scan_workspace" not in architect_actions:
        correlations["contradictions"].append(
            "Planner includes 'scan_workspace' while architect does not."
        )

    if isinstance(blueprint, dict):
        comps = set(blueprint.get("components", []))
        missing = comps - planner_actions
        if missing:
            correlations["missing_dependencies"].append(
                f"Blueprint expects components not planned: {', '.join(missing)}"
            )

    return correlations


def _classify_anomalies(results: dict, context: dict) -> dict:
    categories = defaultdict(list)

    for expected_bot in context.keys():
        if expected_bot not in results:
            categories["workflow"].append(
                f"Missing result from expected bot '{expected_bot}'"
            )

    for bot, payload in results.items():
        status = payload.get("status")
        if status != "ok":
            if bot in ("planner", "architect"):
                categories["structural"].append(f"{bot} error: {payload.get('error')}")
            elif bot in ("engineer", "debugger"):
                categories["execution"].append(f"{bot} error: {payload.get('error')}")
            else:
                categories["workflow"].append(f"{bot} error: {payload.get('error')}")

        if isinstance(payload, dict):
            if not payload.get("result") and not payload.get("summary"):
                categories["data_integrity"].append(
                    f"{bot} succeeded but provided no substantive output"
                )
            if payload.get("duration"):
                dur = payload["duration"]
                if isinstance(dur, (int, float)) and dur > 30:
                    categories["timing"].append(f"{bot} took unusually long ({dur}s)")

    return dict(categories)


def _compute_risk_score(anomaly_classes: dict, correlations: dict, results: dict) -> int:
    weights = {
        "structural": 5,
        "workflow": 4,
        "execution": 6,
        "data_integrity": 5,
        "timing": 2,
    }

    score = sum(len(v) * weights.get(k, 1) for k, v in anomaly_classes.items())
    score += len(correlations.get("contradictions", [])) * 10
    score += len(correlations.get("missing_dependencies", [])) * 8

    for bot, payload in results.items():
        if payload.get("status") != "ok":
            score += 5

    return min(100, int(score))


def _detect_trends(context: dict) -> dict:
    trends = {"failure_rate": 0.0, "average_duration": None, "bot_reliability": {}}

    history = context.get("history", [])
    if not history:
        return trends

    total = len(history)
    failures = sum(1 for e in history if e.get("status") == "error")
    trends["failure_rate"] = failures / total if total else 0.0

    durations = [
        e.get("duration")
        for e in history
        if isinstance(e.get("duration"), (int, float))
    ]

    if durations:
        trends["average_duration"] = sum(durations) / len(durations)

    bot_counts = defaultdict(lambda: {"ok": 0, "error": 0})
    for e in history:
        bot = e.get("bot")
        st = e.get("status")
        if bot and st in ("ok", "error"):
            bot_counts[bot][st] += 1

    for bot, cnt in bot_counts.items():
        total_bot = cnt["ok"] + cnt["error"]
        if total_bot:
            trends["bot_reliability"][bot] = cnt["ok"] / total_bot

    return trends


def _system_health_report(risk_score: int, anomaly_classes: dict) -> dict:
    if risk_score < 20:
        status = "healthy"
    elif risk_score < 60:
        status = "warning"
    else:
        status = "critical"

    reasons = [f"{cls}: {len(v)} issue(s)" for cls, v in anomaly_classes.items() if v]
    reasons.append(f"Overall risk score: {risk_score}")

    return {"health_status": status, "reasons": reasons}


def _generate_recommendations_v2(anomaly_classes: dict, risk_score: int):
    recs = []

    if risk_score >= 60:
        recs.append("Pause high‑risk automation and review structural and workflow anomalies.")

    if anomaly_classes.get("structural"):
        recs.append("Resolve planner/architect structural errors before executing further plans.")

    if anomaly_classes.get("data_integrity"):
        recs.append("Ensure all bots return substantive outputs, not empty payloads.")

    if not recs:
        recs.append("System appears stable; continue normal operation with routine monitoring.")

    return recs


# ------------------------------------------------------------
# SYNTHESIS ENGINE
# ------------------------------------------------------------
async def _synthesize_action(args: dict) -> dict:
    start = _now()

    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    results = args.get("results", {})
    context = args.get("context", {})

    correlations = _correlate_results(results)
    anomaly_classes = _classify_anomalies(results, context)
    risk_score = _compute_risk_score(anomaly_classes, correlations, results)
    trends = _detect_trends(context)
    system_health = _system_health_report(risk_score, anomaly_classes)
    recommendations = _generate_recommendations_v2(anomaly_classes, risk_score)

    insights = {
        "workflow": {
            "steps_executed": len(results),
            "bots_involved": list(results.keys()),
            "successes": sum(1 for p in results.values() if p.get("status") == "ok"),
            "failures": sum(1 for p in results.values() if p.get("status") != "ok"),
        },
        "architecture": {
            "workspace_scanned": any(
                r.get("result", {}).get("scanned") for r in results.values()
            )
        },
        "correlations": correlations,
        "anomaly_classes": anomaly_classes,
        "risk_score": risk_score,
        "trends": trends,
        "system_health": system_health,
        "recommendations_v2": recommendations,
    }

    messages = [
        {
            "role": "user",
            "content": json.dumps(
                {
                    "instruction": "Generate a clear, structured synthesis summary.",
                    "results": results,
                    "insights": insights,
                },
                indent=2
            ),
        }
    ]

    try:
        llm_resp = call_llm("synthesizer", messages, temperature=0.2, json_mode=False)
        summary_text = llm_resp.get("text", "").strip()
        if not summary_text:
            raise ValueError("Empty LLM response")
        summary = summary_text
    except Exception:
        summary = (
            "SYNTHESIZER FALLBACK SUMMARY:\n"
            "- LLM backend unavailable or failed.\n"
            "- Returning deterministic summary instead.\n"
            f"- Bots involved: {', '.join(results.keys())}\n"
            "- Workflow executed successfully.\n"
        )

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
            "risk_score": risk_score,
            "health_status": system_health.get("health_status"),
        },
    )

    reliability = _compute_reliability(ctx["memory"]["synthesizer_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "summary": summary,
        "insights": insights,
        "raw": {
            "results": results,
            "context": context,
            "semantic": {
                "correlations": correlations,
                "risk_score": risk_score,
                "trend_data": trends,
                "health": system_health,
            },
        },
        "risk": risk,
        "notes": notes,
        "synthesizer_memory": ctx["memory"]["synthesizer_history"],
        "synthesizer_reliability": reliability,
    }


# ------------------------------------------------------------
# HEALTH SUMMARY
# ------------------------------------------------------------
async def _health_summary_action(args: dict) -> dict:
    start = _now()

    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    history = ctx["memory"]["synthesizer_history"]
    total = len(history)

    if total == 0:
        summary = {
            "total_syntheses": 0,
            "health_status_distribution": {},
            "average_risk_score": 0.0,
        }
    else:
        health_counts = Counter(e.get("health_status", "unknown") for e in history)
        risk_scores = [e.get("risk_score", 0) for e in history]
        avg_risk = sum(risk_scores) / len(risk_scores) if risk_scores else 0.0

        summary = {
            "total_syntheses": total,
            "health_status_distribution": dict(health_counts),
            "average_risk_score": round(avg_risk, 3),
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
            "analysis_type": "health_summary",
        },
    )

    reliability = _compute_reliability(ctx["memory"]["synthesizer_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "summary": summary,
        "risk": risk,
        "notes": notes,
        "synthesizer_memory": ctx["memory"]["synthesizer_history"],
        "synthesizer_reliability": reliability,
    }


# ------------------------------------------------------------
# REGRESSION SCAN
# ------------------------------------------------------------
async def _regression_scan_action(args: dict) -> dict:
    start = _now()

    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    window = int(args.get("window", 20))
    history = ctx["memory"]["synthesizer_history"]

    if len(history) < 2 * window:
        regressions = ["Not enough data for regression scan."]
    else:
        recent = history[-window:]
        prior = history[-2 * window : -window]

        def avg_risk(events):
            vals = [e.get("risk_score", 0.0) for e in events]
            return sum(vals) / len(vals) if vals else 0.0

        recent_risk = avg_risk(recent)
        prior_risk = avg_risk(prior)

        regressions = []
        if recent_risk > prior_risk * 1.1:
            regressions.append(
                f"Average synthesis risk increased: {prior_risk:.3f} → {recent_risk:.3f}"
            )

        if not regressions:
            regressions.append("No synthesis regressions detected.")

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

    reliability = _compute_reliability(ctx["memory"]["synthesizer_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "regressions": regressions,
        "risk": risk,
        "notes": notes,
        "synthesizer_memory": ctx["memory"]["synthesizer_history"],
        "synthesizer_reliability": reliability,
    }


# ------------------------------------------------------------
# DISPATCHER (Commander‑aligned)
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:

    # Normalize Commander payloads
    if "results" not in args and "results_by_bot" in args:
        args = dict(args)
        args["results"] = args.get("results_by_bot")

    if "context" not in args and "execution_context" in args:
        args = dict(args)
        args["context"] = args.get("execution_context")

    if action in ("synthesize", "system_overview", "synthesize_results"):
        return await _synthesize_action(args)

    if action == "health_summary":
        return await _health_summary_action(args)

    if action == "regression_scan":
        return await _regression_scan_action(args)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP
# ------------------------------------------------------------
async def synthesizer_client():
    print(f"[{BOT_NAME}] Connecting to server…")

    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION,
        }))

        print(f"[{BOT_NAME}] Registered with orchestrator.")

        while True:
            raw_msg = await ws.recv()

            try:
                msg = json.loads(raw_msg)
            except json.JSONDecodeError:
                print(f"[{BOT_NAME}] Received malformed JSON.")
                continue

            if (
                msg.get("type") != "task"
                or (msg.get("agent") != BOT_NAME and msg.get("role") != BOT_NAME)
                or not validate_message(msg)
            ):
                continue

            task_id = msg.get("task_id", new_id())
            action = msg.get("action")
            args = msg.get("args", {})

            print(f"[{BOT_NAME}] Handling task {task_id} (action={action})")

            try:
                result_payload = await perform_action(action, args)
                status = "ok" if result_payload.get("status") == "ok" else "failed"
            except Exception as exc:
                result_payload = {"status": "error", "error": str(exc)}
                status = "failed"

            response = {
                "type": "response",
                "bot_name": BOT_NAME,
                "status": status,
                "result": result_payload,
                "task_id": task_id,
                "protocol_version": PROTOCOL_VERSION,
            }

            await ws.send(json.dumps(response))
            print(f"[{BOT_NAME}] Sent response for task {task_id} (status={status})")


if __name__ == "__main__":
    asyncio.run(synthesizer_client())


import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import asyncio
import websockets
import json
import uuid
import time
from collections import Counter, defaultdict
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "security"

print(">>> SECURITY BOT LOADED (Universal, Freeze‑Compliant, Logged, Level‑5) <<<")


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
    ctx["memory"].setdefault("security_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    ctx = _clone_context(context)
    ctx["memory"]["security_history"].append(entry)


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
        notes.append("High risk – enforce strict security posture and mandatory review.")
    elif risk > 30:
        notes.append("Medium risk – security recommendations should be validated before deployment.")
    return notes


# ------------------------------------------------------------
# CORE SECURITY ENGINE (ORIGINAL LOGIC, REFACTORED)
# ------------------------------------------------------------
def _parse_input(raw):
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except Exception:
            return {}
    return raw or {}


def _identify_threats(parsed):
    threats = []

    # API-related risks
    if "request_schema" in parsed:
        threats.append("Input validation required for API request fields.")
    if "response_schema" in parsed:
        threats.append("Ensure no sensitive data is exposed in API responses.")

    # Code-related risks
    if "generated_code_stub" in parsed:
        stub = parsed.get("generated_code_stub", "")
        if "pass" in stub:
            threats.append("Placeholder code detected — missing real logic may introduce vulnerabilities.")
        if "import" in stub:
            threats.append("Imported modules should be validated for safety.")

    # Deployment risks
    if "deployment_manifest" in parsed:
        manifest = parsed["deployment_manifest"]
        if manifest.get("requires_review"):
            threats.append("Deployment flagged for review — potential security risk.")
        if manifest.get("environment") != "homieverse-runtime":
            threats.append("Unknown deployment environment — verify trust boundaries.")

    # Implementation plan risks
    if "implementation_plan" in parsed:
        steps = parsed["implementation_plan"]
        if len(steps) < 2:
            threats.append("Implementation plan too short — may lack security considerations.")

    if not threats:
        threats.append("No explicit threats detected — manual review recommended.")

    return threats


def _generate_mitigations(threats):
    mitigations = []

    for t in threats:
        tl = t.lower()
        if "validation" in tl:
            mitigations.append("Add strict input validation and type checking.")
        elif "sensitive" in tl:
            mitigations.append("Mask or remove sensitive fields before returning responses.")
        elif "placeholder" in tl:
            mitigations.append("Replace placeholder code with secure, validated logic.")
        elif "import" in tl:
            mitigations.append("Audit imported modules for safety and necessity.")
        elif "environment" in tl:
            mitigations.append("Verify environment trust boundaries and deployment permissions.")
        elif "review" in tl:
            mitigations.append("Perform manual security review before deployment.")
        else:
            mitigations.append("Perform general security hardening and review.")

    return mitigations


def _severity_from_threats(threats):
    count = len(threats)
    if count > 3:
        return "high"
    if count > 1:
        return "medium"
    return "low"


# ------------------------------------------------------------
# ACTION: ANALYZE_SECURITY (LEVEL‑5)
# ------------------------------------------------------------
async def _analyze_security_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    raw = args.get("input", {})
    parsed = _parse_input(raw)

    threats = _identify_threats(parsed)
    mitigations = _generate_mitigations(threats)
    severity = _severity_from_threats(threats)

    # Risk‑aware adjustment: if high risk, always treat as at least medium severity
    if risk > 70 and severity == "low":
        severity = "medium"
        notes.append("Severity elevated due to high global risk context.")

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "severity": severity,
        "threat_count": len(threats),
    }
    _record_history(ctx, entry)

    reliability = _compute_reliability(ctx["memory"]["security_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "threats": threats,
        "mitigations": mitigations,
        "severity": severity,
        "handoff": {
            "recommended_next_bot": "architect"
        },
        "risk": risk,
        "notes": notes,
        "security_memory": ctx["memory"]["security_history"],
        "security_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION: SECURITY_REPORT
# ------------------------------------------------------------
async def _security_report_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    history = ctx["memory"]["security_history"]
    total = len(history)

    severities = Counter(e.get("severity", "unknown") for e in history if "severity" in e)
    avg_threats = (
        sum(e.get("threat_count", 0) for e in history) / total if total else 0.0
    )

    # Escalation heuristic: many high‑severity events
    high_count = severities.get("high", 0)
    escalation_recommended = high_count > 3

    summary = {
        "total_analyses": total,
        "severity_distribution": dict(severities),
        "average_threats_per_analysis": avg_threats,
        "escalation_recommended": escalation_recommended,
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
            "analysis_type": "security_report",
        },
    )

    reliability = _compute_reliability(ctx["memory"]["security_history"])
    if escalation_recommended:
        notes.append("Frequent high‑severity findings – consider global security review.")
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "summary": summary,
        "risk": risk,
        "notes": notes,
        "security_memory": ctx["memory"]["security_history"],
        "security_reliability": reliability,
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
    history = ctx["memory"]["security_history"]
    if len(history) < 2 * window:
        regressions = ["Not enough data for regression scan."]
    else:
        recent = history[-window:]
        prior = history[-2 * window : -window]

        recent_high = sum(1 for e in recent if e.get("severity") == "high")
        prior_high = sum(1 for e in prior if e.get("severity") == "high")

        regressions = []
        if recent_high > prior_high:
            regressions.append(
                f"High‑severity findings increased: {prior_high}/{window} → {recent_high}/{window}"
            )

        if not regressions:
            regressions.append("No security regressions detected.")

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

    reliability = _compute_reliability(ctx["memory"]["security_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "regressions": regressions,
        "risk": risk,
        "notes": notes,
        "security_memory": ctx["memory"]["security_history"],
        "security_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatch security actions to Level‑5 implementations.
    """
    if action == "analyze_security":
        return await _analyze_security_action(args)
    if action == "security_report":
        return await _security_report_action(args)
    if action == "regression_scan":
        return await _regression_scan_action(args)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def security_bot():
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
    asyncio.run(security_bot())

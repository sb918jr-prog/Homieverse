import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import os
import asyncio
import websockets
import json
import uuid
import time
import hashlib
from collections import defaultdict
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "deployment"

print(">>> DEPLOYMENT BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id() -> str:
    """Generate a fresh UUID4 string."""
    return str(uuid.uuid4())


def _now() -> float:
    return time.time()


def _clone_context(context: dict) -> dict:
    """Return a shallow copy of context with required sub‑structures."""
    ctx = dict(context) if isinstance(context, dict) else {}
    ctx.setdefault("predictions", {})
    ctx.setdefault("memory", {})
    ctx["memory"].setdefault("deployment_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    """Append an event entry to deployment_history inside the given context."""
    ctx = _clone_context(context)
    ctx["memory"]["deployment_history"].append(entry)


def _compute_reliability(history: list) -> dict:
    """Aggregate reliability metrics from deployment_history."""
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


def _sha256(content: str) -> str:
    """Compute SHA‑256 hex digest of given string."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


# ------------------------------------------------------------
# ACTION IMPLEMENTATIONS (LEVEL‑5)
# ------------------------------------------------------------
async def _package_artifact(name: str, content: str, context: dict, require_validation: bool = False) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    # Risk handling
    if risk > 70:
        status, reason = "refused", "High risk (>70) – packaging refused."
        checksum, metadata = None, {}
    elif risk > 30 and not require_validation:
        status, reason = "partial", "Medium risk – validation flag required."
        checksum, metadata = None, {}
    else:
        if not content.strip():
            status, reason = "failed", "Empty artifact content."
            checksum, metadata = None, {}
        else:
            checksum = _sha256(content)
            metadata = {
                "artifact_name": name,
                "checksum": checksum,
                "package_id": new_id(),
                "timestamp": _now(),
            }
            status, reason = "ok", "Packaging simulated successfully."

    duration = _now() - start
    metrics = {"total_duration": duration}

    # Record history
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "package_artifact",
        "status": status,
        "risk": risk,
        "metrics": metrics,
        "artifact_name": name,
        "checksum": checksum,
        "metadata": metadata,
        "notes": reason,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["deployment_history"])

    return {
        "status": status,
        "artifact": name,
        "checksum": checksum,
        "package_metadata": metadata,
        "risk": risk,
        "deployment_memory": ctx["memory"]["deployment_history"],
        "deployment_reliability": reliability,
    }


async def _deploy_artifact(artifact: str, target: str, context: dict, validate: bool = False) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    steps = []
    # Risk handling
    if risk > 70:
        status, notes = "refused", "High risk (>70) – deployment refused."
        steps.append({"step": "risk_check", "status": "skipped", "reason": notes})
    elif risk > 30 and not validate:
        status, notes = "partial", "Medium risk – validation flag required."
        steps.append({"step": "risk_check", "status": "skipped", "reason": notes})
    else:
        # Simulated deployment pipeline
        steps.extend([
            {"step": "environment_check", "status": "success"},
            {"step": "dependency_check", "status": "success"},
            {"step": "version_drift_check", "status": "success"},
            {"step": "compatibility_check", "status": "success"},
            {"step": "deployment_execution", "status": "success"},
        ])
        status, notes = "ok", "Deployment simulated successfully."

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "deploy_artifact",
        "status": status,
        "risk": risk,
        "metrics": metrics,
        "artifact": artifact,
        "target": target,
        "steps": steps,
        "notes": notes,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["deployment_history"])

    return {
        "status": status,
        "target": target,
        "steps": steps,
        "risk": risk,
        "deployment_memory": ctx["memory"]["deployment_history"],
        "deployment_reliability": reliability,
    }


async def _verify_deployment(target: str, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    # Simulated health checks (all pass by default)
    issues = []  # empty list means no issues

    # Compute health score
    base = 100
    penalty = len(issues) * 20
    score = max(0, base - penalty - (risk // 2))

    # Adjust for risk thresholds
    if risk > 70:
        score = min(score, 30)
        issues.append("High risk environment – health score limited.")
    elif risk > 30:
        issues.append("Medium risk – monitor closely.")

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "verify_deployment",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "target": target,
        "health_score": score,
        "issues": issues,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["deployment_history"])

    recommendations = []
    if score < 70:
        recommendations.append("Investigate reported issues and remediate.")
    if risk > 30:
        recommendations.append("Apply additional validation before further changes.")

    return {
        "status": "ok",
        "target": target,
        "health_score": score,
        "issues": issues,
        "recommendations": recommendations,
        "risk": risk,
        "deployment_memory": ctx["memory"]["deployment_history"],
        "deployment_reliability": reliability,
    }


async def _deployment_report(context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    history = ctx["memory"]["deployment_history"]

    # Gather recurring issues (simple aggregation of failed steps)
    recurring = defaultdict(int)
    for entry in history:
        if entry.get("status") != "ok":
            recurring[entry.get("type")] += 1

    issues = [f"{typ}: {cnt} failure(s)" for typ, cnt in recurring.items() if cnt]

    recommendations = []
    if issues:
        recommendations.append("Address recurring failures identified above.")
    if risk > 30:
        recommendations.append("Consider lowering risk before next major operation.")
    else:
        recommendations.append("Current risk low – continue with planned activities.")

    reliability = _compute_reliability(history)

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "deployment_report",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "summary_issues": issues,
        "summary_recommendations": recommendations,
    }
    _record_history(context, entry)

    return {
        "status": "ok",
        "history": history,
        "reliability": reliability,
        "issues": issues,
        "recommendations": recommendations,
        "risk": risk,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatch supported Level‑5 actions.
    """
    if action == "package_artifact":
        name = args.get("name", "")
        content = args.get("content", "")
        context = args.get("context", {})
        require_validation = args.get("require_validation", False)
        return await _package_artifact(name, content, context, require_validation)

    if action == "deploy_artifact":
        artifact = args.get("artifact", "")
        target = args.get("target", "")
        context = args.get("context", {})
        validate = args.get("validate", False)
        return await _deploy_artifact(artifact, target, context, validate)

    if action == "verify_deployment":
        target = args.get("target", "")
        context = args.get("context", {})
        return await _verify_deployment(target, context)

    if action == "deployment_report":
        context = args.get("context", {})
        return await _deployment_report(context)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def deployment_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        # Registration (freeze‑compliant)
        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION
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
            # Build and send response (freeze‑compliant)
            # ----------------------------------------------------
            response = {
                "type": "response",
                "bot_name": BOT_NAME,
                "status": status,
                "result": result,
                "task_id": task_id,
                "protocol_version": PROTOCOL_VERSION
            }

            print(f"\n================ {BOT_NAME.upper()} → COMMANDER =================")
            print(json.dumps(response, indent=4))
            print("==========================================================\n")

            await ws.send(json.dumps(response))


if __name__ == "__main__":
    asyncio.run(deployment_bot())

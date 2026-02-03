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
BOT_NAME = "automation"

print(">>> AUTOMATION BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id() -> str:
    """Generate a fresh UUID4 string."""
    return str(uuid.uuid4())


def _now() -> float:
    return time.time()


def _clone_context(context: dict) -> dict:
    """Return a shallow copy of context ensuring required sub‑structures exist."""
    ctx = dict(context) if isinstance(context, dict) else {}
    ctx.setdefault("predictions", {})
    ctx.setdefault("memory", {})
    ctx["memory"].setdefault("automation_history", [])
    return ctx


# ------------------------------------------------------------
# STEP EXECUTION (LEVEL‑5)
# ------------------------------------------------------------
_ALLOWED_STEP_TYPES = {"log", "wait", "notify"}  # safe, non‑destructive types


def _execute_step(step: dict, dry_run: bool, risk: int) -> dict:
    """
    Execute a single workflow step (or simulate it when dry_run=True).

    Returns a dict with:
        - step_id
        - type
        - status ("success", "skipped", "validation_failed", "failed")
        - duration (seconds)
        - details (optional)
    """
    start = _now()
    step_id = step.get("step_id", new_id())
    step_type = step.get("type")
    params = step.get("params", {})

    # ------------------------------------------------------------------
    # Risk‑aware mode handling
    # ------------------------------------------------------------------
    if risk > 70 and step.get("critical"):
        # Conservative mode: skip dangerous critical steps
        status = "skipped"
        details = "Conservative mode (risk>70) – step omitted."
    elif risk > 30 and step.get("critical"):
        # Validation required for critical steps
        if not params.get("validated"):
            status = "validation_failed"
            details = "Critical step missing validation flag."
        else:
            status = "success"
            details = "Validated critical step executed."
    else:
        # Normal processing
        status = "success"
        details = None

    # ------------------------------------------------------------------
    # Simulated execution (never destructive)
    # ------------------------------------------------------------------
    if not dry_run and status == "success":
        if step_type not in _ALLOWED_STEP_TYPES:
            status = "failed"
            details = f"Unsupported step type '{step_type}'."
        else:
            # Safe mock actions
            if step_type == "log":
                # Just record the message
                details = params.get("message", "")
            elif step_type == "wait":
                # Simulate a delay; cap to 0.1 s to keep bot responsive
                try:
                    wait_sec = float(params.get("seconds", 0))
                    wait_sec = min(wait_sec, 0.1)
                except Exception:
                    wait_sec = 0
                time.sleep(wait_sec)
                details = f"waited {wait_sec}s"
            elif step_type == "notify":
                details = params.get("note", "")
            else:
                # Should never reach due to earlier check
                details = "no‑op"

    duration = _now() - start
    return {
        "step_id": step_id,
        "type": step_type,
        "status": status,
        "duration": duration,
        "details": details,
    }


# ------------------------------------------------------------
# WORKFLOW HANDLERS
# ------------------------------------------------------------
def _run_automation(workflow: list, context: dict) -> dict:
    """
    Execute a workflow, respecting risk and dry‑run flags.
    Returns the Level‑5 response payload.
    """
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    dry_run = bool(ctx.get("dry_run", False))

    steps_executed = []
    success_count = 0
    failure_count = 0
    total_duration = 0.0

    for raw_step in workflow:
        step_result = _execute_step(raw_step, dry_run, risk)
        steps_executed.append(step_result)

        total_duration += step_result["duration"]
        if step_result["status"] == "success":
            success_count += 1
        elif step_result["status"] == "failed":
            failure_count += 1

    # ------------------------------------------------------------
    # Metrics & Reliability
    # ------------------------------------------------------------
    total_steps = len(steps_executed)
    success_rate = success_count / total_steps if total_steps else 0.0
    failure_rate = failure_count / total_steps if total_steps else 0.0
    avg_duration = total_duration / total_steps if total_steps else 0.0

    # Update automation history in memory
    run_record = {
        "run_id": new_id(),
        "timestamp": _now(),
        "risk": risk,
        "dry_run": dry_run,
        "steps": steps_executed,
        "metrics": {
            "success_rate": success_rate,
            "failure_rate": failure_rate,
            "average_duration": avg_duration,
        },
    }
    ctx["memory"]["automation_history"].append(run_record)

    # Compute reliability based on accumulated history
    history = ctx["memory"]["automation_history"]
    agg_success = sum(
        1
        for rec in history
        for step in rec.get("steps", [])
        if step.get("status") == "success"
    )
    agg_total = sum(len(rec.get("steps", [])) for rec in history)
    agg_duration = sum(
        step.get("duration", 0.0) for rec in history for step in rec.get("steps", [])
    )
    reliability = {
        "success_rate": agg_success / agg_total if agg_total else 0.0,
        "failure_rate": 1 - (agg_success / agg_total) if agg_total else 0.0,
        "average_duration": agg_duration / agg_total if agg_total else 0.0,
    }

    overall_status = "ok" if failure_count == 0 else "partial"

    return {
        "status": overall_status,
        "steps_executed": steps_executed,
        "metrics": {
            "success_rate": success_rate,
            "failure_rate": failure_rate,
            "average_duration": avg_duration,
        },
        "automation_memory": ctx["memory"]["automation_history"],
        "automation_reliability": reliability,
        "risk": risk,
    }


def _simulate_workflow(workflow: list, context: dict) -> dict:
    """
    Produce a pure simulation of the workflow without real execution.
    """
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))

    simulation = []
    for raw_step in workflow:
        step_id = raw_step.get("step_id", new_id())
        step_type = raw_step.get("type")
        params = raw_step.get("params", {})
        details = None

        if step_type not in _ALLOWED_STEP_TYPES:
            details = f"unsupported type '{step_type}'"
        else:
            # Mocked outcome based on type
            if step_type == "log":
                details = params.get("message", "")
            elif step_type == "wait":
                secs = params.get("seconds", 0)
                details = f"would wait {secs}s"
            elif step_type == "notify":
                details = params.get("note", "")

        # Adjust simulation confidence by risk
        confidence = max(0, 100 - risk)

        simulation.append(
            {
                "step_id": step_id,
                "type": step_type,
                "predicted_status": "simulated",
                "confidence": confidence,
                "details": details,
            }
        )

    return {
        "status": "ok",
        "simulation": simulation,
        "risk": risk,
    }


def _analyze_workflow(workflow: list, context: dict) -> dict:
    """
    Analyse the workflow for structural issues, missing data,
    dependency problems and risk hotspots.
    """
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))

    analysis = {
        "missing_params": [],
        "invalid_step_types": [],
        "dependency_issues": [],
        "risk_hotspots": [],
        "redundant_steps": [],
    }

    step_ids = set()
    for idx, step in enumerate(workflow):
        sid = step.get("step_id", f"idx-{idx}")
        step_ids.add(sid)

        # ---- missing params ----
        if not isinstance(step.get("params", {}), dict):
            analysis["missing_params"].append(
                {"step_id": sid, "reason": "params not a dict"}
            )

        # ---- invalid step types ----
        if step.get("type") not in _ALLOWED_STEP_TYPES:
            analysis["invalid_step_types"].append(
                {"step_id": sid, "type": step.get("type")}
            )

        # ---- risk hotspots ----
        if step.get("critical") and risk > 30:
            analysis["risk_hotspots"].append(
                {"step_id": sid, "reason": "critical step with elevated risk"}
            )

        # ---- redundant steps (simple heuristic) ----
        if step.get("type") == "log" and not step["params"].get("message"):
            analysis["redundant_steps"].append(
                {"step_id": sid, "reason": "empty log message"}
            )

        # ---- dependency issues (optional 'depends_on') ----
        depends = step.get("depends_on")
        if depends and depends not in step_ids:
            analysis["dependency_issues"].append(
                {"step_id": sid, "depends_on": depends}
            )

    # ------------------------------------------------------------
    # Recommendations based on analysis
    # ------------------------------------------------------------
    recommendations = []

    if analysis["missing_params"]:
        recommendations.append(
            "Provide complete parameter dictionaries for all steps."
        )
    if analysis["invalid_step_types"]:
        recommendations.append(
            "Replace unsupported step types with one of: "
            + ", ".join(sorted(_ALLOWED_STEP_TYPES))
        )
    if analysis["dependency_issues"]:
        recommendations.append(
            "Fix broken dependencies: ensure 'depends_on' references existing step IDs."
        )
    if analysis["risk_hotspots"]:
        recommendations.append(
            "Review critical steps flagged as risk hotspots; consider validation or mitigation."
        )
    if analysis["redundant_steps"]:
        recommendations.append(
            "Remove or enrich redundant steps (e.g., empty log actions)."
        )

    if not recommendations:
        recommendations.append("Workflow looks structurally sound.")

    return {
        "status": "ok",
        "analysis": analysis,
        "recommendations": recommendations,
    }


# ------------------------------------------------------------
# TASK HANDLER (BOT‑SPECIFIC)
# ------------------------------------------------------------
async def handle_automation_task(action: str, args: dict) -> dict:
    """
    Dispatches supported Level‑5 actions.
    """
    workflow = args.get("workflow", [])
    context = args.get("context", {})

    if action == "run_automation":
        return _run_automation(workflow, context)

    if action == "simulate_workflow":
        return _simulate_workflow(workflow, context)

    if action == "analyze_workflow":
        return _analyze_workflow(workflow, context)

    # Fallback for unknown actions
    return {
        "status": "error",
        "error": f"Unsupported action '{action}' for automation bot.",
    }


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def automation_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        # Registration (freeze‑compliant)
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

            # --------------------------------------------------------
            # Parse incoming message
            # --------------------------------------------------------
            try:
                msg = json.loads(raw)
                print("\n================ RAW → %s =================" % BOT_NAME.upper())
                print(json.dumps(msg, indent=4))
                print("================================================\n")
            except Exception:
                continue

            # --------------------------------------------------------
            # Basic protocol validation
            # --------------------------------------------------------
            if msg.get("type") != "task":
                continue

            target = msg.get("agent") or msg.get("role")
            if target != BOT_NAME:
                continue

            if not validate_message(msg):
                print(f"[{BOT_NAME}] Invalid message rejected:", msg)
                continue

            # --------------------------------------------------------
            # Extract task details
            # --------------------------------------------------------
            task_id = msg.get("task_id", new_id())
            action = msg.get("action")
            args = msg.get("args", {})

            # --------------------------------------------------------
            # Execute action
            # --------------------------------------------------------
            try:
                result = await handle_automation_task(action, args)
                status = "success" if result.get("status") == "ok" else "failed"
            except Exception as exc:  # pragma: no cover
                result = {"status": "error", "error": str(exc)}
                status = "failed"

            # --------------------------------------------------------
            # Build response (freeze‑compliant)
            # --------------------------------------------------------
            response = {
                "type": "response",
                "bot_name": BOT_NAME,
                "status": status,
                "result": result,
                "task_id": task_id,
                "protocol_version": PROTOCOL_VERSION,
            }

            print("\n================ %s → COMMANDER =================" % BOT_NAME.upper())
            print(json.dumps(response, indent=4))
            print("================================================\n")

            await ws.send(json.dumps(response))


if __name__ == "__main__":
    asyncio.run(automation_bot())

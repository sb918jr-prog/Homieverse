import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import os
import asyncio
import websockets
import json
import uuid
import time
import ast
import shutil
from pathlib import Path
from collections import defaultdict
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "debugger"

print(">>> DEBUGGER BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id() -> str:
    """Generate a fresh UUID4 string."""
    return str(uuid.uuid4())


def _now() -> float:
    return time.time()


def _clone_context(context: dict) -> dict:
    """Ensure context has required sub‑structures and return a shallow copy."""
    ctx = dict(context) if isinstance(context, dict) else {}
    ctx.setdefault("predictions", {})
    ctx.setdefault("memory", {})
    ctx["memory"].setdefault("debugger_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    """Append an event entry to debugger_history inside the provided context."""
    ctx = _clone_context(context)
    ctx["memory"]["debugger_history"].append(entry)


def _compute_reliability(history: list) -> dict:
    """Aggregate reliability metrics from debugger_history."""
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
# STATIC CODE ANALYSIS (LEVEL‑5)
# ------------------------------------------------------------
class _ImportVisitor(ast.NodeVisitor):
    def __init__(self):
        self.imports = set()
        self.used = set()

    def visit_Import(self, node):
        for alias in node.names:
            self.imports.add(alias.asname or alias.name.split('.')[0])
        self.generic_visit(node)

    def visit_ImportFrom(self, node):
        for alias in node.names:
            name = alias.asname or alias.name
            self.imports.add(name)
        self.generic_visit(node)

    def visit_Name(self, node):
        if isinstance(node.ctx, ast.Load):
            self.used.add(node.id)
        self.generic_visit(node)


def _static_analysis(code: str, risk: int) -> dict:
    diagnostics = []
    complexity = 0
    try:
        tree = ast.parse(code)
        diagnostics.append("Syntax OK.")
    except SyntaxError as e:
        diagnostics.append(f"SyntaxError: {e.msg} (line {e.lineno})")
        return {
            "diagnostics": diagnostics,
            "complexity": complexity,
            "risk": risk,
        }

    # Unused imports / undefined names
    visitor = _ImportVisitor()
    visitor.visit(tree)
    unused = visitor.imports - visitor.used
    undefined = visitor.used - visitor.imports - set(dir(__builtins__))
    if unused:
        diagnostics.append(f"Unused imports: {', '.join(sorted(unused))}")
    if undefined:
        diagnostics.append(f"Potential undefined names: {', '.join(sorted(undefined))}")

    # Simple cyclomatic complexity: count of If, For, While, With, Try, BoolOp
    class _ComplexityVisitor(ast.NodeVisitor):
        def __init__(self):
            self.complexity = 0

        def generic_visit(self, node):
            if isinstance(node, (ast.If, ast.For, ast.While, ast.With, ast.Try, ast.BoolOp)):
                self.complexity += 1
            super().generic_visit(node)

    comp_vis = _ComplexityVisitor()
    comp_vis.visit(tree)
    complexity = comp_vis.complexity
    diagnostics.append(f"Cyclomatic complexity estimate: {complexity}")

    # Risk‑aware extra checks
    if risk > 70:
        diagnostics.append("High risk mode: flagging all potential issues.")
    elif risk > 30:
        diagnostics.append("Medium risk mode: requiring validation for fixes.")

    return {
        "diagnostics": diagnostics,
        "complexity": complexity,
        "risk": risk,
    }


# ------------------------------------------------------------
# ARTIFACT VALIDATION (LEVEL‑5)
# ------------------------------------------------------------
def _validate_json(content: str) -> tuple:
    try:
        json.loads(content)
        return True, None
    except json.JSONDecodeError as e:
        return False, f"JSONDecodeError: {e.msg} (line {e.lineno})"


def _validate_yaml(content: str) -> tuple:
    try:
        import yaml  # optional; may not be installed
    except Exception:
        return None, "YAML support not available."
    try:
        yaml.safe_load(content)
        return True, None
    except yaml.YAMLError as e:
        return False, f"YAML error: {str(e)}"


def _artifact_validation(name: str, content: str, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()
    issues = []

    # Determine type by extension
    if name.lower().endswith(".json"):
        ok, err = _validate_json(content)
        if ok is False and err:
            issues.append(err)
        elif ok is None and err:
            issues.append(err)
    elif name.lower().endswith((".yaml", ".yml")):
        ok, err = _validate_yaml(content)
        if ok is False and err:
            issues.append(err)
        elif ok is None and err:
            issues.append(err)
    else:
        # Generic check – try JSON first, then YAML
        ok, err = _validate_json(content)
        if ok:
            pass
        else:
            ok2, err2 = _validate_yaml(content)
            if not ok2:
                issues.append(err or err2)

    # Simple schema drift detection (stub): look for a top‑level "version" key in JSON/YAML
    try:
        data = json.loads(content)
    except Exception:
        data = None
    if isinstance(data, dict) and "version" not in data:
        issues.append("Missing top‑level 'version' field (possible schema drift).")

    # Risk adjustments
    if risk > 70:
        issues.append("High risk environment – validation treated as critical.")
    elif risk > 30 and issues:
        issues.append("Medium risk – manual review recommended for listed issues.")

    duration = _now() - start
    metrics = {"total_duration": duration}

    status = "ok" if not issues else ("warning" if risk <= 30 else "failed")

    # Record history
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "validate_artifact",
        "status": status,
        "risk": risk,
        "metrics": metrics,
        "artifact_name": name,
        "issues": issues,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["debugger_history"])

    return {
        "status": status,
        "artifact": name,
        "issues": issues,
        "risk": risk,
        "debugger_memory": ctx["memory"]["debugger_history"],
        "debugger_reliability": reliability,
    }


# ------------------------------------------------------------
# FAILURE TRIAGE (LEVEL‑5)
# ------------------------------------------------------------
def _triage_failure(error: str, trace: str, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    # Simple classification heuristics
    lowered = error.lower()
    if "syntax" in lowered:
        classification = "syntax"
    elif "import" in lowered or "module" in lowered:
        classification = "dependency"
    elif "permission" in lowered or "access" in lowered:
        classification = "environment"
    elif "assert" in lowered or "expected" in lowered:
        classification = "logic"
    else:
        classification = "runtime"

    # Root cause extraction (very naive)
    root_cause = error.splitlines()[0] if error else "Unknown"

    # Recommendations
    recs = []
    if classification == "syntax":
        recs.append("Fix syntax errors and re‑run.")
    elif classification == "dependency":
        recs.append("Ensure required packages are installed and importable.")
    elif classification == "environment":
        recs.append("Check file permissions and environment variables.")
    elif classification == "logic":
        recs.append("Review assertions and expected conditions.")
    else:
        recs.append("Inspect stack trace for runtime anomalies.")
        recs.append("Consider involving Engineer‑5 for deeper analysis.")

    # Risk‑aware handling
    if risk > 70:
        recs.append("High risk detected – isolate component before proceeding.")
    elif risk > 30:
        recs.append("Medium risk – validate any automated fixes before applying.")

    duration = _now() - start
    metrics = {"total_duration": duration}

    # Record history
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "triage_failure",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "classification": classification,
        "root_cause": root_cause,
        "recommendations": recs,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["debugger_history"])

    return {
        "status": "ok",
        "classification": classification,
        "root_cause": root_cause,
        "recommendations": recs,
        "risk": risk,
        "debugger_memory": ctx["memory"]["debugger_history"],
        "debugger_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCH
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatches supported Level‑5 actions.
    """
    if action == "debug_code":
        code = args.get("code", "")
        context = args.get("context", {})
        analysis = _static_analysis(code, int(_clone_context(context)["predictions"].get("risk", 0)))

        entry = {
            "event_id": new_id(),
            "timestamp": _now(),
            "type": "debug_code",
            "status": analysis["diagnostics"][0] if analysis["diagnostics"] else "ok",
            "risk": analysis["risk"],
            "metrics": {"total_duration": 0.0},
            "diagnostics": analysis["diagnostics"],
            "complexity": analysis["complexity"],
        }
        _record_history(context, entry)

        reliability = _compute_reliability(_clone_context(context)["memory"]["debugger_history"])

        return {
            "status": "ok",
            "diagnostics": analysis["diagnostics"],
            "complexity": analysis["complexity"],
            "risk": analysis["risk"],
            "debugger_memory": _clone_context(context)["memory"]["debugger_history"],
            "debugger_reliability": reliability,
        }

    if action == "validate_artifact":
        name = args.get("name", "")
        content = args.get("content", "")
        context = args.get("context", {})
        return _artifact_validation(name, content, context)

    if action == "triage_failure":
        error = args.get("error", "")
        trace = args.get("trace", "")
        context = args.get("context", {})
        return _triage_failure(error, trace, context)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def debugger_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        # Register (freeze‑compliant)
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
                # PROTOCOL‑CORRECT: use "ok"/"failed" for Commander
                status = "ok" if result.get("status") == "ok" else "failed"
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
    asyncio.run(debugger_bot())

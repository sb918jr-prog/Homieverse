
import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import asyncio
import websockets
import json
import uuid
import time
import ast
import hashlib
from collections import defaultdict
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "evaluator"

print(">>> EVALUATOR BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id() -> str:
    """Generate a fresh UUID4 string."""
    return str(uuid.uuid4())


def _now() -> float:
    return time.time()


def _clone_context(context: dict) -> dict:
    """Shallow‑copy context ensuring required sub‑structures exist."""
    ctx = dict(context) if isinstance(context, dict) else {}
    ctx.setdefault("predictions", {})
    ctx.setdefault("memory", {})
    ctx["memory"].setdefault("evaluator_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    """Append an evaluation event to evaluator_history."""
    ctx = _clone_context(context)
    ctx["memory"]["evaluator_history"].append(entry)


def _compute_reliability(history: list) -> dict:
    """Aggregate reliability metrics from evaluator_history."""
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
    """Return SHA‑256 hex digest of a string."""
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


# ------------------------------------------------------------
# STATIC CODE ANALYSIS (LEVEL‑5)
# ------------------------------------------------------------
def _static_code_analysis(code: str) -> dict:
    diagnostics = []
    complexity = 0

    # Syntax check
    try:
        tree = ast.parse(code)
        diagnostics.append("Syntax OK.")
    except SyntaxError as e:
        diagnostics.append(f"SyntaxError: {e.msg} (line {e.lineno})")
        tree = None

    # Unused imports / undefined names
    if tree:
        class ImportVisitor(ast.NodeVisitor):
            def __init__(self):
                self.imports = set()
                self.used = set()

            def visit_Import(self, node):
                for alias in node.names:
                    self.imports.add(alias.asname or alias.name.split('.')[0])
                self.generic_visit(node)

            def visit_ImportFrom(self, node):
                for alias in node.names:
                    self.imports.add(alias.asname or alias.name)
                self.generic_visit(node)

            def visit_Name(self, node):
                if isinstance(node.ctx, ast.Load):
                    self.used.add(node.id)
                self.generic_visit(node)

        iv = ImportVisitor()
        iv.visit(tree)
        unused = iv.imports - iv.used
        undefined = iv.used - iv.imports - set(dir(__builtins__))
        if unused:
            diagnostics.append(f"Unused imports: {', '.join(sorted(unused))}")
        if undefined:
            diagnostics.append(f"Potential undefined names: {', '.join(sorted(undefined))}")

        # Cyclomatic complexity (simple estimate)
        class ComplexityVisitor(ast.NodeVisitor):
            def __init__(self):
                self.complexity = 0

            def generic_visit(self, node):
                if isinstance(node, (ast.If, ast.For, ast.While, ast.Try, ast.With, ast.BoolOp)):
                    self.complexity += 1
                super().generic_visit(node)

        cv = ComplexityVisitor()
        cv.visit(tree)
        complexity = cv.complexity
        diagnostics.append(f"Cyclomatic complexity estimate: {complexity}")

    return {"diagnostics": diagnostics, "complexity": complexity}


# ------------------------------------------------------------
# PROJECT STRUCTURE EVALUATION
# ------------------------------------------------------------
def _evaluate_project_structure(project: str, files: dict) -> dict:
    """
    files: dict of path -> content (string). Paths are relative to project root.
    """
    required_dirs = {"src", "tests", "docs"}
    required_files = {"README.md"}
    present_dirs = set()
    present_files = set()

    for path in files.keys():
        parts = Path(path).parts
        if len(parts) > 1:
            present_dirs.add(parts[0])
        else:
            present_files.add(parts[0])

    missing_dirs = required_dirs - present_dirs
    missing_files = required_files - present_files

    issues = []
    if missing_dirs:
        issues.append(f"Missing directories: {', '.join(missing_dirs)}")
    if missing_files:
        issues.append(f"Missing top‑level files: {', '.join(missing_files)}")
    if not missing_dirs and not missing_files:
        issues.append("Project layout appears complete.")

    # Simple drift detection: unexpected top‑level items
    unexpected_dirs = present_dirs - required_dirs
    unexpected_files = present_files - required_files
    if unexpected_dirs:
        issues.append(f"Unexpected directories: {', '.join(unexpected_dirs)}")
    if unexpected_files:
        issues.append(f"Unexpected files: {', '.join(unexpected_files)}")

    return {
        "issues": issues,
        "missing_dirs": list(missing_dirs),
        "missing_files": list(missing_files),
        "unexpected_dirs": list(unexpected_dirs),
        "unexpected_files": list(unexpected_files),
    }


# ------------------------------------------------------------
# ARTIFACT VALIDATION
# ------------------------------------------------------------
def _validate_artifact(name: str, metadata: dict) -> dict:
    issues = []
    # Expect checksum and file_count at minimum
    checksum = metadata.get("checksum")
    file_count = metadata.get("file_count")
    if not checksum:
        issues.append("Missing checksum in metadata.")
    if not isinstance(file_count, int):
        issues.append("Missing or invalid file_count in metadata.")

    # Consistency check – if aggregated checksum provided, compare
    agg_checksum = metadata.get("aggregate_checksum")
    if checksum and agg_checksum and checksum != agg_checksum:
        issues.append("Checksum mismatch between artifact and aggregate checksum.")

    score = 0.9 if not issues else max(0.0, 1.0 - 0.2 * len(issues))

    return {"issues": issues, "score": score}


# ------------------------------------------------------------
# RESULTS AGGREGATION
# ------------------------------------------------------------
def _evaluate_results(results: dict) -> dict:
    """
    results: dict of bot_name -> result dict (as returned by other bots)
    """
    issues = []
    scores = []

    for bot, payload in results.items():
        # Expect each payload to contain a numeric "score" if applicable
        score = payload.get("score")
        if isinstance(score, (int, float)):
            scores.append(score)
        else:
            issues.append(f"{bot} missing numeric score.")

        # Simple inconsistency detection: compare status fields
        status = payload.get("status")
        if status != "ok":
            issues.append(f"{bot} reported non‑ok status: {status}")

    overall_score = sum(scores) / len(scores) if scores else 0.0
    return {"issues": issues, "score": overall_score}


# ------------------------------------------------------------
# ACTION IMPLEMENTATIONS (LEVEL‑5)
# ------------------------------------------------------------
async def _evaluate_project(action_args: dict) -> dict:
    project = action_args.get("project", "unknown")
    files = action_args.get("files", {})
    context = action_args.get("context", {})
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    # Structural evaluation
    struct_res = _evaluate_project_structure(project, files)

    # Code diagnostics (concatenate all .py files)
    code_bases = [content for path, content in files.items() if path.endswith(".py")]
    combined_code = "\n".join(code_bases)
    code_analysis = _static_code_analysis(combined_code) if combined_code else {"diagnostics": [], "complexity": 0}

    # Basic scoring
    base_score = 0.8
    if struct_res["issues"]:
        base_score -= 0.1 * len(struct_res["issues"])
    base_score -= 0.05 * code_analysis["complexity"]

    # Risk adjustment
    if risk > 70:
        score = max(0.0, base_score - 0.2)
        struct_res["issues"].append("High risk – conservative scoring applied.")
    elif risk > 30:
        score = max(0.0, base_score - 0.1)
        struct_res["issues"].append("Medium risk – validation recommended.")
    else:
        score = max(0.0, base_score)

    # Recommendations
    recommendations = []
    if struct_res["missing_dirs"]:
        recommendations.append("Add missing directories: " + ", ".join(struct_res["missing_dirs"]))
    if struct_res["missing_files"]:
        recommendations.append("Add missing files: " + ", ".join(struct_res["missing_files"]))
    if code_analysis["diagnostics"]:
        recommendations.append("Review diagnostics from static analysis.")
    if not recommendations:
        recommendations.append("Project appears healthy.")

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "evaluate_project",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "project": project,
        "score": score,
        "issues": struct_res["issues"] + code_analysis["diagnostics"],
        "recommendations": recommendations,
    }
    _record_history(context, entry)
    reliability = _compute_reliability(ctx["memory"]["evaluator_history"])

    return {
        "status": "ok",
        "project": project,
        "score": score,
        "issues": struct_res["issues"] + code_analysis["diagnostics"],
        "recommendations": recommendations,
        "risk": risk,
        "evaluator_memory": ctx["memory"]["evaluator_history"],
        "evaluator_reliability": reliability,
    }


async def _evaluate_feature(action_args: dict) -> dict:
    project = action_args.get("project", "unknown")
    feature = action_args.get("feature", "unknown")
    code = action_args.get("code", "")
    context = action_args.get("context", {})
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    analysis = _static_code_analysis(code)

    # Simple scoring based on diagnostics and complexity
    base_score = 0.85
    base_score -= 0.05 * len(analysis["diagnostics"])
    base_score -= 0.02 * analysis["complexity"]

    if risk > 70:
        score = max(0.0, base_score - 0.15)
        analysis["diagnostics"].append("High risk – stricter scoring applied.")
    elif risk > 30:
        score = max(0.0, base_score - 0.07)
        analysis["diagnostics"].append("Medium risk – validation recommended.")
    else:
        score = max(0.0, base_score)

    recommendations = []
    if analysis["diagnostics"]:
        recommendations.append("Address diagnostics from static analysis.")
    if not recommendations:
        recommendations.append("Feature implementation looks solid.")

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "evaluate_feature",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "project": project,
        "feature": feature,
        "score": score,
        "issues": analysis["diagnostics"],
        "recommendations": recommendations,
    }
    _record_history(context, entry)
    reliability = _compute_reliability(ctx["memory"]["evaluator_history"])

    return {
        "status": "ok",
        "project": project,
        "feature": feature,
        "score": score,
        "issues": analysis["diagnostics"],
        "recommendations": recommendations,
        "risk": risk,
        "evaluator_memory": ctx["memory"]["evaluator_history"],
        "evaluator_reliability": reliability,
    }


async def _evaluate_artifact(action_args: dict) -> dict:
    name = action_args.get("name", "artifact")
    metadata = action_args.get("metadata", {})
    context = action_args.get("context", {})
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    validation = _validate_artifact(name, metadata)
    issues = validation["issues"]
    base_score = validation["score"]

    # Risk adjustments
    if risk > 70:
        score = max(0.0, base_score - 0.2)
        issues.append("High risk – conservative artifact score applied.")
    elif risk > 30:
        score = max(0.0, base_score - 0.1)
        issues.append("Medium risk – additional validation recommended.")
    else:
        score = base_score

    recommendations = []
    if issues:
        recommendations.append("Resolve listed artifact issues.")
    else:
        recommendations.append("Artifact appears valid.")

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "evaluate_artifact",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "artifact": name,
        "score": score,
        "issues": issues,
        "recommendations": recommendations,
    }
    _record_history(context, entry)
    reliability = _compute_reliability(ctx["memory"]["evaluator_history"])

    return {
        "status": "ok",
        "artifact": name,
        "score": score,
        "issues": issues,
        "recommendations": recommendations,
        "risk": risk,
        "evaluator_memory": ctx["memory"]["evaluator_history"],
        "evaluator_reliability": reliability,
    }


async def _evaluate_results(action_args: dict) -> dict:
    results = action_args.get("results", {})
    context = action_args.get("context", {})
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    eval_res = _evaluate_results(results)
    issues = eval_res["issues"]
    base_score = eval_res["score"]

    # Risk adjustment
    if risk > 70:
        score = max(0.0, base_score - 0.15)
        issues.append("High risk – overall workflow score penalized.")
    elif risk > 30:
        score = max(0.0, base_score - 0.07)
        issues.append("Medium risk – recommend validation of individual bot outputs.")
    else:
        score = base_score

    recommendations = []
    if issues:
        recommendations.append("Investigate and resolve listed workflow issues.")
    else:
        recommendations.append("Workflow results appear consistent.")

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "evaluate_results",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "score": score,
        "issues": issues,
        "recommendations": recommendations,
    }
    _record_history(context, entry)
    reliability = _compute_reliability(ctx["memory"]["evaluator_history"])

    return {
        "status": "ok",
        "score": score,
        "issues": issues,
        "recommendations": recommendations,
        "risk": risk,
        "evaluator_memory": ctx["memory"]["evaluator_history"],
        "evaluator_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatch evaluator actions to Level‑5 implementations.
    """
    if action == "evaluate_project":
        return await _evaluate_project(args)
    if action == "evaluate_feature":
        return await _evaluate_feature(args)
    if action == "evaluate_artifact":
        return await _evaluate_artifact(args)
    if action == "evaluate_results":
        return await _evaluate_results(args)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def evaluator_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        # Register (freeze‑compliant)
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
            # Execute action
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
                "protocol_version": PROTOCOL_VERSION,
            }

            print(f"\n================ {BOT_NAME.upper()} → COMMANDER =================")
            print(json.dumps(response, indent=4))
            print("==========================================================\n")

            await ws.send(json.dumps(response))


if __name__ == "__main__":
    asyncio.run(evaluator_bot())

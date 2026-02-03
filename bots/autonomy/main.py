import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import os
import asyncio
import websockets
import json
import uuid
import time
import shutil
from pathlib import Path
from collections import defaultdict
from core.protocol import validate_message, PROTOCOL_VERSION

BOT_NAME = "autonomy"
URI = "ws://localhost:8000"

print(">>> AUTONOMY BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")

# ------------------------------------------------------------
# WORKSPACE ROOT
# ------------------------------------------------------------
WORKSPACE = Path(r"F:\HomieverseAI\JarvisProject\bots\homieverse_workspace")


def safe_path(relative_path: str) -> Path:
    """
    Resolve a path inside the workspace and prevent escape.
    """
    target = (WORKSPACE / relative_path).resolve()
    if not str(target).startswith(str(WORKSPACE.resolve())):
        raise ValueError(f"Unsafe path escape attempt: {relative_path}")
    return target


def new_id() -> str:
    """Generate a fresh UUID4 string."""
    return str(uuid.uuid4())


def _now() -> float:
    return time.time()


def _clone_context(context: dict) -> dict:
    """Return a shallow copy ensuring required sub‑structures exist."""
    ctx = dict(context) if isinstance(context, dict) else {}
    ctx.setdefault("predictions", {})
    ctx.setdefault("memory", {})
    ctx["memory"].setdefault("autonomy_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> dict:
    """Append an event entry to autonomy_history and return updated context."""
    ctx = _clone_context(context)
    ctx["memory"]["autonomy_history"].append(entry)
    return ctx


def _compute_reliability(history: list) -> dict:
    """Aggregate reliability metrics from autonomy_history."""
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
# CORE ACTION IMPLEMENTATIONS (LEVEL‑5)
# ------------------------------------------------------------
async def _cleanup_action(args: dict) -> dict:
    """
    Remove temporary files, logs and caches while respecting risk.
    Expected args: {"context": {...}, "validate": bool (optional)}
    """
    context = args.get("context", {})
    validate_flag = args.get("validate", False)

    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))

    start = _now()
    removed = []
    skipped = []

    # Conservative mode: skip everything
    if risk > 70:
        skipped.append("All cleanup skipped due to high risk (>70).")
        status = "partial"
    else:
        # Prepare patterns
        patterns = ["*.tmp", "*.log"]
        for root, dirs, files in os.walk(WORKSPACE):
            root_path = Path(root)

            # __pycache__ handling
            if "__pycache__" in dirs:
                cache_dir = root_path / "__pycache__"
                if risk > 30 and not validate_flag:
                    skipped.append(str(cache_dir))
                else:
                    shutil.rmtree(cache_dir, ignore_errors=True)
                    removed.append(str(cache_dir))

            # File patterns
            for f in files:
                for pat in patterns:
                    suffix = pat.replace("*", "")
                    if f.endswith(suffix):
                        fp = root_path / f
                        if risk > 30 and not validate_flag:
                            skipped.append(str(fp))
                        else:
                            try:
                                fp.unlink()
                                removed.append(str(fp))
                            except Exception:
                                skipped.append(str(fp))

        status = "ok" if removed else ("partial" if skipped else "ok")

    duration = _now() - start
    metrics = {
        "removed_count": len(removed),
        "skipped_count": len(skipped),
        "total_duration": duration,
    }

    # Record in memory
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "cleanup",
        "status": status,
        "risk": risk,
        "metrics": metrics,
        "removed": removed,
        "skipped": skipped,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(context["memory"]["autonomy_history"])

    return {
        "status": status,
        "removed": removed,
        "skipped": skipped,
        "metrics": metrics,
        "autonomy_memory": context["memory"]["autonomy_history"],
        "autonomy_reliability": reliability,
        "risk": risk,
    }


async def _optimize_workspace_action(args: dict) -> dict:
    """
    Analyse workspace structure and suggest safe optimisations.
    Expected args: {"context": {...}}
    """
    context = args.get("context", {})
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))

    start = _now()
    analysis = {
        "redundant_folders": [],
        "oversized_files": [],
        "fragmentation": [],
        "drift": [],
    }
    suggestions = []

    # Scan for redundant folders (empty dirs)
    for root, dirs, files in os.walk(WORKSPACE):
        for d in dirs:
            dir_path = Path(root) / d
            if not any(dir_path.iterdir()):
                analysis["redundant_folders"].append(str(dir_path))

    # Oversized files (>10 MB)
    for root, _, files in os.walk(WORKSPACE):
        for f in files:
            fp = Path(root) / f
            try:
                if fp.stat().st_size > 10 * 1024 * 1024:
                    analysis["oversized_files"].append(str(fp))
            except Exception:
                pass

    # Simple drift detection: presence of unexpected top‑level folders
    expected_top = {"src", "tests", "docs", "homieverse_workspace"}
    actual_top = {p.name for p in WORKSPACE.iterdir() if p.is_dir()}
    drift = expected_top.symmetric_difference(actual_top)
    if drift:
        analysis["drift"] = list(drift)

    # Build suggestions (non‑destructive)
    if analysis["redundant_folders"]:
        suggestions.append(
            "Consider removing empty folders to keep workspace tidy."
        )
    if analysis["oversized_files"]:
        suggestions.append(
            "Review oversized files; they may be candidates for archiving or compression."
        )
    if analysis["drift"]:
        suggestions.append(
            "Align workspace layout with expected structure (src, tests, docs)."
        )
    if not suggestions:
        suggestions.append("Workspace appears well‑structured.")

    # Risk handling: if risk >30, require validation to apply any automatic clean‑up (none performed here)
    if risk > 70:
        suggestions.insert(
            0,
            "High risk detected; avoid making structural changes until risk lowers.",
        )

    duration = _now() - start
    metrics = {"total_duration": duration}

    # Record history
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "optimize_workspace",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "analysis": analysis,
        "suggestions": suggestions,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(context["memory"]["autonomy_history"])

    return {
        "status": "ok",
        "analysis": analysis,
        "optimizations": suggestions,
        "risk": risk,
        "autonomy_memory": context["memory"]["autonomy_history"],
        "autonomy_reliability": reliability,
    }


async def _rebuild_project_action(args: dict) -> dict:
    """
    Rebuild a fresh project skeleton inside the workspace.
    Expected args: {"name": "...", "context": {...}, "validate": bool (optional)}
    """
    project_name = args.get("name", "project")
    context = args.get("context", {})
    validate_flag = args.get("validate", False)

    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))

    if risk > 70:
        status = "refused"
        reason = "Refused rebuild due to very high risk (>70)."
        rebuilt_path = None
    elif risk > 30 and not validate_flag:
        status = "partial"
        reason = "Validation required for rebuild at medium risk (>30)."
        rebuilt_path = None
    else:
        # Safe rebuild
        target_root = safe_path(project_name)
        if target_root.exists():
            shutil.rmtree(target_root, ignore_errors=True)
        target_root.mkdir(parents=True, exist_ok=True)
        (target_root / "src").mkdir(exist_ok=True)
        (target_root / "tests").mkdir(exist_ok=True)
        (target_root / "docs").mkdir(exist_ok=True)

        readme = target_root / "README.md"
        readme.write_text(f"# {project_name}\n\nRebuilt by Autonomy.\n", encoding="utf-8")

        status = "ok"
        rebuilt_path = str(target_root)
        reason = "Project rebuilt successfully."

    # Record event
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "rebuild_project",
        "status": status,
        "risk": risk,
        "project_name": project_name,
        "rebuilt_path": rebuilt_path,
        "notes": reason,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(context["memory"]["autonomy_history"])

    return {
        "status": status,
        "rebuilt": rebuilt_path,
        "risk": risk,
        "autonomy_memory": context["memory"]["autonomy_history"],
        "autonomy_reliability": reliability,
    }


async def _workspace_health_action(args: dict) -> dict:
    """
    Compute a health score for the workspace and provide recommendations.
    Expected args: {"context": {...}}
    """
    context = args.get("context", {})
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))

    start = _now()
    issues = []
    total_files = 0
    temp_files = 0
    cache_dirs = 0
    large_files = 0

    for root, dirs, files in os.walk(WORKSPACE):
        for d in dirs:
            if d == "__pycache__":
                cache_dirs += 1
        for f in files:
            total_files += 1
            if f.endswith((".tmp", ".log")):
                temp_files += 1
            fp = Path(root) / f
            try:
                if fp.stat().st_size > 10 * 1024 * 1024:
                    large_files += 1
            except Exception:
                pass

    # Simple scoring: start from 100, subtract penalties
    score = 100
    score -= min(30, (temp_files * 2))          # temp files penalty
    score -= min(20, (cache_dirs * 3))          # cache penalty
    score -= min(30, (large_files * 2))         # large file penalty
    score -= min(20, (risk // 5))               # risk penalty

    score = max(0, min(100, score))

    if temp_files:
        issues.append(f"{temp_files} temporary files present.")
    if cache_dirs:
        issues.append(f"{cache_dirs} __pycache__ directories detected.")
    if large_files:
        issues.append(f"{large_files} oversized files (>10 MB).")
    if risk > 30:
        issues.append(f"Elevated risk level ({risk}).")

    recommendations = []
    if temp_files:
        recommendations.append("Run a cleanup to remove temporary files.")
    if cache_dirs:
        recommendations.append("Consider cleaning __pycache__ directories.")
    if large_files:
        recommendations.append("Archive or compress large files.")
    if risk > 70:
        recommendations.append("Investigate root cause of high risk before further changes.")
    elif risk > 30:
        recommendations.append("Validate critical operations before proceeding.")
    else:
        recommendations.append("Workspace health is acceptable; maintain current practices.")

    duration = _now() - start

    # Record health check event
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "workspace_health",
        "status": "ok",
        "risk": risk,
        "metrics": {"total_duration": duration},
        "health_score": score,
        "issues": issues,
        "recommendations": recommendations,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(context["memory"]["autonomy_history"])

    return {
        "status": "ok",
        "health_score": score,
        "issues": issues,
        "recommendations": recommendations,
        "risk": risk,
        "autonomy_memory": context["memory"]["autonomy_history"],
        "autonomy_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCH TABLE
# ------------------------------------------------------------
ACTION_HANDLERS = {
    "cleanup": _cleanup_action,
    "optimize_workspace": _optimize_workspace_action,
    "rebuild_project": _rebuild_project_action,
    "workspace_health": _workspace_health_action,
}


# ------------------------------------------------------------
# UNIVERSAL ACTION WRAPPER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    handler = ACTION_HANDLERS.get(action)

    if not handler:
        return {
            "status": "error",
            "error": f"Unknown action '{action}'"
        }

    return await handler(args)


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def autonomy_bot():
    print(f"[{BOT_NAME}] Workspace root: {WORKSPACE}")
    print(f"[{BOT_NAME}] Connecting to server…")

    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        # Register with router
        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION
        }))

        while True:
            raw = await ws.recv()

            # Try to parse JSON
            try:
                msg = json.loads(raw)

                print(f"\n================ RAW → {BOT_NAME.upper()} ==================")
                print(json.dumps(msg, indent=4))
                print("===========================================================\n")

            except Exception:
                print(f"[{BOT_NAME}] Invalid JSON received")
                continue

            # Only handle tasks
            if msg.get("type") != "task":
                continue

            # Accept both agent and role
            target = msg.get("agent") or msg.get("role")
            if target != BOT_NAME:
                continue

            # Freeze protocol validation
            if not validate_message(msg):
                print(f"[{BOT_NAME}] Invalid task rejected:", msg)
                continue

            task_id = msg["task_id"]
            action = msg["action"]
            args = msg.get("args", {})

            print(f"[{BOT_NAME}] Task received:", action, args)

            # Execute action
            try:
                result = await perform_action(action, args)
                status = "success" if result.get("status") == "ok" else "failed"
            except Exception as e:  # pragma: no cover
                status = "failed"
                result = {"status": "error", "error": str(e)}

            # Build response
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
            print("===========================================================\n")

            await ws.send(json.dumps(response))


if __name__ == "__main__":
    asyncio.run(autonomy_bot())

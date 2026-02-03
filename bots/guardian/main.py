import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import os
import asyncio
import websockets
import json
import uuid
import time
import ast
from pathlib import Path
from collections import defaultdict, Counter
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "guardian"

print(">>> GUARDIAN BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")

# ------------------------------------------------------------
# GLOBAL SETTINGS
# ------------------------------------------------------------
WORKSPACE_ROOT = Path(r"F:\HomieverseAI\JarvisProject\bots\homieverse_workspace")
EXPECTED_TOP_LEVEL = {"src", "tests", "docs"}
EXPECTED_FILES = {"README.md"}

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
    ctx["memory"].setdefault("guardian_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    """Append an event entry to guardian_history inside the given context."""
    ctx = _clone_context(context)
    ctx["memory"]["guardian_history"].append(entry)


def _compute_reliability(history: list) -> dict:
    """Aggregate reliability metrics from guardian_history."""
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


def _list_project_roots() -> list:
    """Return a list of absolute Path objects for each detected project folder."""
    if not WORKSPACE_ROOT.is_dir():
        return []
    roots = []
    for p in WORKSPACE_ROOT.iterdir():
        if p.is_dir() and ((p / "src").exists() or (p / "tests").exists() or (p / "README.md").exists()):
            roots.append(p)
    return roots


def _python_files(root: Path) -> list:
    return [p for p in root.rglob("*.py") if p.is_file()]


# ------------------------------------------------------------
# STATIC ANALYSIS HELPERS
# ------------------------------------------------------------
def _extract_imports(py_path: Path) -> set:
    """Parse a Python file and return a set of top‑level imported module names."""
    try:
        tree = ast.parse(py_path.read_text(encoding="utf-8"))
    except Exception:
        return set()
    imports = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.add(node.module.split(".")[0])
    return imports


def _build_import_graph(project_root: Path) -> dict:
    """Construct a simple module → imported‑modules graph for the project."""
    graph = {}
    root = project_root.resolve()
    for py in _python_files(root):
        rel = py.relative_to(root)
        module = ".".join(rel.with_suffix("").parts)
        graph.setdefault(module, set())
        try:
            tree = ast.parse(py.read_text(encoding="utf-8"))
        except Exception:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for n in node.names:
                    graph[module].add(n.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom):
                if node.module:
                    graph[module].add(node.module.split(".")[0])
    return graph


def _detect_cycles(graph: dict) -> list:
    """Return a list of cycles (each as list of module names)."""
    visited = set()
    stack = set()
    cycles = []

    def dfs(node, path):
        if node in stack:
            idx = path.index(node)
            cycles.append(path[idx:] + [node])
            return
        if node in visited:
            return
        visited.add(node)
        stack.add(node)
        for neigh in graph.get(node, []):
            dfs(neigh, path + [neigh])
        stack.remove(node)

    for n in graph:
        dfs(n, [n])
    return cycles


def _detect_circular_imports(project_root: Path) -> list:
    graph = _build_import_graph(project_root)
    cycles = _detect_cycles(graph)
    issues = []
    for cycle in cycles:
        issues.append({
            "type": "circular_import",
            "severity": "error",
            "project": project_root.name,
            "cycle": cycle,
        })
    return issues


def _detect_orphan_modules(project_root: Path) -> list:
    src = project_root / "src"
    if not src.is_dir():
        return []
    py_files = _python_files(src)
    module_names = {p.stem for p in py_files}
    imported = set()
    for py in py_files:
        imported.update(_extract_imports(py))
    orphans = module_names - imported
    issues = []
    for orphan in orphans:
        issues.append({
            "type": "orphan_module",
            "severity": "warning",
            "project": project_root.name,
            "module": orphan,
        })
    return issues


def _check_readme(project_root: Path) -> list:
    readme = project_root / "README.md"
    if not readme.is_file():
        return [{
            "type": "missing_readme",
            "severity": "warning",
            "project": project_root.name,
        }]
    return []


def _check_src_tests(project_root: Path) -> list:
    issues = []
    src = project_root / "src"
    tests = project_root / "tests"
    if not src.is_dir():
        issues.append({
            "type": "missing_src_folder",
            "severity": "error",
            "project": project_root.name,
        })
    elif not tests.is_dir():
        issues.append({
            "type": "missing_tests_folder",
            "severity": "warning",
            "project": project_root.name,
        })
    return issues


def _check_init_files(project_root: Path) -> list:
    issues = []
    for dirpath, _, filenames in os.walk(project_root):
        p = Path(dirpath)
        py_files = [f for f in filenames if f.endswith(".py")]
        if py_files and "__init__.py" not in py_files:
            issues.append({
                "type": "missing_init",
                "severity": "warning",
                "project": project_root.name,
                "folder": str(p.relative_to(project_root)),
            })
    return issues


# ------------------------------------------------------------
# ACTION IMPLEMENTATIONS (LEVEL‑5)
# ------------------------------------------------------------
async def _scan_project_action(project: str, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()
    root = Path(project).resolve()

    if not root.is_dir():
        status = "failed"
        issues = [{"type": "invalid_path", "severity": "error", "description": f"'{project}' not found"}]
    else:
        issues = []
        issues.extend(_check_readme(root))
        issues.extend(_check_src_tests(root))
        issues.extend(_check_init_files(root))
        issues.extend(_detect_circular_imports(root))
        issues.extend(_detect_orphan_modules(root))

        # Risk‑aware annotations
        if risk > 70:
            for iss in issues:
                iss["severity"] = "error"
        elif risk > 30:
            for iss in issues:
                if iss["severity"] == "info":
                    iss["severity"] = "warning"

        status = "ok"

    by_type = Counter(i["type"] for i in issues)
    summary = {
        "total_issues": len(issues),
        "by_type": dict(by_type),
    }

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "scan_project",
        "status": status,
        "risk": risk,
        "metrics": metrics,
        "project": root.name if root.is_dir() else project,
        "issues_count": len(issues),
        "issues": issues,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["guardian_history"])

    return {
        "status": status,
        "project": root.name if root.is_dir() else project,
        "issues": issues,
        "summary": summary,
        "risk": risk,
        "guardian_memory": ctx["memory"]["guardian_history"],
        "guardian_reliability": reliability,
    }


async def _scan_all_projects_action(context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    roots = _list_project_roots()
    results = []
    total_issues = 0
    global_type_counter = Counter()
    projects_scanned = []

    for root in roots:
        proj_res = await _scan_project_action(str(root), context)
        results.append(proj_res)
        projects_scanned.append(root.name)
        total_issues += proj_res["summary"]["total_issues"]
        global_type_counter.update(proj_res["summary"]["by_type"])

    summary = {
        "projects_scanned": len(projects_scanned),
        "total_issues": total_issues,
        "issues_by_type": dict(global_type_counter),
    }

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "scan_all_projects",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "projects_scanned": len(projects_scanned),
        "total_issues": total_issues,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["guardian_history"])

    return {
        "status": "ok",
        "projects": projects_scanned,
        "results": results,
        "summary": summary,
        "risk": risk,
        "guardian_memory": ctx["memory"]["guardian_history"],
        "guardian_reliability": reliability,
    }


async def _detect_drift_action(context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    # Expected layout check across all projects
    roots = _list_project_roots()
    drift_signals = []
    recurring = defaultdict(lambda: defaultdict(int))

    for root in roots:
        missing_top = [d for d in EXPECTED_TOP_LEVEL if not (root / d).exists()]
        missing_files = [f for f in EXPECTED_FILES if not (root / f).exists()]
        if missing_top:
            drift_signals.append(f"{root.name} missing top‑level dirs: {', '.join(missing_top)}")
        if missing_files:
            drift_signals.append(f"{root.name} missing files: {', '.join(missing_files)}")

        # Look at recent scan issues for recurring patterns
        for ev in reversed(ctx["memory"]["guardian_history"]):
            if ev.get("type") == "scan_project" and ev.get("project") == root.name:
                for iss in ev.get("issues", []):
                    recurring[root.name][iss["type"]] += 1
                break  # only latest scan needed

    # Flatten recurring issues
    recurring_issues = []
    for proj, types in recurring.items():
        for typ, cnt in types.items():
            if cnt > 1:
                recurring_issues.append({"project": proj, "type": typ, "count": cnt})

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "detect_drift",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "drift_signals": drift_signals,
        "recurring_issues": recurring_issues,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["guardian_history"])

    return {
        "status": "ok",
        "drift_signals": drift_signals,
        "recurring_issues": recurring_issues,
        "risk": risk,
        "guardian_memory": ctx["memory"]["guardian_history"],
        "guardian_reliability": reliability,
    }


async def _guardian_health_action(context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    history = ctx["memory"]["guardian_history"]
    scans = [e for e in history if e.get("type") in {"scan_project", "scan_all_projects"}]
    total_scans = len(scans)

    unresolved = sum(e.get("issues_count", 0) for e in scans if e.get("status") == "ok")

    # scans per hour approximation
    if scans:
        span = scans[-1]["timestamp"] - scans[0]["timestamp"]
        scans_per_hour = total_scans / (span / 3600) if span > 0 else total_scans
        last_scan_ts = scans[-1]["timestamp"]
    else:
        scans_per_hour = 0
        last_scan_ts = None

    # Trend detection (simple: compare last two scans)
    trend = "stable"
    if len(scans) >= 2:
        prev = scans[-2]["issues_count"]
        curr = scans[-1]["issues_count"]
        if curr > prev:
            trend = "increasing"
        elif curr < prev:
            trend = "decreasing"

    # Health score composition
    score = 100
    score -= min(30, total_scans * 2)          # too many scans may indicate instability
    score -= min(30, unresolved * 2)           # unresolved issues penalize
    score -= min(20, int(risk / 5))            # risk factor
    score = max(0, score)

    metrics = {
        "scans": total_scans,
        "unresolved_issues": unresolved,
        "scans_per_hour": round(scans_per_hour, 2),
        "last_scan_timestamp": last_scan_ts,
        "issue_trend": trend,
    }

    duration = _now() - start
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "guardian_health",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "health_score": score,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["guardian_history"])

    return {
        "status": "ok",
        "health_score": score,
        "metrics": metrics,
        "risk": risk,
        "guardian_memory": ctx["memory"]["guardian_history"],
        "guardian_reliability": reliability,
    }


async def _guardian_report_action(context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    history = ctx["memory"]["guardian_history"]
    recent_events = history[-10:][::-1]  # latest first

    # Aggregate issues by type & project
    issues_by_type = Counter()
    issues_by_project = Counter()
    for ev in history:
        if ev.get("type") == "scan_project" and ev.get("status") == "ok":
            for iss in ev.get("issues", []):
                issues_by_type[iss["type"]] += 1
                issues_by_project[ev.get("project", "unknown")] += 1

    report = {
        "issues_by_type": dict(issues_by_type),
        "issues_by_project": dict(issues_by_project),
        "recent_events": recent_events,
    }

    duration = _now() - start
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "guardian_report",
        "status": "ok",
        "risk": risk,
        "metrics": {"report_generation_time": duration},
        "report": report,
    }
    _record_history(context, entry)

    reliability = _compute_reliability(ctx["memory"]["guardian_history"])

    return {
        "status": "ok",
        "issues_by_type": dict(issues_by_type),
        "issues_by_project": dict(issues_by_project),
        "recent_events": recent_events,
        "risk": risk,
        "guardian_memory": ctx["memory"]["guardian_history"],
        "guardian_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatch Guardian actions to Level‑5 implementations.
    """
    if action == "scan_project":
        project = args.get("project")
        context = args.get("context", {})
        return await _scan_project_action(project, context)

    if action == "scan_all_projects":
        context = args.get("context", {})
        return await _scan_all_projects_action(context)

    if action == "detect_drift":
        context = args.get("context", {})
        return await _detect_drift_action(context)

    if action == "guardian_health":
        context = args.get("context", {})
        return await _guardian_health_action(context)

    if action == "guardian_report":
        context = args.get("context", {})
        return await _guardian_report_action(context)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# OPTIONAL PERIODIC EVENT LOOP
# ------------------------------------------------------------
async def background_loop(ws):
    """
    Periodically scan all projects and emit an event.
    """
    interval = 300  # seconds
    last = 0
    while True:
        now = time.time()
        if now - last > interval:
            last = now
            summary = await _scan_all_projects_action({})
            event = {
                "type": "event",
                "source": BOT_NAME,
                "event_type": "periodic_scan",
                "payload": summary,
            }
            print(f"\n================ {BOT_NAME.upper()} → EVENT =================")
            print(json.dumps(event, indent=4))
            print("===========================================================\n")
            await ws.send(json.dumps(event))
        await asyncio.sleep(1)


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def guardian_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        # Register (freeze‑compliant)
        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION,
        }))

        # Start background periodic scanner
        bg_task = asyncio.create_task(background_loop(ws))

        try:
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
                    status = "ok" if result.get("status") == "ok" else "failed"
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
        finally:
            bg_task.cancel()
            try:
                await bg_task
            except Exception:
                pass


if __name__ == "__main__":
    asyncio.run(guardian_bot())

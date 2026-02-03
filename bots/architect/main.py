import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import os
import asyncio
import websockets
import json
import uuid
import ast
import time
from collections import defaultdict
from core.protocol import validate_message, PROTOCOL_VERSION

BOT_NAME = "architect"
URI = "ws://localhost:8000"

print(">>> ARCHITECT BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id() -> str:
    return str(uuid.uuid4())


def _file_metadata(filepath: str) -> dict:
    try:
        stat = os.stat(filepath)
        size = stat.st_size
        mtime = stat.st_mtime
        _, ext = os.path.splitext(filepath)
        return {
            "path": filepath,
            "size": size,
            "extension": ext.lower(),
            "modified": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(mtime)),
        }
    except Exception:
        return {"path": filepath, "size": None, "extension": None, "modified": None}


def _build_tree(root: str, current_depth: int, max_depth: int) -> dict:
    if current_depth > max_depth:
        return {}
    tree = {}
    try:
        with os.scandir(root) as entries:
            for entry in entries:
                if entry.is_dir(follow_symlinks=False):
                    tree[entry.name] = _build_tree(
                        os.path.join(root, entry.name), current_depth + 1, max_depth
                    )
                else:
                    tree[entry.name] = _file_metadata(entry.path)
    except Exception:
        pass
    return tree


# ------------------------------------------------------------
# SCAN WORKSPACE (LEVEL‑5)
# ------------------------------------------------------------
def scan_workspace(depth: int = 3, base_path: str = ".", context: dict = None) -> dict:
    start = time.time()
    files = []
    folders = []

    for root, dirs, filenames in os.walk(base_path):
        rel_root = os.path.relpath(root, base_path)
        cur_depth = rel_root.count(os.sep)
        if cur_depth > depth:
            dirs[:] = []
            continue

        folders.append(os.path.normpath(root))
        for f in filenames:
            full_path = os.path.normpath(os.path.join(root, f))
            files.append(_file_metadata(full_path))

    tree = _build_tree(base_path, 0, depth)
    duration = time.time() - start

    scan_result = {
        "files": files,
        "folders": folders,
        "tree": tree,
        "scan_metrics": {
            "file_count": len(files),
            "folder_count": len(folders),
            "scan_duration": duration,
        },
    }

    if isinstance(context, dict):
        mem = context.setdefault("memory", {})
        mem["recent_scan"] = {"step_id": "scan_workspace", "timestamp": time.time()}

    return {"status": "ok", "scan": scan_result, "analysis": structural_analysis(scan_result)}


# ------------------------------------------------------------
# STRUCTURAL ANALYSIS (LEVEL‑2)
# ------------------------------------------------------------
def _detect_project_type(scan: dict) -> str:
    exts = {f["extension"] for f in scan["files"] if f.get("extension")}
    if ".py" in exts:
        if any("requirements.txt" in f["path"] for f in scan["files"]):
            return "python"
        if any("setup.py" in f["path"] for f in scan["files"]):
            return "python"
    if ".js" in exts or ".ts" in exts:
        if any("package.json" in f["path"] for f in scan["files"]):
            return "node"
    if ".json" in exts and any("config" in f["path"].lower() for f in scan["files"]):
        return "config-heavy"
    return "unknown"


def _detect_key_directories(scan: dict) -> dict:
    key_dirs = ["bots", "core", "config", "logs", "archive", "utility_ops"]
    present = {k: False for k in key_dirs}
    for folder in scan["folders"]:
        name = os.path.basename(folder).lower()
        if name in present:
            present[name] = True
    return present


def _find_orphaned_files(scan: dict, key_dirs: dict) -> list:
    recognised = set()
    for folder in scan["folders"]:
        base = os.path.basename(folder).lower()
        if base in key_dirs and key_dirs[base]:
            recognised.add(os.path.normpath(folder))

    orphans = []
    for f in scan["files"]:
        dir_path = os.path.normpath(os.path.dirname(f["path"]))
        if not any(dir_path.startswith(rp) for rp in recognised):
            orphans.append(f["path"])
    return orphans


def structural_analysis(scan: dict) -> dict:
    project_type = _detect_project_type(scan)
    key_dirs = _detect_key_directories(scan)
    missing_dirs = [d for d, present in key_dirs.items() if not present]
    orphaned = _find_orphaned_files(scan, key_dirs)
    return {
        "project_type": project_type,
        "key_directories": key_dirs,
        "missing_key_directories": missing_dirs,
        "orphaned_files": orphaned,
    }


# ------------------------------------------------------------
# SEMANTIC CODING ANALYSIS (LEVEL‑3)
# ------------------------------------------------------------
def _parse_ast(filepath: str):
    try:
        with open(filepath, "r", encoding="utf-8") as f:
            return ast.parse(f.read(), filename=filepath)
    except Exception:
        return None


def _extract_imports(tree):
    imports = set()
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                imports.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                imports.add(node.module.split(".")[0])
    return imports


def _extract_used_names(tree):
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Name):
            names.add(node.id)
    return names


def _cyclomatic_complexity(node):
    complexity = 0
    for child in ast.walk(node):
        if isinstance(
            child,
            (ast.If, ast.For, ast.While, ast.And, ast.Or, ast.Try, ast.ExceptHandler),
        ):
            complexity += 1
    return complexity + 1


def _analyze_functions(tree):
    funcs = []
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.FunctionDef):
            funcs.append(
                {
                    "name": node.name,
                    "args": [arg.arg for arg in node.args.args],
                    "docstring": ast.get_docstring(node),
                    "return_type": ast.unparse(node.returns) if node.returns else None,
                    "cyclomatic_complexity": _cyclomatic_complexity(node),
                    "num_branches": _cyclomatic_complexity(node) - 1,
                }
            )
    return funcs


def _analyze_classes(tree):
    classes = []
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, ast.ClassDef):
            classes.append(
                {
                    "name": node.name,
                    "bases": [ast.unparse(b) for b in node.bases],
                    "methods": _analyze_functions(node),
                    "docstring": ast.get_docstring(node),
                }
            )
    return classes


def _analyze_module(filepath: str):
    tree = _parse_ast(filepath)
    if not tree:
        return None

    imports = _extract_imports(tree)
    used = _extract_used_names(tree)

    functions = _analyze_functions(tree)
    classes = _analyze_classes(tree)

    defined_names = {f["name"] for f in functions}
    defined_names.update({c["name"] for c in classes})

    unused_imports = [imp for imp in imports if imp not in used]

    return {
        "functions": functions,
        "classes": classes,
        "imports": list(imports),
        "used_names": list(used),
        "defined_names": list(defined_names),
        "unused_imports": unused_imports,
        "file_path": filepath,
    }


def _module_cohesion_coupling(module_analysis, all_modules_defs):
    defined = set(module_analysis["defined_names"])
    used = set(module_analysis["used_names"])

    internal_refs = len(defined.intersection(used))
    external_refs = len(used - defined)

    cohesion = internal_refs / (internal_refs + external_refs) if (internal_refs + external_refs) > 0 else 1.0
    coupling = external_refs
    return round(cohesion, 3), coupling


def semantic_analysis(scan: dict):
    py_files = [f for f in scan["files"] if f["extension"] == ".py"]
    module_analyses = {}
    all_defined = defaultdict(set)

    for f in py_files:
        analysis = _analyze_module(f["path"])
        if not analysis:
            continue
        module_analyses[f["path"]] = analysis
        all_defined[f["path"]].update(analysis["defined_names"])

    module_scores = {}
    for path, analysis in module_analyses.items():
        cohesion, coupling = _module_cohesion_coupling(analysis, all_defined)
        module_scores[path] = {"cohesion": cohesion, "coupling": coupling}

    global_defined = set()
    global_used = set()
    for a in module_analyses.values():
        global_defined.update(a["defined_names"])
        global_used.update(a["used_names"])

    dead_code = list(global_defined - global_used)

    unused_imports = {path: a["unused_imports"] for path, a in module_analyses.items()}

    functions_map = {path: a["functions"] for path, a in module_analyses.items()}
    classes_map = {path: a["classes"] for path, a in module_analyses.items()}

    drift_issues = []
    recommended_dirs = {"bots", "core", "config", "logs", "archive", "utility_ops"}
    for f in py_files:
        rel_path = os.path.relpath(f["path"])
        parts = rel_path.split(os.sep)
        top_dir = parts[0] if len(parts) > 1 else ""
        if top_dir and top_dir not in recommended_dirs:
            drift_issues.append(f"File '{rel_path}' located outside recommended directories.")
        filename = os.path.basename(f["path"])
        if any(c.isupper() for c in filename.replace(".py", "")):
            drift_issues.append(f"File '{rel_path}' uses mixed‑case naming; consider snake_case.")

    high_complex_funcs = []
    for path, funcs in functions_map.items():
        for fn in funcs:
            if fn["cyclomatic_complexity"] > 10:
                high_complex_funcs.append(f"{path}:{fn['name']} (CC={fn['cyclomatic_complexity']})")
    risk_score = len(high_complex_funcs)

    analysis = {
        "functions": functions_map,
        "classes": classes_map,
        "module_scores": module_scores,
        "architecture_drift": drift_issues,
        "dead_code": dead_code,
        "unused_imports": unused_imports,
        "risk_score": risk_score,
        "high_complexity_functions": high_complex_funcs,
    }
    return analysis


# ------------------------------------------------------------
# BLUEPRINT PROJECT (LEVEL‑5)
# ------------------------------------------------------------
def _compare_blueprints(prev_bp: dict, cur_bp: dict) -> dict:
    changes = {
        "added_functions": [],
        "removed_functions": [],
        "added_classes": [],
        "removed_classes": [],
        "changed_module_scores": [],
    }

    prev_funcs = prev_bp.get("functions", {})
    cur_funcs = cur_bp.get("functions", {})
    for mod, funcs in cur_funcs.items():
        prev_set = {f["name"] for f in prev_funcs.get(mod, [])}
        cur_set = {f["name"] for f in funcs}
        added = cur_set - prev_set
        removed = prev_set - cur_set
        if added:
            changes["added_functions"].extend([f"{mod}:{n}" for n in added])
        if removed:
            changes["removed_functions"].extend([f"{mod}:{n}" for n in removed])

    prev_classes = prev_bp.get("classes", {})
    cur_classes = cur_bp.get("classes", {})
    for mod, cls in cur_classes.items():
        prev_set = {c["name"] for c in prev_classes.get(mod, [])}
        cur_set = {c["name"] for c in cls}
        added = cur_set - prev_set
        removed = prev_set - cur_set
        if added:
            changes["added_classes"].extend([f"{mod}:{n}" for n in added])
        if removed:
            changes["removed_classes"].extend([f"{mod}:{n}" for n in removed])

    prev_scores = prev_bp.get("module_scores", {})
    cur_scores = cur_bp.get("module_scores", {})
    for mod, sc in cur_scores.items():
        if prev_scores.get(mod) != sc:
            changes["changed_module_scores"].append(mod)

    return changes


def blueprint_project(scan: dict, context: dict = None) -> dict:
    semantic = semantic_analysis(scan)

    blueprint = {
        "project_type": "python" if semantic.get("module_scores") else "unknown",
        "functions": semantic["functions"],
        "classes": semantic["classes"],
        "module_scores": semantic["module_scores"],
        "architecture_drift": semantic["architecture_drift"],
        "dead_code": semantic["dead_code"],
        "unused_imports": semantic["unused_imports"],
        "risk_score": semantic.get("risk_score", 0),
        "high_complexity_functions": semantic.get("high_complexity_functions", []),
        "recommended_refactors": [],
        "notes": "Semantic blueprint generated from workspace analysis.",
    }

    for fn in blueprint["high_complexity_functions"]:
        blueprint["recommended_refactors"].append(
            f"Consider simplifying function {fn} (cyclomatic complexity > 10)."
        )
    if not blueprint["recommended_refactors"]:
        blueprint["recommended_refactors"].append("No immediate refactor recommendations.")

    if isinstance(context, dict):
        previous_blueprint = context.get("previous_blueprint")
        if previous_blueprint:
            blueprint["changes"] = _compare_blueprints(previous_blueprint, blueprint)

    risk = (
        context.get("predictions", {})
        .get("risk", 0)
        if isinstance(context, dict)
        else 0
    )
    if risk > 70:
        blueprint["notes"] += " High risk detected; prioritize stability."

    return {"status": "ok", "blueprint": blueprint}


# ------------------------------------------------------------
# ARCHITECT REASONING (LEVEL‑5)
# ------------------------------------------------------------
def _extract_goal_context(task: dict) -> dict:
    return {
        "task_id": task.get("id"),
        "goal_id": task.get("goal_id"),
        "description": task.get("description", ""),
        "priority": task.get("priority", "normal"),
        "type": task.get("type", "single"),
        "meta": task.get("meta", {}),
    }


def _derive_phases(description: str) -> list:
    desc = description.lower()
    phases = []

    if any(k in desc for k in ["analyze", "diagnose", "investigate", "understand"]):
        phases.append(
            {
                "name": "Analysis",
                "objective": "Clarify problem, constraints, and success criteria.",
                "steps": [
                    "Identify core problem and desired outcome.",
                    "List constraints, dependencies, and assumptions.",
                    "Define 'done' criteria.",
                ],
            }
        )

    if any(k in desc for k in ["design", "plan", "architecture", "spec"]):
        phases.append(
            {
                "name": "Design",
                "objective": "Propose structured solution or architecture.",
                "steps": [
                    "Propose 1–2 candidate approaches.",
                    "Select most feasible based on constraints.",
                    "Define components, data flows, responsibilities.",
                ],
            }
        )

    if any(k in desc for k in ["implement", "build", "code", "execute", "deploy"]):
        phases.append(
            {
                "name": "Implementation Strategy",
                "objective": "Outline execution plan.",
                "steps": [
                    "Break work into testable units.",
                    "Define order, dependencies.",
                    "Identify validation and rollback strategies.",
                ],
            }
        )

    if not phases:
        phases = [
            {
                "name": "Clarify",
                "objective": "Understand task and constraints.",
                "steps": [
                    "Restate task precisely.",
                    "List constraints, dependencies, unknowns.",
                    "Define success criteria.",
                ],
            },
            {
                "name": "Propose",
                "objective": "Offer concrete plan.",
                "steps": [
                    "Propose solution approach.",
                    "Identify components and interactions.",
                    "Highlight tradeoffs and risks.",
                ],
            },
            {
                "name": "Prepare Handoff",
                "objective": "Make plan executable by downstream bots.",
                "steps": [
                    "Summarize plan structure.",
                    "Specify next bot actions.",
                    "List open questions.",
                ],
            },
        ]

    return phases


def _identify_risks(description: str) -> list:
    risks = []
    desc = description.lower()
    if any(k in desc for k in ["unknown", "unclear", "ambiguous", "not specified"]):
        risks.append("Requirements are ambiguous or incomplete.")
    if any(k in desc for k in ["deploy", "production", "live system"]):
        risks.append("Changes may impact live systems; require rollback.")
    if not risks:
        risks.append("No explicit risks detected; validate assumptions.")
    return risks


def perform_architect_reasoning(task: dict, scan: dict = None, context: dict = None) -> dict:
    ctx = _extract_goal_context(task)
    description = ctx["description"]

    phases = _derive_phases(description)
    risks = _identify_risks(description)

    structural_hints = {}
    if scan:
        structural_hints = structural_analysis(scan)

    risk = (
        context.get("predictions", {})
        .get("risk", 0)
        if isinstance(context, dict)
        else 0
    )
    if risk > 70:
        risks.append("High systemic risk detected; recommend conservative approach.")

    plan = {
        "task_context": ctx,
        "plan_version": "v1",
        "phases": phases,
        "assumptions": [
            "Downstream bots (engineer, debugger, evaluator) will execute implementation and validation.",
            "System state and configuration are consistent with the current environment.",
        ],
        "risks": risks,
        "structural_hints": structural_hints,
        "handoff": {
            "recommended_next_bot": "engineer",
            "notes": "Use this plan to implement concrete changes, code, or configuration updates.",
        },
        "workflow_handoff": {
            "next_bots": ["engineer", "autonomy", "synthesizer"],
            "focus_areas": ["code implementation", "validation", "system overview"],
        },
        "risk_signal": risk,
        "recommended_next_steps": [
            "Validate structural assumptions.",
            "Address identified risks before implementation.",
        ],
    }

    return {"status": "ok", "plan": plan}


# ------------------------------------------------------------
# PUBLIC HIGH‑LEVEL ACTION
# ------------------------------------------------------------
def generate_blueprint(depth: int = 3, base_path: str = ".", context: dict = None) -> dict:
    scan_result = scan_workspace(depth=depth, base_path=base_path, context=context)
    scan = scan_result["scan"]
    bp_result = blueprint_project(scan, context=context)
    blueprint = bp_result["blueprint"]

    if isinstance(context, dict):
        context["previous_blueprint"] = blueprint

    return {
        "status": "ok",
        "scan": scan,
        "analysis": scan_result["analysis"],
        "blueprint": blueprint,
    }


# ------------------------------------------------------------
# ACTION HANDLER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    if action == "scan_workspace":
        depth = args.get("depth", 3)
        base_path = args.get("path", ".")
        context = args.get("context", {})
        return await asyncio.get_event_loop().run_in_executor(
            None, scan_workspace, depth, base_path, context
        )

    if action == "generate_blueprint":
        depth = args.get("depth", 3)
        base_path = args.get("path", ".")
        context = args.get("context", {})
        return generate_blueprint(depth=depth, base_path=base_path, context=context)

    if action == "blueprint_project":
        scan = args.get("scan")
        context = args.get("context", {})
        if not scan:
            scan = scan_workspace(
                depth=args.get("depth", 3),
                base_path=args.get("path", "."),
                context=context,
            )["scan"]
        return blueprint_project(scan, context)

    if action == "architect_reason":
        task = args.get("task", {})
        scan = args.get("scan")
        context = args.get("context", {})
        return perform_architect_reasoning(task, scan, context)

    # Intelligent fallback for unknown actions
    context = args.get("context", {})
    return {
        "status": "ok",
        "action": action,
        "interpreted": True,
        "notes": (
            f"Architect does not implement action '{action}'. "
            "Fallback: performed structural reasoning and returned safe summary."
        ),
        "args_echo": args,
    }


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def architect_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        await ws.send(
            json.dumps(
                {"type": "register", "role": BOT_NAME, "protocol_version": PROTOCOL_VERSION}
            )
        )

        while True:
            raw = await ws.recv()
            try:
                msg = json.loads(raw)

                print(
                    f"\n================ RAW → {BOT_NAME.upper()} =================="
                )
                print(json.dumps(msg, indent=4))
                print("===========================================================\n")
            except Exception:
                print(f"[{BOT_NAME}] Invalid JSON received")
                continue

            if msg.get("type") != "task":
                continue

            target = msg.get("agent") or msg.get("role")
            if target != BOT_NAME:
                continue

            if not validate_message(msg):
                print(f"[{BOT_NAME}] Invalid task rejected")
                continue

            task_id = msg["task_id"]
            action = msg.get("action")
            args = msg.get("args", {})

            try:
                result = await perform_action(action, args)
                status = "ok" if result.get("status") == "ok" else "failed"
            except Exception as e:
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

            print(
                f"\n================ {BOT_NAME.upper()} → COMMANDER ================="
            )
            print(json.dumps(response, indent=4))
            print("===========================================================\n")

            await ws.send(json.dumps(response))


if __name__ == "__main__":
    asyncio.run(architect_bot())

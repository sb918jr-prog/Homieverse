
import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import os
import asyncio
import websockets
import json
import uuid
import time
import hashlib
import ast
import difflib
from collections import defaultdict
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "engineer"

print(">>> ENGINEER BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")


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
    ctx["memory"].setdefault("engineer_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    ctx = _clone_context(context)
    ctx["memory"]["engineer_history"].append(entry)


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


def _sha256(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


# ------------------------------------------------------------
# ENGINEER ACTIONS (LEVEL‑5)
# ------------------------------------------------------------
async def _generate_code(description: str, context: dict, require_validation: bool = False) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    if risk > 70:
        generated = f"# High‑risk mode: placeholder for description '{description}'\n"
        status, notes = "ok", "Generated minimal placeholder due to high risk."
    else:
        fn_name = description.strip().replace(" ", "_")[:30] or "generated_func"
        generated = (
            f"def {fn_name}(input_data: str) -> str:\n"
            f"    \"\"\"{description}\"\"\"\n"
            f"    # TODO: implement logic based on description\n"
            f"    return input_data\n"
        )

        if risk > 30 and not require_validation:
            status, notes = "partial", "Medium risk – validation flag required for full generation."
        else:
            status, notes = "ok", "Code generated successfully."

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "generate_code",
        "status": status,
        "risk": risk,
        "metrics": metrics,
        "description": description,
        "generated_code": generated,
        "notes": notes,
    }
    _record_history(context, entry)
    reliability = _compute_reliability(ctx["memory"]["engineer_history"])

    return {
        "status": status,
        "generated_code": generated,
        "risk": risk,
        "engineer_memory": ctx["memory"]["engineer_history"],
        "engineer_reliability": reliability,
    }


async def _modify_code(original: str, instructions: str, context: dict, require_validation: bool = False) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    if risk > 70:
        status, notes = "refused", "High risk – destructive modifications disallowed."
        diff_text = ""
        updated = original
    else:
        instruction_comment = f"# {instructions}"
        updated_lines = [instruction_comment] + original.splitlines()
        updated = "\n".join(updated_lines)

        diff = difflib.unified_diff(
            original.splitlines(),
            updated.splitlines(),
            fromfile="original",
            tofile="modified",
            lineterm="",
        )
        diff_text = "\n".join(diff)

        if risk > 30 and not require_validation:
            status, notes = "partial", "Medium risk – validation flag required for modification."
        else:
            status, notes = "ok", "Modification applied."

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "modify_code",
        "status": status,
        "risk": risk,
        "metrics": metrics,
        "instructions": instructions,
        "diff": diff_text,
        "updated_code": updated,
        "notes": notes,
    }
    _record_history(context, entry)
    reliability = _compute_reliability(ctx["memory"]["engineer_history"])

    return {
        "status": status,
        "diff": diff_text,
        "updated_code": updated,
        "risk": risk,
        "engineer_memory": ctx["memory"]["engineer_history"],
        "engineer_reliability": reliability,
    }


async def _prepare_artifact(name: str, files: dict, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    invalid = [k for k, v in files.items() if not isinstance(v, str)]
    if invalid:
        status, notes = "failed", f"Invalid file contents for keys: {', '.join(invalid)}"
        metadata = {}
    else:
        file_checksums = {k: _sha256(v) for k, v in files.items()}
        aggregate = _sha256("".join(sorted(file_checksums.values())))

        metadata = {
            "artifact_name": name,
            "file_count": len(files),
            "file_checksums": file_checksums,
            "aggregate_checksum": aggregate,
            "timestamp": _now(),
        }
        status, notes = "ok", "Artifact metadata prepared."

    duration = _now() - start
    metrics = {"total_duration": duration}

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "prepare_artifact",
        "status": status,
        "risk": risk,
        "metrics": metrics,
        "artifact_name": name,
        "metadata": metadata,
        "notes": notes,
    }
    _record_history(context, entry)
    reliability = _compute_reliability(ctx["memory"]["engineer_history"])

    return {
        "status": status,
        "artifact": name,
        "metadata": metadata,
        "risk": risk,
        "engineer_memory": ctx["memory"]["engineer_history"],
        "engineer_reliability": reliability,
    }


async def _analyze_code(code: str, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    diagnostics = []
    complexity = 0

    try:
        tree = ast.parse(code)
        diagnostics.append("Syntax OK.")
    except SyntaxError as e:
        diagnostics.append(f"SyntaxError: {e.msg} (line {e.lineno})")
        tree = None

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
        diagnostics.append(f"Estimated cyclomatic complexity: {complexity}")

    if risk > 70:
        diagnostics.append("High risk mode – additional warnings applied.")
    elif risk > 30:
        diagnostics.append("Medium risk – validation recommended.")

    duration = _now() - start
    metrics = {"total_duration": duration}

    analysis = {
        "diagnostics": diagnostics,
        "complexity": complexity,
    }

    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "type": "analyze_code",
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "analysis": analysis,
    }
    _record_history(context, entry)
    reliability = _compute_reliability(ctx["memory"]["engineer_history"])

    return {
        "status": "ok",
        "analysis": analysis,
        "complexity": complexity,
        "risk": risk,
        "engineer_memory": ctx["memory"]["engineer_history"],
        "engineer_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    if action == "generate_code":
        return await _generate_code(
            args.get("description", ""),
            args.get("context", {}),
            args.get("require_validation", False)
        )

    if action == "modify_code":
        return await _modify_code(
            args.get("original", ""),
            args.get("instructions", ""),
            args.get("context", {}),
            args.get("require_validation", False)
        )

    if action == "prepare_artifact":
        return await _prepare_artifact(
            args.get("name", ""),
            args.get("files", {}),
            args.get("context", {})
        )

    if action == "analyze_code":
        return await _analyze_code(
            args.get("code", ""),
            args.get("context", {})
        )

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def engineer_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION
        }))

        while True:
            raw = await ws.recv()

            try:
                msg = json.loads(raw)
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
                "protocol_version": PROTOCOL_VERSION
            }

            await ws.send(json.dumps(response))


if __name__ == "__main__":
    asyncio.run(engineer_bot())

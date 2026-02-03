
import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import asyncio
import websockets
import json
import uuid
import time
from collections import Counter
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "ui"

print(">>> UI BOT LOADED (Universal, Freeze‑Compliant, Logged, Level‑5) <<<")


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
    ctx["memory"].setdefault("ui_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    ctx = _clone_context(context)
    ctx["memory"]["ui_history"].append(entry)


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
        notes.append("High risk – UI should emphasize safety, clarity, and confirmation steps.")
    elif risk > 30:
        notes.append("Medium risk – UI should surface warnings and validation feedback clearly.")
    return notes


# ------------------------------------------------------------
# CORE UI ENGINE (ORIGINAL LOGIC, REFACTORED)
# ------------------------------------------------------------
def infer_ui_type(description: str) -> str:
    desc = (description or "").lower()

    if any(k in desc for k in ["dashboard", "overview", "panel"]):
        return "dashboard"
    if any(k in desc for k in ["form", "input", "submit", "enter"]):
        return "form"
    if any(k in desc for k in ["list", "table", "items", "records"]):
        return "list_view"
    if any(k in desc for k in ["detail", "profile", "info"]):
        return "detail_view"

    return "generic_ui"


def generate_components(ui_type: str, description: str, risk: int):
    # Risk‑aware tweaks: add confirmations / warnings for higher risk
    risk_banner = None
    if risk > 70:
        risk_banner = {"type": "alert", "level": "danger", "text": "High‑risk operation – review carefully before proceeding."}
    elif risk > 30:
        risk_banner = {"type": "alert", "level": "warning", "text": "Medium‑risk operation – double‑check inputs and outputs."}

    base_components = []

    if ui_type == "dashboard":
        base_components = [
            {"type": "header", "text": "Dashboard"},
            {"type": "card_group", "cards": ["metric_1", "metric_2", "metric_3"]},
            {"type": "chart", "chart_type": "line"},
        ]
    elif ui_type == "form":
        base_components = [
            {"type": "header", "text": "Form"},
            {"type": "input", "label": "Field 1"},
            {"type": "input", "label": "Field 2"},
            {"type": "button", "label": "Submit"},
        ]
        if risk > 30:
            base_components.append({"type": "confirmation", "text": "Are you sure you want to submit?"})
    elif ui_type == "list_view":
        base_components = [
            {"type": "header", "text": "List"},
            {"type": "table", "columns": ["Column A", "Column B", "Column C"]},
        ]
    elif ui_type == "detail_view":
        base_components = [
            {"type": "header", "text": "Details"},
            {"type": "info_block", "fields": ["Name", "Description", "Status"]},
        ]
    else:
        base_components = [
            {"type": "header", "text": "UI"},
            {"type": "text", "value": description},
        ]

    components = []
    if risk_banner:
        components.append(risk_banner)
    components.extend(base_components)
    return components


def generate_interaction_flow(ui_type: str, risk: int):
    if ui_type == "form":
        flow = [
            "User enters data",
            "User submits form",
            "System validates input",
            "System processes request",
            "System returns result",
        ]
        if risk > 30:
            flow.insert(3, "System requests user confirmation for high‑impact actions")
        return flow

    if ui_type == "dashboard":
        return [
            "User views metrics",
            "User interacts with widgets",
            "User navigates to detail pages",
        ]

    if ui_type == "list_view":
        return [
            "User views list",
            "User selects item",
            "System loads detail view",
        ]

    if ui_type == "detail_view":
        return [
            "User views details",
            "User performs actions (edit/delete)",
            "System updates data",
        ]

    return ["User interacts with UI", "System responds"]


def build_ui_spec(description: str, context: dict = None):
    ctx = _clone_context(context or {})
    risk = int(ctx["predictions"].get("risk", 0))

    ui_type = infer_ui_type(description)
    components = generate_components(ui_type, description, risk)
    flow = generate_interaction_flow(ui_type, risk)

    spec = {
        "status": "ok",
        "ui_type": ui_type,
        "components": components,
        "interaction_flow": flow,
        "handoff": {
            "recommended_next_bot": "engineer",
        },
        "risk": risk,
    }
    return spec, ctx


# ------------------------------------------------------------
# ACTION: DESIGN_UI (LEVEL‑5)
# ------------------------------------------------------------
async def _design_ui_action(args: dict) -> dict:
    start = _now()
    context = args.get("context", {})
    description = args.get("description", "")

    spec, ctx = build_ui_spec(description, context)

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "metrics": metrics,
            "description": description,
            "ui_type": spec.get("ui_type"),
            "risk": spec.get("risk", 0),
        },
    )
    reliability = _compute_reliability(ctx["memory"]["ui_history"])
    notes = _apply_risk_notes(spec.get("risk", 0), [])

    spec["ui_memory"] = ctx["memory"]["ui_history"]
    spec["ui_reliability"] = reliability
    spec["notes"] = notes

    return spec


# ------------------------------------------------------------
# ACTION: UI_SUMMARY
# ------------------------------------------------------------
async def _ui_summary_action(args: dict) -> dict:
    start = _now()
    context = args.get("context", {})
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    history = ctx["memory"]["ui_history"]

    total = len(history)
    if total == 0:
        summary = {
            "total_designs": 0,
            "ui_type_distribution": {},
            "average_risk": 0.0,
        }
    else:
        types = Counter(e.get("ui_type", "unknown") for e in history)
        risks = [e.get("risk", 0) for e in history]
        avg_risk = sum(risks) / len(risks) if risks else 0.0

        summary = {
            "total_designs": total,
            "ui_type_distribution": dict(types),
            "average_risk": round(avg_risk, 2),
        }

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "metrics": metrics,
            "analysis_type": "ui_summary",
            "risk": risk,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["ui_history"])
    notes = _apply_risk_notes(risk, [])

    return {
        "status": "ok",
        "summary": summary,
        "risk": risk,
        "notes": notes,
        "ui_memory": ctx["memory"]["ui_history"],
        "ui_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION: REGRESSION_SCAN
# ------------------------------------------------------------
async def _regression_scan_action(args: dict) -> dict:
    start = _now()
    context = args.get("context", {})
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    history = ctx["memory"]["ui_history"]

    window = int(args.get("window", 20))
    if len(history) < 2 * window:
        regressions = ["Not enough data for regression scan."]
    else:
        recent = history[-window:]
        prior = history[-2 * window : -window]

        def avg_risk(events):
            vals = [e.get("risk", 0) for e in events]
            return sum(vals) / len(vals) if vals else 0.0

        recent_risk = avg_risk(recent)
        prior_risk = avg_risk(prior)

        regressions = []
        if recent_risk > prior_risk * 1.1:
            regressions.append(
                f"Average UI design risk increased: {prior_risk:.2f} → {recent_risk:.2f}"
            )
        if not regressions:
            regressions.append("No UI regressions detected.")

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "metrics": metrics,
            "analysis_type": "regression_scan",
            "risk": risk,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["ui_history"])
    notes = _apply_risk_notes(risk, [])

    return {
        "status": "ok",
        "regressions": regressions,
        "risk": risk,
        "notes": notes,
        "ui_memory": ctx["memory"]["ui_history"],
        "ui_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    if action == "design_ui":
        return await _design_ui_action(args)
    if action == "ui_summary":
        return await _ui_summary_action(args)
    if action == "regression_scan":
        return await _regression_scan_action(args)
    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def ui_bot():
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
                print(f"\n================ RAW → {BOT_NAME.upper()} ==================")
                print(json.dumps(msg, indent=4))
                print("===========================================================\n")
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

            print(f"\n================ {BOT_NAME.upper()} → COMMANDER =================")
            print(json.dumps(response, indent=4))
            print("===========================================================\n")

            await ws.send(json.dumps(response))


if __name__ == "__main__":
    asyncio.run(ui_bot())

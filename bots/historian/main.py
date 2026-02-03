import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import os
import asyncio
import websockets
import json
import time
import uuid
from pathlib import Path
from collections import defaultdict, Counter
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "historian"

print(">>> HISTORIAN BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")

# ------------------------------------------------------------
# PERSISTENT STORAGE
# ------------------------------------------------------------
HISTORY_FILE = Path("historian_timeline.json")


def load_history() -> list:
    """Load persisted timeline; return empty list on failure."""
    if HISTORY_FILE.is_file():
        try:
            return json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return []
    return []


def save_history(history: list) -> None:
    """Persist timeline to disk (non‑destructive)."""
    HISTORY_FILE.write_text(json.dumps(history, indent=2), encoding="utf-8")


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
    ctx["memory"].setdefault("historian_history", [])
    return ctx


def _record_event(
    context: dict,
    source: str,
    event_type: str,
    payload: dict,
    status: str = "ok",
    risk: int = 0,
    metrics: dict = None,
) -> None:
    """Append an event to both in‑memory history and persisted file."""
    ctx = _clone_context(context)
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "source": source,
        "event_type": event_type,
        "payload": payload,
        "status": status,
        "risk": risk,
        "metrics": metrics or {},
    }
    ctx["memory"]["historian_history"].append(entry)
    # also persist globally (file acts as a simple DB)
    global_history = load_history()
    global_history.append(entry)
    save_history(global_history)


def _compute_reliability(history: list) -> dict:
    """Aggregate reliability metrics from historian_history."""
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
    """Inject risk‑aware notes based on current risk level."""
    if risk > 70:
        notes.append("High risk – conservative analysis applied.")
    elif risk > 30:
        notes.append("Medium risk – validation recommended.")
    return notes


# ------------------------------------------------------------
# ACTION IMPLEMENTATIONS (LEVEL‑5)
# ------------------------------------------------------------
async def _timeline(action_args: dict, context: dict) -> dict:
    limit = int(action_args.get("limit", 200))
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    history = ctx["memory"]["historian_history"]
    recent = sorted(history, key=lambda e: e["timestamp"], reverse=True)[:limit]

    summary = {
        "event_count": len(recent),
        "earliest_timestamp": recent[-1]["timestamp"] if recent else None,
        "latest_timestamp": recent[0]["timestamp"] if recent else None,
    }

    _record_event(
        context,
        BOT_NAME,
        "timeline",
        {"limit": limit, "result_count": len(recent)},
        risk=risk,
        metrics={"total_duration": _now() - start},
    )

    reliability = _compute_reliability(ctx["memory"]["historian_history"])
    notes = _apply_risk_notes(risk, [])

    return {
        "status": "ok",
        "timeline": recent,
        "summary": summary,
        "risk": risk,
        "notes": notes,
        "historian_memory": ctx["memory"]["historian_history"],
        "historian_reliability": reliability,
    }


async def _project_history(action_args: dict, context: dict) -> dict:
    project = action_args.get("project")
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    filtered = [
        e for e in ctx["memory"]["historian_history"]
        if project.lower() in json.dumps(e.get("payload", {})).lower()
    ]
    filtered = sorted(filtered, key=lambda e: e["timestamp"], reverse=True)

    notes = []
    failures = [e for e in filtered if e.get("status") != "ok"]
    if len(failures) > 3:
        notes.append(f"Multiple failures observed for project '{project}'.")

    _record_event(
        context,
        BOT_NAME,
        "project_history",
        {"project": project, "result_count": len(filtered)},
        risk=risk,
        metrics={"total_duration": _now() - start},
    )

    reliability = _compute_reliability(ctx["memory"]["historian_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "project": project,
        "events": filtered,
        "risk": risk,
        "notes": notes,
        "historian_memory": ctx["memory"]["historian_history"],
        "historian_reliability": reliability,
    }


async def _event_type_history(action_args: dict, context: dict) -> dict:
    ev_type = action_args.get("event_type")
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    filtered = [
        e for e in ctx["memory"]["historian_history"]
        if e.get("event_type") == ev_type
    ]
    filtered = sorted(filtered, key=lambda e: e["timestamp"], reverse=True)

    # Frequency & simple trend detection
    count = len(filtered)
    timestamps = [e["timestamp"] for e in filtered]
    trend = "stable"
    if len(timestamps) >= 2:
        if timestamps[-1] - timestamps[0] < (len(timestamps) * 60):  # more than 1 per minute on avg
            trend = "increasing"
        else:
            trend = "decreasing"

    _record_event(
        context,
        BOT_NAME,
        "event_type_history",
        {"event_type": ev_type, "result_count": count},
        risk=risk,
        metrics={"total_duration": _now() - start},
    )

    reliability = _compute_reliability(ctx["memory"]["historian_history"])
    notes = _apply_risk_notes(risk, [])

    return {
        "status": "ok",
        "event_type": ev_type,
        "events": filtered,
        "summary": {"count": count, "trend": trend},
        "risk": risk,
        "notes": notes,
        "historian_memory": ctx["memory"]["historian_history"],
        "historian_reliability": reliability,
    }


async def _recent_changes(action_args: dict, context: dict) -> dict:
    seconds = int(action_args.get("seconds", 600))
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    cutoff = _now() - seconds
    recent = [e for e in ctx["memory"]["historian_history"] if e["timestamp"] >= cutoff]

    density = len(recent) / (seconds / 60) if seconds > 0 else 0.0

    notes = []
    if risk > 70 and density > 10:  # arbitrary anomaly threshold
        notes.append("High density of events – possible anomaly.")

    _record_event(
        context,
        BOT_NAME,
        "recent_changes",
        {"window_seconds": seconds, "event_count": len(recent)},
        risk=risk,
        metrics={"total_duration": _now() - start},
    )

    reliability = _compute_reliability(ctx["memory"]["historian_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "window_seconds": seconds,
        "events": recent,
        "summary": {"count": len(recent), "density_per_min": density},
        "risk": risk,
        "notes": notes,
        "historian_memory": ctx["memory"]["historian_history"],
        "historian_reliability": reliability,
    }


async def _diff(action_args: dict, context: dict) -> dict:
    start_ts = float(action_args.get("start", 0))
    end_ts = float(action_args.get("end", 0))
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    if end_ts <= start_ts:
        return {"status": "error", "error": "invalid_time_range"}

    diff_events = [
        e for e in ctx["memory"]["historian_history"]
        if start_ts <= e["timestamp"] <= end_ts
    ]
    types_present = list({e["event_type"] for e in diff_events})

    _record_event(
        context,
        BOT_NAME,
        "diff",
        {"start": start_ts, "end": end_ts, "result_count": len(diff_events)},
        risk=risk,
        metrics={"total_duration": _now() - start},
    )

    reliability = _compute_reliability(ctx["memory"]["historian_history"])
    notes = _apply_risk_notes(risk, [])

    return {
        "status": "ok",
        "start": start_ts,
        "end": end_ts,
        "events": diff_events,
        "event_types": types_present,
        "risk": risk,
        "notes": notes,
        "historian_memory": ctx["memory"]["historian_history"],
        "historian_reliability": reliability,
    }


async def _epoch_summary(action_args: dict, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    history = sorted(ctx["memory"]["historian_history"], key=lambda e: e["timestamp"])
    if not history:
        epochs = []
    else:
        # Simple epoch detection: gap > 10 minutes separates epochs
        gap_threshold = 600
        epochs = []
        current_epoch = {"start": history[0]["timestamp"], "events": []}
        prev_ts = history[0]["timestamp"]
        for ev in history:
            if ev["timestamp"] - prev_ts > gap_threshold and current_epoch["events"]:
                current_epoch["end"] = prev_ts
                epochs.append(current_epoch)
                current_epoch = {"start": ev["timestamp"], "events": []}
            current_epoch["events"].append(ev)
            prev_ts = ev["timestamp"]
        current_epoch["end"] = prev_ts
        epochs.append(current_epoch)

    # Dominant type per epoch
    for epoch in epochs:
        type_counts = Counter(e["event_type"] for e in epoch["events"])
        epoch["dominant_type"] = type_counts.most_common(1)[0][0] if type_counts else None
        epoch["event_count"] = len(epoch["events"])

    _record_event(
        context,
        BOT_NAME,
        "epoch_summary",
        {"epoch_count": len(epochs)},
        risk=risk,
        metrics={"total_duration": _now() - start},
    )

    reliability = _compute_reliability(ctx["memory"]["historian_history"])
    notes = _apply_risk_notes(risk, [])

    return {
        "status": "ok",
        "epochs": epochs,
        "risk": risk,
        "notes": notes,
        "historian_memory": ctx["memory"]["historian_history"],
        "historian_reliability": reliability,
    }


async def _regression_scan(action_args: dict, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    history = sorted(ctx["memory"]["historian_history"], key=lambda e: e["timestamp"])
    n = 20
    recent = history[-n:]
    previous = history[-2 * n:-n] if len(history) >= 2 * n else []

    recent_fail = sum(1 for e in recent if e.get("status") != "ok")
    prev_fail = sum(1 for e in previous if e.get("status") != "ok")

    regressions = []
    if recent_fail > prev_fail:
        regressions.append(
            f"Failures increased from {prev_fail} to {recent_fail} in the last {n} events."
        )

    # Simple reliability trend
    recent_success = sum(1 for e in recent if e.get("status") == "ok")
    prev_success = sum(1 for e in previous if e.get("status") == "ok")
    if recent_success < prev_success:
        regressions.append("Success rate has decreased.")

    _record_event(
        context,
        BOT_NAME,
        "regression_scan",
        {"regressions_found": len(regressions)},
        risk=risk,
        metrics={"total_duration": _now() - start},
    )

    reliability = _compute_reliability(ctx["memory"]["historian_history"])
    notes = _apply_risk_notes(risk, regressions)

    return {
        "status": "ok",
        "regressions": regressions,
        "risk": risk,
        "notes": notes,
        "historian_memory": ctx["memory"]["historian_history"],
        "historian_reliability": reliability,
    }


async def _historian_report(action_args: dict, context: dict) -> dict:
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    start = _now()

    history = ctx["memory"]["historian_history"]
    top_sources = Counter(e["source"] for e in history).most_common(5)
    top_types = Counter(e["event_type"] for e in history).most_common(5)

    # Simple anomaly detection: types with sudden spike in last 50 events
    recent = sorted(history, key=lambda e: e["timestamp"], reverse=True)[:50]
    recent_counts = Counter(e["event_type"] for e in recent)
    overall_counts = Counter(e["event_type"] for e in history)
    anomalies = []
    for typ, cnt in recent_counts.items():
        if overall_counts[typ] == 0:
            continue
        if cnt / overall_counts[typ] > 0.5:  # >50% of all occurrences in recent window
            anomalies.append(f"Spike in event type '{typ}'")

    _record_event(
        context,
        BOT_NAME,
        "historian_report",
        {"top_sources": top_sources, "top_types": top_types},
        risk=risk,
        metrics={"total_duration": _now() - start},
    )

    reliability = _compute_reliability(ctx["memory"]["historian_history"])
    notes = _apply_risk_notes(risk, anomalies)

    return {
        "status": "ok",
        "top_sources": dict(top_sources),
        "top_event_types": dict(top_types),
        "anomalies": anomalies,
        "risk": risk,
        "notes": notes,
        "historian_memory": ctx["memory"]["historian_history"],
        "historian_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatch historian actions to Level‑5 implementations.
    """
    if action == "timeline":
        return await _timeline(args, args.get("context", {}))
    if action == "project_history":
        return await _project_history(args, args.get("context", {}))
    if action == "event_type_history":
        return await _event_type_history(args, args.get("context", {}))
    if action == "recent_changes":
        return await _recent_changes(args, args.get("context", {}))
    if action == "diff":
        return await _diff(args, args.get("context", {}))
    if action == "epoch_summary":
        return await _epoch_summary(args, args.get("context", {}))
    if action == "regression_scan":
        return await _regression_scan(args, args.get("context", {}))
    if action == "historian_report":
        return await _historian_report(args, args.get("context", {}))

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# OPTIONAL PERIODIC EVENT LOOP (maintains compatibility)
# ------------------------------------------------------------
async def background_loop(ws):
    """
    Periodically emit a snapshot event (every 5 min) for external observers.
    """
    interval = 300
    last = 0
    while True:
        now = time.time()
        if now - last > interval:
            last = now
            payload = {"snapshot": "historian timeline snapshot"}
            event = {
                "type": "event",
                "source": BOT_NAME,
                "event_type": "periodic_snapshot",
                "payload": payload,
            }
            print(f"\n================ {BOT_NAME.upper()} → EVENT =================")
            print(json.dumps(event, indent=4))
            print("===========================================================\n")
            await ws.send(json.dumps(event))
        await asyncio.sleep(1)


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def historian_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        # Register (freeze‑compliant)
        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION,
        }))

        # Load persisted history into memory
        persisted = load_history()
        ctx = _clone_context({})
        ctx["memory"]["historian_history"] = persisted

        # Start background snapshot loop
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

                # ------------------------------------------------
                # 1. EVENT RECORDING FROM OTHER BOTS
                # ------------------------------------------------
                if msg.get("type") == "event":
                    src = msg.get("source", "unknown")
                    ev_type = msg.get("event_type", "unknown")
                    payload = msg.get("payload", {})
                    # risk context may be absent; default 0
                    risk = int(ctx["predictions"].get("risk", 0))
                    _record_event(ctx, src, ev_type, payload, risk=risk)
                    continue

                # ------------------------------------------------
                # 2. HANDLE HISTORIAN TASKS
                # ------------------------------------------------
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
        finally:
            bg_task.cancel()
            try:
                await bg_task
            except Exception:
                pass


if __name__ == "__main__":
    asyncio.run(historian_bot())

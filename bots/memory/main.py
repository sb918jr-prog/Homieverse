
import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import asyncio
import websockets
import json
import uuid
import time
from datetime import datetime, timezone
from pathlib import Path
from collections import Counter, defaultdict
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "memory"

print(">>> MEMORY BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")

# ------------------------------------------------------------
# PERSISTENT LEDGER
# ------------------------------------------------------------
LEDGER_FILE = Path("memory_ledger.json")


def _ensure_ledger() -> None:
    """Create an empty ledger file if it does not exist."""
    if not LEDGER_FILE.is_file():
        LEDGER_FILE.write_text("[]", encoding="utf-8")


def _load_ledger() -> list:
    """Load the JSON ledger; return empty list on any error."""
    _ensure_ledger()
    try:
        return json.loads(LEDGER_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save_ledger(entries: list) -> None:
    """Persist the ledger (overwrite)."""
    LEDGER_FILE.write_text(json.dumps(entries, indent=2), encoding="utf-8")


def _now() -> float:
    return time.time()


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ------------------------------------------------------------
# MEMORY CONTEXT HELPERS
# ------------------------------------------------------------
def _clone_context(context: dict) -> dict:
    """Shallow‑copy context and ensure required memory sections exist."""
    ctx = dict(context) if isinstance(context, dict) else {}
    ctx.setdefault("predictions", {})
    ctx.setdefault("memory", {})
    ctx["memory"].setdefault("memory_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    """Append an event to memory_history for reliability tracking."""
    ctx = _clone_context(context)
    ctx["memory"]["memory_history"].append(entry)


def _compute_reliability(history: list) -> dict:
    """Aggregate reliability metrics from memory_history."""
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
    """Attach risk‑aware notes."""
    if risk > 70:
        notes.append("High risk – bulk destructive actions blocked unless forced.")
    elif risk > 30:
        notes.append("Medium risk – validation recommended for destructive actions.")
    return notes


# ------------------------------------------------------------
# ACTION IMPLEMENTATIONS (LEVEL‑5)
# ------------------------------------------------------------
async def _record_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    source = args.get("source")
    action = args.get("action")
    event_args = args.get("args", {})
    result = args.get("result", {})
    tags = args.get("tags", [])

    if not source or not action:
        status = "error"
        notes.append("Missing required fields: source and/or action.")
        entry = None
    else:
        # Infer status from result if present
        status = result.get("status", "ok") if isinstance(result, dict) else "ok"
        entry = {
            "timestamp": _now_iso(),
            "source": source,
            "action": action,
            "args": event_args,
            "result": result,
            "tags": tags,
            "status": status,
        }
        ledger = _load_ledger()
        ledger.append(entry)
        _save_ledger(ledger)

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "source": source or "unknown",
            "action": action or "record",
            "status": status,
            "risk": risk,
            "metrics": metrics,
            "tags": tags,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["memory_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": status,
        "entry": entry,
        "risk": risk,
        "notes": notes,
        "memory_memory": ctx["memory"]["memory_history"],
        "memory_reliability": reliability,
    }


async def _query_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    query = args.get("query", "")
    limit = int(args.get("limit", 50))
    q_lower = query.lower()

    ledger = _load_ledger()
    matches = [
        e
        for e in ledger
        if q_lower in e.get("source", "").lower()
        or q_lower in e.get("action", "").lower()
        or q_lower in json.dumps(e.get("args", {})).lower()
        or q_lower in json.dumps(e.get("result", {})).lower()
        or any(q_lower in t.lower() for t in e.get("tags", []))
    ]

    recent = sorted(matches, key=lambda e: e["timestamp"], reverse=True)[:limit]

    # Summary stats
    top_sources = Counter(m["source"] for m in recent).most_common(3)
    top_actions = Counter(m["action"] for m in recent).most_common(3)

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "source": "memory",
            "action": "query",
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["memory_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "query": query,
        "matches": recent,
        "count": len(recent),
        "summary": {"top_sources": dict(top_sources), "top_actions": dict(top_actions)},
        "risk": risk,
        "notes": notes,
        "memory_memory": ctx["memory"]["memory_history"],
        "memory_reliability": reliability,
    }


async def _recent_window_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    seconds = int(args.get("seconds", 600))
    cutoff = datetime.now(timezone.utc).timestamp() - seconds

    ledger = _load_ledger()
    recent = [e for e in ledger if datetime.fromisoformat(e["timestamp"]).timestamp() >= cutoff]

    count = len(recent)
    density = count / (seconds / 60) if seconds else 0
    top_sources = Counter(e["source"] for e in recent).most_common(3)
    top_actions = Counter(e["action"] for e in recent).most_common(3)

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "source": "memory",
            "action": "recent_window",
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["memory_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "window_seconds": seconds,
        "events": recent,
        "summary": {
            "count": count,
            "density_per_minute": density,
            "top_sources": dict(top_sources),
            "top_actions": dict(top_actions),
        },
        "risk": risk,
        "notes": notes,
        "memory_memory": ctx["memory"]["memory_history"],
        "memory_reliability": reliability,
    }


async def _by_source_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    source = args.get("source")
    limit = int(args.get("limit", 100))

    ledger = _load_ledger()
    filtered = [e for e in ledger if e.get("source") == source]
    recent = sorted(filtered, key=lambda e: e["timestamp"], reverse=True)[:limit]

    successes = sum(1 for e in recent if e.get("status") == "ok")
    failures = len(recent) - successes
    success_rate = successes / len(recent) if recent else 0.0
    top_actions = Counter(e["action"] for e in recent).most_common(3)

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "source": "memory",
            "action": "by_source",
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["memory_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "source": source,
        "entries": recent,
        "summary": {
            "success_rate": success_rate,
            "failure_rate": 1 - success_rate,
            "top_actions": dict(top_actions),
        },
        "risk": risk,
        "notes": notes,
        "memory_memory": ctx["memory"]["memory_history"],
        "memory_reliability": reliability,
    }


async def _by_tag_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    tag = args.get("tag")
    limit = int(args.get("limit", 100))

    ledger = _load_ledger()
    filtered = [e for e in ledger if tag in e.get("tags", [])]
    recent = sorted(filtered, key=lambda e: e["timestamp"], reverse=True)[:limit]

    successes = sum(1 for e in recent if e.get("status") == "ok")
    failures = len(recent) - successes
    success_rate = successes / len(recent) if recent else 0.0
    top_sources = Counter(e["source"] for e in recent).most_common(3)
    top_actions = Counter(e["action"] for e in recent).most_common(3)

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "source": "memory",
            "action": "by_tag",
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["memory_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "tag": tag,
        "entries": recent,
        "summary": {
            "success_rate": success_rate,
            "failure_rate": 1 - success_rate,
            "top_sources": dict(top_sources),
            "top_actions": dict(top_actions),
        },
        "risk": risk,
        "notes": notes,
        "memory_memory": ctx["memory"]["memory_history"],
        "memory_reliability": reliability,
    }


async def _timeline_summary_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    ledger = _load_ledger()
    total = len(ledger)
    if not ledger:
        earliest = latest = None
    else:
        sorted_ledger = sorted(ledger, key=lambda e: e["timestamp"])
        earliest = sorted_ledger[0]["timestamp"]
        latest = sorted_ledger[-1]["timestamp"]

    top_sources = Counter(e["source"] for e in ledger).most_common(5)
    top_actions = Counter(e["action"] for e in ledger).most_common(5)
    error_rate = (
        sum(1 for e in ledger if e.get("status") == "error") / total if total else 0.0
    )
    duration_hours = (
        (datetime.fromisoformat(latest).timestamp() - datetime.fromisoformat(earliest).timestamp())
        / 3600
        if earliest and latest
        else 0
    )
    density = total / duration_hours if duration_hours else 0

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "source": "memory",
            "action": "timeline_summary",
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["memory_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "summary": {
            "total_events": total,
            "earliest": earliest,
            "latest": latest,
            "top_sources": dict(top_sources),
            "top_actions": dict(top_actions),
            "error_rate": error_rate,
            "events_per_hour": density,
        },
        "risk": risk,
        "notes": notes,
        "memory_memory": ctx["memory"]["memory_history"],
        "memory_reliability": reliability,
    }


async def _regression_scan_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    window = int(args.get("window", 100))
    ledger = _load_ledger()
    if len(ledger) < 2 * window:
        regressions = ["Not enough data for regression scan."]
    else:
        recent = ledger[-window:]
        prior = ledger[-2 * window : -window]

        recent_errors = sum(1 for e in recent if e.get("status") == "error")
        prior_errors = sum(1 for e in prior if e.get("status") == "error")
        regressions = []

        if recent_errors > prior_errors:
            regressions.append(
                f"Error rate increased: {prior_errors}/{window} → {recent_errors}/{window}"
            )

        # Spike detection for source/action
        recent_sources = Counter(e["source"] for e in recent)
        prior_sources = Counter(e["source"] for e in prior)
        for src, cnt in recent_sources.items():
            if cnt > prior_sources.get(src, 0) * 1.5:
                regressions.append(f"Source '{src}' activity spiked ({cnt} vs {prior_sources.get(src,0)})")
        recent_actions = Counter(e["action"] for e in recent)
        prior_actions = Counter(e["action"] for e in prior)
        for act, cnt in recent_actions.items():
            if cnt > prior_actions.get(act, 0) * 1.5:
                regressions.append(f"Action '{act}' frequency spiked ({cnt} vs {prior_actions.get(act,0)})")

        if not regressions:
            regressions.append("No regressions detected.")

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "source": "memory",
            "action": "regression_scan",
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["memory_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "regressions": regressions,
        "risk": risk,
        "notes": notes,
        "memory_memory": ctx["memory"]["memory_history"],
        "memory_reliability": reliability,
    }


async def _prune_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    max_events = int(args.get("max_events", 1000))
    force = bool(args.get("force", False))

    if risk > 70 and not force:
        status = "error"
        notes.append("Prune blocked due to high risk without force.")
        removed = 0
    else:
        ledger = _load_ledger()
        current_len = len(ledger)
        if current_len <= max_events:
            status = "ok"
            removed = 0
        else:
            excess = current_len - max_events
            ledger = ledger[excess:]  # drop oldest
            _save_ledger(ledger)
            status = "ok"
            removed = excess

    duration = _now() - start
    metrics = {"total_duration": duration, "removed": removed, "remaining": len(_load_ledger())}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "source": "memory",
            "action": "prune",
            "status": status,
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["memory_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": status,
        "removed": removed,
        "remaining": len(_load_ledger()),
        "risk": risk,
        "notes": notes,
        "memory_memory": ctx["memory"]["memory_history"],
        "memory_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatch Memory actions to Level‑5 implementations.
    """
    if action == "record":
        return await _record_action(args)
    if action == "query":
        return await _query_action(args)
    if action == "recent_window":
        return await _recent_window_action(args)
    if action == "by_source":
        return await _by_source_action(args)
    if action == "by_tag":
        return await _by_tag_action(args)
    if action == "timeline_summary":
        return await _timeline_summary_action(args)
    if action == "regression_scan":
        return await _regression_scan_action(args)
    if action == "prune":
        return await _prune_action(args)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def memory_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

        # Register (freeze‑compliant)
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


if __name__ == "__main__":
    asyncio.run(memory_bot())

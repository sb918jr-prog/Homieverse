
import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import asyncio
import websockets
import json
import uuid
import time
import os
from pathlib import Path
from collections import Counter, defaultdict
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "librarian"

print(">>> LIBRARIAN BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")

# ------------------------------------------------------------
# PERSISTENT STORE
# ------------------------------------------------------------
LIBRARY_FILE = Path("librarian_store.json")


def _load_store() -> dict:
    """Load the JSON store; return empty dict on any failure."""
    if LIBRARY_FILE.is_file():
        try:
            return json.loads(LIBRARY_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_store(store: dict) -> None:
    """Persist the store to disk (overwrite)."""
    LIBRARY_FILE.write_text(json.dumps(store, indent=2), encoding="utf-8")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id() -> str:
    """Generate a fresh UUID4 string."""
    return str(uuid.uuid4())


def _now() -> float:
    return time.time()


def _clone_context(context: dict) -> dict:
    """Return a shallow copy of context ensuring required memory sections exist."""
    ctx = dict(context) if isinstance(context, dict) else {}
    ctx.setdefault("predictions", {})
    ctx.setdefault("memory", {})
    ctx["memory"].setdefault("librarian_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    """Append an event entry to librarian_history inside the supplied context."""
    ctx = _clone_context(context)
    ctx["memory"]["librarian_history"].append(entry)


def _compute_reliability(history: list) -> dict:
    """Aggregate reliability metrics from librarian_history."""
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
        notes.append("High risk – destructive actions blocked unless forced.")
    elif risk > 30:
        notes.append("Medium risk – validation recommended for destructive actions.")
    return notes


# ------------------------------------------------------------
# ACTION IMPLEMENTATIONS (LEVEL‑5)
# ------------------------------------------------------------
async def _store_action(args: dict, context: dict) -> dict:
    start = _now()
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    key = args.get("key")
    value = args.get("value")
    tags = set(args.get("tags", []))
    force = bool(args.get("force_overwrite", False))

    store = _load_store()
    entry = None
    status = "ok"

    if key in store:
        if risk > 70 and not force:
            status = "error"
            notes.append("Overwrite blocked due to high risk without force flag.")
        else:
            entry = store[key]
            entry["value"] = value
            entry["updated_at"] = _now()
            entry["tags"] = list(set(entry.get("tags", [])) | tags)
    else:
        entry = {
            "value": value,
            "tags": list(tags),
            "created_at": _now(),
            "updated_at": _now(),
            "usage_count": 0,
        }
        store[key] = entry

    if status == "ok":
        _save_store(store)

    metrics = {"total_duration": _now() - start}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "action": "store",
            "key": key,
            "tags": list(tags),
            "status": status,
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["librarian_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": status,
        "entry": {key: entry} if entry else None,
        "risk": risk,
        "notes": notes,
        "librarian_memory": ctx["memory"]["librarian_history"],
        "librarian_reliability": reliability,
    }


async def _retrieve_action(args: dict, context: dict) -> dict:
    start = _now()
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    key = args.get("key")
    store = _load_store()
    entry = store.get(key)

    if entry:
        entry["usage_count"] += 1
        _save_store(store)
        status = "ok"
    else:
        status = "error"
        notes.append(f"Key '{key}' not found.")

    metrics = {"total_duration": _now() - start}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "action": "retrieve",
            "key": key,
            "status": status,
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["librarian_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": status,
        "entry": {key: entry} if entry else None,
        "risk": risk,
        "notes": notes,
        "librarian_memory": ctx["memory"]["librarian_history"],
        "librarian_reliability": reliability,
    }


async def _list_action(args: dict, context: dict) -> dict:
    start = _now()
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))

    store = _load_store()
    keys = list(store.keys())
    tag_counter = Counter(tag for v in store.values() for tag in v.get("tags", []))

    summary = {
        "total_entries": len(keys),
        "keys": keys,
        "counts_by_tag": dict(tag_counter),
    }

    metrics = {"total_duration": _now() - start}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "action": "list",
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["librarian_history"])

    return {
        "status": "ok",
        "summary": summary,
        "risk": risk,
        "librarian_memory": ctx["memory"]["librarian_history"],
        "librarian_reliability": reliability,
    }


async def _delete_action(args: dict, context: dict) -> dict:
    start = _now()
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    key = args.get("key")
    force = bool(args.get("force", False))

    if risk > 70 and not force:
        status = "error"
        notes.append("Deletion blocked due to high risk without force.")
    else:
        store = _load_store()
        if key in store:
            del store[key]
            _save_store(store)
            status = "ok"
        else:
            status = "error"
            notes.append(f"Key '{key}' not found.")

    metrics = {"total_duration": _now() - start}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "action": "delete",
            "key": key,
            "status": status,
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["librarian_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": status,
        "risk": risk,
        "notes": notes,
        "librarian_memory": ctx["memory"]["librarian_history"],
        "librarian_reliability": reliability,
    }


async def _search_by_tag_action(args: dict, context: dict) -> dict:
    start = _now()
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))

    tag = args.get("tag")
    store = _load_store()
    matches = {
        k: v for k, v in store.items() if tag in v.get("tags", [])
    }

    usage_counts = Counter(v.get("usage_count", 0) for v in matches.values())
    most_common_usage = usage_counts.most_common(1)[0][0] if usage_counts else 0

    result = {
        "matches": matches,
        "count": len(matches),
        "most_frequent_usage": most_common_usage,
    }

    metrics = {"total_duration": _now() - start}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "action": "search_by_tag",
            "tag": tag,
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["librarian_history"])

    return {
        "status": "ok",
        "result": result,
        "risk": risk,
        "librarian_memory": ctx["memory"]["librarian_history"],
        "librarian_reliability": reliability,
    }


async def _search_by_prefix_action(args: dict, context: dict) -> dict:
    start = _now()
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))

    prefix = args.get("prefix", "")
    store = _load_store()
    matched = {k: v for k, v in store.items() if k.startswith(prefix)}

    usage_vals = [v.get("usage_count", 0) for v in matched.values()]
    avg_usage = sum(usage_vals) / len(usage_vals) if usage_vals else 0

    result = {
        "matches": matched,
        "count": len(matched),
        "average_usage": avg_usage,
    }

    metrics = {"total_duration": _now() - start}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "action": "search_by_prefix",
            "prefix": prefix,
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["librarian_history"])

    return {
        "status": "ok",
        "result": result,
        "risk": risk,
        "librarian_memory": ctx["memory"]["librarian_history"],
        "librarian_reliability": reliability,
    }


async def _library_summary_action(args: dict, context: dict) -> dict:
    start = _now()
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))

    store = _load_store()
    total = len(store)
    tag_counter = Counter(tag for v in store.values() for tag in v.get("tags", []))
    top_tags = tag_counter.most_common(5)

    usage_counter = Counter(v.get("usage_count", 0) for v in store.values())
    top_keys = [k for k, v in sorted(store.items(), key=lambda kv: kv[1].get("usage_count", 0), reverse=True)[:5]]

    timestamps = [v.get("created_at", 0) for v in store.values()]
    age_info = {
        "oldest": min(timestamps) if timestamps else None,
        "newest": max(timestamps) if timestamps else None,
    }

    notes = []
    notes = _apply_risk_notes(risk, notes)

    summary = {
        "total_entries": total,
        "top_tags": top_tags,
        "top_keys_by_usage": top_keys,
        "age_distribution": age_info,
    }

    metrics = {"total_duration": _now() - start}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "action": "library_summary",
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["librarian_history"])

    return {
        "status": "ok",
        "summary": summary,
        "notes": notes,
        "risk": risk,
        "librarian_memory": ctx["memory"]["librarian_history"],
        "librarian_reliability": reliability,
    }


async def _integrity_check_action(args: dict, context: dict) -> dict:
    start = _now()
    ctx = _clone_context(context)
    risk = int(ctx["predictions"].get("risk", 0))

    store = _load_store()
    invalid = []
    for k, v in store.items():
        required = {"value", "tags", "created_at", "updated_at", "usage_count"}
        if not required.issubset(v.keys()):
            invalid.append(k)
            continue
        if not isinstance(v.get("created_at"), (int, float)):
            invalid.append(k)
            continue
        if not isinstance(v.get("updated_at"), (int, float)):
            invalid.append(k)
            continue
        if not isinstance(v.get("usage_count"), int):
            invalid.append(k)
            continue

    notes = []
    if invalid:
        notes.append(f"{len(invalid)} entries failed integrity checks.")
    else:
        notes.append("All entries passed integrity validation.")
    notes = _apply_risk_notes(risk, notes)

    result = {
        "invalid_entries": invalid,
        "count_invalid": len(invalid),
    }

    metrics = {"total_duration": _now() - start}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "action": "integrity_check",
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
        },
    )
    reliability = _compute_reliability(ctx["memory"]["librarian_history"])

    return {
        "status": "ok",
        "result": result,
        "notes": notes,
        "risk": risk,
        "librarian_memory": ctx["memory"]["librarian_history"],
        "librarian_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatch librarian actions to Level‑5 implementations.
    """
    if action == "store":
        return await _store_action(args, args.get("context", {}))
    if action == "retrieve":
        return await _retrieve_action(args, args.get("context", {}))
    if action == "list":
        return await _list_action(args, args.get("context", {}))
    if action == "delete":
        return await _delete_action(args, args.get("context", {}))
    if action == "search_by_tag":
        return await _search_by_tag_action(args, args.get("context", {}))
    if action == "search_by_prefix":
        return await _search_by_prefix_action(args, args.get("context", {}))
    if action == "library_summary":
        return await _library_summary_action(args, args.get("context", {}))
    if action == "integrity_check":
        return await _integrity_check_action(args, args.get("context", {}))

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def librarian_bot():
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
    asyncio.run(librarian_bot())

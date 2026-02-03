import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import asyncio
import websockets
import json
import uuid
import time
from collections import Counter, defaultdict
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "negotiator"

print(">>> NEGOTIATOR BOT LOADED (Universal, Freeze‑Compliant, Logged) <<<")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id() -> str:
    """Generate a fresh UUID4 string."""
    return str(uuid.uuid4())


def _now() -> float:
    return time.time()


def _clone_context(context: dict) -> dict:
    """Return a shallow copy of context ensuring required memory sections."""
    ctx = dict(context) if isinstance(context, dict) else {}
    ctx.setdefault("predictions", {})
    ctx.setdefault("memory", {})
    ctx["memory"].setdefault("negotiator_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    """Append an event to negotiator_history for reliability tracking."""
    ctx = _clone_context(context)
    ctx["memory"]["negotiator_history"].append(entry)


def _compute_reliability(history: list) -> dict:
    """Aggregate reliability metrics from negotiator_history."""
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
        notes.append("High risk – conservative negotiation, prefer safest proposal.")
    elif risk > 30:
        notes.append("Medium risk – validation recommended, need stronger consensus.")
    return notes


# ------------------------------------------------------------
# PARSING & POSITION EXTRACTION
# ------------------------------------------------------------
def _parse_inputs(inputs) -> list:
    parsed = []
    for item in inputs:
        if isinstance(item, str):
            try:
                parsed.append(json.loads(item))
            except Exception:
                parsed.append({"raw": item})
        else:
            parsed.append(item)
    return parsed


def _extract_positions(parsed_inputs) -> list:
    positions = []
    for entry in parsed_inputs:
        meta = entry.get("meta", {})
        bot = meta.get("bot", "unknown")
        positions.append(
            {
                "bot": bot,
                "score": entry.get("score"),
                "risks": entry.get("risks") or entry.get("structure_issues") or [],
                "proposal": entry.get(
                    "output",
                    entry.get("implementation_plan", entry.get("deployment_manifest", None)),
                ),
                "raw": entry,
            }
        )
    return positions


# ------------------------------------------------------------
# CONFLICT DETECTION
# ------------------------------------------------------------
def _detect_conflicts(positions) -> list:
    conflicts = []
    # Low‑score conflict
    low_score = [p for p in positions if p["score"] is not None and p["score"] < 50]
    if low_score:
        conflicts.append(
            f"Low quality: {[p['bot'] for p in low_score]} (score < 50)"
        )
    # Risk list conflict
    risk_conflict = [p for p in positions if p["risks"]]
    if risk_conflict:
        for p in risk_conflict:
            conflicts.append(f"{p['bot']} reports risks: {p['risks']}")
    # Contradictory proposals (simple string compare)
    proposals = [p["proposal"] for p in positions if p["proposal"] is not None]
    if len(set(map(str, proposals))) > 1:
        conflicts.append("Contradictory proposals detected among bots.")
    if not conflicts:
        conflicts.append("No explicit conflicts detected.")
    return conflicts


# ------------------------------------------------------------
# WEIGHTED PROPOSAL SCORING
# ------------------------------------------------------------
def _bot_reliability(context: dict) -> dict:
    """Extract reliability metrics for each bot from the provided context memory."""
    # Expect context["memory"]["bot_reliability"] mapping bot→reliability dict
    bot_rel = context.get("memory", {}).get("bot_reliability", {})
    return {bot: data.get("success_rate", 0.5) for bot, data in bot_rel.items()}


def _historical_success_rate(context: dict) -> float:
    """Average historical negotiation success rate (from negotiator_history)."""
    history = context.get("memory", {}).get("negotiator_history", [])
    if not history:
        return 0.5
    successes = sum(1 for e in history if e.get("status") == "ok")
    return successes / len(history)


def _weight_position(pos: dict, risk: int, bot_rel: dict, hist_success: float) -> float:
    """Compute a weighted score for a position."""
    base = pos.get("score") or 0
    # penalty for risks
    risk_penalty = len(pos.get("risks", [])) * 5
    # bot reliability factor (0‑1)
    rel_factor = bot_rel.get(pos["bot"], 0.5)
    # historical negotiation success as a modifier
    hist_factor = hist_success
    weighted = (base - risk_penalty) * rel_factor * hist_factor
    return weighted


# ------------------------------------------------------------
# RESOLUTION STRATEGY
# ------------------------------------------------------------
def _propose_resolution(positions, conflicts, risk, context):
    bot_rel = _bot_reliability(context)
    hist_success = _historical_success_rate(context)

    # Compute weighted scores
    weighted = [
        (pos, _weight_position(pos, risk, bot_rel, hist_success)) for pos in positions
    ]
    # Sort descending by weighted score
    weighted.sort(key=lambda x: x[1], reverse=True)

    best = weighted[0][0] if weighted else None
    resolution = {
        "strategy": "",
        "selected_bot": None,
        "merged_elements": [],
        "requires_escalation": False,
        "transcript": [],
    }

    # Choose strategy based on risk
    if risk > 70:
        # Conservative – pick safest (lowest risk count)
        safest = min(
            positions,
            key=lambda p: len(p.get("risks", [])) if p.get("risks") else 0,
        )
        resolution["strategy"] = "risk_minimization"
        resolution["selected_bot"] = safest["bot"]
    elif risk > 30:
        # Validation required – aim for consensus
        resolution["strategy"] = "consensus"
        # Use top weighted as provisional
        resolution["selected_bot"] = best["bot"] if best else None
        # If many conflicts, flag escalation
        if any("contradictory" in c.lower() for c in conflicts):
            resolution["requires_escalation"] = True
    else:
        # Normal – choose highest weighted quality
        resolution["strategy"] = "select_highest_quality"
        resolution["selected_bot"] = best["bot"] if best else None

    # Merged elements fallback
    if not resolution["selected_bot"]:
        resolution["strategy"] = "merge"
        resolution["merged_elements"] = [p["proposal"] for p in positions if p["proposal"]]

    # Simple transcript generation
    for idx, (pos, score) in enumerate(weighted, 1):
        resolution["transcript"].append(
            f"Step {idx}: Bot {pos['bot']} weighted score {score:.2f}"
        )
    if conflict_notes := [c for c in conflicts if "escalation" in c.lower()]:
        resolution["requires_escalation"] = True

    return resolution


# ------------------------------------------------------------
# ACTION: NEGOTIATE
# ------------------------------------------------------------
async def _negotiate_action(args: dict) -> dict:
    start = _now()
    inputs = args.get("inputs", [])
    context = args.get("context", {})

    # Parsing and extraction
    parsed = _parse_inputs(inputs)
    positions = _extract_positions(parsed)
    conflicts = _detect_conflicts(positions)

    risk = int(_clone_context(context)["predictions"].get("risk", 0))
    resolution = _propose_resolution(positions, conflicts, risk, context)

    # Record history event
    metrics = {"total_duration": _now() - start}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
            "positions": positions,
            "conflicts": conflicts,
            "resolution": resolution,
        },
    )
    reliability = _compute_reliability(
        _clone_context(context)["memory"]["negotiator_history"]
    )
    notes = _apply_risk_notes(risk, [])

    return {
        "status": "ok",
        "positions": positions,
        "conflicts": conflicts,
        "resolution": resolution,
        "handoff": {
            "recommended_next_bot": (
                "evaluator" if resolution["requires_escalation"] else "orchestrator"
            )
        },
        "risk": risk,
        "notes": notes,
        "negotiator_memory": _clone_context(context)["memory"]["negotiator_history"],
        "negotiator_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION: ANALYZE_CONFLICTS
# ------------------------------------------------------------
async def _analyze_conflicts_action(args: dict) -> dict:
    start = _now()
    inputs = args.get("inputs", [])
    context = args.get("context", {})

    parsed = _parse_inputs(inputs)
    positions = _extract_positions(parsed)
    # Detailed classification
    quality_conflicts = [
        p["bot"]
        for p in positions
        if p["score"] is not None and p["score"] < 50
    ]
    risk_conflicts = [
        p["bot"] for p in positions if p["risks"]
    ]
    structural_conflicts = []  # placeholder for deeper analysis
    semantic_conflicts = []    # placeholder for deeper analysis

    recommendations = []
    if quality_conflicts:
        recommendations.append(
            "Improve low‑score proposals or request revisions from affected bots."
        )
    if risk_conflicts:
        recommendations.append(
            "Address reported risks before proceeding."
        )
    if not recommendations:
        recommendations.append("No major conflicts detected.")

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "risk": int(_clone_context(context)["predictions"].get("risk", 0)),
            "metrics": metrics,
            "analysis_type": "conflict_analysis",
        },
    )
    reliability = _compute_reliability(
        _clone_context(context)["memory"]["negotiator_history"]
    )
    notes = _apply_risk_notes(int(_clone_context(context)["predictions"].get("risk", 0)), [])

    return {
        "status": "ok",
        "conflict_breakdown": {
            "quality_conflicts": quality_conflicts,
            "risk_conflicts": risk_conflicts,
            "structural_conflicts": structural_conflicts,
            "semantic_conflicts": semantic_conflicts,
        },
        "recommendations": recommendations,
        "risk": int(_clone_context(context)["predictions"].get("risk", 0)),
        "notes": notes,
        "negotiator_memory": _clone_context(context)["memory"]["negotiator_history"],
        "negotiator_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION: CONSENSUS_CHECK
# ------------------------------------------------------------
async def _consensus_check_action(args: dict) -> dict:
    start = _now()
    inputs = args.get("inputs", [])
    context = args.get("context", {})

    parsed = _parse_inputs(inputs)
    positions = _extract_positions(parsed)

    # Compute consensus score (0‑1) based on overlap of proposals
    proposals = [p["proposal"] for p in positions if p["proposal"]]
    if not proposals:
        consensus_score = 0.0
        outliers = []
    else:
        # Simple Jaccard-like similarity across stringified proposals
        strings = [json.dumps(p, sort_keys=True) for p in proposals]
        total_pairs = len(strings) * (len(strings) - 1) / 2
        matches = 0
        for i in range(len(strings)):
            for j in range(i + 1, len(strings)):
                if strings[i] == strings[j]:
                    matches += 1
        consensus_score = matches / total_pairs if total_pairs else 1.0

        # Identify outliers (bots whose proposal differs)
        common = strings[0]
        outliers = [
            p["bot"]
            for p, s in zip(positions, strings)
            if s != common
        ]

    recommendations = []
    if consensus_score < 0.5:
        recommendations.append(
            "Low consensus – consider iterative negotiation or escalation."
        )
    else:
        recommendations.append("Consensus acceptable.")

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "risk": int(_clone_context(context)["predictions"].get("risk", 0)),
            "metrics": metrics,
            "analysis_type": "consensus",
        },
    )
    reliability = _compute_reliability(
        _clone_context(context)["memory"]["negotiator_history"]
    )
    notes = _apply_risk_notes(int(_clone_context(context)["predictions"].get("risk", 0)), [])

    return {
        "status": "ok",
        "consensus_score": consensus_score,
        "outliers": outliers,
        "recommendations": recommendations,
        "risk": int(_clone_context(context)["predictions"].get("risk", 0)),
        "notes": notes,
        "negotiator_memory": _clone_context(context)["memory"]["negotiator_history"],
        "negotiator_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION: NEGOTIATION_SUMMARY
# ------------------------------------------------------------
async def _negotiation_summary_action(args: dict) -> dict:
    start = _now()
    context = args.get("context", {})

    history = _clone_context(context)["memory"]["negotiator_history"]
    total = len(history)

    # Top conflict types
    conflict_counter = Counter()
    strategy_counter = Counter()
    escalation_count = 0

    for ev in history:
        for c in ev.get("conflicts", []):
            conflict_counter[c] += 1
        strat = ev.get("resolution", {}).get("strategy")
        if strat:
            strategy_counter[strat] += 1
        if ev.get("resolution", {}).get("requires_escalation"):
            escalation_count += 1

    top_conflicts = conflict_counter.most_common(3)
    top_strategies = strategy_counter.most_common(3)

    # Reliability of bots (from external context if available)
    bot_rel = context.get("memory", {}).get("bot_reliability", {})

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        context,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "risk": int(_clone_context(context)["predictions"].get("risk", 0)),
            "metrics": metrics,
            "analysis_type": "summary",
        },
    )
    reliability = _compute_reliability(_clone_context(context)["memory"]["negotiator_history"])
    notes = _apply_risk_notes(int(_clone_context(context)["predictions"].get("risk", 0)), [])

    return {
        "status": "ok",
        "summary": {
            "total_negotiations": total,
            "top_conflict_types": dict(top_conflicts),
            "top_strategies": dict(top_strategies),
            "escalation_frequency": escalation_count / total if total else 0.0,
            "bot_reliability": bot_rel,
        },
        "risk": int(_clone_context(context)["predictions"].get("risk", 0)),
        "notes": notes,
        "negotiator_memory": _clone_context(context)["memory"]["negotiator_history"],
        "negotiator_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatch negotiator actions to Level‑5 implementations.
    """
    if action == "negotiate":
        return await _negotiate_action(args)
    if action == "analyze_conflicts":
        return await _analyze_conflicts_action(args)
    if action == "consensus_check":
        return await _consensus_check_action(args)
    if action == "negotiation_summary":
        return await _negotiation_summary_action(args)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def negotiator_bot():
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
    asyncio.run(negotiator_bot())

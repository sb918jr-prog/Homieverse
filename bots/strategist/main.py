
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
BOT_NAME = "strategist"

print(">>> STRATEGIST BOT LOADED (Universal, Freeze‑Compliant, Logged, Level‑5) <<<")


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
    ctx["memory"].setdefault("strategist_history", [])
    return ctx


def _record_history(context: dict, entry: dict) -> None:
    ctx = _clone_context(context)
    ctx["memory"]["strategist_history"].append(entry)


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
        notes.append("High risk – prefer conservative, stabilization‑first strategies.")
    elif risk > 30:
        notes.append("Medium risk – strategies should include validation and rollback paths.")
    return notes


# ------------------------------------------------------------
# CORE STRATEGY ENGINE (ORIGINAL LOGIC, REFACTORED)
# ------------------------------------------------------------
def build_phase(name, objective, steps):
    return {
        "name": name,
        "objective": objective,
        "steps": steps,
    }


def _generate_system_roadmap(goal: str):
    g = goal.lower()
    phases = []

    # Stability / Cleanup
    if any(k in g for k in ["stability", "clean", "refactor", "fix"]):
        phases.append(build_phase(
            "Stabilization",
            "Reduce system volatility and ensure a clean baseline.",
            [
                "Scan workspace for structural inconsistencies.",
                "Identify unstable modules or outdated components.",
                "Recommend cleanup or refactor operations.",
            ],
        ))

    # Autonomy / Self-Healing
    if any(k in g for k in ["autonomy", "self-heal", "self heal", "selfheal"]):
        phases.append(build_phase(
            "Autonomy Expansion",
            "Increase system independence and reduce manual intervention.",
            [
                "Identify repetitive tasks suitable for automation.",
                "Recommend new autonomy routines.",
                "Propose monitoring hooks for early anomaly detection.",
            ],
        ))

    # Visibility / Observability
    if any(k in g for k in ["visibility", "observability", "monitor"]):
        phases.append(build_phase(
            "Visibility Upgrade",
            "Improve system insight, logging, and monitoring.",
            [
                "Map current logging coverage.",
                "Identify blind spots in system state.",
                "Recommend new metrics or dashboards.",
            ],
        ))

    # Evolution / Growth
    if any(k in g for k in ["evolve", "evolution", "next phase", "future", "improve the whole"]):
        phases.append(build_phase(
            "Evolution Roadmap",
            "Define long-horizon improvements and system growth.",
            [
                "Identify major system bottlenecks.",
                "Propose next-phase architecture upgrades.",
                "Outline multi-week evolution milestones.",
            ],
        ))

    # Default
    if not phases:
        phases = [
            build_phase(
                "Clarify Goal",
                "Understand the intent and constraints behind the goal.",
                [
                    "Break the goal into subcomponents.",
                    "Identify dependencies and constraints.",
                    "Define success criteria.",
                ],
            ),
            build_phase(
                "Propose Strategy",
                "Offer a structured roadmap for execution.",
                [
                    "Propose 1–2 strategic approaches.",
                    "Highlight risks and tradeoffs.",
                    "Recommend next steps for Planner and Commander.",
                ],
            ),
        ]

    roadmap = {
        "goal": goal,
        "roadmap_version": "v2",
        "phases": phases,
        "assumptions": [
            "Planner will convert roadmap into executable steps.",
            "Commander will orchestrate execution with Forecaster and Synthesizer.",
        ],
        "notes": "Strategist provides direction; Planner provides execution steps.",
    }

    return roadmap


# ------------------------------------------------------------
# RISK‑AWARE STRATEGY ADJUSTMENTS
# ------------------------------------------------------------
def _adjust_roadmap_for_risk(roadmap: dict, risk: int) -> dict:
    phases = roadmap.get("phases", [])

    if risk > 70:
        # Ensure Stabilization is first and present
        names = [p["name"] for p in phases]
        if "Stabilization" not in names:
            phases.insert(0, build_phase(
                "Stabilization",
                "Reduce system volatility and ensure a clean baseline.",
                [
                    "Scan workspace for structural inconsistencies.",
                    "Identify unstable modules or outdated components.",
                    "Recommend cleanup or refactor operations.",
                ],
            ))
        roadmap["phases"] = phases
        roadmap.setdefault("risk_posture", "conservative")
    elif risk > 30:
        roadmap.setdefault("risk_posture", "balanced")
    else:
        roadmap.setdefault("risk_posture", "normal")

    return roadmap


# ------------------------------------------------------------
# ACTION: SYSTEM_ROADMAP (LEVEL‑5)
# ------------------------------------------------------------
async def _system_roadmap_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    goal = args.get("goal", "(no goal provided)")
    roadmap = _generate_system_roadmap(goal)
    roadmap = _adjust_roadmap_for_risk(roadmap, risk)

    duration = _now() - start
    metrics = {"total_duration": duration}
    entry = {
        "event_id": new_id(),
        "timestamp": _now(),
        "status": "ok",
        "risk": risk,
        "metrics": metrics,
        "goal": goal,
        "roadmap_version": roadmap.get("roadmap_version"),
        "risk_posture": roadmap.get("risk_posture"),
    }
    _record_history(ctx, entry)

    reliability = _compute_reliability(ctx["memory"]["strategist_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "goal": goal,
        "roadmap": roadmap,
        "risk": risk,
        "notes": notes,
        "strategist_memory": ctx["memory"]["strategist_history"],
        "strategist_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION: STRATEGY_SUMMARY
# ------------------------------------------------------------
async def _strategy_summary_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    history = ctx["memory"]["strategist_history"]
    total = len(history)

    if total == 0:
        summary = {
            "total_strategies": 0,
            "risk_posture_distribution": {},
            "recent_goals": [],
        }
    else:
        postures = Counter(e.get("risk_posture", "unknown") for e in history)
        recent_goals = [e.get("goal") for e in history[-10:] if e.get("goal")]

        summary = {
            "total_strategies": total,
            "risk_posture_distribution": dict(postures),
            "recent_goals": recent_goals,
        }

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
            "analysis_type": "strategy_summary",
        },
    )

    reliability = _compute_reliability(ctx["memory"]["strategist_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "summary": summary,
        "risk": risk,
        "notes": notes,
        "strategist_memory": ctx["memory"]["strategist_history"],
        "strategist_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION: REGRESSION_SCAN
# ------------------------------------------------------------
async def _regression_scan_action(args: dict) -> dict:
    start = _now()
    ctx = _clone_context(args.get("context", {}))
    risk = int(ctx["predictions"].get("risk", 0))
    notes = []

    window = int(args.get("window", 20))
    history = ctx["memory"]["strategist_history"]

    if len(history) < 2 * window:
        regressions = ["Not enough data for regression scan."]
    else:
        recent = history[-window:]
        prior = history[-2 * window : -window]

        def posture_counts(events):
            return Counter(e.get("risk_posture", "unknown") for e in events)

        recent_postures = posture_counts(recent)
        prior_postures = posture_counts(prior)

        regressions = []
        # Example: spike in conservative posture
        recent_cons = recent_postures.get("conservative", 0)
        prior_cons = prior_postures.get("conservative", 0)
        if recent_cons > prior_cons * 1.5:
            regressions.append(
                f"Conservative strategies increased: {prior_cons}/{window} → {recent_cons}/{window}"
            )

        if not regressions:
            regressions.append("No strategic regressions detected.")

    duration = _now() - start
    metrics = {"total_duration": duration}
    _record_history(
        ctx,
        {
            "event_id": new_id(),
            "timestamp": _now(),
            "status": "ok",
            "risk": risk,
            "metrics": metrics,
            "analysis_type": "regression_scan",
        },
    )

    reliability = _compute_reliability(ctx["memory"]["strategist_history"])
    notes = _apply_risk_notes(risk, notes)

    return {
        "status": "ok",
        "regressions": regressions,
        "risk": risk,
        "notes": notes,
        "strategist_memory": ctx["memory"]["strategist_history"],
        "strategist_reliability": reliability,
    }


# ------------------------------------------------------------
# ACTION DISPATCHER
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    """
    Dispatch strategist actions to Level‑5 implementations.
    """
    if action == "system_roadmap":
        return await _system_roadmap_action(args)
    if action == "strategy_summary":
        return await _strategy_summary_action(args)
    if action == "regression_scan":
        return await _regression_scan_action(args)

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (UNIVERSAL, LOGGED, FREEZE‑COMPLIANT)
# ------------------------------------------------------------
async def strategist_bot():
    print(f"[{BOT_NAME}] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print(f"[{BOT_NAME}] Connected.")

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
    asyncio.run(strategist_bot())

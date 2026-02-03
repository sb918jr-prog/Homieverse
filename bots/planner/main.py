
import sys
sys.path.insert(0, r"F:\HomieverseAI\JarvisProject")

import os
import asyncio
import websockets
import json
import uuid
import re
from core.protocol import validate_message, PROTOCOL_VERSION

URI = "ws://localhost:8000"
BOT_NAME = "planner"

print(">>> PLANNER BOT LOADED (Freeze‑Compliant, Logged, Corrected) <<<")


# ------------------------------------------------------------
# UTILITIES
# ------------------------------------------------------------
def new_id() -> str:
    return str(uuid.uuid4())


def build_step(
    bot,
    action,
    args=None,
    description="",
    critical=True,
    step_id=None,
    depends_on=None,
    requires_context=False,
):
    step = {
        "bot": bot,
        "action": action,
        "args": args or {},
        "description": description,
        "critical": critical,
    }
    if step_id is not None:
        step["step_id"] = step_id
    if depends_on:
        step["depends_on"] = depends_on
    if requires_context:
        step["requires_context"] = True
    return step


# ------------------------------------------------------------
# CONTEXT HELPERS
# ------------------------------------------------------------
def _get_predicted_risk(context: dict) -> int:
    if not isinstance(context, dict):
        return 0
    return int(context.get("predictions", {}).get("risk", 0))


def _adjust_plan_for_risk(plan: list, risk: int):
    if risk > 70:
        for step in plan:
            step["critical"] = True
        verification = build_step(
            "architect",
            "generate_blueprint",
            {"name": "verification"},
            "Verify blueprint integrity",
            critical=True,
        )
        plan.append(verification)
    return plan


# ------------------------------------------------------------
# KEYWORD MAP
# ------------------------------------------------------------
_KEYWORD_MAP = {
    "scan workspace": ("architect", "scan_workspace", "Scan workspace structure"),
    "scan the workspace": ("architect", "scan_workspace", "Scan workspace structure"),

    "generate blueprint": ("architect", "generate_blueprint", "Generate project blueprint"),
    "blueprint": ("architect", "generate_blueprint", "Generate project blueprint"),

    "health summary": ("synthesizer", "health_summary", "Generate system health summary"),
    "system health": ("synthesizer", "health_summary", "Generate system health summary"),
    "health report": ("synthesizer", "health_summary", "Generate system health summary"),
    "status": ("synthesizer", "health_summary", "Generate system health summary"),

    "system overview": ("synthesizer", "synthesize", "Generate system overview"),
    "overview": ("synthesizer", "synthesize", "Generate system overview"),

    "cleanup": ("autonomy", "cleanup", "Cleanup workspace"),
    "optimize": ("autonomy", "optimize_workspace", "Optimize workspace structure"),
    "rebuild": ("autonomy", "rebuild_project", "Rebuild project structure"),
}


# ------------------------------------------------------------
# KEYWORD + PARAMETER EXTRACTION
# ------------------------------------------------------------
def _extract_keywords(goal_lower: str):
    separators = [",", " and ", " then ", ";"]
    for sep in separators:
        goal_lower = goal_lower.replace(sep, "|")
    parts = [p.strip() for p in goal_lower.split("|") if p.strip()]
    found = []
    for part in parts:
        for kw in _KEYWORD_MAP:
            if kw in part:
                found.append(kw)
                break
    return found


def _extract_parameters(goal: str) -> dict:
    params = {}

    depth_match = re.search(r"depth\s*[:=]\s*(\d+)", goal, re.IGNORECASE)
    if not depth_match:
        depth_match = re.search(r"depth\s+(\d+)", goal, re.IGNORECASE)
    if depth_match:
        params["depth"] = int(depth_match.group(1))

    name_match = re.search(r"name\s*[:=]\s*([a-zA-Z0-9_]+)", goal, re.IGNORECASE)
    if not name_match:
        name_match = re.search(r"named\s+([a-zA-Z0-9_]+)", goal, re.IGNORECASE)
    if name_match:
        params["name"] = name_match.group(1)

    target_match = re.search(r"target\s*[:=]\s*([a-zA-Z0-9_]+)", goal, re.IGNORECASE)
    if target_match:
        params["target"] = target_match.group(1)

    return params


# ------------------------------------------------------------
# PLAN GENERATOR
# ------------------------------------------------------------
def generate_plan(goal: str, context: dict = None):
    g = goal.lower()
    params = _extract_parameters(g)
    keywords = _extract_keywords(g)

    plan = []
    notes = []
    step_counter = 0

    def add_step(
        bot,
        action,
        description,
        args=None,
        critical=True,
        requires_context=False,
        depends_on=None,
    ):
        nonlocal step_counter
        step_id = f"step_{step_counter}"
        step_counter += 1

        step = build_step(
            bot,
            action,
            args,
            description,
            critical,
            step_id=step_id,
            depends_on=depends_on,
            requires_context=requires_context,
        )

        plan.append(step)
        return step_id

    # Insert scan if needed
    scan_step_id = None
    if any(kw in ["blueprint", "cleanup", "optimize", "rebuild"] for kw in keywords):
        recent_scan = context.get("memory", {}).get("recent_scan") if isinstance(context, dict) else None
        if recent_scan:
            notes.append("Skipping scan; recent scan detected.")
            scan_step_id = recent_scan
        else:
            scan_step_id = add_step(
                "architect",
                "scan_workspace",
                "Initial workspace scan",
                {"depth": params.get("depth", 3)},
                critical=True,
            )
            notes.append("Inserted mandatory workspace scan.")

    previous_step_id = None

    for kw in keywords:
        bot, action, description = _KEYWORD_MAP[kw]
        args = {}
        critical = True
        requires_context = False
        deps = []

        if action == "scan_workspace":
            args = {"depth": params.get("depth", 3)}
            critical = False

        elif action == "generate_blueprint":
            args = {"name": params.get("name", "project")}
            requires_context = True

        elif action in ["cleanup", "optimize_workspace", "rebuild_project"]:
            args = {}
            requires_context = True

        elif action in ["synthesize", "health_summary"]:
            args = {}
            critical = False

        if requires_context and scan_step_id:
            deps.append(scan_step_id)

        if previous_step_id and not deps:
            deps.append(previous_step_id)

        step_id = add_step(
            bot,
            action,
            description,
            args,
            critical,
            requires_context,
            depends_on=deps if deps else None,
        )

        notes.append(f"Added {action} step.")
        previous_step_id = step_id

    # If no keywords → safe minimal plan
    if not plan:
        scan_step_id = add_step(
            "architect",
            "scan_workspace",
            "Scan workspace",
            {"depth": params.get("depth", 3)},
            critical=True,
        )
        add_step(
            "synthesizer",
            "synthesize",
            "Generate system overview",
            {},
            critical=False,
            depends_on=[scan_step_id],
        )
        notes.append("Goal vague – generated safe minimal plan.")

    # Risk adjustments
    risk = _get_predicted_risk(context or {})
    plan = _adjust_plan_for_risk(plan, risk)

    notes_str = " ".join(notes) if notes else "Plan generated."
    return plan, notes_str


# ------------------------------------------------------------
# ACTION HANDLER (CORRECTED SCHEMA)
# ------------------------------------------------------------
async def perform_action(action: str, args: dict) -> dict:
    if action == "plan_goal":
        goal = args.get("goal", "(no goal provided)")
        context = args.get("context", {})

        plan, notes = generate_plan(goal, context)

        # HUD + Commander schema
        return {
            "status": "ok",
            "result": {
                "status": "ok",
                "goal": goal,
                "plan": plan,
                "notes": notes,
            },
        }

    return {"status": "error", "error": f"Unknown action '{action}'"}


# ------------------------------------------------------------
# MAIN LOOP (NO DOUBLE WRAP)
# ------------------------------------------------------------
async def planner_bot():
    print("[planner] Connecting to server…")
    async with websockets.connect(URI) as ws:
        print("[planner] Connected.")

        await ws.send(json.dumps({
            "type": "register",
            "role": BOT_NAME,
            "protocol_version": PROTOCOL_VERSION,
        }))

        while True:
            raw = await ws.recv()

            try:
                msg = json.loads(raw)
                print("\n================ RAW → PLANNER ==================")
                print(json.dumps(msg, indent=4))
                print("=================================================\n")
            except Exception:
                continue

            if msg.get("type") != "task":
                continue

            target = msg.get("agent") or msg.get("role")
            if target != BOT_NAME:
                continue

            if not validate_message(msg):
                print("[planner] Invalid message rejected:", msg)
                continue

            task_id = msg["task_id"]
            action = msg["action"]
            args = msg.get("args", {})

            try:
                result = await perform_action(action, args)
                status = "success" if result.get("status") == "ok" else "failed"
            except Exception as e:
                status = "failed"
                result = {"status": "error", "error": str(e)}

            # 🔑 No extra nesting: expose inner result directly to HUD/Commander
            response = {
                "type": "response",
                "bot_name": BOT_NAME,
                "status": status,
                "result": result.get("result", result),
                "task_id": task_id,
                "protocol_version": PROTOCOL_VERSION,
            }

            print("\n================ PLANNER → COMMANDER =============")
            print(json.dumps(response, indent=4))
            print("=================================================\n")

            await ws.send(json.dumps(response))


if __name__ == "__main__":
    asyncio.run(planner_bot())

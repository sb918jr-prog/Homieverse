import json
import time
from pathlib import Path
from statistics import mean
from core.logger import log_event, log_error
from core.knowledge_sync import publish_insight

BOT_NAME = "reflection"


def load_task(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        log_error(BOT_NAME, f"task_load_failed: {e}", {"file": str(path)})
        return None


def save_result(task_id: str, result: dict, done_dir: Path):
    done_dir.mkdir(parents=True, exist_ok=True)
    out = done_dir / f"{task_id}.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------
# REFLECTION ENGINE
# ---------------------------------------------------------

def _extract_context(task: dict) -> dict:
    return {
        "task_id": task.get("id"),
        "description": task.get("description", ""),
        "history": task.get("history", []),
        "meta": task.get("meta", {})
    }


def _load_swarm_history():
    """
    Pulls from telemetry + predictive_core + world_model.
    In v1, we simulate this with placeholder structure.
    """
    return {
        "recent_tasks": 50,
        "success_rate": 0.84,
        "failures": 3,
        "common_bots": ["architect", "engineer", "evaluator"],
        "trend": "improving"
    }


def _generate_reflection_points(ctx: dict, swarm: dict) -> list:
    """
    Generates reflective insights about:
    - task history
    - swarm behavior
    - decision patterns
    - improvement opportunities
    """
    insights = []

    if len(ctx["history"]) > 5:
        insights.append("Task shows a long routing chain — consider simplifying workflow.")

    if swarm["success_rate"] < 0.75:
        insights.append("Swarm success rate is below optimal — review Evaluator and Debugger outputs.")

    if swarm["trend"] == "improving":
        insights.append("System trend improving — recent optimizations appear effective.")

    if "architect" in swarm["common_bots"]:
        insights.append("Architect is heavily involved — consider distributing planning load.")

    if not insights:
        insights.append("No major reflective insights — system appears stable.")

    return insights


def _generate_recommendations(insights: list) -> list:
    """
    Converts insights into actionable recommendations.
    """
    recs = []

    for i in insights:
        if "routing chain" in i:
            recs.append("Review Orchestrator routing heuristics for simplification.")
        elif "success rate" in i:
            recs.append("Increase Evaluator strictness and Debugger coverage.")
        elif "improving" in i:
            recs.append("Continue current optimization cycle.")
        elif "Architect" in i:
            recs.append("Shift some planning tasks to Long-Horizon Planner.")
        else:
            recs.append("Maintain current system configuration.")

    return recs


def reason(task: dict) -> dict:
    """
    Reflection reasoning:
    - Extract context
    - Load swarm history
    - Generate reflection points
    - Generate recommendations
    - Produce reflection package
    """
    try:
        ctx = _extract_context(task)
        swarm = _load_swarm_history()

        insights = _generate_reflection_points(ctx, swarm)
        recommendations = _generate_recommendations(insights)

        result = {
            "task_id": ctx["task_id"],
            "insights": insights,
            "recommendations": recommendations,
            "handoff": {
                "recommended_next_bot": "memory",
                "notes": "Memory bot should store reflections for long-term improvement."
            }
        }

        return {
            "success": True,
            "output": json.dumps(result, indent=2, ensure_ascii=False),
            "error": "",
            "meta": {
                "bot": BOT_NAME,
                "insight_count": len(insights)
            }
        }

    except Exception as e:
        return {
            "success": False,
            "output": "",
            "error": str(e),
            "meta": {"bot": BOT_NAME}
        }


# ---------------------------------------------------------
# BOT LOOP
# ---------------------------------------------------------

def run_bot():
    base = Path(".").resolve()
    pending = base / "tasks" / "pending"
    done = base / "tasks" / "done"

    while True:
        tasks = list(pending.glob("*.json"))
        if not tasks:
            time.sleep(1)
            continue

        for task_file in tasks:
            task = load_task(task_file)
            if not task:
                task_file.unlink(missing_ok=True)
                continue

            task_id = task.get("id", "unknown")

            publish_insight({
                "bot": BOT_NAME,
                "event": "task_started",
                "task_id": task_id
            })

            result = reason(task)

            publish_insight({
                "bot": BOT_NAME,
                "event": "task_completed",
                "task_id": task_id,
                "success": result["success"]
            })

            save_result(task_id, result, done)
            task_file.unlink(missing_ok=True)


if __name__ == "__main__":
    run_bot()

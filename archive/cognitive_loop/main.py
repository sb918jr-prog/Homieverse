import json
import time
from pathlib import Path
from core.logger import log_event, log_error
from core.knowledge_sync import publish_insight

BOT_NAME = "cognitive_loop"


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
# LOOP ENGINE
# ---------------------------------------------------------

def _extract_context(task: dict) -> dict:
    return {
        "task_id": task.get("id"),
        "description": task.get("description", ""),
        "meta": task.get("meta", {}),
        "history": task.get("history", [])
    }


def _generate_loop_steps(description: str) -> list:
    """
    The Cognitive Loop v1 is a 5‑step cycle:
    1. Plan
    2. Execute
    3. Evaluate
    4. Learn
    5. Adjust
    """
    return [
        {"step": "plan", "bot": "architect", "description": f"Plan: {description}"},
        {"step": "execute", "bot": "engineer", "description": "Implement the plan."},
        {"step": "evaluate", "bot": "evaluator", "description": "Evaluate the implementation."},
        {"step": "learn", "bot": "memory", "description": "Store insights and patterns."},
        {"step": "adjust", "bot": "architect", "description": "Refine the plan based on learning."}
    ]


def _generate_subtasks(loop_steps: list, parent_id: str) -> list:
    """
    Convert loop steps into actual subtasks routed through the Orchestrator.
    """
    subtasks = []
    for i, step in enumerate(loop_steps):
        subtasks.append({
            "id": f"cogloop_{parent_id}_{i}_{int(time.time()*1000)}",
            "description": step["description"],
            "target_bot": step["bot"],
            "meta": {
                "origin": "cognitive_loop",
                "loop_step": step["step"],
                "parent_task": parent_id
            }
        })
    return subtasks


def reason(task: dict) -> dict:
    """
    Cognitive Loop reasoning:
    - Understand the task
    - Generate loop steps
    - Convert them into subtasks
    - Provide loop blueprint
    """
    try:
        ctx = _extract_context(task)
        description = ctx["description"]
        task_id = ctx["task_id"]

        loop_steps = _generate_loop_steps(description)
        subtasks = _generate_subtasks(loop_steps, task_id)

        result = {
            "task_id": task_id,
            "loop_steps": loop_steps,
            "generated_subtasks": subtasks,
            "handoff": {
                "recommended_next_bot": "orchestrator",
                "notes": "Orchestrator should route each loop step to the correct bot."
            }
        }

        return {
            "success": True,
            "output": json.dumps(result, indent=2, ensure_ascii=False),
            "error": "",
            "meta": {
                "bot": BOT_NAME,
                "subtasks_generated": len(subtasks),
                "loop_length": len(loop_steps)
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

import json
import time
from pathlib import Path
from core.logger import log_event, log_error
from core.knowledge_sync import publish_insight

BOT_NAME = "evolution_engine"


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
# EVOLUTION ENGINE
# ---------------------------------------------------------

def _extract_context(task: dict) -> dict:
    return {
        "task_id": task.get("id"),
        "description": task.get("description", ""),
        "meta": task.get("meta", {})
    }


def _load_swarm_state():
    """
    Pulls from:
    - telemetry
    - predictive_core
    - world_model
    - reflection
    - self_optimization
    In v1, simulated.
    """
    return {
        "success_rate": 0.83,
        "trend": "improving",
        "bottlenecks": ["architect", "debugger"],
        "anomalies": 2,
        "complexity": "high",
        "recent_failures": 1
    }


def _identify_architecture_weaknesses(state: dict) -> list:
    weaknesses = []

    if state["success_rate"] < 0.75:
        weaknesses.append("Overall success rate below optimal threshold.")

    if state["anomalies"] > 0:
        weaknesses.append("System anomalies detected — stability improvements needed.")

    if "architect" in state["bottlenecks"]:
        weaknesses.append("Architect bot overloaded — planning load too centralized.")

    if "debugger" in state["bottlenecks"]:
        weaknesses.append("Debugger bottleneck — error resolution pipeline slow.")

    if not weaknesses:
        weaknesses.append("Architecture stable — no critical weaknesses detected.")

    return weaknesses


def _propose_evolution_paths(weaknesses: list) -> list:
    """
    High-level architectural evolution proposals.
    """
    paths = []

    for w in weaknesses:
        if "success rate" in w:
            paths.append("Introduce secondary Evaluator for parallel scoring.")
        elif "anomalies" in w:
            paths.append("Enhance Predictive Core anomaly detection thresholds.")
        elif "Architect" in w:
            paths.append("Shift long-horizon planning to Long-Horizon Planner v2.")
        elif "Debugger" in w:
            paths.append("Add automated pre-debug validation layer.")
        else:
            paths.append("Maintain current architecture with minor tuning.")

    return paths


def _generate_blueprint(paths: list) -> dict:
    """
    Converts evolution paths into a structured blueprint.
    """
    return {
        "version": f"evolution_{int(time.time())}",
        "phases": [
            {
                "phase": "analysis",
                "actions": ["Review weaknesses", "Confirm telemetry trends"]
            },
            {
                "phase": "design",
                "actions": ["Architect evolution plan", "Define new modules"]
            },
            {
                "phase": "implementation",
                "actions": ["Engineer upgrades", "Evaluator validates"]
            },
            {
                "phase": "integration",
                "actions": ["Merge into swarm", "Update world model"]
            }
        ],
        "proposals": paths
    }


def reason(task: dict) -> dict:
    """
    Evolution Engine reasoning:
    - Load swarm state
    - Identify weaknesses
    - Propose evolution paths
    - Generate evolution blueprint
    - Hand off to Architect for system-level redesign
    """
    try:
        ctx = _extract_context(task)
        state = _load_swarm_state()

        weaknesses = _identify_architecture_weaknesses(state)
        paths = _propose_evolution_paths(weaknesses)
        blueprint = _generate_blueprint(paths)

        result = {
            "task_id": ctx["task_id"],
            "weaknesses": weaknesses,
            "evolution_paths": paths,
            "blueprint": blueprint,
            "handoff": {
                "recommended_next_bot": "architect",
                "notes": "Architect should evaluate and refine the evolution blueprint."
            }
        }

        return {
            "success": True,
            "output": json.dumps(result, indent=2, ensure_ascii=False),
            "error": "",
            "meta": {
                "bot": BOT_NAME,
                "weakness_count": len(weaknesses),
                "proposal_count": len(paths)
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

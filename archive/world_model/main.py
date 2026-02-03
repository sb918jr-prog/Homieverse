import json
import time
from pathlib import Path
from core.logger import log_event, log_error
from core.knowledge_sync import publish_insight

BOT_NAME = "world_model"


# ---------------------------------------------------------
# WORLD MODEL STORAGE
# ---------------------------------------------------------

def _wm_root():
    base = Path(".").resolve()
    root = base / "world_model_store"
    root.mkdir(parents=True, exist_ok=True)
    return root

def _wm_file():
    return _wm_root() / "world.json"

def _load_world():
    path = _wm_file()
    if not path.exists():
        return {
            "entities": {},
            "states": {},
            "relations": [],
            "history": [],
            "last_update": None
        }
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except:
        return {
            "entities": {},
            "states": {},
            "relations": [],
            "history": [],
            "last_update": None
        }

def _save_world(world):
    path = _wm_file()
    path.write_text(json.dumps(world, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------
# WORLD MODEL OPERATIONS
# ---------------------------------------------------------

def _update_entities(world, task_output):
    """
    Extract entities from task outputs.
    """
    task_id = task_output.get("task_id")
    if not task_id:
        return

    world["entities"][task_id] = {
        "type": "task",
        "timestamp": time.time(),
        "attributes": {
            "score": task_output.get("score"),
            "risk": task_output.get("risk"),
            "ui_type": task_output.get("ui_type"),
            "endpoint": task_output.get("endpoint")
        }
    }


def _update_relations(world, task_output):
    """
    Extract relationships from task outputs.
    """
    task_id = task_output.get("task_id")
    if not task_id:
        return

    # Subtasks
    for sub in task_output.get("generated_subtasks", []):
        world["relations"].append({
            "source": task_id,
            "relation": "generates_subtask",
            "target": sub["id"],
            "timestamp": time.time()
        })

    # Scenarios
    for s in task_output.get("scenarios", []):
        world["relations"].append({
            "source": task_id,
            "relation": "has_scenario",
            "target": s["type"],
            "metadata": {"prob": s["probability"]},
            "timestamp": time.time()
        })

    # Threats
    for t in task_output.get("threats", []):
        world["relations"].append({
            "source": task_id,
            "relation": "has_threat",
            "target": t,
            "timestamp": time.time()
        })


def _update_state(world, task_output):
    """
    Update the world state based on task outputs.
    """
    task_id = task_output.get("task_id")
    if not task_id:
        return

    world["states"][task_id] = {
        "status": "completed",
        "timestamp": time.time(),
        "meta": task_output.get("meta", {})
    }


def _predict_future_state(world, task_output):
    """
    Lightweight future-state prediction.
    """
    risk = task_output.get("risk") or 0.3
    score = task_output.get("score") or 0.7

    return {
        "predicted_stability": round((score * 0.7) + (1 - risk) * 0.3, 3),
        "predicted_risk": round(risk * 0.8, 3),
        "predicted_success": round(score * 0.9, 3)
    }


# ---------------------------------------------------------
# WORLD MODEL REASONING
# ---------------------------------------------------------

def reason(task: dict) -> dict:
    """
    World Model reasoning:
    - Update entities
    - Update relations
    - Update world state
    - Predict future state
    - Provide unified world snapshot
    """
    try:
        raw = task.get("output", "")
        if isinstance(raw, str):
            parsed = json.loads(raw)
        else:
            parsed = raw

        world = _load_world()

        _update_entities(world, parsed)
        _update_relations(world, parsed)
        _update_state(world, parsed)

        prediction = _predict_future_state(world, parsed)

        world["history"].append({
            "timestamp": time.time(),
            "task_id": parsed.get("task_id"),
            "prediction": prediction
        })

        world["last_update"] = time.time()

        _save_world(world)

        result = {
            "task_id": parsed.get("task_id"),
            "world_snapshot": world,
            "prediction": prediction,
            "handoff": {
                "recommended_next_bot": "simulation",
                "notes": "Simulation bot should explore future branches based on updated world model."
            }
        }

        return {
            "success": True,
            "output": json.dumps(result, indent=2, ensure_ascii=False),
            "error": "",
            "meta": {
                "bot": BOT_NAME,
                "entities": len(world["entities"]),
                "relations": len(world["relations"])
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

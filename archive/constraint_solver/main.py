import json
import time
from pathlib import Path
from core.logger import log_event, log_error
from core.knowledge_sync import publish_insight

BOT_NAME = "constraint_solver"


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
# CONSTRAINT SOLVER ENGINE
# ---------------------------------------------------------

def _extract_context(task: dict) -> dict:
    return {
        "task_id": task.get("id"),
        "description": task.get("description", ""),
        "constraints": task.get("constraints", []),
        "objectives": task.get("objectives", []),
        "meta": task.get("meta", {})
    }


def _evaluate_constraints(constraints: list) -> list:
    """
    Evaluate each constraint and classify:
    - hard (must be satisfied)
    - soft (preferred but flexible)
    """
    evaluated = []
    for c in constraints:
        evaluated.append({
            "constraint": c,
            "type": "hard" if "must" in c.lower() or "required" in c.lower() else "soft"
        })
    return evaluated


def _check_feasibility(evaluated_constraints: list) -> bool:
    """
    Simple feasibility check:
    If too many hard constraints conflict, mark infeasible.
    """
    hard = [c for c in evaluated_constraints if c["type"] == "hard"]
    if len(hard) > 6:
        return False
    return True


def _generate_tradeoffs(evaluated_constraints: list, objectives: list) -> list:
    """
    Identify tradeoffs between constraints and objectives.
    """
    tradeoffs = []

    for c in evaluated_constraints:
        for o in objectives:
            if any(word in c["constraint"].lower() for word in ["limit", "cap", "reduce"]):
                tradeoffs.append(f"Constraint '{c['constraint']}' may reduce ability to achieve objective '{o}'.")
            if any(word in o.lower() for word in ["maximize", "increase"]) and c["type"] == "hard":
                tradeoffs.append(f"Objective '{o}' may conflict with hard constraint '{c['constraint']}'.")

    if not tradeoffs:
        tradeoffs.append("No major tradeoffs detected.")

    return tradeoffs


def _compute_optimal_path(constraints: list, objectives: list) -> dict:
    """
    Lightweight optimization heuristic.
    """
    score = 1.0

    # Hard constraints reduce flexibility
    for c in constraints:
        if c["type"] == "hard":
            score -= 0.1

    # More objectives increase complexity
    score -= len(objectives) * 0.05

    return {
        "feasibility_score": round(max(score, 0.0), 3),
        "recommended_strategy": "maximize_soft_constraints_first" if score > 0.5 else "minimize_conflicts_first"
    }


def reason(task: dict) -> dict:
    """
    Constraint Solver reasoning:
    - Extract constraints + objectives
    - Evaluate constraints
    - Check feasibility
    - Generate tradeoffs
    - Compute optimal path
    - Provide structured optimization package
    """
    try:
        ctx = _extract_context(task)

        evaluated_constraints = _evaluate_constraints(ctx["constraints"])
        feasible = _check_feasibility(evaluated_constraints)
        tradeoffs = _generate_tradeoffs(evaluated_constraints, ctx["objectives"])
        optimal = _compute_optimal_path(evaluated_constraints, ctx["objectives"])

        result = {
            "task_id": ctx["task_id"],
            "evaluated_constraints": evaluated_constraints,
            "feasible": feasible,
            "tradeoffs": tradeoffs,
            "optimal_path": optimal,
            "handoff": {
                "recommended_next_bot": "architect" if feasible else "negotiator",
                "notes": "Architect should integrate optimal path into updated plan."
            }
        }

        return {
            "success": True,
            "output": json.dumps(result, indent=2, ensure_ascii=False),
            "error": "",
            "meta": {
                "bot": BOT_NAME,
                "feasible": feasible,
                "tradeoff_count": len(tradeoffs)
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

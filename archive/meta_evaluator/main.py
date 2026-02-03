import json
import time
from pathlib import Path
from core.logger import log_event, log_error
from core.knowledge_sync import publish_insight

BOT_NAME = "meta_evaluator"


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
# META‑EVALUATION ENGINE
# ---------------------------------------------------------

def _parse_evaluator_output(task: dict) -> dict:
    """
    Meta‑Evaluator receives the Evaluator's output.
    Must parse safely.
    """
    try:
        raw = task.get("output", "")
        if isinstance(raw, str):
            return json.loads(raw)
        return raw
    except Exception:
        return {}


def _score_consistency(parsed: dict) -> float:
    """
    Score how consistent the Evaluator was.
    """
    issues = parsed.get("structure_issues", []) + parsed.get("clarity_issues", []) + parsed.get("correctness_issues", [])
    suggestions = parsed.get("suggestions", [])

    # Heuristic: fewer issues + more suggestions = more consistent
    base = 1.0
    base -= min(len(issues) * 0.1, 0.5)
    base += min(len(suggestions) * 0.05, 0.25)

    return round(max(min(base, 1.0), 0.0), 3)


def _score_fairness(parsed: dict) -> float:
    """
    Score how fair the Evaluator's scoring appears.
    """
    score = parsed.get("score", 0)

    if score >= 85:
        return 0.9
    if score >= 60:
        return 0.75
    if score >= 40:
        return 0.6
    return 0.5


def _score_structure(parsed: dict) -> float:
    """
    Score how well‑structured the evaluation output is.
    """
    keys = ["score", "suggestions", "structure_issues", "clarity_issues", "correctness_issues"]
    present = sum(1 for k in keys if k in parsed)

    return round(present / len(keys), 3)


def _generate_meta_feedback(parsed: dict, scores: dict) -> list:
    """
    Provide feedback to improve the Evaluator itself.
    """
    feedback = []

    if scores["consistency"] < 0.6:
        feedback.append("Evaluator output shows inconsistency — consider stabilizing scoring heuristics.")

    if scores["fairness"] < 0.7:
        feedback.append("Evaluator fairness score is low — review scoring thresholds.")

    if scores["structure"] < 0.8:
        feedback.append("Evaluator output structure incomplete — ensure all fields are included.")

    if not feedback:
        feedback.append("Evaluator performance strong — no major improvements needed.")

    return feedback


def reason(task: dict) -> dict:
    """
    Meta‑Evaluator reasoning:
    - Parse evaluator output
    - Score consistency, fairness, structure
    - Generate meta‑feedback
    - Provide meta‑evaluation package
    """
    try:
        parsed = _parse_evaluator_output(task)

        scores = {
            "consistency": _score_consistency(parsed),
            "fairness": _score_fairness(parsed),
            "structure": _score_structure(parsed)
        }

        feedback = _generate_meta_feedback(parsed, scores)

        result = {
            "task_id": task.get("id"),
            "meta_scores": scores,
            "meta_feedback": feedback,
            "handoff": {
                "recommended_next_bot": "memory",
                "notes": "Memory bot should store meta‑evaluation insights for long‑term improvement."
            }
        }

        return {
            "success": True,
            "output": json.dumps(result, indent=2, ensure_ascii=False),
            "error": "",
            "meta": {
                "bot": BOT_NAME,
                "consistency": scores["consistency"],
                "fairness": scores["fairness"],
                "structure": scores["structure"]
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

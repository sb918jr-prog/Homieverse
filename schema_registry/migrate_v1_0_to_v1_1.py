import json
from pathlib import Path


# ---------------------------------------------------------
# LOAD / SAVE HELPERS
# ---------------------------------------------------------

def load_task(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_task(path: Path, task: dict):
    path.write_text(json.dumps(task, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------
# MIGRATION LOGIC
# ---------------------------------------------------------

def migrate_v1_0_to_v1_1(task: dict) -> dict:
    """
    v1.1 is backward-compatible.
    This script:
      - adds new optional fields
      - ensures meta.version is set
      - expands evaluator + world_model fields
      - preserves all existing structure
    """

    new = task.copy()

    # -----------------------------------------------------
    # META
    # -----------------------------------------------------
    meta = new.setdefault("meta", {})
    meta.setdefault("version", "v1.1")
    meta.setdefault("tags", [])

    # -----------------------------------------------------
    # LIFECYCLE
    # -----------------------------------------------------
    lc = new.setdefault("lifecycle", {})

    # INGESTION
    ingestion = lc.setdefault("ingestion", {})
    ingestion.setdefault("confidence", None)

    # PLANNING
    planning = lc.setdefault("planning", {})
    planning.setdefault("priority", None)
    planning.setdefault("estimated_complexity", None)

    # EXECUTION
    execution = lc.setdefault("execution", {})
    execution.setdefault("runtime_notes", None)

    # EVALUATION
    evaluation = lc.setdefault("evaluation", {})
    evaluation.setdefault("quality_tier", None)

    meta_eval_scores = evaluation.setdefault("meta_evaluator_scores", {})
    meta_eval_scores.setdefault("depth", None)

    # RISK / SECURITY
    risk = lc.setdefault("risk_security", {})
    risk.setdefault("risk_category", None)

    # SIMULATION
    simulation = lc.setdefault("simulation", {})
    for scenario in simulation.get("scenarios", []):
        scenario.setdefault("notes", None)

    # CONSTRAINT SOLVER
    cs = lc.setdefault("constraint_solver", {})
    cs.setdefault("confidence", None)

    # WORLD MODEL
    wm = lc.setdefault("world_model", {})
    prediction = wm.setdefault("prediction", {})
    prediction.setdefault("confidence", None)

    # KNOWLEDGE GRAPH
    kg = lc.setdefault("knowledge_graph", {})
    kg.setdefault("semantic_tags", [])

    # REFLECTION
    reflection = lc.setdefault("reflection", {})
    reflection.setdefault("confidence", None)

    # SELF OPTIMIZATION
    so = lc.setdefault("self_optimization", {})
    so.setdefault("impact_estimate", None)

    # EVOLUTION ENGINE
    evo = lc.setdefault("evolution_engine", {})
    evo.setdefault("priority", None)

    # TELEMETRY
    telemetry = lc.setdefault("telemetry", {})
    telemetry.setdefault("latency_ms", None)

    # HANDOFF
    handoff = lc.setdefault("handoff", {})
    handoff.setdefault("confidence", None)

    # SUBTASKS
    for sub in new.get("generated_subtasks", []):
        sub.setdefault("priority", None)

    return new


# ---------------------------------------------------------
# CLI
# ---------------------------------------------------------

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("Usage: migrate_v1_0_to_v1_1.py <input.json> <output.json>")
        sys.exit(1)

    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])

    task = load_task(src)
    migrated = migrate_v1_0_to_v1_1(task)
    save_task(dst, migrated)

    print(f"Migrated {src} → {dst}")

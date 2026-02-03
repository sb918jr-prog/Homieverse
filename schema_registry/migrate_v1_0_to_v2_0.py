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
# MIGRATION LOGIC (v1.0 → v2.0 DIRECT)
# ---------------------------------------------------------

def migrate_v1_0_to_v2_0(task: dict) -> dict:
    """
    Direct migration from v1.0 → v2.0.
    Handles:
      - persona moved to top-level
      - routing section created
      - evaluation restructured
      - debugging split out
      - safety replaces risk_security
      - contextual_state merges world_model + knowledge_graph
      - children replaces generated_subtasks
      - adds schema_version=v2.0
    """

    new = {}

    # -----------------------------------------------------
    # BASIC FIELDS
    # -----------------------------------------------------
    new["id"] = task.get("id")
    new["description"] = task.get("description")
    new["created_at"] = task.get("created_at")
    new["schema_version"] = "v2.0"

    # -----------------------------------------------------
    # PERSONA (moved from meta)
    # -----------------------------------------------------
    persona = task.get("meta", {}).get("persona", {})
    new["persona"] = {
        "name": persona.get("name"),
        "tone": persona.get("tone"),
        "style": persona.get("style")
    }

    # -----------------------------------------------------
    # ROUTING (new)
    # -----------------------------------------------------
    new["routing"] = {
        "origin": task.get("meta", {}).get("origin"),
        "parent_task": task.get("meta", {}).get("parent_task"),
        "current_bot": None,
        "next_bot": task.get("lifecycle", {}).get("handoff", {}).get("recommended_next_bot"),
        "priority": task.get("lifecycle", {}).get("planning", {}).get("priority")
    }

    # -----------------------------------------------------
    # META (reduced)
    # -----------------------------------------------------
    new["meta"] = {
        "tags": task.get("meta", {}).get("tags", []),
        "loop_step": task.get("meta", {}).get("loop_step")
    }

    # -----------------------------------------------------
    # LIFECYCLE
    # -----------------------------------------------------
    old_lc = task.get("lifecycle", {})
    new_lc = {}

    # INGESTION
    new_lc["ingestion"] = {
        "source": old_lc.get("ingestion", {}).get("source"),
        "validated": old_lc.get("ingestion", {}).get("validated"),
        "confidence": old_lc.get("ingestion", {}).get("confidence")
    }

    # PLANNING
    new_lc["planning"] = {
        "plan_summary": old_lc.get("planning", {}).get("architect_plan"),
        "long_horizon_plan": old_lc.get("planning", {}).get("long_horizon_plan"),
        "constraints": old_lc.get("planning", {}).get("constraints", []),
        "objectives": old_lc.get("planning", {}).get("objectives", []),
        "estimated_complexity": old_lc.get("planning", {}).get("estimated_complexity")
    }

    # EXECUTION
    new_lc["execution"] = {
        "implementation": old_lc.get("execution", {}).get("engineer_output"),
        "runtime_notes": old_lc.get("execution", {}).get("runtime_notes")
    }

    # DEBUGGING (new)
    new_lc["debugging"] = {
        "errors_detected": [],
        "fixes": old_lc.get("execution", {}).get("debugger_fixes", [])
    }

    # EVALUATION (restructured)
    eval_old = old_lc.get("evaluation", {})
    new_lc["evaluation"] = {
        "score": {
            "primary": eval_old.get("evaluator_score"),
            "secondary": None
        },
        "feedback": [eval_old.get("evaluator_feedback")] if eval_old.get("evaluator_feedback") else [],
        "quality_tier": eval_old.get("quality_tier")
    }

    # META EVALUATION (renamed)
    meta_eval_old = eval_old.get("meta_evaluator_scores", {})
    new_lc["meta_evaluation"] = {
        "dimensions": {
            "consistency": meta_eval_old.get("consistency"),
            "fairness": meta_eval_old.get("fairness"),
            "structure": meta_eval_old.get("structure"),
            "depth": meta_eval_old.get("depth")
        },
        "comments": eval_old.get("meta_evaluator_feedback", [])
    }

    # SAFETY (renamed from risk_security)
    rs = old_lc.get("risk_security", {})
    new_lc["safety"] = {
        "risk_level": rs.get("risk_category"),
        "risk_score": rs.get("risk_score"),
        "threats": rs.get("security_threats", []),
        "mitigations": rs.get("security_mitigations", [])
    }

    # SIMULATION
    new_lc["simulation"] = old_lc.get("simulation", {})

    # CONSTRAINTS (renamed + reorganized)
    cs = old_lc.get("constraint_solver", {})
    new_lc["constraints"] = {
        "evaluated": cs.get("evaluated_constraints", []),
        "feasible": cs.get("feasible"),
        "tradeoffs": cs.get("tradeoffs", []),
        "optimal_path": {
            "feasibility_score": cs.get("optimal_path", {}).get("feasibility_score"),
            "strategy": cs.get("optimal_path", {}).get("recommended_strategy")
        }
    }

    # CONTEXTUAL STATE (world_model + knowledge_graph merged)
    new_lc["contextual_state"] = {
        "world_model": old_lc.get("world_model", {}),
        "knowledge_graph": old_lc.get("knowledge_graph", {})
    }

    # REFLECTION
    new_lc["reflection"] = old_lc.get("reflection", {})

    # SELF OPTIMIZATION
    new_lc["self_optimization"] = old_lc.get("self_optimization", {})

    # EVOLUTION
    new_lc["evolution"] = old_lc.get("evolution_engine", {})

    # TELEMETRY
    new_lc["telemetry"] = old_lc.get("telemetry", {})

    new["lifecycle"] = new_lc

    # -----------------------------------------------------
    # CHILDREN (replaces generated_subtasks)
    # -----------------------------------------------------
    new["children"] = []

    for sub in task.get("generated_subtasks", []):
        new["children"].append({
            "id": sub.get("id"),
            "description": sub.get("description"),
            "target_bot": sub.get("target_bot"),
            "priority": sub.get("priority")
        })

    return new


# ---------------------------------------------------------
# CLI
# ---------------------------------------------------------

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 3:
        print("Usage: migrate_v1_0_to_v2_0.py <input.json> <output.json>")
        sys.exit(1)

    src = Path(sys.argv[1])
    dst = Path(sys.argv[2])

    task = load_task(src)
    migrated = migrate_v1_0_to_v2_0(task)
    save_task(dst, migrated)

    print(f"Migrated {src} → {dst}")

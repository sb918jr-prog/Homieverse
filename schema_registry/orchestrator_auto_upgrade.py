import json
from pathlib import Path

from migrate_v1_0_to_v1_1 import migrate_v1_0_to_v1_1
from migrate_v1_1_to_v2_0 import migrate_v1_1_to_v2_0
from migrate_v1_0_to_v2_0 import migrate_v1_0_to_v2_0


# ---------------------------------------------------------
# VERSION DETECTION
# ---------------------------------------------------------

def detect_version(task: dict) -> str:
    """
    Detects schema version based on known fields.
    v1.0 → no meta.version, no schema_version
    v1.1 → meta.version = v1.1
    v2.0 → schema_version = v2.0
    """
    if task.get("schema_version") == "v2.0":
        return "v2.0"

    meta = task.get("meta", {})
    if meta.get("version") == "v1.1":
        return "v1.1"

    return "v1.0"


# ---------------------------------------------------------
# MIGRATION ROUTER
# ---------------------------------------------------------

def upgrade_to_latest(task: dict) -> dict:
    """
    Automatically migrates any task to v2.0.
    Handles:
      v1.0 → v1.1 → v2.0
      v1.1 → v2.0
      v1.0 → v2.0 (direct)
    """

    version = detect_version(task)

    # Already latest
    if version == "v2.0":
        return task

    # v1.1 → v2.0
    if version == "v1.1":
        return migrate_v1_1_to_v2_0(task)

    # v1.0 → v2.0 (direct)
    if version == "v1.0":
        return migrate_v1_0_to_v2_0(task)

    raise ValueError(f"Unknown schema version: {version}")


# ---------------------------------------------------------
# FILE HELPERS
# ---------------------------------------------------------

def load_task(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def save_task(path: Path, task: dict):
    path.write_text(json.dumps(task, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------
# ORCHESTRATOR HOOK
# ---------------------------------------------------------

def load_and_upgrade(path: str) -> dict:
    """
    Loads a task file, auto-upgrades it to v2.0,
    and returns the upgraded dict.
    """
    p = Path(path)
    task = load_task(p)
    upgraded = upgrade_to_latest(task)
    return upgraded


def load_upgrade_and_save(path: str):
    """
    Loads a task file, auto-upgrades it to v2.0,
    and overwrites the original file.
    """
    p = Path(path)
    task = load_task(p)
    upgraded = upgrade_to_latest(task)
    save_task(p, upgraded)


# ---------------------------------------------------------
# CLI
# ---------------------------------------------------------

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("Usage: orchestrator_auto_upgrade.py <task.json>")
        sys.exit(1)

    path = sys.argv[1]
    load_upgrade_and_save(path)
    print(f"Upgraded {path} → v2.0")

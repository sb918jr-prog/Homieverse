import json
from pathlib import Path
from migrate_v1_0_to_v1_1 import migrate_v1_0_to_v1_1
from migrate_v1_1_to_v2_0 import migrate_v1_1_to_v2_0
from migrate_v1_0_to_v2_0 import migrate_v1_0_to_v2_0


# ---------------------------------------------------------
# DETECT VERSION
# ---------------------------------------------------------

def detect_version(task: dict) -> str:
    """
    Detects schema version based on known fields.
    v1.0 has no meta.version
    v1.1 has meta.version = v1.1
    v2.0 has schema_version = v2.0
    """
    if task.get("schema_version") == "v2.0":
        return "v2.0"

    meta = task.get("meta", {})
    if meta.get("version") == "v1.1":
        return "v1.1"

    return "v1.0"


# ---------------------------------------------------------
# MIGRATE SINGLE TASK
# ---------------------------------------------------------

def migrate_task(task: dict, target_version: str) -> dict:
    current = detect_version(task)

    # Already at target
    if current == target_version:
        return task

    # v1.0 → v1.1
    if current == "v1.0" and target_version == "v1.1":
        return migrate_v1_0_to_v1_1(task)

    # v1.1 → v2.0
    if current == "v1.1" and target_version == "v2.0":
        return migrate_v1_1_to_v2_0(task)

    # v1.0 → v2.0 (direct)
    if current == "v1.0" and target_version == "v2.0":
        return migrate_v1_0_to_v2_0(task)

    raise ValueError(f"Unsupported migration path: {current} → {target_version}")


# ---------------------------------------------------------
# BATCH MIGRATION
# ---------------------------------------------------------

def batch_migrate_folder(src_folder: str, dst_folder: str, target_version: str):
    src = Path(src_folder)
    dst = Path(dst_folder)

    if not src.exists():
        raise FileNotFoundError(f"Source folder not found: {src}")

    dst.mkdir(parents=True, exist_ok=True)

    for file in src.glob("*.json"):
        try:
            task = json.loads(file.read_text(encoding="utf-8"))
            migrated = migrate_task(task, target_version)

            out_path = dst / file.name
            out_path.write_text(
                json.dumps(migrated, indent=2, ensure_ascii=False),
                encoding="utf-8"
            )

            print(f"Migrated {file.name} → {out_path.name}")

        except Exception as e:
            print(f"ERROR migrating {file.name}: {e}")


# ---------------------------------------------------------
# CLI
# ---------------------------------------------------------

if __name__ == "__main__":
    import sys

    if len(sys.argv) < 4:
        print("Usage: batch_migrate_all.py <src_folder> <dst_folder> <target_version>")
        print("Example: batch_migrate_all.py tasks/pending tasks/v2  v2.0")
        sys.exit(1)

    src_folder = sys.argv[1]
    dst_folder = sys.argv[2]
    target_version = sys.argv[3]

    batch_migrate_folder(src_folder, dst_folder, target_version)

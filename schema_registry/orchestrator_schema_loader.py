import json
from pathlib import Path

# ---------------------------------------------------------
# PATH HELPERS
# ---------------------------------------------------------

def _registry_root():
    base = Path(".").resolve()
    return base / "schema_registry"

def _latest_file():
    return _registry_root() / "latest.json"


# ---------------------------------------------------------
# LOAD LATEST POINTER
# ---------------------------------------------------------

def load_latest_pointer():
    path = _latest_file()
    if not path.exists():
        raise FileNotFoundError(f"Missing latest.json at: {path}")

    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:
        raise RuntimeError(f"Failed to parse latest.json: {e}")


# ---------------------------------------------------------
# LOAD ACTUAL SCHEMA
# ---------------------------------------------------------

def load_latest_schema():
    pointer = load_latest_pointer()

    schema_path = pointer.get("schema_path")
    if not schema_path:
        raise RuntimeError("latest.json missing 'schema_path' field")

    full_path = Path(schema_path)
    if not full_path.exists():
        raise FileNotFoundError(f"Schema file not found: {full_path}")

    try:
        return json.loads(full_path.read_text(encoding="utf-8"))
    except Exception as e:
        raise RuntimeError(f"Failed to load schema file {full_path}: {e}")


# ---------------------------------------------------------
# VALIDATION WRAPPER
# ---------------------------------------------------------

def validate_task(task: dict, validator_fn) -> dict:
    """
    Loads the latest schema and passes it to the validator function.
    validator_fn must be a function like:
        validate_task(task_dict, schema_dict)
    """
    schema = load_latest_schema()
    return validator_fn(task, schema)

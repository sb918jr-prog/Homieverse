import json
from pathlib import Path

# ---------------------------------------------------------
# LOAD SCHEMA
# ---------------------------------------------------------

def _schema_path():
    base = Path(".").resolve()
    return base / "schema" / "task_lifecycle_v1.json"

def load_schema():
    path = _schema_path()
    if not path.exists():
        raise FileNotFoundError(f"Schema not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------
# VALIDATION ENGINE
# ---------------------------------------------------------

def validate_task(task: dict, schema: dict = None) -> dict:
    """
    Validates a task dict against the unified lifecycle schema.
    Returns:
      {
        "valid": bool,
        "errors": [ ... ]
      }
    """
    if schema is None:
        schema = load_schema()

    errors = []
    _validate_object(task, schema, errors, path="task")

    return {
        "valid": len(errors) == 0,
        "errors": errors
    }


# ---------------------------------------------------------
# INTERNAL VALIDATION HELPERS
# ---------------------------------------------------------

def _validate_object(obj, schema, errors, path):
    if schema.get("type") != "object":
        errors.append(f"{path}: expected object, got {type(obj).__name__}")
        return

    props = schema.get("properties", {})

    # Validate known fields
    for key, subschema in props.items():
        if key in obj:
            _validate_value(obj[key], subschema, errors, f"{path}.{key}")

    # Additional properties allowed (schema is flexible)


def _validate_array(arr, schema, errors, path):
    if not isinstance(arr, list):
        errors.append(f"{path}: expected array, got {type(arr).__name__}")
        return

    item_schema = schema.get("items", {})
    for i, item in enumerate(arr):
        _validate_value(item, item_schema, errors, f"{path}[{i}]")


def _validate_value(value, schema, errors, path):
    expected_type = schema.get("type")

    if expected_type == "object":
        if isinstance(value, dict):
            _validate_object(value, schema, errors, path)
        else:
            errors.append(f"{path}: expected object, got {type(value).__name__}")

    elif expected_type == "array":
        _validate_array(value, schema, errors, path)

    elif expected_type == "string":
        if not isinstance(value, str):
            errors.append(f"{path}: expected string, got {type(value).__name__}")

    elif expected_type == "number":
        if not isinstance(value, (int, float)):
            errors.append(f"{path}: expected number, got {type(value).__name__}")

    elif expected_type == "boolean":
        if not isinstance(value, bool):
            errors.append(f"{path}: expected boolean, got {type(value).__name__}")

    elif expected_type is None:
        # Schema allows anything
        return

    else:
        errors.append(f"{path}: unknown schema type '{expected_type}'")


# ---------------------------------------------------------
# CONVENIENCE WRAPPER
# ---------------------------------------------------------

def validate_file(path: str) -> dict:
    """
    Validate a task JSON file on disk.
    """
    p = Path(path)
    if not p.exists():
        return {"valid": False, "errors": [f"File not found: {path}"]}

    try:
        task = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        return {"valid": False, "errors": [f"Invalid JSON: {e}"]}

    return validate_task(task)

import json
import importlib
from pathlib import Path
from typing import Any, Dict


# ---------------------------------------------------------
# HELPERS
# ---------------------------------------------------------

def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def validate_required_fields(obj: Any, schema: Dict[str, Any], path="") -> list:
    """
    Recursively validate required fields exist in migrated output.
    """
    errors = []

    if isinstance(schema, dict) and schema.get("type") == "object":
        required = schema.get("required", [])
        props = schema.get("properties", {})

        for r in required:
            if r not in obj:
                errors.append(f"{path}.{r}: missing required field")

        for key, subschema in props.items():
            if key in obj:
                errors.extend(
                    validate_required_fields(
                        obj[key],
                        subschema,
                        f"{path}.{key}" if path else key
                    )
                )

    if isinstance(schema, dict) and schema.get("type") == "array":
        items = schema.get("items", {})
        if isinstance(obj, list):
            for i, elem in enumerate(obj):
                errors.extend(
                    validate_required_fields(
                        elem,
                        items,
                        f"{path}[{i}]"
                    )
                )

    return errors


# ---------------------------------------------------------
# MIGRATION VALIDATOR
# ---------------------------------------------------------

def run_migration(old_version: str, new_version: str, sample_path: Path) -> Dict[str, Any]:
    """
    Executes the migration script for old_version → new_version.
    Validates output against target schema.
    """

    # Load sample input
    sample = load_json(sample_path)

    # Load target schema
    target_schema_path = Path("schema_registry") / new_version / "task_lifecycle.json"
    target_schema = load_json(target_schema_path)

    # Import migration script
    module_name = f"schema_registry.migrate_{old_version.replace('.', '_')}_to_{new_version.replace('.', '_')}"
    module = importlib.import_module(module_name)

    # Detect migration function
    func_name = f"migrate_{old_version.replace('.', '_')}_to_{new_version.replace('.', '_')}"
    if not hasattr(module, func_name):
        return {
            "status": "error",
            "error": f"Migration function {func_name} not found in {module_name}"
        }

    migrate_func = getattr(module, func_name)

    # Run migration
    migrated = migrate_func(sample)

    # Validate required fields
    required_errors = validate_required_fields(migrated, target_schema)

    return {
        "status": "ok" if not required_errors else "fail",
        "required_errors": required_errors,
        "migrated_output": migrated,
    }


# ---------------------------------------------------------
# CLI
# ---------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Migration Validator")
    parser.add_argument("--old", required=True)
    parser.add_argument("--new", required=True)
    parser.add_argument("--sample", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    result = run_migration(args.old, args.new, Path(args.sample))

    Path(args.out).write_text(json.dumps(result, indent=2), encoding="utf-8")

    if result["status"] != "ok":
        print("Migration validation failed.")
        exit(1)

    print("Migration validation passed.")

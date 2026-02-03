
import json
from pathlib import Path
from typing import Any, Dict, List


# ---------------------------------------------------------
# LOAD SCHEMA
# ---------------------------------------------------------

def _schema_path(version: str) -> Path:
    base = Path(".").resolve()
    return base / "schema_registry" / version / "task_lifecycle.json"


def load_schema(version: str) -> Dict[str, Any]:
    path = _schema_path(version)
    if not path.exists():
        raise FileNotFoundError(f"Schema not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


# ---------------------------------------------------------
# DEEP RECURSIVE DIFF ENGINE
# ---------------------------------------------------------

def _join(path: str, key: str) -> str:
    return f"{path}.{key}" if path else key


def diff_schemas(old: Any, new: Any, path: str = "") -> Dict[str, List[Dict[str, Any]]]:
    """
    Deep recursive diff between two JSON schemas.
    Returns a structured diff object.
    """

    result = {
        "added": [],
        "removed": [],
        "type_changes": [],
        "required_changes": [],
        "enum_changes": [],
        "metadata_changes": [],
    }

    def walk(o: Any, n: Any, p: str):
        # Type mismatch at this node
        if type(o) is not type(n):
            result["type_changes"].append({
                "path": p,
                "old_type": type(o).__name__,
                "new_type": type(n).__name__,
            })
            return

        # Primitive values
        if not isinstance(o, (dict, list)):
            if o != n:
                result["metadata_changes"].append({
                    "path": p,
                    "old": o,
                    "new": n,
                })
            return

        # Lists (required, enum, or generic)
        if isinstance(o, list):
            if p.endswith(".required"):
                old_set, new_set = set(o), set(n)
                if old_set != new_set:
                    result["required_changes"].append({
                        "path": p,
                        "added": sorted(list(new_set - old_set)),
                        "removed": sorted(list(old_set - new_set)),
                    })
            elif p.endswith(".enum"):
                old_set, new_set = set(o), set(n)
                if old_set != new_set:
                    result["enum_changes"].append({
                        "path": p,
                        "added": sorted(list(new_set - old_set)),
                        "removed": sorted(list(old_set - new_set)),
                    })
            else:
                # Generic list diff
                for idx, (ov, nv) in enumerate(zip(o, n)):
                    walk(ov, nv, f"{p}[{idx}]")
                if len(o) < len(n):
                    for idx in range(len(o), len(n)):
                        result["added"].append({
                            "path": f"{p}[{idx}]",
                            "new": n[idx],
                        })
                elif len(o) > len(n):
                    for idx in range(len(n), len(o)):
                        result["removed"].append({
                            "path": f"{p}[{idx}]",
                            "old": o[idx],
                        })
            return

        # Dicts
        if isinstance(o, dict):
            old_keys = set(o.keys())
            new_keys = set(n.keys())

            # Added keys
            for k in sorted(new_keys - old_keys):
                result["added"].append({
                    "path": _join(p, k),
                    "new": n[k],
                })

            # Removed keys
            for k in sorted(old_keys - new_keys):
                result["removed"].append({
                    "path": _join(p, k),
                    "old": o[k],
                })

            # Shared keys → recurse
            for k in sorted(old_keys & new_keys):
                walk(o[k], n[k], _join(p, k))

            return

    walk(old, new, path)
    return result


# ---------------------------------------------------------
# VERSION DIFF WRAPPER
# ---------------------------------------------------------

def diff_versions(old_version: str, new_version: str) -> Dict[str, Any]:
    old_schema = load_schema(old_version)
    new_schema = load_schema(new_version)

    diff = diff_schemas(old_schema, new_schema)

    return {
        "old_version": old_version,
        "new_version": new_version,
        "diff": diff,
    }


# ---------------------------------------------------------
# CLI ENTRY
# ---------------------------------------------------------

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Deep schema diff between two versions.")
    parser.add_argument("--old", required=True)
    parser.add_argument("--new", required=True)
    parser.add_argument("--out", required=False)
    args = parser.parse_args()

    result = diff_versions(args.old, args.new)

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(result, indent=2), encoding="utf-8")
    else:
        print(json.dumps(result, indent=2))

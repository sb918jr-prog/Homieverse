import json
from pathlib import Path
from typing import Any, Dict, List


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def classify_change(change: Dict[str, Any]) -> str:
    """
    Very simple heuristic classifier.
    You can refine this over time.
    """
    kind = change.get("change_type")
    path = change.get("path", "")

    # Removing fields is breaking
    if kind in ("removed_field", "removed_property"):
        return "breaking"

    # Tightening constraints is breaking
    if kind in ("type_narrowed", "enum_reduced", "required_added"):
        return "breaking"

    # Adding optional fields is non-breaking
    if kind in ("added_field", "added_property", "enum_expanded"):
        return "non_breaking"

    # Default: unknown → treat as potentially breaking
    return "breaking"


def analyze_diff(diff: Dict[str, Any]) -> Dict[str, Any]:
    changes: List[Dict[str, Any]] = diff.get("changes", [])
    breaking: List[Dict[str, Any]] = []
    non_breaking: List[Dict[str, Any]] = []

    for ch in changes:
        cls = classify_change(ch)
        if cls == "breaking":
            breaking.append(ch)
        else:
            non_breaking.append(ch)

    status = "breaking" if breaking else "non_breaking"

    return {
        "status": status,
        "breaking_changes": breaking,
        "non_breaking_changes": non_breaking,
        "summary": {
            "total": len(changes),
            "breaking": len(breaking),
            "non_breaking": len(non_breaking),
        },
    }


def run_detector(diff_path: Path) -> Dict[str, Any]:
    diff = load_json(diff_path)
    return analyze_diff(diff)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Breaking Change Detector")
    parser.add_argument("--diff", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    result = run_detector(Path(args.diff))
    Path(args.out).write_text(json.dumps(result, indent=2), encoding="utf-8")

    if result["status"] == "breaking":
        print("Breaking changes detected.")
        exit(1)

    print("No breaking changes detected.")

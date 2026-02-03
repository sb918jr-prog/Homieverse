import json
from pathlib import Path
from typing import Dict, Any


def load_json(path: Path) -> Dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: Dict[str, Any]):
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def bump_version(version: str, breaking: bool) -> str:
    """
    Semantic bump:
    - breaking change → major bump
    - non-breaking → minor bump
    """
    major, minor = map(int, version.lstrip("v").split("."))

    if breaking:
        major += 1
        minor = 0
    else:
        minor += 1

    return f"v{major}.{minor}"


def run_auto_bump(breaking_path: Path, latest_path: Path, out_path: Path):
    breaking_info = load_json(breaking_path)
    latest = load_json(latest_path)

    current_version = latest.get("version")
    if not current_version:
        raise ValueError("latest.json missing version field")

    is_breaking = breaking_info.get("status") == "breaking"
    new_version = bump_version(current_version, is_breaking)

    latest["version"] = new_version
    save_json(latest_path, latest)

    out_path.write_text(json.dumps({"new_version": new_version}, indent=2))

    return new_version


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Auto-Bump Engine")
    parser.add_argument("--breaking", required=True)
    parser.add_argument("--latest", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    new_version = run_auto_bump(
        Path(args.breaking),
        Path(args.latest),
        Path(args.out)
    )

    print(f"Auto-bumped version → {new_version}")

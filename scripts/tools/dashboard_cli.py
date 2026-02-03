import json
from pathlib import Path

from core.runtime_integration import dashboard_snapshot, memory_tick, scheduler_tick, submit_goal_via_commander


BASE_DIR = Path(__file__).parent


def cmd_snapshot() -> None:
    snap = dashboard_snapshot(BASE_DIR)
    print(json.dumps(snap, indent=2, ensure_ascii=False))


def cmd_scheduler_tick() -> None:
    report = scheduler_tick(BASE_DIR)
    print(json.dumps(report, indent=2, ensure_ascii=False))


def cmd_memory_tick() -> None:
    report = memory_tick(BASE_DIR)
    print(json.dumps(report, indent=2, ensure_ascii=False))


def cmd_submit_goal(goal: str) -> None:
    result = submit_goal_via_commander(BASE_DIR, goal)
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="HomieVerse dashboard + control CLI")
    parser.add_argument("action", choices=["snapshot", "scheduler_tick", "memory_tick", "submit_goal"])
    parser.add_argument("--goal", type=str, help="Goal text for submit_goal")

    args = parser.parse_args()

    if args.action == "snapshot":
        cmd_snapshot()
    elif args.action == "scheduler_tick":
        cmd_scheduler_tick()
    elif args.action == "memory_tick":
        cmd_memory_tick()
    elif args.action == "submit_goal":
        if not args.goal:
            raise SystemExit("submit_goal requires --goal")
        cmd_submit_goal(args.goal)

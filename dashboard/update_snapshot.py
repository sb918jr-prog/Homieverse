import json
from pathlib import Path
from core.runtime_integration import dashboard_snapshot, scheduler_tick, memory_tick

BASE = Path(__file__).resolve().parent.parent
DASHBOARD_DIR = BASE / "dashboard"
SNAPSHOT_PATH = DASHBOARD_DIR / "snapshot.json"


def update():
    # Ensure dashboard directory exists
    DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)

    # Run maintenance ticks
    scheduler_tick(BASE)
    memory_tick(BASE)

    # Generate snapshot
    snap = dashboard_snapshot(BASE)

    # Write snapshot
    SNAPSHOT_PATH.write_text(
        json.dumps(snap, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )


if __name__ == "__main__":
    update()

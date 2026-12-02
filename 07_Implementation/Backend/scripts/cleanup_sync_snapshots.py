"""Run bounded cleanup for staged Android sync snapshots."""

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.database import SessionLocal
from app.services.sync_snapshot import cleanup_device_snapshots


def main() -> None:
    with SessionLocal() as db:
        with db.begin():
            result = cleanup_device_snapshots(db)

    print(
        "Sync snapshot cleanup completed: "
        f"expired={result['expired_count']}, "
        f"purged={result['purged_count']}"
    )


if __name__ == "__main__":
    main()

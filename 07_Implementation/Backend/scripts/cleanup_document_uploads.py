"""Expire abandoned uploads and remove non-authoritative staging objects."""

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.database import SessionLocal
from app.services.document_storage import LocalFilesystemDocumentStorage
from app.services.document_uploads import cleanup_document_upload_storage


def main() -> None:
    storage = LocalFilesystemDocumentStorage.from_environment()
    with SessionLocal() as db:
        with db.begin():
            result = cleanup_document_upload_storage(
                db,
                storage,
                batch_size=500,
            )

    temporary_objects_deleted = storage.cleanup_stale_temporary_objects(
        older_than_seconds=24 * 60 * 60,
        max_objects=10_000,
        max_depth=16,
    )

    print(
        "Document upload cleanup completed: "
        f"expired={result['expired_count']}, "
        f"stale_assemblies_failed={result['failed_assembly_count']}, "
        f"staging_objects_deleted={result['chunks_deleted']}, "
        f"quarantine_cleanup_completed={result['quarantine_cleanup_completed']}, "
        f"orphan_quarantine_objects_deleted={result['orphan_quarantine_objects_deleted']}, "
        f"stale_temporary_objects_deleted={temporary_objects_deleted}, "
        f"storage_errors={result['storage_errors']}"
    )
    if result["storage_errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()

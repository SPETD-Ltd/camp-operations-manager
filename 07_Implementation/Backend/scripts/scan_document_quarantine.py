"""Process a bounded batch of durable quarantined-document scan jobs."""

from __future__ import annotations

import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from app.database import SessionLocal
from app.services.document_scan_jobs import (
    get_document_scanner,
    run_one_document_scan,
)
from app.services.document_storage import LocalFilesystemDocumentStorage


def _batch_size() -> int:
    raw = os.getenv("DOCUMENT_SCAN_BATCH_SIZE", "5")
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError("DOCUMENT_SCAN_BATCH_SIZE must be an integer.") from exc
    if not 1 <= value <= 20:
        raise RuntimeError("DOCUMENT_SCAN_BATCH_SIZE must be between 1 and 20.")
    return value


def main() -> None:
    storage = LocalFilesystemDocumentStorage.from_environment()
    scanner = get_document_scanner()
    processed = 0

    for _ in range(_batch_size()):
        with SessionLocal() as db:
            did_process = run_one_document_scan(db, storage, scanner)
        if not did_process:
            break
        processed += 1

    print(f"Document scan batch completed: processed={processed}")


if __name__ == "__main__":
    main()

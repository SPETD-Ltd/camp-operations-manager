"""Durable, lease-based malware scan queue for quarantined document objects.

A clean result means only that the exact quarantine digest passed a scanner.
It does not promote the object or make the document downloadable.
"""

from __future__ import annotations

import hashlib
import os
import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterator

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import (
    DocumentScanAttempt,
    DocumentScanJob,
    DocumentUploadSession,
)
from app.services.audit import record_audit_event
from app.services.document_scanning import (
    ClamAVUnixSocketScanner,
    DocumentMalwareScanner,
    MalwareScanInputTooLarge,
    MalwareScanResult,
    MalwareScanVerdict,
    MalwareScannerProtocolError,
    MalwareScannerTimeout,
    MalwareScannerUnavailable,
    SCANNER_POLICY_VERSION,
)
from app.services.document_storage import (
    DocumentStorageProvider,
    DocumentStorageUnavailable,
    InvalidStorageKey,
)


DEFAULT_SCAN_LEASE_SECONDS = 15 * 60
MAX_SCAN_LEASE_SECONDS = 30 * 60
SCAN_STREAM_CHUNK_BYTES = 64 * 1024


@dataclass(frozen=True)
class DocumentScanClaim:
    job_id: uuid.UUID
    company_id: uuid.UUID
    document_id: uuid.UUID
    document_version_id: uuid.UUID
    upload_session_id: uuid.UUID
    quarantine_storage_key: str
    object_sha256: str
    object_size_bytes: int
    attempt_number: int
    lease_token: uuid.UUID
    started_at: datetime


def _env_int(name: str, default: int, minimum: int, maximum: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer.") from exc
    if not minimum <= value <= maximum:
        raise RuntimeError(f"{name} must be between {minimum} and {maximum}.")
    return value


def get_document_scanner() -> ClamAVUnixSocketScanner:
    socket_path = os.getenv("CLAMAV_UNIX_SOCKET")
    if not socket_path:
        raise RuntimeError("CLAMAV_UNIX_SOCKET is not configured.")
    max_bytes = _env_int(
        "DOCUMENT_SCAN_MAX_BYTES", 100 * 1024 * 1024,
        1, 1024 * 1024 * 1024,
    )
    timeout = _env_int("DOCUMENT_SCAN_TIMEOUT_SECONDS", 120, 1, 900)
    chunk_bytes = _env_int("DOCUMENT_SCAN_CHUNK_BYTES", 64 * 1024, 1, 1024 * 1024)
    return ClamAVUnixSocketScanner(
        socket_path,
        max_bytes=max_bytes,
        chunk_bytes=chunk_bytes,
        timeout_seconds=timeout,
    )


def enqueue_document_scan(
    db: Session,
    upload_session: DocumentUploadSession,
    *,
    object_sha256: str,
    object_size_bytes: int,
) -> DocumentScanJob:
    """Create or return the one durable job for this version and exact digest."""
    existing = db.scalar(
        select(DocumentScanJob)
        .where(
            DocumentScanJob.company_id == upload_session.company_id,
            DocumentScanJob.document_version_id == upload_session.document_version_id,
            DocumentScanJob.object_sha256 == object_sha256,
        )
        .order_by(DocumentScanJob.scan_generation.desc())
        .limit(1)
    )
    if existing is not None:
        if (
            existing.upload_session_id != upload_session.id
            or existing.object_size_bytes != object_size_bytes
        ):
            raise RuntimeError("A document scan job digest is bound to conflicting upload metadata.")
        return existing

    job = DocumentScanJob(
        company_id=upload_session.company_id,
        document_id=upload_session.document_id,
        document_version_id=upload_session.document_version_id,
        upload_session_id=upload_session.id,
        object_sha256=object_sha256,
        object_size_bytes=object_size_bytes,
        scan_generation=1,
        status="queued",
        attempt_count=0,
        max_attempts=5,
        available_at=datetime.now(timezone.utc),
    )
    db.add(job)
    db.flush()
    return job



def enqueue_document_rescan(
    db: Session,
    scan_job: DocumentScanJob,
    *,
    now: datetime | None = None,
) -> DocumentScanJob:
    """Create a new scan generation while preserving all prior scan attempts."""
    now = now or datetime.now(timezone.utc)
    locked_job = db.scalar(
        select(DocumentScanJob)
        .where(
            DocumentScanJob.id == scan_job.id,
            DocumentScanJob.company_id == scan_job.company_id,
        )
        .with_for_update()
    )
    if locked_job is None or locked_job.status != "clean":
        raise RuntimeError("Only a completed clean scan job can be rescanned.")

    latest_generation = db.scalar(
        select(func.max(DocumentScanJob.scan_generation)).where(
            DocumentScanJob.company_id == locked_job.company_id,
            DocumentScanJob.document_version_id == locked_job.document_version_id,
            DocumentScanJob.object_sha256 == locked_job.object_sha256,
        )
    ) or locked_job.scan_generation
    if latest_generation > locked_job.scan_generation:
        already_queued = db.scalar(
            select(DocumentScanJob).where(
                DocumentScanJob.company_id == locked_job.company_id,
                DocumentScanJob.document_version_id == locked_job.document_version_id,
                DocumentScanJob.object_sha256 == locked_job.object_sha256,
                DocumentScanJob.scan_generation == latest_generation,
            )
        )
        if already_queued is not None:
            return already_queued

    next_generation = latest_generation + 1

    session = db.scalar(
        select(DocumentUploadSession).where(
            DocumentUploadSession.id == locked_job.upload_session_id,
            DocumentUploadSession.company_id == locked_job.company_id,
        )
    )
    if session is None or session.status != "quarantined":
        raise RuntimeError("The original quarantine session is no longer eligible for rescanning.")

    new_job = DocumentScanJob(
        company_id=locked_job.company_id,
        document_id=locked_job.document_id,
        document_version_id=locked_job.document_version_id,
        upload_session_id=locked_job.upload_session_id,
        object_sha256=locked_job.object_sha256,
        object_size_bytes=locked_job.object_size_bytes,
        scan_generation=next_generation,
        status="queued",
        attempt_count=0,
        max_attempts=5,
        available_at=now,
    )
    db.add(new_job)
    db.flush()
    record_audit_event(
        db,
        actor_user_id=None,
        company_id=locked_job.company_id,
        action="document.scan_generation_created",
        entity_type="document_scan_job",
        entity_id=new_job.id,
        details={
            "document_version_id": str(locked_job.document_version_id),
            "previous_scan_job_id": str(locked_job.id),
            "scan_generation": next_generation,
            "reason": "promotion_requires_fresh_scan",
        },
    )
    return new_job


def claim_document_scan_job(
    db: Session,
    *,
    now: datetime | None = None,
    lease_seconds: int = DEFAULT_SCAN_LEASE_SECONDS,
    company_id: uuid.UUID | None = None,
    document_version_id: uuid.UUID | None = None,
) -> DocumentScanClaim | None:
    """Claim one job with SKIP LOCKED; caller must commit before scanning.

    Optional company and document-version filters support bounded administrative
    runs and isolated tests; the normal background worker omits both and drains
    the shared queue.
    """
    if not 1 <= lease_seconds <= MAX_SCAN_LEASE_SECONDS:
        raise ValueError("Document scan lease is outside the allowed range.")
    now = now or datetime.now(timezone.utc)
    company_scope = (
        (DocumentScanJob.company_id == company_id,)
        if company_id is not None
        else ()
    )
    version_scope = (
        (DocumentScanJob.document_version_id == document_version_id,)
        if document_version_id is not None
        else ()
    )

    # A worker may disappear while holding its final lease. Reap those jobs
    # explicitly; otherwise they would remain leased forever because their
    # attempt counter can no longer satisfy the normal claim predicate.
    exhausted = db.scalars(
        select(DocumentScanJob)
        .where(
            DocumentScanJob.status == "leased",
            DocumentScanJob.lease_expires_at <= now,
            DocumentScanJob.attempt_count >= DocumentScanJob.max_attempts,
            *company_scope,
            *version_scope,
        )
        .order_by(DocumentScanJob.lease_expires_at, DocumentScanJob.id)
        .limit(100)
        .with_for_update(skip_locked=True)
    ).all()
    for expired_job in exhausted:
        expired_job.status = "failed"
        expired_job.lease_token = None
        expired_job.lease_expires_at = None
        expired_job.last_error_code = "worker_lease_expired_attempts_exhausted"
        record_audit_event(
            db,
            actor_user_id=None,
            company_id=expired_job.company_id,
            action="document.scan_job_failed",
            entity_type="document_scan_job",
            entity_id=expired_job.id,
            details={
                "reason": "worker_lease_expired_attempts_exhausted",
                "attempt_count": expired_job.attempt_count,
            },
        )
    if exhausted:
        db.flush()

    eligible = or_(
        (DocumentScanJob.status == "queued") & (DocumentScanJob.available_at <= now),
        (DocumentScanJob.status == "leased") & (DocumentScanJob.lease_expires_at <= now),
    )
    row = db.execute(
        select(DocumentScanJob, DocumentUploadSession.quarantine_storage_key)
        .join(
            DocumentUploadSession,
            (DocumentUploadSession.id == DocumentScanJob.upload_session_id)
            & (DocumentUploadSession.company_id == DocumentScanJob.company_id),
        )
        .where(
            eligible,
            DocumentScanJob.attempt_count < DocumentScanJob.max_attempts,
            DocumentUploadSession.status == "quarantined",
            DocumentUploadSession.quarantine_storage_key.is_not(None),
            *company_scope,
            *version_scope,
        )
        .order_by(DocumentScanJob.available_at, DocumentScanJob.created_at, DocumentScanJob.id)
        .with_for_update(of=DocumentScanJob, skip_locked=True)
        .limit(1)
    ).first()
    if row is None:
        return None

    job, quarantine_key = row
    token = uuid.uuid4()
    job.status = "leased"
    job.attempt_count += 1
    job.lease_token = token
    job.lease_expires_at = now + timedelta(seconds=lease_seconds)
    job.leased_at = now
    job.last_error_code = None
    db.flush()
    return DocumentScanClaim(
        job_id=job.id,
        company_id=job.company_id,
        document_id=job.document_id,
        document_version_id=job.document_version_id,
        upload_session_id=job.upload_session_id,
        quarantine_storage_key=quarantine_key,
        object_sha256=job.object_sha256,
        object_size_bytes=job.object_size_bytes,
        attempt_number=job.attempt_count,
        lease_token=token,
        started_at=now,
    )


class DocumentObjectIntegrityMismatch(RuntimeError):
    """The exact bytes streamed to the scanner did not match the upload ledger."""


class _VerifiedDocumentChunks:
    """Single-pass stream that verifies the exact bytes consumed by the scanner."""

    def __init__(
        self,
        provider: DocumentStorageProvider,
        storage_key: str,
        *,
        expected_size_bytes: int,
        expected_sha256: str,
    ) -> None:
        self.provider = provider
        self.storage_key = storage_key
        self.expected_size_bytes = expected_size_bytes
        self.expected_sha256 = expected_sha256
        self.verified = False
        self._iterated = False

    def __iter__(self) -> Iterator[bytes]:
        if self._iterated:
            raise DocumentObjectIntegrityMismatch(
                "The quarantine stream may be consumed only once."
            )
        self._iterated = True
        digest = hashlib.sha256()
        total = 0
        with self.provider.open_read(self.storage_key) as stream:
            while chunk := stream.read(SCAN_STREAM_CHUNK_BYTES):
                total += len(chunk)
                if total > self.expected_size_bytes:
                    raise DocumentObjectIntegrityMismatch(
                        "The quarantine object exceeds its recorded byte size."
                    )
                digest.update(chunk)
                yield chunk

        if (
            total != self.expected_size_bytes
            or not secrets.compare_digest(
                digest.hexdigest(), self.expected_sha256
            )
        ):
            raise DocumentObjectIntegrityMismatch(
                "The bytes streamed to the scanner do not match the quarantine digest."
            )
        self.verified = True


def _record_result(
    db: Session,
    claim: DocumentScanClaim,
    *,
    verdict: str,
    scanner_name: str,
    engine_version: str | None = None,
    signature_version: str | None = None,
    signature_database_built_at: datetime | None = None,
    threat_identifier: str | None = None,
    error_code: str | None = None,
    retryable: bool = False,
    now: datetime | None = None,
) -> bool:
    now = now or datetime.now(timezone.utc)
    job = db.scalar(
        select(DocumentScanJob)
        .where(
            DocumentScanJob.id == claim.job_id,
            DocumentScanJob.company_id == claim.company_id,
        )
        .with_for_update()
    )
    if (
        job is None
        or job.status != "leased"
        or job.lease_token != claim.lease_token
        or job.attempt_count != claim.attempt_number
    ):
        return False

    db.add(DocumentScanAttempt(
        company_id=claim.company_id,
        scan_job_id=claim.job_id,
        attempt_number=claim.attempt_number,
        object_sha256=claim.object_sha256,
        object_size_bytes=claim.object_size_bytes,
        scanner_name=scanner_name[:60],
        engine_version=engine_version[:80] if engine_version else None,
        signature_version=signature_version[:160] if signature_version else None,
        signature_database_built_at=signature_database_built_at,
        scanner_policy_version=SCANNER_POLICY_VERSION,
        verdict=verdict,
        threat_identifier=threat_identifier[:200] if threat_identifier else None,
        started_at=claim.started_at,
        completed_at=now,
        correlation_id=claim.lease_token,
    ))

    if verdict == "clean":
        job.status = "clean"
    elif verdict == "infected":
        job.status = "infected"
    elif retryable and job.attempt_count < job.max_attempts:
        delay_seconds = min(15 * (2 ** (job.attempt_count - 1)), 15 * 60)
        job.status = "queued"
        job.available_at = now + timedelta(seconds=delay_seconds)
        job.last_error_code = error_code or verdict
    else:
        job.status = "failed"
        job.last_error_code = error_code or verdict

    job.lease_token = None
    job.lease_expires_at = None
    db.flush()
    record_audit_event(
        db,
        actor_user_id=None,
        company_id=claim.company_id,
        action="document.scan_attempt_completed",
        entity_type="document_scan_job",
        entity_id=claim.job_id,
        details={
            "document_version_id": str(claim.document_version_id),
            "attempt_number": claim.attempt_number,
            "object_sha256": claim.object_sha256,
            "verdict": verdict,
            "scanner_name": scanner_name[:60],
            "engine_version": engine_version[:80] if engine_version else None,
            "signature_version": signature_version[:160] if signature_version else None,
            "signature_database_built_at": (
                signature_database_built_at.isoformat()
                if signature_database_built_at else None
            ),
            "scanner_policy_version": SCANNER_POLICY_VERSION,
            "retry_scheduled": job.status == "queued",
        },
    )
    return True


def run_one_document_scan(
    db: Session,
    provider: DocumentStorageProvider,
    scanner: DocumentMalwareScanner,
    *,
    lease_seconds: int = DEFAULT_SCAN_LEASE_SECONDS,
    company_id: uuid.UUID | None = None,
    document_version_id: uuid.UUID | None = None,
) -> bool:
    """Claim, commit, stream-scan and persist one job without holding a DB lock.

    The normal worker processes the shared queue. Bounded administrative/test
    runs may provide a company and/or document-version filter.
    """
    claim = claim_document_scan_job(
        db, lease_seconds=lease_seconds, company_id=company_id,
        document_version_id=document_version_id,
    )
    if claim is None:
        db.commit()
        return False
    db.commit()

    try:
        if not provider.verify(
            claim.quarantine_storage_key,
            expected_size_bytes=claim.object_size_bytes,
            expected_sha256=claim.object_sha256,
        ):
            with db.begin():
                _record_result(
                    db, claim, verdict="error", scanner_name="storage",
                    error_code="quarantine_integrity_mismatch", retryable=False,
                )
            return True
        scan_stream = _VerifiedDocumentChunks(
            provider,
            claim.quarantine_storage_key,
            expected_size_bytes=claim.object_size_bytes,
            expected_sha256=claim.object_sha256,
        )
        result = scanner.scan(scan_stream)
        if not scan_stream.verified:
            raise DocumentObjectIntegrityMismatch(
                "The scanner did not consume the complete quarantine object."
            )
        with db.begin():
            _record_result(
                db, claim,
                verdict=result.verdict.value,
                scanner_name=result.scanner_name,
                engine_version=result.engine_version,
                signature_version=result.signature_version,
                signature_database_built_at=result.signature_database_built_at,
                threat_identifier=result.signature_name,
                error_code=("scanner_reported_error" if result.verdict == MalwareScanVerdict.ERROR else None),
                retryable=result.verdict == MalwareScanVerdict.ERROR,
            )
        return True
    except DocumentObjectIntegrityMismatch:
        with db.begin():
            _record_result(
                db, claim, verdict="error", scanner_name="storage",
                error_code="quarantine_integrity_mismatch", retryable=False,
            )
        return True
    except MalwareScannerTimeout:
        with db.begin():
            _record_result(
                db, claim, verdict="timeout", scanner_name="clamav",
                error_code="scanner_timeout", retryable=True,
            )
        return True
    except MalwareScannerUnavailable:
        with db.begin():
            _record_result(
                db, claim, verdict="unavailable", scanner_name="clamav",
                error_code="scanner_unavailable", retryable=True,
            )
        return True
    except MalwareScannerProtocolError:
        with db.begin():
            _record_result(
                db, claim, verdict="error", scanner_name="clamav",
                error_code="scanner_protocol_error", retryable=True,
            )
        return True
    except MalwareScanInputTooLarge:
        with db.begin():
            _record_result(
                db, claim, verdict="error", scanner_name="clamav",
                error_code="scanner_input_limit", retryable=False,
            )
        return True
    except (DocumentStorageUnavailable, FileNotFoundError, OSError):
        with db.begin():
            _record_result(
                db, claim, verdict="error", scanner_name="storage",
                error_code="quarantine_storage_unavailable", retryable=True,
            )
        return True
    except InvalidStorageKey:
        with db.begin():
            _record_result(
                db, claim, verdict="error", scanner_name="storage",
                error_code="quarantine_storage_key_invalid", retryable=False,
            )
        return True

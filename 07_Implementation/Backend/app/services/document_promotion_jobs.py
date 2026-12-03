"""Durable, fail-closed promotion of clean quarantined documents to primary storage.

This worker deliberately requires an injected readiness attestor. The current
project has not yet provisioned/verified the real primary NAS encryption or
independent backup target, so there is no production-ready default attestor.
"""
from __future__ import annotations

import secrets
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Protocol, BinaryIO, Iterator

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, aliased

from app.models import (
    Document,
    DocumentPromotionJob,
    DocumentScanAttempt,
    DocumentScanJob,
    DocumentStorageCopy,
    DocumentStorageLocation,
    DocumentUploadSession,
    DocumentVersion,
)
from app.services.audit import record_audit_event
from app.services.document_scan_jobs import enqueue_document_rescan
from app.services.document_scanning import (
    MAX_SIGNATURE_DATABASE_AGE,
    SCANNER_POLICY_VERSION,
)
from app.services.document_storage import (
    DocumentObjectTooLarge,
    DocumentStorageProvider,
    DocumentStorageUnavailable,
    InvalidStorageKey,
)

DEFAULT_PROMOTION_LEASE_SECONDS = 15 * 60
MAX_PROMOTION_LEASE_SECONDS = 30 * 60
MAX_CLEAN_SCAN_AGE = timedelta(hours=24)
MAX_STORAGE_HEALTH_AGE = timedelta(minutes=5)
PROMOTION_STREAM_CHUNK_BYTES = 64 * 1024
PROMOTION_POLICY_VERSION = SCANNER_POLICY_VERSION


class PromotionPrerequisiteUnavailable(RuntimeError):
    """A required storage, encryption or backup prerequisite is not ready."""


class PromotionEvidenceStale(RuntimeError):
    """The clean scan or its signature database evidence is too old."""

    def __init__(self, message: str, *, rescan_required: bool = True):
        super().__init__(message)
        self.rescan_required = rescan_required


class PromotionIntegrityMismatch(RuntimeError):
    """The document identity, quarantine bytes or primary bytes do not match."""


class PromotionReadinessAttestor(Protocol):
    """External deployment attestation for physical encryption and backup readiness."""

    def assert_ready(
        self,
        db: Session,
        location: DocumentStorageLocation,
        provider: DocumentStorageProvider,
        *,
        now: datetime,
    ) -> None: ...


@dataclass(frozen=True)
class DocumentPromotionClaim:
    job_id: uuid.UUID
    company_id: uuid.UUID
    document_id: uuid.UUID
    document_version_id: uuid.UUID
    upload_session_id: uuid.UUID
    scan_job_id: uuid.UUID
    scan_attempt_id: uuid.UUID
    storage_location_id: uuid.UUID
    quarantine_storage_key: str
    destination_storage_key: str
    object_sha256: str
    object_size_bytes: int
    attempt_number: int
    lease_token: uuid.UUID
    started_at: datetime


@dataclass(frozen=True)
class PromotionContext:
    job: DocumentPromotionJob
    document: Document
    version: DocumentVersion
    upload_session: DocumentUploadSession
    scan_job: DocumentScanJob
    scan_attempt: DocumentScanAttempt
    location: DocumentStorageLocation


def destination_key_for(
    company_id: uuid.UUID,
    document_version_id: uuid.UUID,
    object_sha256: str,
) -> str:
    if len(object_sha256) != 64 or any(c not in "0123456789abcdef" for c in object_sha256):
        raise ValueError("A lowercase SHA-256 digest is required.")
    return (
        f"primary/{company_id}/{document_version_id}/"
        f"{object_sha256}.blob"
    )


def enqueue_ready_document_promotions(
    db: Session,
    *,
    now: datetime | None = None,
    limit: int = 100,
) -> int:
    """Discover clean scan attempts with a configured active primary location."""
    if not 1 <= limit <= 1000:
        raise ValueError("Promotion discovery limit must be between 1 and 1000.")
    now = now or datetime.now(timezone.utc)

    latest_scan_job = aliased(DocumentScanJob)
    latest_generation = (
        select(func.max(latest_scan_job.scan_generation))
        .where(
            latest_scan_job.company_id == DocumentScanJob.company_id,
            latest_scan_job.document_version_id == DocumentScanJob.document_version_id,
            latest_scan_job.object_sha256 == DocumentScanJob.object_sha256,
        )
        .correlate(DocumentScanJob)
        .scalar_subquery()
    )

    candidates = db.execute(
        select(
            DocumentScanJob,
            DocumentScanAttempt,
            DocumentUploadSession,
            DocumentVersion,
            DocumentStorageLocation,
        )
        .join(
            DocumentScanAttempt,
            and_(
                DocumentScanAttempt.scan_job_id == DocumentScanJob.id,
                DocumentScanAttempt.company_id == DocumentScanJob.company_id,
                DocumentScanAttempt.attempt_number == DocumentScanJob.attempt_count,
            ),
        )
        .join(
            DocumentUploadSession,
            and_(
                DocumentUploadSession.id == DocumentScanJob.upload_session_id,
                DocumentUploadSession.company_id == DocumentScanJob.company_id,
            ),
        )
        .join(
            DocumentVersion,
            and_(
                DocumentVersion.id == DocumentScanJob.document_version_id,
                DocumentVersion.company_id == DocumentScanJob.company_id,
                DocumentVersion.document_id == DocumentScanJob.document_id,
            ),
        )
        .join(
            Document,
            and_(
                Document.id == DocumentScanJob.document_id,
                Document.company_id == DocumentScanJob.company_id,
            ),
        )
        .join(
            DocumentStorageLocation,
            and_(
                DocumentStorageLocation.company_id == DocumentScanJob.company_id,
                DocumentStorageLocation.is_primary.is_(True),
                DocumentStorageLocation.is_active.is_(True),
            ),
        )
        .where(
            DocumentScanJob.status == "clean",
            DocumentScanJob.scan_generation == latest_generation,
            DocumentScanAttempt.verdict == "clean",
            DocumentUploadSession.status == "quarantined",
            DocumentVersion.upload_status == "quarantined",
            Document.status == "active",
        )
        .order_by(DocumentScanJob.created_at, DocumentScanJob.id)
        .with_for_update(of=DocumentScanJob, skip_locked=True)
        .limit(limit)
    ).all()

    created = 0
    for scan_job, attempt, session, version, location in candidates:
        existing = db.scalar(
            select(DocumentPromotionJob.id).where(
                DocumentPromotionJob.company_id == scan_job.company_id,
                DocumentPromotionJob.document_version_id == scan_job.document_version_id,
                DocumentPromotionJob.scan_attempt_id == attempt.id,
                DocumentPromotionJob.storage_location_id == location.id,
            )
        )
        if existing is not None:
            continue

        job = DocumentPromotionJob(
            company_id=scan_job.company_id,
            document_id=scan_job.document_id,
            document_version_id=scan_job.document_version_id,
            upload_session_id=session.id,
            scan_job_id=scan_job.id,
            scan_attempt_id=attempt.id,
            storage_location_id=location.id,
            object_sha256=scan_job.object_sha256,
            object_size_bytes=scan_job.object_size_bytes,
            destination_storage_key=destination_key_for(
                scan_job.company_id,
                scan_job.document_version_id,
                scan_job.object_sha256,
            ),
            scanner_policy_version=PROMOTION_POLICY_VERSION,
            status="queued",
            attempt_count=0,
            max_attempts=10,
            available_at=now,
        )
        db.add(job)
        record_audit_event(
            db,
            actor_user_id=None,
            company_id=scan_job.company_id,
            action="document.promotion_job_queued",
            entity_type="document_promotion_job",
            entity_id=job.id,
            details={
                "document_version_id": str(scan_job.document_version_id),
                "scan_attempt_id": str(attempt.id),
                "storage_location_id": str(location.id),
                "object_sha256": scan_job.object_sha256,
                "scanner_policy_version": PROMOTION_POLICY_VERSION,
            },
        )
        created += 1

    if created:
        db.flush()
    return created


def claim_document_promotion_job(
    db: Session,
    *,
    now: datetime | None = None,
    lease_seconds: int = DEFAULT_PROMOTION_LEASE_SECONDS,
) -> DocumentPromotionClaim | None:
    """Claim one promotion job; caller commits before any filesystem operation."""
    if not 1 <= lease_seconds <= MAX_PROMOTION_LEASE_SECONDS:
        raise ValueError("Document promotion lease is outside the allowed range.")
    now = now or datetime.now(timezone.utc)

    exhausted = db.scalars(
        select(DocumentPromotionJob)
        .where(
            DocumentPromotionJob.status == "leased",
            DocumentPromotionJob.lease_expires_at <= now,
            DocumentPromotionJob.attempt_count >= DocumentPromotionJob.max_attempts,
        )
        .order_by(
            DocumentPromotionJob.lease_expires_at,
            DocumentPromotionJob.id,
        )
        .limit(100)
        .with_for_update(skip_locked=True)
    ).all()
    for job in exhausted:
        job.status = "failed"
        job.lease_token = None
        job.lease_expires_at = None
        job.last_error_code = "worker_lease_expired_attempts_exhausted"
        record_audit_event(
            db,
            actor_user_id=None,
            company_id=job.company_id,
            action="document.promotion_job_failed",
            entity_type="document_promotion_job",
            entity_id=job.id,
            details={
                "reason": job.last_error_code,
                "attempt_count": job.attempt_count,
            },
        )
    if exhausted:
        db.flush()

    eligible = or_(
        and_(
            DocumentPromotionJob.status == "queued",
            DocumentPromotionJob.available_at <= now,
        ),
        and_(
            DocumentPromotionJob.status == "leased",
            DocumentPromotionJob.lease_expires_at <= now,
        ),
    )
    row = db.execute(
        select(DocumentPromotionJob, DocumentUploadSession.quarantine_storage_key)
        .join(
            DocumentUploadSession,
            and_(
                DocumentUploadSession.id == DocumentPromotionJob.upload_session_id,
                DocumentUploadSession.company_id == DocumentPromotionJob.company_id,
            ),
        )
        .where(
            eligible,
            DocumentPromotionJob.attempt_count < DocumentPromotionJob.max_attempts,
            DocumentUploadSession.status == "quarantined",
            DocumentUploadSession.quarantine_storage_key.is_not(None),
        )
        .order_by(
            DocumentPromotionJob.available_at,
            DocumentPromotionJob.created_at,
            DocumentPromotionJob.id,
        )
        .with_for_update(of=DocumentPromotionJob, skip_locked=True)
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
    return DocumentPromotionClaim(
        job_id=job.id,
        company_id=job.company_id,
        document_id=job.document_id,
        document_version_id=job.document_version_id,
        upload_session_id=job.upload_session_id,
        scan_job_id=job.scan_job_id,
        scan_attempt_id=job.scan_attempt_id,
        storage_location_id=job.storage_location_id,
        quarantine_storage_key=quarantine_key,
        destination_storage_key=job.destination_storage_key,
        object_sha256=job.object_sha256,
        object_size_bytes=job.object_size_bytes,
        attempt_number=job.attempt_count,
        lease_token=token,
        started_at=now,
    )


def _load_context(
    db: Session,
    claim: DocumentPromotionClaim,
) -> PromotionContext:
    job = db.scalar(
        select(DocumentPromotionJob).where(
            DocumentPromotionJob.id == claim.job_id,
            DocumentPromotionJob.company_id == claim.company_id,
        )
    )
    document = db.scalar(
        select(Document).where(
            Document.id == claim.document_id,
            Document.company_id == claim.company_id,
        )
    )
    version = db.scalar(
        select(DocumentVersion).where(
            DocumentVersion.id == claim.document_version_id,
            DocumentVersion.company_id == claim.company_id,
            DocumentVersion.document_id == claim.document_id,
        )
    )
    session = db.scalar(
        select(DocumentUploadSession).where(
            DocumentUploadSession.id == claim.upload_session_id,
            DocumentUploadSession.company_id == claim.company_id,
        )
    )
    scan_job = db.scalar(
        select(DocumentScanJob).where(
            DocumentScanJob.id == claim.scan_job_id,
            DocumentScanJob.company_id == claim.company_id,
        )
    )
    attempt = db.scalar(
        select(DocumentScanAttempt).where(
            DocumentScanAttempt.id == claim.scan_attempt_id,
            DocumentScanAttempt.company_id == claim.company_id,
            DocumentScanAttempt.scan_job_id == claim.scan_job_id,
        )
    )
    location = db.scalar(
        select(DocumentStorageLocation).where(
            DocumentStorageLocation.id == claim.storage_location_id,
            DocumentStorageLocation.company_id == claim.company_id,
        )
    )
    if any(item is None for item in (job, document, version, session, scan_job, attempt, location)):
        raise PromotionIntegrityMismatch("A promotion identity reference is missing.")
    return PromotionContext(job, document, version, session, scan_job, attempt, location)


def _assert_context(
    context: PromotionContext,
    claim: DocumentPromotionClaim,
    *,
    now: datetime,
) -> None:
    job = context.job
    if (
        job.status != "leased"
        or job.lease_token != claim.lease_token
        or job.attempt_count != claim.attempt_number
        or job.lease_expires_at is None
        or job.lease_expires_at <= now
        or job.document_id != claim.document_id
        or job.document_version_id != claim.document_version_id
        or job.upload_session_id != claim.upload_session_id
        or job.scan_job_id != claim.scan_job_id
        or job.scan_attempt_id != claim.scan_attempt_id
        or job.storage_location_id != claim.storage_location_id
        or job.object_sha256 != claim.object_sha256
        or job.object_size_bytes != claim.object_size_bytes
        or job.destination_storage_key != claim.destination_storage_key
    ):
        raise PromotionPrerequisiteUnavailable("The promotion lease is no longer current.")

    document = context.document
    version = context.version
    session = context.upload_session
    scan_job = context.scan_job
    attempt = context.scan_attempt
    location = context.location

    if document.status != "active":
        raise PromotionIntegrityMismatch("The document is not active.")
    if version.upload_status != "quarantined" or session.status != "quarantined":
        raise PromotionIntegrityMismatch("The document version/session is not quarantined.")
    if (
        session.document_id != document.id
        or session.document_version_id != version.id
        or session.quarantine_storage_key != claim.quarantine_storage_key
        or version.document_id != document.id
    ):
        raise PromotionIntegrityMismatch("The document/version/upload-session identity does not match.")
    if (
        version.file_size_bytes != claim.object_size_bytes
        or version.sha256_checksum != claim.object_sha256
        or session.expected_size_bytes != claim.object_size_bytes
        or (
            session.expected_sha256 is not None
            and not secrets.compare_digest(session.expected_sha256, claim.object_sha256)
        )
    ):
        raise PromotionIntegrityMismatch("The registered version and quarantine digest differ.")
    if (
        scan_job.status != "clean"
        or scan_job.company_id != claim.company_id
        or scan_job.document_version_id != version.id
        or scan_job.upload_session_id != session.id
        or scan_job.object_sha256 != claim.object_sha256
        or scan_job.object_size_bytes != claim.object_size_bytes
        or attempt.verdict != "clean"
        or attempt.object_sha256 != claim.object_sha256
        or attempt.object_size_bytes != claim.object_size_bytes
        or attempt.attempt_number != scan_job.attempt_count
    ):
        raise PromotionIntegrityMismatch("The clean scan evidence does not match this exact upload.")
    if (
        context.job.scanner_policy_version != PROMOTION_POLICY_VERSION
        or attempt.scanner_policy_version != PROMOTION_POLICY_VERSION
        or attempt.scanner_name != "clamav"
        or not attempt.engine_version
        or not attempt.signature_version
    ):
        raise PromotionEvidenceStale(
            "The scan was not completed under the current approved scanner policy."
        )

    if (
        attempt.signature_database_built_at is None
        or attempt.completed_at is None
        or attempt.signature_database_built_at.tzinfo is None
        or attempt.completed_at.tzinfo is None
        or attempt.started_at.tzinfo is None
        or attempt.signature_database_built_at > attempt.started_at
        or attempt.completed_at < attempt.started_at
    ):
        raise PromotionEvidenceStale("The clean scan lacks trustworthy freshness timestamps.")
    signature_age = now - attempt.signature_database_built_at
    scan_age = now - attempt.completed_at
    if signature_age < timedelta(0) or signature_age > MAX_SIGNATURE_DATABASE_AGE:
        raise PromotionEvidenceStale("The signature database is outside the approved 48-hour window.")
    if scan_age < timedelta(0) or scan_age > MAX_CLEAN_SCAN_AGE:
        raise PromotionEvidenceStale("The clean scan is outside the approved 24-hour window.")

    if (
        not location.is_primary
        or not location.is_active
        or location.encryption_status != "encrypted"
        or location.health_status != "available"
        or location.last_health_check_at is None
    ):
        raise PromotionPrerequisiteUnavailable("The primary storage location is not ready.")
    health_age = now - location.last_health_check_at
    if health_age < timedelta(0) or health_age > MAX_STORAGE_HEALTH_AGE:
        raise PromotionPrerequisiteUnavailable("The primary storage health check is stale.")


def _read_chunks(stream: BinaryIO) -> Iterator[bytes]:
    while chunk := stream.read(PROMOTION_STREAM_CHUNK_BYTES):
        yield chunk


def _write_or_reconcile_destination(
    provider: DocumentStorageProvider,
    claim: DocumentPromotionClaim,
) -> None:
    try:
        provider.inspect(claim.destination_storage_key)
    except FileNotFoundError:
        try:
            source = provider.open_read(claim.quarantine_storage_key)
        except FileNotFoundError as exc:
            raise PromotionIntegrityMismatch(
                "The registered quarantine object is missing."
            ) from exc
        try:
            with source:
                provider.write_atomic(
                    claim.destination_storage_key,
                    _read_chunks(source),
                    max_bytes=claim.object_size_bytes,
                )
        except FileExistsError:
            # A previous lease may have completed the atomic link immediately
            # before expiring. Reconcile by checksum rather than overwriting.
            pass
    try:
        destination_matches = provider.verify(
            claim.destination_storage_key,
            expected_size_bytes=claim.object_size_bytes,
            expected_sha256=claim.object_sha256,
        )
    except FileNotFoundError as exc:
        raise PromotionIntegrityMismatch(
            "The primary destination disappeared before read-back verification."
        ) from exc
    if not destination_matches:
        raise PromotionIntegrityMismatch(
            "The primary destination is missing or does not match the quarantine digest."
        )


def _record_failure(
    db: Session,
    claim: DocumentPromotionClaim,
    *,
    error_code: str,
    retryable: bool,
    rescan_required: bool = False,
    now: datetime | None = None,
) -> bool:
    now = now or datetime.now(timezone.utc)
    with db.begin():
        job = db.scalar(
            select(DocumentPromotionJob)
            .where(
                DocumentPromotionJob.id == claim.job_id,
                DocumentPromotionJob.company_id == claim.company_id,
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

        if rescan_required:
            scan_job = db.scalar(
                select(DocumentScanJob)
                .where(
                    DocumentScanJob.id == claim.scan_job_id,
                    DocumentScanJob.company_id == claim.company_id,
                )
                .with_for_update()
            )
            if scan_job is not None and scan_job.status == "clean":
                enqueue_document_rescan(db, scan_job, now=now)

        if retryable and job.attempt_count < job.max_attempts:
            delay = min(60 * (2 ** (job.attempt_count - 1)), 6 * 60 * 60)
            job.status = "queued"
            job.available_at = now + timedelta(seconds=delay)
        else:
            job.status = "failed"
        job.lease_token = None
        job.lease_expires_at = None
        job.last_error_code = error_code
        record_audit_event(
            db,
            actor_user_id=None,
            company_id=claim.company_id,
            action=(
                "document.promotion_retry_scheduled"
                if job.status == "queued"
                else "document.promotion_job_failed"
            ),
            entity_type="document_promotion_job",
            entity_id=job.id,
            details={
                "document_version_id": str(claim.document_version_id),
                "attempt_number": claim.attempt_number,
                "error_code": error_code,
                "retry_scheduled": job.status == "queued",
                "rescan_required": rescan_required,
            },
        )
    return True


def run_one_document_promotion(
    db: Session,
    provider: DocumentStorageProvider,
    readiness: PromotionReadinessAttestor,
    *,
    lease_seconds: int = DEFAULT_PROMOTION_LEASE_SECONDS,
) -> bool:
    """Claim, copy, independently verify and transactionally promote one object."""
    enqueue_ready_document_promotions(db)
    claim = claim_document_promotion_job(db, lease_seconds=lease_seconds)
    if claim is None:
        db.commit()
        return False
    db.commit()

    try:
        context = _load_context(db, claim)
        now = datetime.now(timezone.utc)
        _assert_context(context, claim, now=now)
        latest_generation = db.scalar(
            select(func.max(DocumentScanJob.scan_generation)).where(
                DocumentScanJob.company_id == claim.company_id,
                DocumentScanJob.document_version_id == claim.document_version_id,
                DocumentScanJob.object_sha256 == claim.object_sha256,
            )
        )
        if latest_generation != context.scan_job.scan_generation:
            raise PromotionEvidenceStale(
                "A newer scan generation superseded this result.",
                rescan_required=False,
            )
        db.commit()
        readiness.assert_ready(db, context.location, provider, now=now)
        if not provider.health_check():
            raise PromotionPrerequisiteUnavailable("Primary storage health check failed.")
        db.commit()
        try:
            quarantine_matches = provider.verify(
                claim.quarantine_storage_key,
                expected_size_bytes=claim.object_size_bytes,
                expected_sha256=claim.object_sha256,
            )
        except FileNotFoundError as exc:
            raise PromotionIntegrityMismatch(
                "The registered quarantine object is missing."
            ) from exc
        if not quarantine_matches:
            raise PromotionIntegrityMismatch("The quarantine object no longer matches its scan digest.")

        _write_or_reconcile_destination(provider, claim)

        # Re-check deployment attestations and all DB policy evidence after I/O.
        context = _load_context(db, claim)
        now = datetime.now(timezone.utc)
        _assert_context(context, claim, now=now)
        latest_generation = db.scalar(
            select(func.max(DocumentScanJob.scan_generation)).where(
                DocumentScanJob.company_id == claim.company_id,
                DocumentScanJob.document_version_id == claim.document_version_id,
                DocumentScanJob.object_sha256 == claim.object_sha256,
            )
        )
        if latest_generation != context.scan_job.scan_generation:
            raise PromotionEvidenceStale(
                "A newer scan generation superseded this result.",
                rescan_required=False,
            )
        db.commit()
        readiness.assert_ready(db, context.location, provider, now=now)
        if not provider.health_check():
            raise PromotionPrerequisiteUnavailable("Primary storage health check failed after copy.")
        db.commit()

        with db.begin():
            # Lock in a fixed order. No filesystem or network I/O occurs here.
            job = db.scalar(
                select(DocumentPromotionJob)
                .where(
                    DocumentPromotionJob.id == claim.job_id,
                    DocumentPromotionJob.company_id == claim.company_id,
                )
                .with_for_update()
            )
            document = db.scalar(
                select(Document).where(
                    Document.id == claim.document_id,
                    Document.company_id == claim.company_id,
                ).with_for_update()
            )
            version = db.scalar(
                select(DocumentVersion).where(
                    DocumentVersion.id == claim.document_version_id,
                    DocumentVersion.company_id == claim.company_id,
                    DocumentVersion.document_id == claim.document_id,
                ).with_for_update()
            )
            session = db.scalar(
                select(DocumentUploadSession).where(
                    DocumentUploadSession.id == claim.upload_session_id,
                    DocumentUploadSession.company_id == claim.company_id,
                ).with_for_update()
            )
            scan_job = db.scalar(
                select(DocumentScanJob).where(
                    DocumentScanJob.id == claim.scan_job_id,
                    DocumentScanJob.company_id == claim.company_id,
                ).with_for_update()
            )
            attempt = db.scalar(
                select(DocumentScanAttempt).where(
                    DocumentScanAttempt.id == claim.scan_attempt_id,
                    DocumentScanAttempt.company_id == claim.company_id,
                    DocumentScanAttempt.scan_job_id == claim.scan_job_id,
                )
            )
            location = db.scalar(
                select(DocumentStorageLocation).where(
                    DocumentStorageLocation.id == claim.storage_location_id,
                    DocumentStorageLocation.company_id == claim.company_id,
                ).with_for_update()
            )
            if any(item is None for item in (job, document, version, session, scan_job, attempt, location)):
                raise PromotionIntegrityMismatch("A promotion identity disappeared before commit.")

            locked_context = PromotionContext(
                job, document, version, session, scan_job, attempt, location
            )
            now = datetime.now(timezone.utc)
            _assert_context(locked_context, claim, now=now)

            latest_generation = db.scalar(
                select(func.max(DocumentScanJob.scan_generation)).where(
                    DocumentScanJob.company_id == claim.company_id,
                    DocumentScanJob.document_version_id == claim.document_version_id,
                    DocumentScanJob.object_sha256 == claim.object_sha256,
                )
            )
            if latest_generation != scan_job.scan_generation:
                raise PromotionEvidenceStale(
                    "A newer scan generation superseded this result.",
                    rescan_required=False,
                )

            existing_primary = db.scalar(
                select(DocumentStorageCopy)
                .where(
                    DocumentStorageCopy.company_id == claim.company_id,
                    DocumentStorageCopy.document_version_id == claim.document_version_id,
                    DocumentStorageCopy.copy_role == "primary",
                    DocumentStorageCopy.replication_status.not_in(("failed", "revoked")),
                )
                .with_for_update()
            )
            if existing_primary is not None:
                if (
                    existing_primary.storage_location_id != location.id
                    or existing_primary.storage_key != claim.destination_storage_key
                ):
                    raise PromotionIntegrityMismatch(
                        "A different active primary copy already exists for this version."
                    )
                target_copy = existing_primary
            else:
                # The per-location unique key also covers failed/revoked rows.
                # A failed row may be reconciled after verified read-back; a
                # revoked row is an explicit security decision and is never revived.
                target_copy = db.scalar(
                    select(DocumentStorageCopy)
                    .where(
                        DocumentStorageCopy.company_id == claim.company_id,
                        DocumentStorageCopy.document_version_id == claim.document_version_id,
                        DocumentStorageCopy.storage_location_id == location.id,
                        DocumentStorageCopy.copy_role == "primary",
                    )
                    .with_for_update()
                )
                if target_copy is not None:
                    if target_copy.replication_status == "revoked":
                        raise PromotionIntegrityMismatch(
                            "The primary copy at this location was explicitly revoked."
                        )
                    if target_copy.storage_key != claim.destination_storage_key:
                        raise PromotionIntegrityMismatch(
                            "The existing primary-copy record points to a different object."
                        )
                else:
                    target_copy = DocumentStorageCopy(
                        company_id=claim.company_id,
                        document_version_id=claim.document_version_id,
                        storage_location_id=location.id,
                        storage_key=claim.destination_storage_key,
                        copy_role="primary",
                        replication_status="verified",
                        checksum_verified_at=now,
                        last_verified_at=now,
                    )
                    db.add(target_copy)

            target_copy.replication_status = "verified"
            target_copy.checksum_verified_at = now
            target_copy.last_verified_at = now

            version.upload_status = "verified"
            session.status = "verified"
            job.status = "promoted"
            job.lease_token = None
            job.lease_expires_at = None
            job.promoted_at = now
            job.last_error_code = None
            record_audit_event(
                db,
                actor_user_id=None,
                company_id=claim.company_id,
                action="document.primary_copy_promoted",
                entity_type="document_promotion_job",
                entity_id=job.id,
                details={
                    "document_version_id": str(version.id),
                    "scan_attempt_id": str(attempt.id),
                    "storage_location_id": str(location.id),
                    "object_sha256": claim.object_sha256,
                    "object_size_bytes": claim.object_size_bytes,
                    "signature_database_built_at": (
                        attempt.signature_database_built_at.isoformat()
                        if attempt.signature_database_built_at else None
                    ),
                    "scanner_policy_version": job.scanner_policy_version,
                },
            )
        return True

    except PromotionEvidenceStale as exc:
        db.rollback()
        _record_failure(
            db, claim, error_code="scan_evidence_stale",
            retryable=False, rescan_required=exc.rescan_required,
        )
        return True
    except PromotionPrerequisiteUnavailable:
        db.rollback()
        _record_failure(
            db, claim, error_code="promotion_prerequisite_unavailable",
            retryable=True,
        )
        return True
    except PromotionIntegrityMismatch:
        db.rollback()
        _record_failure(
            db, claim, error_code="promotion_integrity_mismatch",
            retryable=False,
        )
        return True
    except (DocumentStorageUnavailable, FileNotFoundError, OSError):
        db.rollback()
        _record_failure(
            db, claim, error_code="primary_storage_unavailable",
            retryable=True,
        )
        return True
    except (InvalidStorageKey, DocumentObjectTooLarge):
        db.rollback()
        _record_failure(
            db, claim, error_code="primary_storage_key_or_size_invalid",
            retryable=False,
        )
        return True

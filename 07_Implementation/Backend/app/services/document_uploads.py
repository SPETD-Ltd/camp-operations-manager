"""Resumable, retry-safe document upload and quarantine services."""

from __future__ import annotations

import codecs
import hashlib
import os
import secrets
import zipfile
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Iterable
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import or_, select

from app.authorization import has_scoped_permission
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    Document,
    DocumentVersion,
    DocumentUploadChunk,
    DocumentUploadSession,
)
from app.security import CurrentAuth
from app.services.audit import record_audit_event
from app.services.document_storage import (
    DocumentObjectTooLarge,
    DocumentStorageProvider,
    InvalidStorageKey,
    StoredObject,
)


DEFAULT_MAX_FILE_BYTES = 100 * 1024 * 1024
DEFAULT_CHUNK_BYTES = 4 * 1024 * 1024
DEFAULT_SESSION_TTL_SECONDS = 2 * 60 * 60
MAX_ALLOWED_FILE_BYTES = 1024 * 1024 * 1024
MAX_ALLOWED_CHUNK_BYTES = 16 * 1024 * 1024


class UnsupportedDocumentType(ValueError):
    """The uploaded content is not in the supported document allowlist."""


@dataclass(frozen=True)
class DocumentUploadLimits:
    max_file_bytes: int
    chunk_bytes: int
    session_ttl_seconds: int


@dataclass(frozen=True)
class UploadChunkReceipt:
    chunk: DocumentUploadChunk
    duplicate: bool
    received_size_bytes: int
    next_chunk_number: int


@dataclass(frozen=True)
class CompletedUpload:
    session: DocumentUploadSession
    version: DocumentVersion
    stored_object: StoredObject
    completed_now: bool


def _bounded_env_int(
    name: str,
    default: int,
    *,
    minimum: int,
    maximum: int,
) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer.") from exc
    if not minimum <= value <= maximum:
        raise RuntimeError(
            f"{name} must be between {minimum} and {maximum}."
        )
    return value


def get_document_upload_limits() -> DocumentUploadLimits:
    max_file_bytes = _bounded_env_int(
        "DOCUMENT_UPLOAD_MAX_BYTES",
        DEFAULT_MAX_FILE_BYTES,
        minimum=1,
        maximum=MAX_ALLOWED_FILE_BYTES,
    )
    chunk_bytes = _bounded_env_int(
        "DOCUMENT_UPLOAD_CHUNK_BYTES",
        DEFAULT_CHUNK_BYTES,
        minimum=64 * 1024,
        maximum=MAX_ALLOWED_CHUNK_BYTES,
    )
    ttl = _bounded_env_int(
        "DOCUMENT_UPLOAD_SESSION_TTL_SECONDS",
        DEFAULT_SESSION_TTL_SECONDS,
        minimum=300,
        maximum=24 * 60 * 60,
    )
    if chunk_bytes > max_file_bytes:
        raise RuntimeError(
            "DOCUMENT_UPLOAD_CHUNK_BYTES cannot exceed DOCUMENT_UPLOAD_MAX_BYTES."
        )
    return DocumentUploadLimits(
        max_file_bytes=max_file_bytes,
        chunk_bytes=chunk_bytes,
        session_ttl_seconds=ttl,
    )


def create_document_upload_session(
    db: Session,
    auth: CurrentAuth,
    document: Document,
    version: DocumentVersion,
    *,
    expected_size_bytes: int,
    expected_sha256: str | None,
    limits: DocumentUploadLimits,
    originating_device_id: UUID | None = None,
) -> DocumentUploadSession:
    if document.status != "active":
        raise HTTPException(
            status_code=409,
            detail="Archived or withdrawn documents cannot receive uploads.",
        )
    if version.company_id != document.company_id or version.document_id != document.id:
        raise HTTPException(status_code=404, detail="Document version not found.")
    if version.upload_status not in {"pending_upload", "failed"}:
        raise HTTPException(
            status_code=409,
            detail="This document version is not available for a new upload.",
        )
    if not 1 <= expected_size_bytes <= limits.max_file_bytes:
        raise HTTPException(
            status_code=413,
            detail="The file size is outside the configured upload limit.",
        )
    if expected_sha256 is not None:
        expected_sha256 = expected_sha256.lower()
        if (
            len(expected_sha256) != 64
            or any(character not in "0123456789abcdef" for character in expected_sha256)
        ):
            raise HTTPException(status_code=422, detail="Invalid SHA-256 checksum.")

    now = datetime.now(timezone.utc)
    session = DocumentUploadSession(
        company_id=document.company_id,
        document_id=document.id,
        document_version_id=version.id,
        created_by_user_id=auth.user.id,
        originating_device_id=originating_device_id,
        status="open",
        expected_size_bytes=expected_size_bytes,
        expected_sha256=expected_sha256,
        max_chunk_size_bytes=limits.chunk_bytes,
        received_size_bytes=0,
        next_chunk_number=0,
        expires_at=now + timedelta(seconds=limits.session_ttl_seconds),
    )
    version.upload_status = "uploading"
    db.add(session)
    try:
        db.flush()
        return session
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An active upload session already exists for this version.",
        ) from exc


def _session_for_update(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    document_id: UUID,
    session_id: UUID,
) -> DocumentUploadSession:
    session = db.scalar(
        select(DocumentUploadSession)
        .where(
            DocumentUploadSession.id == session_id,
            DocumentUploadSession.company_id == company_id,
            DocumentUploadSession.document_id == document_id,
        )
        .with_for_update()
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Upload session not found.")
    if (
        session.created_by_user_id != auth.user.id
        and not has_scoped_permission(
            db, auth, company_id, "documents.manage"
        )
    ):
        raise HTTPException(status_code=404, detail="Upload session not found.")
    return session


def _version_for_session(
    db: Session, session: DocumentUploadSession, *, lock: bool = False
) -> DocumentVersion:
    statement = select(DocumentVersion).where(
        DocumentVersion.id == session.document_version_id,
        DocumentVersion.company_id == session.company_id,
        DocumentVersion.document_id == session.document_id,
    )
    if lock:
        statement = statement.with_for_update()
    version = db.scalar(statement)
    if version is None:
        raise HTTPException(status_code=404, detail="Document version not found.")
    return version


def _verify_chunk_object(
    provider: DocumentStorageProvider, chunk: DocumentUploadChunk
) -> bool:
    try:
        return provider.verify(
            chunk.storage_key,
            expected_size_bytes=chunk.size_bytes,
            expected_sha256=chunk.sha256_checksum,
        )
    except FileNotFoundError:
        return False


def receive_document_upload_chunk(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    document_id: UUID,
    session_id: UUID,
    chunk_number: int,
    content: bytes,
    provider: DocumentStorageProvider,
) -> UploadChunkReceipt:
    session = _session_for_update(
        db, auth, company_id, document_id, session_id
    )
    now = datetime.now(timezone.utc)
    if session.status != "open":
        raise HTTPException(status_code=409, detail="Upload session is not open.")
    if now >= session.expires_at:
        version = _version_for_session(db, session, lock=True)
        session.status = "expired"
        version.upload_status = "failed"
        db.commit()
        raise HTTPException(status_code=410, detail="Upload session has expired.")
    if not content:
        raise HTTPException(status_code=422, detail="Upload chunks cannot be empty.")
    if len(content) > session.max_chunk_size_bytes:
        raise HTTPException(status_code=413, detail="Upload chunk is too large.")

    digest = hashlib.sha256(content).hexdigest()

    if chunk_number < session.next_chunk_number:
        existing = db.scalar(
            select(DocumentUploadChunk).where(
                DocumentUploadChunk.company_id == company_id,
                DocumentUploadChunk.upload_session_id == session.id,
                DocumentUploadChunk.chunk_number == chunk_number,
            )
        )
        if (
            existing is None
            or existing.size_bytes != len(content)
            or not secrets.compare_digest(existing.sha256_checksum, digest)
            or not _verify_chunk_object(provider, existing)
        ):
            raise HTTPException(
                status_code=409,
                detail="The repeated upload chunk does not match its original receipt.",
            )
        return UploadChunkReceipt(
            chunk=existing,
            duplicate=True,
            received_size_bytes=session.received_size_bytes,
            next_chunk_number=session.next_chunk_number,
        )

    if chunk_number != session.next_chunk_number:
        raise HTTPException(
            status_code=409,
            detail=f"Expected upload chunk {session.next_chunk_number}.",
        )
    if session.received_size_bytes + len(content) > session.expected_size_bytes:
        raise HTTPException(
            status_code=413,
            detail="Upload chunk exceeds the declared file size.",
        )
    if (
        session.received_size_bytes + len(content) < session.expected_size_bytes
        and len(content) != session.max_chunk_size_bytes
    ):
        raise HTTPException(
            status_code=422,
            detail="Non-final chunks must use the configured chunk size.",
        )

    storage_key = (
        f"staging/{company_id}/{session.id}/{chunk_number:08d}.chunk"
    )
    try:
        stored = provider.write_atomic(
            storage_key,
            (content,),
            max_bytes=session.max_chunk_size_bytes,
        )
    except FileExistsError:
        if not provider.verify(
            storage_key,
            expected_size_bytes=len(content),
            expected_sha256=digest,
        ):
            raise HTTPException(
                status_code=409,
                detail="A conflicting staged chunk already exists.",
            )
        stored = StoredObject(size_bytes=len(content), sha256=digest)
    except DocumentObjectTooLarge as exc:
        raise HTTPException(status_code=413, detail=str(exc)) from exc

    chunk = DocumentUploadChunk(
        company_id=company_id,
        upload_session_id=session.id,
        chunk_number=chunk_number,
        offset_bytes=session.received_size_bytes,
        size_bytes=stored.size_bytes,
        sha256_checksum=stored.sha256,
        storage_key=storage_key,
    )
    db.add(chunk)
    session.received_size_bytes += stored.size_bytes
    session.next_chunk_number += 1
    try:
        db.flush()
        db.commit()
        db.refresh(chunk)
        db.refresh(session)
    except Exception:
        db.rollback()
        # Storage and PostgreSQL cannot share a transaction. If the receipt
        # did not commit, remove the just-written object where possible. A
        # later orphan sweeper remains the recovery path if the mount is down.
        try:
            provider.delete(storage_key)
        except (FileNotFoundError, OSError):
            pass
        raise

    return UploadChunkReceipt(
        chunk=chunk,
        duplicate=False,
        received_size_bytes=session.received_size_bytes,
        next_chunk_number=session.next_chunk_number,
    )


def _hash_stored_object(
    provider: DocumentStorageProvider, storage_key: str
) -> StoredObject:
    digest = hashlib.sha256()
    total = 0
    with provider.open_read(storage_key) as stream:
        while chunk := stream.read(1024 * 1024):
            total += len(chunk)
            digest.update(chunk)
    return StoredObject(size_bytes=total, sha256=digest.hexdigest())


def _hash_chunk_sequence(
    provider: DocumentStorageProvider,
    chunks: list[DocumentUploadChunk],
) -> StoredObject:
    digest = hashlib.sha256()
    total = 0
    for chunk in chunks:
        chunk_digest = hashlib.sha256()
        chunk_size = 0
        with provider.open_read(chunk.storage_key) as stream:
            while data := stream.read(1024 * 1024):
                chunk_size += len(data)
                chunk_digest.update(data)
                digest.update(data)
        if (
            chunk_size != chunk.size_bytes
            or not secrets.compare_digest(
                chunk_digest.hexdigest(), chunk.sha256_checksum
            )
        ):
            raise UnsupportedDocumentType(
                "A staged upload chunk failed its checksum verification."
            )
        total += chunk_size
    return StoredObject(size_bytes=total, sha256=digest.hexdigest())


def _chunk_stream(
    provider: DocumentStorageProvider,
    chunks: list[DocumentUploadChunk],
) -> Iterable[bytes]:
    for chunk in chunks:
        with provider.open_read(chunk.storage_key) as stream:
            while data := stream.read(1024 * 1024):
                yield data


def _zip_office_mime(
    provider: DocumentStorageProvider,
    storage_key: str,
    suffix: str,
) -> str:
    expected = {
        ".docx": (
            "word/document.xml",
            "wordprocessingml.document.main+xml",
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ),
        ".xlsx": (
            "xl/workbook.xml",
            "spreadsheetml.sheet.main+xml",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        ),
        ".pptx": (
            "ppt/presentation.xml",
            "presentationml.presentation.main+xml",
            "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        ),
    }
    if suffix not in expected:
        raise UnsupportedDocumentType("Unsupported archive or compressed file.")

    required_part, required_content_type, mime_type = expected[suffix]
    with provider.open_read(storage_key) as stream:
        try:
            with zipfile.ZipFile(stream) as archive:
                infos = archive.infolist()
                if not 1 <= len(infos) <= 10000:
                    raise UnsupportedDocumentType("Office archive entry count is invalid.")
                total_uncompressed = 0
                names: set[str] = set()
                for info in infos:
                    name = info.filename
                    path_parts = name.rstrip("/").split("/")
                    if (
                        name.startswith("/")
                        or "\\" in name
                        or any(part in {"", ".", ".."} for part in path_parts)
                    ):
                        raise UnsupportedDocumentType("Office archive contains an unsafe path.")
                    if info.flag_bits & 0x1:
                        raise UnsupportedDocumentType("Encrypted Office archives are not accepted.")
                    total_uncompressed += info.file_size
                    if total_uncompressed > 1024 * 1024 * 1024:
                        raise UnsupportedDocumentType("Office archive expands beyond the safety limit.")
                    names.add(name)
                if required_part not in names or "[Content_Types].xml" not in names:
                    raise UnsupportedDocumentType("Office archive structure is invalid.")
                content_types_info = archive.getinfo("[Content_Types].xml")
                if content_types_info.file_size > 1024 * 1024:
                    raise UnsupportedDocumentType("Office content-type metadata is too large.")
                content_types = archive.read("[Content_Types].xml")
                if required_content_type.encode("ascii") not in content_types:
                    raise UnsupportedDocumentType("Office archive content type does not match its extension.")
        except (zipfile.BadZipFile, KeyError, OSError) as exc:
            raise UnsupportedDocumentType("Invalid Office archive.") from exc
    return mime_type


def detect_document_mime(
    provider: DocumentStorageProvider,
    storage_key: str,
    original_filename: str,
) -> str:
    suffix = os.path.splitext(original_filename.casefold())[1]
    with provider.open_read(storage_key) as stream:
        prefix = stream.read(32)

    signatures = (
        (prefix.startswith(b"%PDF-"), ".pdf", "application/pdf"),
        (prefix.startswith(b"\xff\xd8\xff"), ".jpg", "image/jpeg"),
        (prefix.startswith(b"\x89PNG\r\n\x1a\n"), ".png", "image/png"),
        (prefix.startswith((b"GIF87a", b"GIF89a")), ".gif", "image/gif"),
        (
            len(prefix) >= 12 and prefix[:4] == b"RIFF" and prefix[8:12] == b"WEBP",
            ".webp",
            "image/webp",
        ),
        (len(prefix) >= 8 and prefix[4:8] == b"ftyp", ".mp4", "video/mp4"),
    )
    for matches, expected_suffix, mime_type in signatures:
        if matches:
            aliases = {
                ".jpg": {".jpg", ".jpeg"},
            }.get(expected_suffix, {expected_suffix})
            if suffix not in aliases:
                raise UnsupportedDocumentType(
                    "The filename extension does not match the file content."
                )
            return mime_type

    if prefix.startswith(b"PK\x03\x04"):
        return _zip_office_mime(provider, storage_key, suffix)

    if suffix in {".txt", ".csv", ".log", ".md"}:
        decoder = codecs.getincrementaldecoder("utf-8")("strict")
        try:
            with provider.open_read(storage_key) as stream:
                while chunk := stream.read(1024 * 1024):
                    if b"\x00" in chunk:
                        raise UnsupportedDocumentType("Text files cannot contain NUL bytes.")
                    decoder.decode(chunk)
                decoder.decode(b"", final=True)
        except UnicodeDecodeError as exc:
            raise UnsupportedDocumentType("Text documents must be valid UTF-8.") from exc
        return "text/plain"

    raise UnsupportedDocumentType("The uploaded file type is not supported.")


def complete_document_upload_session(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    document_id: UUID,
    session_id: UUID,
    provider: DocumentStorageProvider,
) -> CompletedUpload:
    session = _session_for_update(
        db, auth, company_id, document_id, session_id
    )
    version = _version_for_session(db, session, lock=True)

    if session.status in {"quarantined", "verified"}:
        if not session.quarantine_storage_key:
            raise HTTPException(
                status_code=500,
                detail="Completed upload session is missing its quarantine object.",
            )
        stored = _hash_stored_object(provider, session.quarantine_storage_key)
        return CompletedUpload(
            session=session,
            version=version,
            stored_object=stored,
            completed_now=False,
        )

    if session.status == "open":
        now = datetime.now(timezone.utc)
        if now >= session.expires_at:
            session.status = "expired"
            version.upload_status = "failed"
            db.commit()
            raise HTTPException(status_code=410, detail="Upload session has expired.")
        if (
            session.received_size_bytes != session.expected_size_bytes
            or session.next_chunk_number <= 0
        ):
            raise HTTPException(
                status_code=409,
                detail="The declared file has not been completely uploaded.",
            )
    elif session.status != "assembling":
        raise HTTPException(status_code=409, detail="Upload session cannot be completed.")

    chunks = db.scalars(
        select(DocumentUploadChunk)
        .where(
            DocumentUploadChunk.company_id == company_id,
            DocumentUploadChunk.upload_session_id == session.id,
        )
        .order_by(DocumentUploadChunk.chunk_number)
    ).all()
    if len(chunks) != session.next_chunk_number:
        raise HTTPException(
            status_code=409,
            detail="Upload chunk receipts are incomplete.",
        )

    expected_offset = 0
    for index, chunk in enumerate(chunks):
        if chunk.chunk_number != index or chunk.offset_bytes != expected_offset:
            raise HTTPException(
                status_code=409,
                detail="Upload chunk receipts are not contiguous.",
            )
        expected_offset += chunk.size_bytes
    if expected_offset != session.expected_size_bytes:
        raise HTTPException(
            status_code=409,
            detail="Upload chunk receipts do not match the declared file size.",
        )

    try:
        chunk_sequence = _hash_chunk_sequence(provider, chunks)
    except (FileNotFoundError, OSError, UnsupportedDocumentType) as exc:
        session.status = "failed"
        version.upload_status = "failed"
        db.commit()
        raise HTTPException(
            status_code=409,
            detail="A staged upload chunk is missing or failed verification.",
        ) from exc
    if (
        chunk_sequence.size_bytes != session.expected_size_bytes
        or (
            session.expected_sha256 is not None
            and not secrets.compare_digest(
                chunk_sequence.sha256, session.expected_sha256
            )
        )
    ):
        session.status = "failed"
        version.upload_status = "failed"
        db.commit()
        raise HTTPException(
            status_code=422,
            detail="The staged upload does not match the declared file size or checksum.",
        )

    if session.status == "open":
        session.status = "assembling"
        db.commit()

    quarantine_key = (
        f"quarantine/{company_id}/{session.id}/source.blob"
    )
    try:
        try:
            stored = provider.write_atomic(
                quarantine_key,
                _chunk_stream(provider, chunks),
                max_bytes=session.expected_size_bytes,
            )
        except FileExistsError:
            # A previous completion attempt may have atomically written the
            # quarantine object before the database transaction committed.
            stored = _hash_stored_object(provider, quarantine_key)

        if (
            stored.size_bytes != chunk_sequence.size_bytes
            or not secrets.compare_digest(stored.sha256, chunk_sequence.sha256)
        ):
            raise UnsupportedDocumentType(
                "Assembled quarantine object does not match the verified chunk sequence."
            )

        mime_type = detect_document_mime(
            provider,
            quarantine_key,
            version.original_filename,
        )
    except DocumentObjectTooLarge as exc:
        session.status = "failed"
        version.upload_status = "failed"
        db.commit()
        try:
            provider.delete(quarantine_key)
        except FileNotFoundError:
            pass
        raise HTTPException(status_code=413, detail=str(exc)) from exc
    except (UnsupportedDocumentType, FileNotFoundError, OSError) as exc:
        session.status = "failed"
        version.upload_status = "failed"
        db.commit()
        try:
            provider.delete(quarantine_key)
        except FileNotFoundError:
            pass
        raise HTTPException(status_code=415, detail=str(exc)) from exc

    session.status = "quarantined"
    session.quarantine_storage_key = quarantine_key
    session.quarantined_at = datetime.now(timezone.utc)
    version.upload_status = "quarantined"
    version.mime_type = mime_type
    version.file_size_bytes = stored.size_bytes
    version.sha256_checksum = stored.sha256
    version.uploaded_at = datetime.now(timezone.utc)
    version.uploaded_by_user_id = auth.user.id
    db.flush()
    return CompletedUpload(
        session=session,
        version=version,
        stored_object=stored,
        completed_now=True,
    )


def cleanup_document_upload_storage(
    db: Session,
    provider: DocumentStorageProvider,
    *,
    company_id: UUID | None = None,
    now: datetime | None = None,
    batch_size: int = 500,
    assembling_grace: timedelta = timedelta(hours=1),
) -> dict[str, int]:
    """Expire abandoned sessions and remove staged objects in bounded batches.

    Upload session/chunk receipts remain immutable audit evidence. Only the
    physical staging objects are removed. Registered quarantine objects are
    preserved; only unregistered orphan objects from failed/expired sessions
    are removed.
    The caller owns the database transaction.
    """
    if not 1 <= batch_size <= 5000:
        raise ValueError(
            "Document upload cleanup batch size must be between 1 and 5000."
        )
    if (
        assembling_grace < timedelta(minutes=5)
        or assembling_grace > timedelta(days=1)
    ):
        raise ValueError("Assembly cleanup grace must be between 5 minutes and 1 day.")

    now = now or datetime.now(timezone.utc)
    stale_assembling_before = now - assembling_grace
    session_statement = select(DocumentUploadSession).where(
        or_(
            (
                (DocumentUploadSession.status == "open")
                & (DocumentUploadSession.expires_at <= now)
            ),
            (
                (DocumentUploadSession.status == "assembling")
                & (
                    DocumentUploadSession.expires_at
                    <= stale_assembling_before
                )
            ),
        )
    )
    if company_id is not None:
        session_statement = session_statement.where(
            DocumentUploadSession.company_id == company_id
        )
    candidates = db.scalars(
        session_statement
        .order_by(
            DocumentUploadSession.expires_at,
            DocumentUploadSession.id,
        )
        .limit(batch_size)
        .with_for_update(skip_locked=True)
    ).all()

    expired_count = 0
    failed_assembly_count = 0
    for session in candidates:
        previous_status = session.status
        if previous_status == "open":
            session.status = "expired"
            action = "document.upload_session_expired"
            reason = "session_expired"
            expired_count += 1
        else:
            session.status = "failed"
            action = "document.upload_session_failed"
            reason = "stale_assembly_recovery"
            failed_assembly_count += 1

        version = db.scalar(
            select(DocumentVersion)
            .where(
                DocumentVersion.id == session.document_version_id,
                DocumentVersion.company_id == session.company_id,
                DocumentVersion.document_id == session.document_id,
            )
            .with_for_update()
        )
        if version is not None and version.upload_status in {
            "pending_upload", "uploading"
        }:
            version.upload_status = "failed"

        record_audit_event(
            db,
            actor_user_id=None,
            company_id=session.company_id,
            action=action,
            entity_type="document_upload_session",
            entity_id=session.id,
            details={
                "reason": reason,
                "received_size_bytes": session.received_size_bytes,
                "expected_size_bytes": session.expected_size_bytes,
                "cleanup_job": True,
            },
        )

    db.flush()

    chunk_statement = (
        select(DocumentUploadChunk)
        .join(
            DocumentUploadSession,
            (DocumentUploadSession.id == DocumentUploadChunk.upload_session_id)
            & (
                DocumentUploadSession.company_id
                == DocumentUploadChunk.company_id
            ),
        )
        .where(
            DocumentUploadSession.status.in_(
                ("quarantined", "verified", "failed", "expired")
            ),
            DocumentUploadChunk.storage_deleted_at.is_(None),
        )
    )
    if company_id is not None:
        chunk_statement = chunk_statement.where(
            DocumentUploadSession.company_id == company_id
        )
    chunk_candidates = db.scalars(
        chunk_statement
        .order_by(
            DocumentUploadChunk.received_at,
            DocumentUploadChunk.id,
        )
        .limit(batch_size)
        .with_for_update(of=DocumentUploadChunk, skip_locked=True)
    ).all()

    chunks_deleted = 0
    storage_errors = 0
    for chunk in chunk_candidates:
        try:
            provider.delete(chunk.storage_key)
        except FileNotFoundError:
            pass
        except (OSError, InvalidStorageKey):
            storage_errors += 1
            continue
        chunk.storage_deleted_at = now
        chunks_deleted += 1

    quarantine_statement = select(DocumentUploadSession).where(
        DocumentUploadSession.status.in_(("failed", "expired")),
        DocumentUploadSession.quarantine_cleanup_completed_at.is_(None),
    )
    if company_id is not None:
        quarantine_statement = quarantine_statement.where(
            DocumentUploadSession.company_id == company_id
        )
    quarantine_candidates = db.scalars(
        quarantine_statement
        .order_by(
            DocumentUploadSession.created_at,
            DocumentUploadSession.id,
        )
        .limit(batch_size)
        .with_for_update(skip_locked=True)
    ).all()

    quarantine_cleanup_completed = 0
    orphan_quarantine_objects_deleted = 0
    for session in quarantine_candidates:
        # A registered quarantine key is authoritative evidence, even if a
        # later scanner or reviewer moves the session to failed. Only remove
        # the deterministic path when the DB never recorded a quarantine key.
        if session.quarantine_storage_key is None:
            quarantine_key = (
                f"quarantine/{session.company_id}/{session.id}/source.blob"
            )
            try:
                provider.delete(quarantine_key)
            except FileNotFoundError:
                pass
            except (OSError, InvalidStorageKey):
                storage_errors += 1
                continue
            orphan_quarantine_objects_deleted += 1
        session.quarantine_cleanup_completed_at = now
        quarantine_cleanup_completed += 1

    return {
        "expired_count": expired_count,
        "failed_assembly_count": failed_assembly_count,
        "chunks_deleted": chunks_deleted,
        "quarantine_cleanup_completed": quarantine_cleanup_completed,
        "orphan_quarantine_objects_deleted": orphan_quarantine_objects_deleted,
        "storage_errors": storage_errors,
    }

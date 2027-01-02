import hashlib
import re
from datetime import datetime, timedelta, timezone
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy import exists, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.authorization import has_scoped_permission, require_company_permission
from app.database import get_db
from app.models import (
    Document,
    DocumentAttachment,
    DocumentVersion,
    DocumentStorageCopy,
    DocumentStorageLocation,
    DocumentUploadSession,
    DocumentUploadChunk,
    ReferenceDataItem,
    SafetyIncidentEvent,
)
from app.request_context import get_client_ip
from app.schemas.documents import (
    DocumentArchive,
    DocumentClassificationUpdate,
    DocumentCreate,
    DocumentRead,
    DocumentUpdate,
    DocumentVersionCreate,
    DocumentVersionRead,
    DocumentAttachmentCreate,
    DocumentAttachmentDetach,
    DocumentAttachmentRead,
    DocumentUploadSessionCreate,
    DocumentUploadSessionRead,
)
from app.security import CurrentAuth, get_current_auth
from app.services.audit import record_audit_event
from app.services.document_access import (
    require_document_read_access,
    resolve_document_target,
)
from app.services.document_storage import (
    DocumentStorageUnavailable,
    LocalFilesystemDocumentStorage,
)
from app.services.document_scan_jobs import enqueue_document_scan
from app.services.document_uploads import (
    complete_document_upload_session,
    get_document_upload_limits,
    receive_document_upload_chunk,
)


router = APIRouter(
    prefix="/companies/{company_id}/documents",
    tags=["Documents"],
)


def _audit(db, auth, request, company_id, action, entity_type, entity_id, details):
    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=company_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        details=details,
        ip_address=get_client_ip(request) if request is not None else None,
        user_agent=(
            request.headers.get("user-agent", "")[:500] or None
            if request is not None else None
        ),
    )


def _get_document(db, company_id, document_id, *, lock=False):
    statement = select(Document).where(
        Document.id == document_id,
        Document.company_id == company_id,
    )
    if lock:
        statement = statement.with_for_update()
    document = db.scalar(statement)
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found.")
    return document


def _all_attachment_targets_visible(db, auth, document):
    attachments = db.scalars(
        select(DocumentAttachment).where(
            DocumentAttachment.company_id == document.company_id,
            DocumentAttachment.document_id == document.id,
            DocumentAttachment.detached_at.is_(None),
        )
    ).all()
    for attachment in attachments:
        try:
            resolve_document_target(
                db,
                auth,
                document.company_id,
                attachment.target_record_type,
                attachment.target_record_id,
                action="read",
            )
        except HTTPException as exc:
            if exc.status_code == 404:
                return False
            raise
    return True


def _require_visible_document(db, auth, document):
    require_document_read_access(db, auth, document)
    if not _all_attachment_targets_visible(db, auth, document):
        raise HTTPException(status_code=404, detail="Document not found.")


def _document_payload(
    db, auth, document, *, can_manage=None, can_audit=None
):
    payload = DocumentRead.model_validate(document).model_dump()
    if can_manage is None:
        can_manage = has_scoped_permission(
            db, auth, document.company_id, "documents.manage"
        )
    if can_audit is None:
        can_audit = has_scoped_permission(
            db, auth, document.company_id, "documents.audit.read"
        )
    if not can_manage:
        payload["description"] = None
    if not can_audit:
        payload["created_by_user_id"] = None
    return payload


def _version_payload(db, auth, version, *, can_audit=None):
    payload = DocumentVersionRead.model_validate(version).model_dump()
    if can_audit is None:
        can_audit = has_scoped_permission(
            db, auth, version.company_id, "documents.audit.read"
        )
    if not can_audit:
        payload["created_by_user_id"] = None
        payload["uploaded_by_user_id"] = None
        payload["change_reason"] = None
    return payload


def _record_sensitive_metadata_access(db, auth, request, document, access_type):
    if document.confidentiality not in {"confidential", "restricted"}:
        return
    _audit(
        db,
        auth,
        request,
        document.company_id,
        "document.sensitive_metadata_accessed",
        "document",
        document.id,
        {
            "confidentiality": document.confidentiality,
            "access_type": access_type,
        },
    )


def _validate_category(db, company_id, category_id, category_item_id):
    if (category_id is None) != (category_item_id is None):
        raise HTTPException(
            status_code=422,
            detail="A document category and category item must be supplied together.",
        )
    if category_id is None:
        return
    item = db.scalar(
        select(ReferenceDataItem).where(
            ReferenceDataItem.id == category_item_id,
            ReferenceDataItem.company_id == company_id,
            ReferenceDataItem.category_id == category_id,
        )
    )
    if item is None:
        raise HTTPException(status_code=422, detail="Document category item not found.")


@router.get("", response_model=list[DocumentRead])
def list_standalone_documents(
    company_id: UUID,
    request: Request,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "documents.read")

    allowed_confidentiality = ["general", "internal"]
    if has_scoped_permission(
        db, auth, company_id, "documents.read.confidential"
    ):
        allowed_confidentiality.append("confidential")
    if has_scoped_permission(
        db, auth, company_id, "documents.read.restricted"
    ):
        allowed_confidentiality.append("restricted")

    active_attachment_exists = exists(
        select(DocumentAttachment.id).where(
            DocumentAttachment.company_id == Document.company_id,
            DocumentAttachment.document_id == Document.id,
            DocumentAttachment.detached_at.is_(None),
        )
    )
    records = db.scalars(
        select(Document)
        .where(
            Document.company_id == company_id,
            Document.status == "active",
            Document.confidentiality.in_(allowed_confidentiality),
            ~active_attachment_exists,
        )
        .order_by(Document.created_at.desc(), Document.id)
        .limit(limit)
        .offset(offset)
    ).all()
    for record in records:
        _record_sensitive_metadata_access(
            db, auth, request=request, document=record, access_type="metadata_list"
        )
    if any(
        record.confidentiality in {"confidential", "restricted"}
        for record in records
    ):
        db.commit()
    can_manage = has_scoped_permission(
        db, auth, company_id, "documents.manage"
    )
    can_audit = has_scoped_permission(
        db, auth, company_id, "documents.audit.read"
    )
    return [
        _document_payload(
            db, auth, record, can_manage=can_manage, can_audit=can_audit
        )
        for record in records
    ]


@router.post("", response_model=DocumentRead, status_code=201)
def create_document(
    company_id: UUID,
    payload: DocumentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "documents.create")
    require_company_permission(db, auth, company_id, "documents.read")
    require_company_permission(db, auth, company_id, "documents.upload")
    _validate_category(
        db, company_id, payload.category_id, payload.category_item_id
    )

    if payload.confidentiality in {"confidential", "restricted"}:
        require_company_permission(db, auth, company_id, "documents.manage")
        require_company_permission(
            db, auth, company_id, f"documents.read.{payload.confidentiality}"
        )
        if not payload.classification_reason:
            raise HTTPException(
                status_code=422,
                detail="A reason is required for elevated document confidentiality.",
            )

    document_id = uuid4()
    document = Document(
        id=document_id,
        company_id=company_id,
        title=payload.title,
        description=payload.description,
        category_id=payload.category_id,
        category_item_id=payload.category_item_id,
        confidentiality=payload.confidentiality,
        status="active",
        created_by_user_id=auth.user.id,
        captured_at=payload.captured_at,
        captured_by_user_id=auth.user.id if payload.captured_at else None,
    )
    version = DocumentVersion(
        company_id=company_id,
        document_id=document_id,
        version_number=1,
        original_filename=payload.original_filename,
        upload_status="pending_upload",
        captured_at=payload.captured_at,
        change_reason=payload.change_reason,
        created_by_user_id=auth.user.id,
    )
    db.add_all([document, version])
    try:
        db.flush()
        _audit(
            db,
            auth,
            request,
            company_id,
            "document.created",
            "document",
            document.id,
            {
                "confidentiality": document.confidentiality,
                "initial_version_id": str(version.id),
                "initial_upload_status": version.upload_status,
            },
        )
        if payload.classification_reason:
            _audit(
                db,
                auth,
                request,
                company_id,
                "document.confidentiality_set",
                "document",
                document.id,
                {
                    "confidentiality": document.confidentiality,
                    "reason": payload.classification_reason,
                },
            )
        db.commit()
        db.refresh(document)
        return _document_payload(db, auth, document)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="The document metadata conflicts with an existing record.",
        )
    except Exception:
        db.rollback()
        raise


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(
    company_id: UUID,
    document_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    document = _get_document(db, company_id, document_id)
    _require_visible_document(db, auth, document)
    _record_sensitive_metadata_access(
        db, auth, request, document, "metadata_detail"
    )
    if document.confidentiality in {"confidential", "restricted"}:
        db.commit()
    return _document_payload(db, auth, document)


@router.get("/{document_id}/versions", response_model=list[DocumentVersionRead])
def list_document_versions(
    company_id: UUID,
    document_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    document = _get_document(db, company_id, document_id)
    _require_visible_document(db, auth, document)
    _record_sensitive_metadata_access(
        db, auth, request, document, "version_metadata"
    )
    if document.confidentiality in {"confidential", "restricted"}:
        db.commit()
    versions = db.scalars(
        select(DocumentVersion)
        .where(
            DocumentVersion.company_id == company_id,
            DocumentVersion.document_id == document_id,
        )
        .order_by(DocumentVersion.version_number)
    ).all()
    can_audit = has_scoped_permission(
        db, auth, company_id, "documents.audit.read"
    )
    return [
        _version_payload(db, auth, version, can_audit=can_audit)
        for version in versions
    ]


@router.patch("/{document_id}", response_model=DocumentRead)
def update_document(
    company_id: UUID,
    document_id: UUID,
    payload: DocumentUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "documents.manage")
    document = _get_document(db, company_id, document_id, lock=True)
    _require_visible_document(db, auth, document)
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("title") is None:
        changes.pop("title")
    if not changes:
        return _document_payload(db, auth, document)
    for field, value in changes.items():
        setattr(document, field, value)
    try:
        _audit(
            db,
            auth,
            request,
            company_id,
            "document.metadata_updated",
            "document",
            document.id,
            {"changed_fields": sorted(changes)},
        )
        db.commit()
        db.refresh(document)
        return _document_payload(db, auth, document)
    except Exception:
        db.rollback()
        raise


@router.patch("/{document_id}/confidentiality", response_model=DocumentRead)
def update_document_confidentiality(
    company_id: UUID,
    document_id: UUID,
    payload: DocumentClassificationUpdate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "documents.manage")
    document = _get_document(db, company_id, document_id, lock=True)
    _require_visible_document(db, auth, document)
    if payload.confidentiality in {"confidential", "restricted"}:
        require_company_permission(
            db, auth, company_id, f"documents.read.{payload.confidentiality}"
        )
    previous = document.confidentiality
    if previous == payload.confidentiality:
        return _document_payload(db, auth, document)
    document.confidentiality = payload.confidentiality
    try:
        _audit(
            db,
            auth,
            request,
            company_id,
            "document.confidentiality_changed",
            "document",
            document.id,
            {
                "previous": previous,
                "new": document.confidentiality,
                "reason": payload.reason,
            },
        )
        db.commit()
        db.refresh(document)
        return _document_payload(db, auth, document)
    except Exception:
        db.rollback()
        raise


@router.post("/{document_id}/archive", response_model=DocumentRead)
def archive_document(
    company_id: UUID,
    document_id: UUID,
    payload: DocumentArchive,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "documents.archive")
    document = _get_document(db, company_id, document_id, lock=True)
    _require_visible_document(db, auth, document)
    if document.status != "active":
        raise HTTPException(status_code=409, detail="The document is no longer active.")
    document.status = payload.status
    try:
        cancelled_uploads = db.scalars(
            select(DocumentUploadSession)
            .where(
                DocumentUploadSession.company_id == company_id,
                DocumentUploadSession.document_id == document.id,
                DocumentUploadSession.status.in_(("open", "assembling")),
            )
            .order_by(DocumentUploadSession.id)
            .with_for_update()
        ).all()
        for upload_session in cancelled_uploads:
            version = db.scalar(
                select(DocumentVersion)
                .where(
                    DocumentVersion.id == upload_session.document_version_id,
                    DocumentVersion.company_id == company_id,
                    DocumentVersion.document_id == document.id,
                )
                .with_for_update()
            )
            if version is None:
                raise HTTPException(status_code=404, detail="Document version not found.")
            if version.upload_status == "uploading":
                version.upload_status = "failed"
            elif version.upload_status != "failed":
                raise HTTPException(
                    status_code=409,
                    detail="The open upload session and document version states are inconsistent.",
                )
            previous_upload_status = upload_session.status
            upload_session.status = "failed"
            _audit(
                db,
                auth,
                request,
                company_id,
                "document.upload_session_cancelled",
                "document_upload_session",
                upload_session.id,
                {
                    "document_id": str(document.id),
                    "document_version_id": str(version.id),
                    "previous_status": previous_upload_status,
                    "reason": "The document was archived or withdrawn.",
                },
            )

        _audit(
            db,
            auth,
            request,
            company_id,
            f"document.{payload.status}",
            "document",
            document.id,
            {
                "reason": payload.reason,
                "cancelled_upload_sessions": len(cancelled_uploads),
            },
        )
        db.commit()
        db.refresh(document)
        return _document_payload(db, auth, document)
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{document_id}/versions",
    response_model=DocumentVersionRead,
    status_code=201,
)
def create_document_version(
    company_id: UUID,
    document_id: UUID,
    payload: DocumentVersionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "documents.manage")
    require_company_permission(db, auth, company_id, "documents.read")
    document = _get_document(db, company_id, document_id, lock=True)
    _require_visible_document(db, auth, document)
    if document.status != "active":
        raise HTTPException(status_code=409, detail="A closed document cannot receive a new version.")
    current_number = db.scalar(
        select(func.max(DocumentVersion.version_number)).where(
            DocumentVersion.company_id == company_id,
            DocumentVersion.document_id == document_id,
        )
    ) or 0
    version = DocumentVersion(
        company_id=company_id,
        document_id=document_id,
        version_number=current_number + 1,
        original_filename=payload.original_filename,
        upload_status="pending_upload",
        captured_at=payload.captured_at,
        change_reason=payload.change_reason,
        created_by_user_id=auth.user.id,
    )
    db.add(version)
    try:
        db.flush()
        _audit(
            db,
            auth,
            request,
            company_id,
            "document.version_created",
            "document_version",
            version.id,
            {
                "document_id": str(document_id),
                "version_number": version.version_number,
                "upload_status": version.upload_status,
            },
        )
        db.commit()
        db.refresh(version)
        return _version_payload(db, auth, version)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="A concurrent version creation conflicted. Retry the request.",
        )
    except Exception:
        db.rollback()
        raise



@router.get(
    "/{document_id}/attachments",
    response_model=list[DocumentAttachmentRead],
)
def list_document_attachments(
    company_id: UUID,
    document_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    document = _get_document(db, company_id, document_id)
    _require_visible_document(db, auth, document)
    attachments = db.scalars(
        select(DocumentAttachment)
        .where(
            DocumentAttachment.company_id == company_id,
            DocumentAttachment.document_id == document_id,
            DocumentAttachment.detached_at.is_(None),
        )
        .order_by(DocumentAttachment.attached_at, DocumentAttachment.id)
    ).all()
    _record_sensitive_metadata_access(
        db, auth, request, document, "attachment_metadata"
    )
    if document.confidentiality in {"confidential", "restricted"}:
        db.commit()
    return [
        DocumentAttachmentRead.model_validate(item)
        for item in attachments
    ]


@router.post(
    "/{document_id}/attachments",
    response_model=DocumentAttachmentRead,
    status_code=201,
)
def attach_document(
    company_id: UUID,
    document_id: UUID,
    payload: DocumentAttachmentCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    document = _get_document(db, company_id, document_id, lock=True)
    require_company_permission(db, auth, company_id, "documents.read")
    require_company_permission(db, auth, company_id, "documents.attach")
    _require_visible_document(db, auth, document)
    if document.status != "active":
        raise HTTPException(
            status_code=409,
            detail="Archived or withdrawn documents cannot be attached.",
        )

    target = resolve_document_target(
        db,
        auth,
        company_id,
        payload.target_record_type,
        payload.target_record_id,
        action="attach",
    )
    allowed_purposes = {
        "project": {
            "project_evidence", "permit", "reference_material",
        },
        "operational_task": {
            "task_evidence", "inspection_evidence", "delivery_evidence",
            "completion_evidence", "permit", "work_instruction",
            "reference_material",
        },
        "safety_incident": {
            "incident_evidence", "investigation_evidence",
            "corrective_action_evidence",
        },
    }
    if payload.attachment_purpose not in allowed_purposes[target.target_record_type]:
        raise HTTPException(
            status_code=422,
            detail="This attachment purpose is not valid for the selected target type.",
        )
    version = db.scalar(
        select(DocumentVersion)
        .where(
            DocumentVersion.id == payload.document_version_id,
            DocumentVersion.company_id == company_id,
            DocumentVersion.document_id == document_id,
        )
        .with_for_update()
    )
    if version is None:
        raise HTTPException(status_code=404, detail="Document version not found.")
    if version.upload_status != "verified":
        raise HTTPException(
            status_code=409,
            detail="Only verified document versions can be attached.",
        )

    verified_primary_copy = db.scalar(
        select(DocumentStorageCopy.id)
        .join(
            DocumentStorageLocation,
            (DocumentStorageLocation.id == DocumentStorageCopy.storage_location_id)
            & (DocumentStorageLocation.company_id == DocumentStorageCopy.company_id),
        )
        .where(
            DocumentStorageCopy.company_id == company_id,
            DocumentStorageCopy.document_version_id == version.id,
            DocumentStorageCopy.copy_role == "primary",
            DocumentStorageCopy.replication_status == "verified",
            DocumentStorageCopy.checksum_verified_at.is_not(None),
            DocumentStorageCopy.last_verified_at.is_not(None),
            DocumentStorageLocation.is_primary.is_(True),
            DocumentStorageLocation.last_health_check_at.is_not(None),
            DocumentStorageLocation.is_active.is_(True),
            DocumentStorageLocation.health_status == "available",
        )
    )
    if verified_primary_copy is None:
        raise HTTPException(
            status_code=409,
            detail="The document version has no verified available primary storage copy.",
        )

    attachment = DocumentAttachment(
        company_id=company_id,
        document_id=document_id,
        document_version_id=version.id,
        target_record_type=target.target_record_type,
        target_record_id=target.target_record_id,
        attachment_purpose=payload.attachment_purpose,
        attached_by_user_id=auth.user.id,
    )
    db.add(attachment)
    if target.target_record_type == "safety_incident":
        latest_event_at = db.scalar(
            select(SafetyIncidentEvent.event_at)
            .where(
                SafetyIncidentEvent.company_id == company_id,
                SafetyIncidentEvent.incident_id == target.target_record_id,
            )
            .order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc())
            .limit(1)
        )
        now = datetime.now(timezone.utc)
        event_at = max(now, latest_event_at) if latest_event_at else now
        db.add(SafetyIncidentEvent(
            company_id=company_id,
            incident_id=target.target_record_id,
            event_type="evidence_linked",
            event_at=event_at,
            recorded_by_user_id=auth.user.id,
            details=(
                f"Document evidence linked: {document.title} "
                f"(document {document.id}, version {version.id}, "
                f"purpose {payload.attachment_purpose})."
            ),
        ))
    try:
        db.flush()
        _audit(
            db,
            auth,
            request,
            company_id,
            "document.attached",
            "document_attachment",
            attachment.id,
            {
                "document_id": str(document_id),
                "document_version_id": str(version.id),
                "target_record_type": target.target_record_type,
                "target_record_id": str(target.target_record_id),
                "attachment_purpose": attachment.attachment_purpose,
            },
        )
        db.commit()
        db.refresh(attachment)
        return DocumentAttachmentRead.model_validate(attachment)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="This document is already actively attached to that target.",
        )
    except Exception:
        db.rollback()
        raise


@router.post(
    "/{document_id}/attachments/{attachment_id}/detach",
    response_model=DocumentAttachmentRead,
)
def detach_document(
    company_id: UUID,
    document_id: UUID,
    attachment_id: UUID,
    payload: DocumentAttachmentDetach,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "documents.detach")
    document = _get_document(db, company_id, document_id, lock=True)
    require_document_read_access(db, auth, document)
    attachment = db.scalar(
        select(DocumentAttachment)
        .where(
            DocumentAttachment.id == attachment_id,
            DocumentAttachment.company_id == company_id,
            DocumentAttachment.document_id == document_id,
            DocumentAttachment.detached_at.is_(None),
        )
        .with_for_update()
    )
    if attachment is None:
        raise HTTPException(status_code=404, detail="Document attachment not found.")

    target = resolve_document_target(
        db,
        auth,
        company_id,
        attachment.target_record_type,
        attachment.target_record_id,
        action="attach",
    )
    from datetime import datetime, timezone

    attachment.detached_at = datetime.now(timezone.utc)
    attachment.detached_by_user_id = auth.user.id
    if target.target_record_type == "safety_incident":
        latest_event_at = db.scalar(
            select(SafetyIncidentEvent.event_at)
            .where(
                SafetyIncidentEvent.company_id == company_id,
                SafetyIncidentEvent.incident_id == target.target_record_id,
            )
            .order_by(SafetyIncidentEvent.event_at.desc(), SafetyIncidentEvent.id.desc())
            .limit(1)
        )
        now = datetime.now(timezone.utc)
        event_at = max(now, latest_event_at) if latest_event_at else now
        db.add(SafetyIncidentEvent(
            company_id=company_id,
            incident_id=target.target_record_id,
            event_type="note_added",
            event_at=event_at,
            recorded_by_user_id=auth.user.id,
            details=f"Document evidence link {attachment.id} detached: {payload.reason}",
        ))
    try:
        _audit(
            db,
            auth,
            request,
            company_id,
            "document.detached",
            "document_attachment",
            attachment.id,
            {
                "document_id": str(document_id),
                "target_record_type": target.target_record_type,
                "target_record_id": str(target.target_record_id),
                "reason": payload.reason,
            },
        )
        db.commit()
        db.refresh(attachment)
        return DocumentAttachmentRead.model_validate(attachment)
    except Exception:
        db.rollback()
        raise


# Uploads are deliberately chunked and bounded. A disconnected handheld can
# retry the last chunk without sending the entire file again.

def _document_storage():
    try:
        return LocalFilesystemDocumentStorage.from_environment()
    except DocumentStorageUnavailable as exc:
        raise HTTPException(
            status_code=503,
            detail="Document storage is not configured or safely available.",
        ) from exc


def _get_upload_session(
    db,
    auth,
    company_id,
    session_id,
    *,
    lock=False,
):
    session = db.scalar(
        select(DocumentUploadSession).where(
            DocumentUploadSession.id == session_id,
            DocumentUploadSession.company_id == company_id,
        )
    )
    if session is None:
        raise HTTPException(status_code=404, detail="Upload session not found.")

    # All upload mutations lock in document -> session -> version order. The
    # initial read only discovers the document key; re-read the session under
    # lock after acquiring its parent document lock.
    document = _get_document(db, company_id, session.document_id, lock=lock)
    if lock:
        session = db.scalar(
            select(DocumentUploadSession)
            .where(
                DocumentUploadSession.id == session_id,
                DocumentUploadSession.company_id == company_id,
                DocumentUploadSession.document_id == document.id,
            )
            .with_for_update()
        )
        if session is None:
            raise HTTPException(status_code=404, detail="Upload session not found.")

    _require_visible_document(db, auth, document)
    require_company_permission(db, auth, company_id, "documents.upload")
    if (
        session.created_by_user_id != auth.user.id
        and not has_scoped_permission(
            db, auth, company_id, "documents.manage"
        )
    ):
        raise HTTPException(status_code=404, detail="Upload session not found.")
    version = db.scalar(
        select(DocumentVersion).where(
            DocumentVersion.id == session.document_version_id,
            DocumentVersion.company_id == company_id,
            DocumentVersion.document_id == document.id,
        )
    )
    if version is None:
        raise HTTPException(status_code=404, detail="Document version not found.")
    return session, document, version


def _parse_content_range(value: str):
    match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", value or "")
    if match is None:
        raise HTTPException(
            status_code=400,
            detail="Content-Range must use bytes start-end/total.",
        )
    start, end, total = (int(part) for part in match.groups())
    if end < start or total <= end:
        raise HTTPException(status_code=400, detail="Invalid Content-Range.")
    return start, end, total, end - start + 1


@router.post(
    "/{document_id}/versions/{version_id}/upload-session",
    response_model=DocumentUploadSessionRead,
    status_code=201,
)
def create_document_upload_session(
    company_id: UUID,
    document_id: UUID,
    version_id: UUID,
    payload: DocumentUploadSessionCreate,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    require_company_permission(db, auth, company_id, "documents.upload")
    try:
        upload_limits = get_document_upload_limits()
    except RuntimeError as exc:
        raise HTTPException(
            status_code=503,
            detail="Document upload limits are not safely configured.",
        ) from exc
    if payload.expected_size_bytes > upload_limits.max_file_bytes:
        raise HTTPException(
            status_code=413,
            detail="The file exceeds the configured upload size limit.",
        )
    document = _get_document(db, company_id, document_id, lock=True)
    _require_visible_document(db, auth, document)
    if document.status != "active":
        raise HTTPException(
            status_code=409,
            detail="Archived or withdrawn documents cannot receive uploads.",
        )
    now = datetime.now(timezone.utc)
    existing = db.scalar(
        select(DocumentUploadSession)
        .where(
            DocumentUploadSession.company_id == company_id,
            DocumentUploadSession.document_version_id == version_id,
            DocumentUploadSession.status.in_(
                ("open", "assembling", "quarantined")
            ),
        )
        .with_for_update()
    )
    if existing is not None and existing.status == "open" and now >= existing.expires_at:
        version = db.scalar(
            select(DocumentVersion)
            .where(
                DocumentVersion.id == version_id,
                DocumentVersion.company_id == company_id,
                DocumentVersion.document_id == document_id,
            )
            .with_for_update()
        )
        if version is None:
            raise HTTPException(status_code=404, detail="Document version not found.")
        existing.status = "expired"
        version.upload_status = "failed"
        _audit(
            db,
            auth,
            request,
            company_id,
            "document.upload_session_expired",
            "document_upload_session",
            existing.id,
            {
                "document_id": str(document_id),
                "document_version_id": str(version_id),
                "received_size_bytes": existing.received_size_bytes,
            },
        )
        db.flush()
        existing = None
    if existing is not None:
        if (
            existing.created_by_user_id == auth.user.id
            and existing.expected_size_bytes == payload.expected_size_bytes
            and existing.expected_sha256 == payload.expected_sha256
        ):
            return existing
        raise HTTPException(
            status_code=409,
            detail="This document version already has an active upload session.",
        )

    version = db.scalar(
        select(DocumentVersion)
        .where(
            DocumentVersion.id == version_id,
            DocumentVersion.company_id == company_id,
            DocumentVersion.document_id == document_id,
        )
        .with_for_update()
    )
    if version is None:
        raise HTTPException(status_code=404, detail="Document version not found.")

    if version.upload_status not in {"pending_upload", "failed", "uploading"}:
        raise HTTPException(
            status_code=409,
            detail="This document version is not awaiting an upload.",
        )

    session = DocumentUploadSession(
        company_id=company_id,
        document_id=document_id,
        document_version_id=version_id,
        created_by_user_id=auth.user.id,
        status="open",
        expected_size_bytes=payload.expected_size_bytes,
        expected_sha256=payload.expected_sha256,
        max_chunk_size_bytes=upload_limits.chunk_bytes,
        received_size_bytes=0,
        next_chunk_number=0,
        expires_at=now + timedelta(seconds=upload_limits.session_ttl_seconds),
    )
    version.upload_status = "uploading"
    db.add(session)
    try:
        db.flush()
        _audit(
            db,
            auth,
            request,
            company_id,
            "document.upload_session_created",
            "document_upload_session",
            session.id,
            {
                "document_id": str(document_id),
                "document_version_id": str(version_id),
                "expected_size_bytes": payload.expected_size_bytes,
                "chunk_size_bytes": upload_limits.chunk_bytes,
                "expires_at": session.expires_at.isoformat(),
            },
        )
        db.commit()
        db.refresh(session)
        return session
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An upload session was created concurrently. Refresh and retry.",
        )
    except Exception:
        db.rollback()
        raise


@router.get(
    "/upload-sessions/{session_id}",
    response_model=DocumentUploadSessionRead,
)
def get_document_upload_session(
    company_id: UUID,
    session_id: UUID,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    session, _, _ = _get_upload_session(
        db, auth, company_id, session_id
    )
    return session


@router.put(
    "/upload-sessions/{session_id}/chunks/{chunk_number}",
)
async def put_document_upload_chunk(
    company_id: UUID,
    session_id: UUID,
    chunk_number: int,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    if chunk_number < 0:
        raise HTTPException(status_code=422, detail="Chunk number cannot be negative.")
    session, document, _ = _get_upload_session(
        db, auth, company_id, session_id, lock=True
    )
    if document.status != "active":
        raise HTTPException(
            status_code=409,
            detail="Archived or withdrawn documents cannot receive upload chunks.",
        )
    start, end, total, declared_size = _parse_content_range(
        request.headers.get("content-range", "")
    )
    declared_checksum = request.headers.get("x-chunk-sha256", "").lower()
    if not re.fullmatch(r"[0-9a-f]{64}", declared_checksum):
        raise HTTPException(
            status_code=400,
            detail="X-Chunk-SHA256 must contain a lowercase SHA-256 checksum.",
        )
    if total != session.expected_size_bytes:
        raise HTTPException(
            status_code=416,
            detail="Content-Range total does not match the upload session.",
        )
    if declared_size > session.max_chunk_size_bytes:
        raise HTTPException(status_code=413, detail="Upload chunk is too large.")
    if declared_size < session.max_chunk_size_bytes and end + 1 < total:
        raise HTTPException(
            status_code=422,
            detail="Only the final chunk may be smaller than the configured chunk size.",
        )
    if request.headers.get("content-length") is not None:
        try:
            content_length = int(request.headers["content-length"])
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid Content-Length.") from exc
        if content_length != declared_size:
            raise HTTPException(
                status_code=400,
                detail="Content-Length does not match Content-Range.",
            )

    existing = db.scalar(
        select(DocumentUploadChunk).where(
            DocumentUploadChunk.company_id == company_id,
            DocumentUploadChunk.upload_session_id == session.id,
            DocumentUploadChunk.chunk_number == chunk_number,
        )
    )
    expected_offset = (
        existing.offset_bytes if existing is not None
        else session.received_size_bytes
    )
    if start != expected_offset:
        raise HTTPException(
            status_code=409,
            detail="Content-Range offset does not match the upload ledger.",
        )

    body_parts = []
    received = 0
    async for body_part in request.stream():
        if not body_part:
            continue
        received += len(body_part)
        if received > declared_size:
            raise HTTPException(
                status_code=413,
                detail="The request body exceeds the declared chunk size.",
            )
        body_parts.append(body_part)
    if received != declared_size:
        raise HTTPException(
            status_code=400,
            detail="The request body does not match the declared chunk size.",
        )
    content = b"".join(body_parts)
    actual_checksum = hashlib.sha256(content).hexdigest()
    if actual_checksum != declared_checksum:
        raise HTTPException(
            status_code=422,
            detail="The upload chunk checksum does not match its contents.",
        )

    storage = _document_storage()
    try:
        receipt = receive_document_upload_chunk(
            db,
            auth,
            company_id,
            document.id,
            session.id,
            chunk_number,
            content,
            storage,
        )
    except HTTPException:
        raise
    except (OSError, DocumentStorageUnavailable) as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Document storage could not safely accept this upload chunk.",
        ) from exc

    return {
        "session_id": session.id,
        "chunk_number": receipt.chunk.chunk_number,
        "offset_bytes": receipt.chunk.offset_bytes,
        "size_bytes": receipt.chunk.size_bytes,
        "sha256_checksum": receipt.chunk.sha256_checksum,
        "received_size_bytes": receipt.received_size_bytes,
        "next_chunk_number": receipt.next_chunk_number,
        "duplicate": receipt.duplicate,
    }


@router.post(
    "/upload-sessions/{session_id}/finalize",
    response_model=DocumentUploadSessionRead,
)
def finalize_document_upload(
    company_id: UUID,
    session_id: UUID,
    request: Request,
    db: Session = Depends(get_db),
    auth: CurrentAuth = Depends(get_current_auth),
):
    session, document, _ = _get_upload_session(
        db, auth, company_id, session_id, lock=True
    )
    if document.status != "active" and session.status not in {"quarantined", "verified"}:
        raise HTTPException(
            status_code=409,
            detail="An archived or withdrawn document cannot finalise an incomplete upload.",
        )
    storage = _document_storage()
    try:
        completed = complete_document_upload_session(
            db,
            auth,
            company_id,
            document.id,
            session.id,
            storage,
        )
        if completed.session.status == "quarantined":
            enqueue_document_scan(
                db,
                completed.session,
                object_sha256=completed.stored_object.sha256,
                object_size_bytes=completed.stored_object.size_bytes,
            )
        if completed.completed_now:
            _audit(
                db,
                auth,
                request,
                company_id,
                "document.upload_quarantined",
                "document_upload_session",
                session.id,
                {
                    "document_id": str(document.id),
                    "document_version_id": str(completed.version.id),
                    "file_size_bytes": completed.stored_object.size_bytes,
                    "sha256_checksum": completed.stored_object.sha256,
                    "mime_type": completed.version.mime_type,
                    "quarantine_only": True,
                },
            )
        db.commit()
        db.refresh(completed.session)
    except HTTPException:
        raise
    except (OSError, DocumentStorageUnavailable) as exc:
        db.rollback()
        raise HTTPException(
            status_code=503,
            detail="Document storage could not safely finalise this upload.",
        ) from exc
    except Exception:
        db.rollback()
        raise

    # Quarantine is committed before staged chunks are removed. If cleanup
    # fails, a future retention sweeper can safely remove the orphaned chunks.
    chunks = db.scalars(
        select(DocumentUploadChunk).where(
            DocumentUploadChunk.company_id == company_id,
            DocumentUploadChunk.upload_session_id == session.id,
        )
    ).all()
    for chunk in chunks:
        try:
            storage.delete(chunk.storage_key)
        except (FileNotFoundError, OSError):
            pass
    return completed.session

"""Document confidentiality and operational attachment-target access policy."""

from dataclasses import dataclass
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.authorization import has_scoped_permission, require_company_permission
from app.models import Document, OperationalTask, Project, SafetyIncident
from app.security import CurrentAuth


@dataclass(frozen=True)
class ResolvedDocumentTarget:
    target_record_type: str
    target_record_id: UUID
    company_id: UUID
    project_id: UUID | None
    record: Project | OperationalTask | SafetyIncident


def resolve_document_target(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    target_record_type: str,
    target_record_id: UUID,
    *,
    action: str = "read",
) -> ResolvedDocumentTarget:
    """Resolve an allowlisted target under its own domain permission and scope.

    Missing and out-of-scope targets deliberately share the same 404 response.
    Document permissions are checked separately by the caller.
    """
    if action not in {"read", "attach"}:
        raise ValueError("Unsupported document-target action.")

    target_type = target_record_type.strip().lower()
    if target_type == "project":
        record = db.scalar(
            select(Project).where(
                Project.id == target_record_id,
                Project.company_id == company_id,
            )
        )
        if record is None:
            raise HTTPException(status_code=404, detail="Attachment target not found.")
        permission_codes = (
            ("projects.read",)
            if action == "read"
            else ("projects.read", "projects.manage")
        )
        if not all(
            has_scoped_permission(
                db, auth, company_id, permission_code, project_id=record.id
            )
            for permission_code in permission_codes
        ):
            raise HTTPException(status_code=404, detail="Attachment target not found.")
        return ResolvedDocumentTarget(
            target_record_type="project",
            target_record_id=record.id,
            company_id=company_id,
            project_id=record.id,
            record=record,
        )

    if target_type == "safety_incident":
        record = db.scalar(
            select(SafetyIncident).where(
                SafetyIncident.id == target_record_id,
                SafetyIncident.company_id == company_id,
            )
        )
        if record is None:
            raise HTTPException(status_code=404, detail="Attachment target not found.")
        permission_codes = (
            ("safety.incidents.read",)
            if action == "read"
            else ("safety.incidents.read", "safety.incidents.manage")
        )
        if not all(
            has_scoped_permission(db, auth, company_id, code)
            for code in permission_codes
        ):
            raise HTTPException(status_code=404, detail="Attachment target not found.")
        return ResolvedDocumentTarget(
            target_record_type="safety_incident",
            target_record_id=record.id,
            company_id=company_id,
            project_id=None,
            record=record,
        )

    if target_type == "operational_task":
        record = db.scalar(
            select(OperationalTask).where(
                OperationalTask.id == target_record_id,
                OperationalTask.company_id == company_id,
            )
        )
        if record is None:
            raise HTTPException(status_code=404, detail="Attachment target not found.")
        permission_codes = (
            ("tasks.read",)
            if action == "read"
            else ("tasks.read", "tasks.manage")
        )
        if not all(
            has_scoped_permission(
                db,
                auth,
                company_id,
                permission_code,
                project_id=record.project_id,
            )
            for permission_code in permission_codes
        ):
            raise HTTPException(status_code=404, detail="Attachment target not found.")
        return ResolvedDocumentTarget(
            target_record_type="operational_task",
            target_record_id=record.id,
            company_id=company_id,
            project_id=record.project_id,
            record=record,
        )

    raise HTTPException(status_code=404, detail="Attachment target not found.")


def require_document_read_access(
    db: Session,
    auth: CurrentAuth,
    document: Document,
    *,
    download: bool = False,
) -> None:
    """Require document permission and the independent confidentiality gate."""
    require_company_permission(db, auth, document.company_id, "documents.read")

    confidentiality_permissions = {
        "general": None,
        "internal": None,
        "confidential": "documents.read.confidential",
        "restricted": "documents.read.restricted",
    }
    required_permission = confidentiality_permissions.get(document.confidentiality)
    if document.confidentiality not in confidentiality_permissions:
        raise HTTPException(status_code=404, detail="Document not found.")
    if required_permission is not None:
        require_company_permission(
            db, auth, document.company_id, required_permission
        )

    if download:
        require_company_permission(
            db, auth, document.company_id, "documents.download"
        )
        if document.status != "active":
            raise HTTPException(status_code=404, detail="Document not found.")


def require_document_attach_access(
    db: Session,
    auth: CurrentAuth,
    company_id: UUID,
    target_record_type: str,
    target_record_id: UUID,
) -> ResolvedDocumentTarget:
    """Require document attach authority plus the target domain's write scope."""
    require_company_permission(db, auth, company_id, "documents.attach")
    return resolve_document_target(
        db,
        auth,
        company_id,
        target_record_type,
        target_record_id,
        action="attach",
    )

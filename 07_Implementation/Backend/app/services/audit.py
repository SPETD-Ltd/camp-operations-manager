import re
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.audit import AuditLog


_SAFE_AUDIT_DETAIL_KEYS = {
    "credentialversion",
    "tokencount",
    "tokensused",
    "tokenpresent",
}

_SENSITIVE_KEY_PARTS = (
    "password",
    "passwd",
    "token",
    "credential",
    "authorization",
    "cookie",
    "apikey",
    "privatekey",
)


def _redact_sensitive_values(value: Any) -> Any:
    if isinstance(value, UUID):
        return str(value)

    if isinstance(value, dict):
        cleaned = {}

        for key, item in value.items():
            compact = re.sub(r"[^a-z0-9]", "", str(key).casefold())

            sensitive = compact not in _SAFE_AUDIT_DETAIL_KEYS and (
                any(part in compact for part in _SENSITIVE_KEY_PARTS)
                or compact == "secret"
                or compact.endswith("secret")
            )

            cleaned[str(key)] = (
                "[REDACTED]"
                if sensitive
                else _redact_sensitive_values(item)
            )

        return cleaned

    if isinstance(value, (list, tuple, set, frozenset)):
        return [_redact_sensitive_values(item) for item in value]

    return value


def record_audit_event(
    db: Session,
    *,
    actor_user_id: UUID | None,
    company_id: UUID | None,
    action: str,
    entity_type: str,
    entity_id: UUID | str | None = None,
    details: dict[str, Any] | None = None,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> AuditLog:
    """Add an audit event to the current transaction; never commits it."""

    if not action.strip() or len(action) > 100:
        raise ValueError("Audit action must contain 1–100 characters.")

    if not entity_type.strip() or len(entity_type) > 100:
        raise ValueError("Audit entity type must contain 1–100 characters.")

    event = AuditLog(
        actor_user_id=actor_user_id,
        company_id=company_id,
        action=action.strip(),
        entity_type=entity_type.strip(),
        entity_id=str(entity_id) if entity_id is not None else None,
        details=_redact_sensitive_values(details) if details is not None else None,
        ip_address=ip_address,
        user_agent=user_agent[:500] if user_agent else None,
    )
    db.add(event)
    return event

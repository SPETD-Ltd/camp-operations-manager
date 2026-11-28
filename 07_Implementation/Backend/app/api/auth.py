import uuid

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.auth import AuthSession
from app.schemas.auth import AuthUserRead, LoginRequest, TokenResponse
from app.services.audit import record_audit_event
from app.security import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    CurrentAuth,
    authenticate_user,
    create_access_token,
    ensure_login_not_rate_limited,
    get_current_auth,
    login_rate_limit_key_hash,
    record_failed_login,
)
from app.request_context import get_client_ip

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(
    data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    client_ip = get_client_ip(request)

    ensure_login_not_rate_limited(db, data.identifier, client_ip)

    user = authenticate_user(db, data.identifier, data.password)

    if user is None:
        record_failed_login(db, data.identifier, client_ip)
        identifier_hash = login_rate_limit_key_hash(
            "identifier", data.identifier
        )
        record_audit_event(
            db,
            actor_user_id=None,
            company_id=None,
            action="auth.login_failed",
            entity_type="authentication_attempt",
            entity_id=identifier_hash,
            details={
                "identifier_hash": identifier_hash,
                "reason": "invalid_credentials",
            },
            ip_address=client_ip,
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_jti = uuid.uuid4().hex
    token, expires_at = create_access_token(user.id, token_jti)

    auth_session = AuthSession(
        user_id=user.id,
        token_jti=token_jti,
        expires_at=expires_at,
        ip_address=client_ip,
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )
    db.add(auth_session)
    db.flush()

    record_audit_event(
        db,
        actor_user_id=user.id,
        company_id=None,
        action="auth.login_succeeded",
        entity_type="auth_session",
        entity_id=auth_session.id,
        details={
            "session_id": str(auth_session.id),
            "expires_at": expires_at.isoformat(),
        },
        ip_address=client_ip,
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )

    try:
        db.commit()
    except Exception:
        db.rollback()
        raise

    return TokenResponse(
        access_token=token,
        expires_in=ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.get("/me", response_model=AuthUserRead)
def get_me(auth: CurrentAuth = Depends(get_current_auth)):
    return auth.user


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    auth.session.revoked_at = datetime.now(timezone.utc)

    record_audit_event(
        db,
        actor_user_id=auth.user.id,
        company_id=None,
        action="auth.logout",
        entity_type="auth_session",
        entity_id=auth.session.id,
        details={"session_id": str(auth.session.id)},
        ip_address=get_client_ip(request),
        user_agent=request.headers.get("user-agent", "")[:500] or None,
    )

    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

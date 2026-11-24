import uuid

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.auth import AuthSession
from app.schemas.auth import AuthUserRead, LoginRequest, TokenResponse
from app.security import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    CurrentAuth,
    authenticate_user,
    create_access_token,
    ensure_login_not_rate_limited,
    get_current_auth,
    record_failed_login,
)

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=TokenResponse)
def login(
    data: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    client_ip = request.client.host if request.client else None

    ensure_login_not_rate_limited(db, data.identifier, client_ip)

    user = authenticate_user(db, data.identifier, data.password)

    if user is None:
        record_failed_login(db, data.identifier, client_ip)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_jti = uuid.uuid4().hex
    token, expires_at = create_access_token(user.id, token_jti)

    db.add(
        AuthSession(
            user_id=user.id,
            token_jti=token_jti,
            expires_at=expires_at,
            ip_address=client_ip,
            user_agent=request.headers.get("user-agent", "")[:500] or None,
        )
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
    auth: CurrentAuth = Depends(get_current_auth),
    db: Session = Depends(get_db),
):
    auth.session.revoked_at = datetime.now(timezone.utc)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)

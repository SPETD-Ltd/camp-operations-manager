import hashlib
import hmac
import math
import os
import secrets
import uuid

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from pwdlib import PasswordHash
from sqlalchemy import case, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.auth import AuthSession, LoginRateLimit, User


password_hash = PasswordHash.recommended()

JWT_SECRET_KEY = os.environ["JWT_SECRET_KEY"]
if len(JWT_SECRET_KEY.encode()) < 32:
    raise RuntimeError("JWT_SECRET_KEY must contain at least 32 bytes.")

try:
    ACCESS_TOKEN_EXPIRE_MINUTES = int(
        os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "15")
    )
except ValueError as exc:
    raise RuntimeError("ACCESS_TOKEN_EXPIRE_MINUTES must be an integer.") from exc

if not 1 <= ACCESS_TOKEN_EXPIRE_MINUTES <= 1440:
    raise RuntimeError(
        "ACCESS_TOKEN_EXPIRE_MINUTES must be between 1 and 1440."
    )

JWT_ISSUER = "camp-operations-manager"
JWT_AUDIENCE = "camp-operations-manager-api"
JWT_ALGORITHM = "HS256"

RATE_WINDOW = timedelta(minutes=15)
RATE_BLOCK = timedelta(minutes=15)
IDENTIFIER_LIMIT = 10
IP_LIMIT = 60

_DUMMY_PASSWORD_HASH = password_hash.hash(secrets.token_urlsafe(32))
bearer_scheme = HTTPBearer(auto_error=False)


@dataclass
class CurrentAuth:
    user: User
    session: AuthSession


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, stored_hash: str) -> bool:
    return password_hash.verify(password, stored_hash)


def hash_sync_device_credential(credential: str) -> str:
    return hashlib.sha256(credential.encode("utf-8")).hexdigest()


def verify_sync_device_credential(
    credential: str,
    stored_hash: str | None,
) -> bool:
    if not stored_hash:
        return False
    candidate_hash = hash_sync_device_credential(credential)
    return hmac.compare_digest(candidate_hash, stored_hash)


def login_rate_limit_key_hash(scope: str, value: str) -> str:
    normalized = value.strip().casefold()
    message = f"{scope}:{normalized}".encode()
    return hmac.new(
        JWT_SECRET_KEY.encode(),
        message,
        hashlib.sha256,
    ).hexdigest()


def _login_rate_keys(identifier: str, client_ip: str | None):
    keys = [
        (
            login_rate_limit_key_hash("identifier", identifier),
            IDENTIFIER_LIMIT,
        )
    ]
    if client_ip:
        keys.append(
            (login_rate_limit_key_hash("ip", client_ip), IP_LIMIT)
        )
    return keys


def ensure_login_not_rate_limited(
    db: Session,
    identifier: str,
    client_ip: str | None,
) -> None:
    keys = _login_rate_keys(identifier, client_ip)
    now = datetime.now(timezone.utc)
    key_hashes = [key_hash for key_hash, _ in keys]

    rows = db.scalars(
        select(LoginRateLimit).where(
            LoginRateLimit.key_hash.in_(key_hashes),
            LoginRateLimit.blocked_until.is_not(None),
            LoginRateLimit.blocked_until > now,
        )
    ).all()

    if rows:
        retry_seconds = max(
            math.ceil((row.blocked_until - now).total_seconds())
            for row in rows
        )
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Please try again later.",
            headers={"Retry-After": str(max(1, retry_seconds))},
        )


def record_failed_login(
    db: Session,
    identifier: str,
    client_ip: str | None,
) -> None:
    now = datetime.now(timezone.utc)
    cutoff = now - RATE_WINDOW

    db.execute(
        delete(LoginRateLimit).where(
            (LoginRateLimit.blocked_until <= now)
            | (
                LoginRateLimit.blocked_until.is_(None)
                & (LoginRateLimit.window_started_at <= cutoff)
            )
        )
    )

    for key_hash, limit in _login_rate_keys(identifier, client_ip):
        expired_window = LoginRateLimit.window_started_at <= cutoff
        next_attempts = case(
            (expired_window, 1),
            else_=LoginRateLimit.attempts + 1,
        )
        next_blocked_until = case(
            (expired_window, None),
            (
                LoginRateLimit.attempts + 1 >= limit,
                now + RATE_BLOCK,
            ),
            else_=LoginRateLimit.blocked_until,
        )

        statement = insert(LoginRateLimit).values(
            key_hash=key_hash,
            window_started_at=now,
            attempts=1,
            blocked_until=None,
        )

        statement = statement.on_conflict_do_update(
            index_elements=[LoginRateLimit.key_hash],
            set_={
                "window_started_at": case(
                    (expired_window, now),
                    else_=LoginRateLimit.window_started_at,
                ),
                "attempts": next_attempts,
                "blocked_until": next_blocked_until,
            },
        )
        db.execute(statement)

    # Atomically count failures for an existing account.
    # An expired account lock starts a fresh attempt count.
    expired_lock = (
        User.locked_until.is_not(None)
        & (User.locked_until <= now)
    )
    next_account_attempts = case(
        (expired_lock, 1),
        else_=User.failed_login_attempts + 1,
    )
    next_account_lock = case(
        (expired_lock, None),
        (
            User.failed_login_attempts + 1 >= IDENTIFIER_LIMIT,
            now + RATE_BLOCK,
        ),
        else_=User.locked_until,
    )

    db.execute(
        update(User)
        .where(
            or_(
                func.lower(User.username) == identifier.strip().casefold(),
                func.lower(User.email) == identifier.strip().casefold(),
            )
        )
        .values(
            failed_login_attempts=next_account_attempts,
            locked_until=next_account_lock,
        )
    )


def create_access_token(user_id: uuid.UUID, token_jti: str):
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    payload = {
        "sub": str(user_id),
        "jti": token_jti,
        "iat": now,
        "exp": expires_at,
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
    }

    token = jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )
    return token, expires_at


def authenticate_user(
    db: Session,
    identifier: str,
    password: str,
) -> User | None:
    identifier = identifier.strip().casefold()

    statement = (
        select(User)
        .where(
            (func.lower(User.username) == identifier)
            | (func.lower(User.email) == identifier)
        )
        .limit(2)
    )
    matches = db.scalars(statement).all()

    if len(matches) != 1:
        verify_password(password, _DUMMY_PASSWORD_HASH)
        return None

    user = matches[0]
    password_valid = verify_password(password, user.password_hash)
    now = datetime.now(timezone.utc)

    if (
        not user.is_active
        or not password_valid
        or (
            user.locked_until is not None
            and user.locked_until > now
        )
    ):
        return None

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    return user


def get_current_auth(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> CurrentAuth:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required or session is no longer valid.",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None or credentials.scheme.lower() != "bearer":
        raise unauthorized

    try:
        payload = jwt.decode(
            credentials.credentials,
            JWT_SECRET_KEY,
            algorithms=[JWT_ALGORITHM],
            issuer=JWT_ISSUER,
            audience=JWT_AUDIENCE,
            options={
                "require": ["exp", "iat", "sub", "jti", "iss", "aud"],
            },
        )
        user_id = uuid.UUID(payload["sub"])
        token_jti = payload["jti"]
        if not isinstance(token_jti, str) or not token_jti:
            raise ValueError("Invalid token identifier")
    except (InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized

    now = datetime.now(timezone.utc)

    auth_session = db.scalar(
        select(AuthSession).where(
            AuthSession.token_jti == token_jti,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now,
        )
    )

    if auth_session is None or auth_session.user_id != user_id:
        raise unauthorized

    user = db.get(User, user_id)
    if user is None or not user.is_active:
        raise unauthorized

    return CurrentAuth(user=user, session=auth_session)


def revalidate_current_auth(
    db: Session, *, user_id: uuid.UUID, auth_session_id: uuid.UUID
) -> CurrentAuth:
    """Recheck a previously verified bearer session inside a new transaction."""
    now = datetime.now(timezone.utc)
    auth_session = db.scalar(
        select(AuthSession)
        .where(
            AuthSession.id == auth_session_id,
            AuthSession.user_id == user_id,
            AuthSession.revoked_at.is_(None),
            AuthSession.expires_at > now,
        )
        .with_for_update(read=True)
    )
    user = db.scalar(
        select(User)
        .where(User.id == user_id, User.is_active.is_(True))
        .with_for_update(read=True)
    )
    if auth_session is None or user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required or session is no longer valid.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return CurrentAuth(user=user, session=auth_session)

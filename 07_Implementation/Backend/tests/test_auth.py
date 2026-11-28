import uuid
import time
from datetime import datetime, timedelta, timezone

import jwt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select
from fastapi import HTTPException

from app.database import SessionLocal
from app.main import app
from app.models.auth import AuthSession, LoginRateLimit, User
from app.models.audit import AuditLog
from app.security import (
    JWT_ALGORITHM,
    JWT_AUDIENCE,
    JWT_ISSUER,
    JWT_SECRET_KEY,
    IP_LIMIT,
    ensure_login_not_rate_limited,
    hash_password,
    login_rate_limit_key_hash,
    record_failed_login,
)


client = TestClient(app)


@pytest.fixture
def test_user():
    username = f"auth-{uuid.uuid4().hex[:12]}"
    email = f"{username}@example.invalid"

    with SessionLocal() as db:
        user = User(
            username=username,
            email=email,
            password_hash=hash_password("Test-Password-2026!"),
            is_active=True,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        user_id = user.id

    yield {
        "id": str(user_id),
        "username": username,
        "email": email,
        "password": "Test-Password-2026!",
    }

    ip_hash = login_rate_limit_key_hash("ip", "testclient")
    identifier_hash = login_rate_limit_key_hash("identifier", username)

    with SessionLocal() as db:
        db.execute(delete(AuthSession).where(AuthSession.user_id == user_id))
        db.execute(delete(User).where(User.id == user_id))
        db.execute(
            delete(LoginRateLimit).where(
                LoginRateLimit.key_hash.in_([ip_hash, identifier_hash])
            )
        )
        db.commit()


def login(username_or_email, password):
    return client.post(
        "/api/v1/auth/login",
        json={
            "identifier": username_or_email,
            "password": password,
        },
    )


def test_login_with_username_and_access_me(test_user):
    response = login(test_user["username"].upper(), test_user["password"])

    assert response.status_code == 200, response.text
    token_data = response.json()
    assert token_data["token_type"] == "bearer"
    assert token_data["expires_in"] == 900
    assert token_data["access_token"]

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token_data['access_token']}"},
    )

    assert me.status_code == 200
    assert me.json()["id"] == test_user["id"]
    assert me.json()["username"] == test_user["username"]


def test_login_with_email(test_user):
    response = login(test_user["email"].upper(), test_user["password"])
    assert response.status_code == 200, response.text


def test_invalid_password_is_rejected(test_user):
    response = login(test_user["username"], "Wrong-Password")
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username/email or password."



def test_failed_logins_are_audited_without_exposing_identifiers(test_user):
    unknown_identifier = f"unknown-{uuid.uuid4().hex}@example.invalid"
    identifiers = [test_user["username"], unknown_identifier]
    hashes = [
        login_rate_limit_key_hash("identifier", value)
        for value in identifiers
    ]

    for identifier in identifiers:
        response = login(identifier, "Incorrect-Password")
        assert response.status_code == 401

    with SessionLocal() as db:
        events = db.scalars(
            select(AuditLog).where(
                AuditLog.action == "auth.login_failed",
                AuditLog.entity_id.in_(hashes),
            )
        ).all()

        assert len(events) == 2
        for event in events:
            assert event.actor_user_id is None
            assert event.company_id is None
            assert event.entity_type == "authentication_attempt"
            assert event.details["identifier_hash"] == event.entity_id
            assert event.details["reason"] == "invalid_credentials"
            assert event.ip_address is not None
            assert event.user_agent is not None

        stored_details = repr([event.details for event in events])
        assert all(identifier not in stored_details for identifier in identifiers)


def test_unknown_user_is_rejected():
    response = login("nobody@example.invalid", "Wrong-Password")
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username/email or password."


def test_me_requires_authentication():
    response = client.get("/api/v1/auth/me")
    assert response.status_code == 401


@pytest.mark.parametrize(
    "missing_claim",
    ["exp", "iat", "sub", "jti", "iss", "aud"],
)
def test_token_missing_required_claim_is_rejected(test_user, missing_claim):
    now = int(time.time())
    payload = {
        "sub": test_user["id"],
        "jti": str(uuid.uuid4()),
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "iat": now,
        "exp": now + 900,
    }
    del payload[missing_claim]

    token = jwt.encode(
        payload,
        JWT_SECRET_KEY,
        algorithm=JWT_ALGORITHM,
    )

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_logout_revokes_session(test_user):
    response = login(test_user["username"], test_user["password"])
    assert response.status_code == 200

    token = response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    before_logout = client.get("/api/v1/auth/me", headers=headers)
    assert before_logout.status_code == 200

    logout_response = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_response.status_code == 204

    after_logout = client.get("/api/v1/auth/me", headers=headers)
    assert after_logout.status_code == 401


def test_deactivated_user_cannot_reuse_existing_token(test_user):
    response = login(test_user["username"], test_user["password"])
    assert response.status_code == 200

    token = response.json()["access_token"]

    with SessionLocal() as db:
        user = db.get(User, uuid.UUID(test_user["id"]))
        user.is_active = False
        db.commit()

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_expired_server_session_cannot_be_reused(test_user):
    response = login(test_user["username"], test_user["password"])
    assert response.status_code == 200

    token = response.json()["access_token"]

    with SessionLocal() as db:
        auth_session = (
            db.query(AuthSession)
            .filter_by(user_id=uuid.UUID(test_user["id"]))
            .one()
        )
        auth_session.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        db.commit()

    response = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 401


def test_five_failed_attempts_do_not_lock_account(test_user):
    for _ in range(5):
        response = login(test_user["username"], "Incorrect-Password")
        assert response.status_code == 401

    correct_password = login(test_user["username"], test_user["password"])
    assert correct_password.status_code == 200


def test_repeated_failures_block_identifier_and_account(test_user):
    for _ in range(10):
        response = login(test_user["username"], "Incorrect-Password")
        assert response.status_code == 401

    with SessionLocal() as db:
        user = db.get(User, uuid.UUID(test_user["id"]))
        assert user.failed_login_attempts == 10
        assert user.locked_until is not None

    blocked = login(test_user["username"], test_user["password"])
    assert blocked.status_code == 429


def test_ip_rate_limit_blocks_repeated_failures():
    test_ip = "192.0.2.123"
    ip_hash = login_rate_limit_key_hash("ip", test_ip)
    identifier_hashes = [
        login_rate_limit_key_hash("identifier", f"ip-limit-test-{i}@example.invalid")
        for i in range(IP_LIMIT)
    ]

    try:
        with SessionLocal() as db:
            for i in range(IP_LIMIT):
                record_failed_login(
                    db, f"ip-limit-test-{i}@example.invalid", test_ip
                )

            with pytest.raises(HTTPException) as exc:
                ensure_login_not_rate_limited(
                    db, "ip-limit-final@example.invalid", test_ip
                )

            assert exc.value.status_code == 429
            assert "Retry-After" in exc.value.headers
    finally:
        with SessionLocal() as db:
            db.execute(
                delete(LoginRateLimit).where(
                    LoginRateLimit.key_hash.in_([ip_hash, *identifier_hashes])
                )
            )
            db.commit()


def test_api_documentation_is_disabled_by_default():
    from app.main import ENABLE_API_DOCS

    if not ENABLE_API_DOCS:
        assert client.get("/docs").status_code == 404
        assert client.get("/openapi.json").status_code == 404


def test_database_health_does_not_expose_internal_details():
    response = client.get("/health/database")

    assert response.status_code == 200, response.text
    data = response.json()

    assert data == {
        "status": "healthy",
        "database": "connected",
    }
    assert "user" not in data
    assert "database_name" not in data

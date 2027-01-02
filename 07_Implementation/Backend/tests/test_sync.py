import secrets
import uuid

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

import pytest

from sqlalchemy import delete, select
from sqlalchemy.exc import DBAPIError

from app.database import SessionLocal
from app.models import (
    CompanyMembership, MembershipRole, Role, SyncAuthAuditThrottle, SyncChange,
    SyncDevice, User, Permission, RolePermission, Project, Site,
    SyncDeviceSnapshot, SyncOutboxEvent, Employee, EmploymentPeriod,
    EmploymentStatusEvent,
)
from app.models.audit import AuditLog
from app.services.sync_outbox import record_sync_outbox_event
from app.services.sync_delivery_ledger import gm_replica_required_permissions
from app.services.sync_events import (
    record_inventory_item_sync_event,
    record_organisation_reference_sync_event,
    record_project_relationship_sync_event,
    record_reference_data_sync_event,
    record_employment_period_sync_event,
    record_employment_status_event_sync_event,
)
from app.sync_policy import (
    SYNC_ENTITY_POLICIES,
    get_sync_entity_policy,
    get_sync_write_permission,
    validate_sync_payload,
)
from tests.test_api import api_context, client


def _register_device(context, installation_id=None, device_type="gm_desktop"):
    installation_id = installation_id or uuid.uuid4()
    credential = secrets.token_urlsafe(32)
    response = client.post(
        f"/api/v1/sync/companies/{context['company']['id']}/devices",
        headers=context["headers"],
        json={
            "installation_id": str(installation_id),
            "device_name": (
                "Test GM Computer"
                if device_type == "gm_desktop"
                else "Test Android Device"
            ),
            "device_type": device_type,
            "platform": "Linux" if device_type == "gm_desktop" else "Android",
            "app_version": "test",
            "device_credential": credential,
        },
    )
    assert response.status_code == 201, response.text
    result = response.json()
    assert "device_credential" not in result
    result["_client_credential"] = credential
    return result


def _device_headers(context, device):
    return {
        **context["headers"],
        "X-Sync-Device-Token": device["_client_credential"],
    }


def _grant_complete_gm_replica_permissions(db, role_id):
    from app.services.sync_delivery_ledger import gm_replica_required_permissions

    required = set(gm_replica_required_permissions())
    required.update(
        policy.delivery_permission for policy in SYNC_ENTITY_POLICIES.values()
    )
    required.update({"sync.replica.full"})
    for code in sorted(required):
        permission = db.scalar(
            select(Permission).where(Permission.code == code)
        )
        assert permission is not None, code
        existing = db.scalar(
            select(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission.id,
            )
        )
        if existing is None:
            db.add(RolePermission(role_id=role_id, permission_id=permission.id))



def _change(change_id=None):
    return {
        "change_id": str(change_id or uuid.uuid4()),
        "entity_type": "employee",
        "entity_id": str(uuid.uuid4()),
        "operation_type": "update",
        "occurred_at": datetime.now(timezone.utc).isoformat(),
        "base_revision": 3,
        "payload": {"first_name": "Test"},
    }


def test_sync_outbox_entity_revision_has_no_invalid_zero_default():
    column = SyncOutboxEvent.__table__.c.entity_revision
    assert column.default is None
    assert column.server_default is None


def test_sync_device_registration_and_idempotency(api_context):
    device = _register_device(api_context)
    same = client.post(
        f"/api/v1/sync/companies/{api_context['company']['id']}/devices",
        headers=api_context["headers"],
        json={
            "installation_id": device["installation_id"],
            "device_name": "Renamed GM Computer",
            "device_type": "gm_desktop",
            "platform": "Linux",
            "app_version": "test",
            "device_credential": device["_client_credential"],
        },
    )
    assert same.status_code == 200, same.text
    assert same.json()["id"] == device["id"]
    assert same.json()["device_name"] == "Renamed GM Computer"
    assert "device_credential" not in same.json()

    with SessionLocal() as db:
        event = db.scalar(
            select(AuditLog).where(
                AuditLog.action == "sync.device_updated",
                AuditLog.entity_id == device["id"],
            )
        )
        assert event is not None
        assert event.details == {
            "changed_fields": ["device_name"],
            "before": {"device_name": "Test GM Computer"},
            "after": {"device_name": "Renamed GM Computer"},
        }


def test_legacy_device_without_credential_cannot_be_claimed(api_context):
    device = _register_device(api_context)

    with SessionLocal() as db:
        stored = db.scalar(
            select(SyncDevice).where(
                SyncDevice.id == uuid.UUID(device["id"])
            )
        )
        assert stored is not None
        stored.device_token_hash = None
        db.commit()

    response = client.post(
        f"/api/v1/sync/companies/{api_context['company']['id']}/devices",
        headers=api_context["headers"],
        json={
            "installation_id": device["installation_id"],
            "device_name": "Claim Attempt",
            "device_type": "gm_desktop",
            "platform": "Linux",
            "app_version": "test",
            "device_credential": secrets.token_urlsafe(32),
        },
    )

    assert response.status_code == 409
    assert "administrator-led recovery" in response.json()["detail"]

    with SessionLocal() as db:
        stored = db.scalar(
            select(SyncDevice).where(
                SyncDevice.id == uuid.UUID(device["id"])
            )
        )
        assert stored is not None
        assert stored.device_token_hash is None


def test_sync_device_type_cannot_be_changed(api_context):
    device = _register_device(api_context)
    response = client.post(
        f"/api/v1/sync/companies/{api_context['company']['id']}/devices",
        headers=api_context["headers"],
        json={
            "installation_id": device["installation_id"],
            "device_name": "Test GM Computer",
            "device_type": "android",
            "platform": "Android",
            "app_version": "test",
            "device_credential": device["_client_credential"],
        },
    )
    assert response.status_code == 409


def test_conflicting_batch_is_rolled_back_atomically(api_context):
    device = _register_device(api_context)
    url = f"/api/v1/sync/devices/{device['id']}/changes"

    original = _change()
    first = client.post(
        url, headers=_device_headers(api_context, device), json={"changes": [original]}
    )
    assert first.status_code == 200, first.text

    new_change = _change()
    altered_existing = dict(original)
    altered_existing["payload"] = {"first_name": "Changed"}

    response = client.post(
        url,
        headers=_device_headers(api_context, device),
        json={"changes": [new_change, altered_existing]},
    )
    assert response.status_code == 409

    with SessionLocal() as db:
        new_record = db.scalar(
            select(SyncChange).where(
                SyncChange.device_id == uuid.UUID(device["id"]),
                SyncChange.change_id == uuid.UUID(new_change["change_id"]),
            )
        )
        assert new_record is None


def test_android_device_cannot_submit_inbound_changes(api_context):
    device = _register_device(api_context, device_type="android")
    change = _change()
    response = client.post(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=_device_headers(api_context, device),
        json={"changes": [change]},
    )

    assert response.status_code == 403, response.text
    assert "not enabled for Android" in response.json()["detail"]

    with SessionLocal() as db:
        stored = db.scalar(
            select(SyncChange).where(
                SyncChange.device_id == uuid.UUID(device["id"]),
                SyncChange.change_id == uuid.UUID(change["change_id"]),
            )
        )
        assert stored is None


def test_sync_change_receipt_is_idempotent(api_context):
    device = _register_device(api_context)
    change = _change()
    url = f"/api/v1/sync/devices/{device['id']}/changes"

    first = client.post(
        url, headers=_device_headers(api_context, device), json={"changes": [change]}
    )
    assert first.status_code == 200, first.text
    assert first.json()["results"][0]["status"] == "received"
    assert first.json()["results"][0]["duplicate"] is False

    second = client.post(
        url, headers=_device_headers(api_context, device), json={"changes": [change]}
    )
    assert second.status_code == 200, second.text
    assert second.json()["results"][0]["duplicate"] is True
    assert (
        second.json()["results"][0]["server_change_id"]
        == first.json()["results"][0]["server_change_id"]
    )

    with SessionLocal() as db:
        records = db.scalars(
            select(SyncChange).where(
                SyncChange.device_id == uuid.UUID(device["id"]),
                SyncChange.change_id == uuid.UUID(change["change_id"]),
            )
        ).all()
        assert len(records) == 1
        assert records[0].status == "received"
        # Legacy clients omit origin_user_id; uploader becomes the originator.
        assert records[0].actor_user_id == uuid.UUID(api_context["user_id"])
        assert records[0].origin_user_id == uuid.UUID(api_context["user_id"])


def test_sync_change_id_cannot_be_reused_with_different_originator(api_context):
    suffix = uuid.uuid4().hex[:12]
    origin_user = User(
        username=f"sync_retry_origin_{suffix}",
        password_hash="test-only-not-a-real-password-hash",
        is_active=True,
    )
    with SessionLocal() as db:
        db.add(origin_user)
        db.flush()
        membership = CompanyMembership(
            user_id=origin_user.id,
            company_id=uuid.UUID(api_context["company"]["id"]),
            is_active=True,
        )
        db.add(membership)
        db.commit()
        origin_id = origin_user.id
        membership_id = membership.id

    try:
        device = _register_device(api_context)
        change = _change()
        change["origin_user_id"] = str(origin_id)
        url = f"/api/v1/sync/devices/{device['id']}/changes"
        headers = _device_headers(api_context, device)

        first = client.post(url, headers=headers, json={"changes": [change]})
        assert first.status_code == 200, first.text

        # Same change ID and payload, but now attributed to the uploader.
        retry = dict(change)
        retry.pop("origin_user_id")
        second = client.post(url, headers=headers, json={"changes": [retry]})
        assert second.status_code == 409
    finally:
        with SessionLocal() as db:
            db.query(SyncChange).filter(
                SyncChange.origin_user_id == origin_id
            ).delete(synchronize_session=False)
            db.query(CompanyMembership).filter(
                CompanyMembership.id == membership_id
            ).delete(synchronize_session=False)
            db.query(User).filter(
                User.id == origin_id
            ).delete(synchronize_session=False)
            db.commit()


def test_sync_change_id_cannot_be_reused_with_different_payload(api_context):
    device = _register_device(api_context)
    change = _change()
    url = f"/api/v1/sync/devices/{device['id']}/changes"

    first = client.post(
        url, headers=_device_headers(api_context, device), json={"changes": [change]}
    )
    assert first.status_code == 200, first.text

    altered = dict(change)
    altered["payload"] = {"first_name": "Different"}
    second = client.post(
        url,
        headers=_device_headers(api_context, device),
        json={"changes": [altered]},
    )
    assert second.status_code == 409


def test_revoked_device_cannot_submit_changes(api_context):
    device = _register_device(api_context)
    revoke = client.post(
        f"/api/v1/sync/companies/{api_context['company']['id']}"
        f"/devices/{device['id']}/revoke",
        headers={
            **api_context["headers"],
            "User-Agent": "sync-revoke-test/1.0",
        },
    )
    assert revoke.status_code == 200, revoke.text
    assert revoke.json()["revoked_at"] is not None

    repeated_revoke = client.post(
        f"/api/v1/sync/companies/{api_context['company']['id']}"
        f"/devices/{device['id']}/revoke",
        headers=api_context["headers"],
    )
    assert repeated_revoke.status_code == 200, repeated_revoke.text
    assert repeated_revoke.json()["revoked_at"] == revoke.json()["revoked_at"]

    with SessionLocal() as db:
        events = db.scalars(
            select(AuditLog).where(
                AuditLog.action == "sync.device_revoked",
                AuditLog.entity_id == device["id"],
            )
        ).all()

        assert len(events) == 1
        assert events[0].ip_address
        assert events[0].user_agent == "sync-revoke-test/1.0"

    response = client.post(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=api_context["headers"],
        json={"changes": [_change()]},
    )
    assert response.status_code == 404


def test_sync_changes_require_valid_device_credential(api_context):
    device = _register_device(api_context)
    url = f"/api/v1/sync/devices/{device['id']}/changes"
    payload = {"changes": [_change()]}

    missing = client.post(url, headers=api_context["headers"], json=payload)
    assert missing.status_code == 401

    invalid_headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": "x" * 43,
    }
    invalid = client.post(url, headers=invalid_headers, json=payload)
    assert invalid.status_code == 401

    valid = client.post(
        url,
        headers=_device_headers(api_context, device),
        json=payload,
    )
    assert valid.status_code == 200, valid.text

    with SessionLocal() as db:
        events = db.scalars(
            select(AuditLog).where(
                AuditLog.action == "sync.device_authentication_failed",
                AuditLog.entity_id == device["id"],
            ).order_by(AuditLog.created_at)
        ).all()

        assert len(events) == 1
        assert events[0].details["reason"] == "missing_credential"
        assert all(event.actor_user_id is not None for event in events)
        assert all(event.company_id == uuid.UUID(api_context["company"]["id"])
                   for event in events)


def test_sync_auth_failure_audit_resumes_after_cooldown(api_context):
    from datetime import timedelta

    device = _register_device(api_context)
    url = f"/api/v1/sync/devices/{device['id']}/changes"
    payload = {"changes": [_change()]}
    invalid_headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": "x" * 43,
    }

    first = client.post(url, headers=invalid_headers, json=payload)
    second = client.post(url, headers=invalid_headers, json=payload)
    assert first.status_code == 401
    assert second.status_code == 401

    with SessionLocal() as db:
        throttle = db.get(
            SyncAuthAuditThrottle, uuid.UUID(device["id"])
        )
        assert throttle is not None
        throttle.last_audit_at = datetime.now(timezone.utc) - timedelta(
            minutes=16
        )
        db.commit()

    third = client.post(url, headers=invalid_headers, json=payload)
    assert third.status_code == 401

    with SessionLocal() as db:
        events = db.scalars(
            select(AuditLog).where(
                AuditLog.action == "sync.device_authentication_failed",
                AuditLog.entity_id == device["id"],
            )
        ).all()
        assert len(events) == 2


def test_device_credential_rotation_is_versioned_and_retry_safe(api_context):
    device = _register_device(api_context)
    old_credential = device["_client_credential"]
    new_credential = secrets.token_urlsafe(32)

    url = (
        f"/api/v1/sync/companies/{api_context['company']['id']}"
        f"/devices/{device['id']}/credential/rotate"
    )
    payload = {
        "current_credential": old_credential,
        "new_credential": new_credential,
        "expected_version": 0,
    }

    rotation = client.post(
        url, headers=api_context["headers"], json=payload
    )
    assert rotation.status_code == 200, rotation.text
    assert "device_credential" not in rotation.json()
    assert rotation.json()["credential_version"] == 1

    # A retry after a lost response must be safe.
    retry = client.post(
        url, headers=api_context["headers"], json=payload
    )
    assert retry.status_code == 200, retry.text
    assert retry.json()["credential_version"] == 1

    # A retry after the local keyring accepted the new value but its read-back
    # failed sends that same value as both current and proposed credentials.
    persisted_retry = {
        "current_credential": new_credential,
        "new_credential": new_credential,
        "expected_version": 0,
    }
    persisted = client.post(
        url, headers=api_context["headers"], json=persisted_retry
    )
    assert persisted.status_code == 200, persisted.text
    assert persisted.json()["credential_version"] == 1

    # Equal values are not accepted as a fresh rotation.
    invalid_same_value = {
        "current_credential": old_credential,
        "new_credential": old_credential,
        "expected_version": 1,
    }
    invalid = client.post(
        url, headers=api_context["headers"], json=invalid_same_value
    )
    assert invalid.status_code == 422

    # A competing request with a stale version cannot replace the credential.
    competing = {
        "current_credential": old_credential,
        "new_credential": secrets.token_urlsafe(32),
        "expected_version": 0,
    }
    stale = client.post(
        url, headers=api_context["headers"], json=competing
    )
    assert stale.status_code == 409

    changes_url = f"/api/v1/sync/devices/{device['id']}/changes"
    old_result = client.post(
        changes_url,
        headers={
            **api_context["headers"],
            "X-Sync-Device-Token": old_credential,
        },
        json={"changes": [_change()]},
    )
    assert old_result.status_code == 401

    new_result = client.post(
        changes_url,
        headers={
            **api_context["headers"],
            "X-Sync-Device-Token": new_credential,
        },
        json={"changes": [_change()]},
    )
    assert new_result.status_code == 200, new_result.text



def test_device_credential_is_stored_only_as_hash(api_context):
    device = _register_device(api_context)

    with SessionLocal() as db:
        stored = db.scalar(
            select(SyncDevice).where(
                SyncDevice.id == uuid.UUID(device["id"])
            )
        )
        assert stored is not None
        assert stored.device_token_hash is not None
        assert stored.device_token_hash != device["_client_credential"]
        assert len(stored.device_token_hash) == 64

def test_sync_payload_rejects_nested_null_characters(api_context):
    device = _register_device(api_context)
    change = _change()
    change["payload"] = {"details": {"items": ["invalid\u0000value"]}}

    response = client.post(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=_device_headers(api_context, device),
        json={"changes": [change]},
    )

    assert response.status_code == 422


def test_sync_batch_rejects_duplicate_change_ids(api_context):
    device = _register_device(api_context)
    change = _change()

    response = client.post(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=_device_headers(api_context, device),
        json={"changes": [change, change]},
    )

    assert response.status_code == 422


def test_sync_change_records_originator_separately_and_allows_inactive_membership(
    api_context,
):
    suffix = uuid.uuid4().hex[:12]
    origin_user = User(
        username=f"sync_origin_{suffix}",
        password_hash="test-only-not-a-real-password-hash",
        is_active=False,
    )

    with SessionLocal() as db:
        db.add(origin_user)
        db.flush()
        origin_membership = CompanyMembership(
            user_id=origin_user.id,
            company_id=uuid.UUID(api_context["company"]["id"]),
            is_active=False,
        )
        db.add(origin_membership)
        db.commit()
        origin_id = origin_user.id
        membership_id = origin_membership.id

    try:
        device = _register_device(api_context)
        change = _change()
        change["origin_user_id"] = str(origin_id)

        response = client.post(
            f"/api/v1/sync/devices/{device['id']}/changes",
            headers=_device_headers(api_context, device),
            json={"changes": [change]},
        )
        assert response.status_code == 200, response.text

        with SessionLocal() as db:
            stored = db.scalar(
                select(SyncChange).where(
                    SyncChange.device_id == uuid.UUID(device["id"]),
                    SyncChange.change_id == uuid.UUID(change["change_id"]),
                )
            )
            assert stored is not None
            assert stored.actor_user_id == uuid.UUID(api_context["user_id"])
            assert stored.origin_user_id == origin_id
            assert stored.actor_user_id != stored.origin_user_id
    finally:
        with SessionLocal() as db:
            # Remove the test change before deleting its referenced test user.
            db.query(SyncChange).filter(
                SyncChange.origin_user_id == origin_id
            ).delete(synchronize_session=False)
            db.query(CompanyMembership).filter(
                CompanyMembership.id == membership_id
            ).delete(synchronize_session=False)
            db.query(User).filter(
                User.id == origin_id
            ).delete(synchronize_session=False)
            db.commit()


def test_inbound_outbox_event_uses_authenticated_actor_not_origin_attribution(
    api_context,
):
    suffix = uuid.uuid4().hex[:12]
    origin_user = User(
        username=f"sync_event_origin_{suffix}",
        password_hash="test-only-not-a-real-password-hash",
        is_active=False,
    )
    with SessionLocal() as db:
        db.add(origin_user)
        db.flush()
        origin_membership = CompanyMembership(
            user_id=origin_user.id,
            company_id=uuid.UUID(api_context["company"]["id"]),
            is_active=False,
        )
        db.add(origin_membership)
        db.commit()
        origin_id = origin_user.id
        membership_id = origin_membership.id

    try:
        device = _register_device(api_context)
        change = _change()
        change["origin_user_id"] = str(origin_id)
        response = client.post(
            f"/api/v1/sync/devices/{device['id']}/changes",
            headers=_device_headers(api_context, device),
            json={"changes": [change]},
        )
        assert response.status_code == 200, response.text

        with SessionLocal() as db:
            stored = db.scalar(
                select(SyncChange).where(
                    SyncChange.device_id == uuid.UUID(device["id"]),
                    SyncChange.change_id == uuid.UUID(change["change_id"]),
                )
            )
            assert stored is not None
            authenticated_actor_id = uuid.UUID(api_context["user_id"])
            assert stored.actor_user_id == authenticated_actor_id
            assert stored.origin_user_id == origin_id
            event = record_sync_outbox_event(
                db,
                company_id=stored.company_id,
                entity_type=stored.entity_type,
                entity_id=stored.entity_id,
                operation_type=stored.operation_type,
                payload=stored.payload,
                actor_user_id=stored.actor_user_id,
                occurred_at=stored.occurred_at,
                origin_device_id=stored.device_id,
                source_change_id=stored.id,
            )
            assert event.actor_user_id == authenticated_actor_id
            assert stored.status == "accepted"
            db.rollback()
    finally:
        with SessionLocal() as db:
            db.query(SyncChange).filter(
                SyncChange.origin_user_id == origin_id
            ).delete(synchronize_session=False)
            db.query(CompanyMembership).filter(
                CompanyMembership.id == membership_id
            ).delete(synchronize_session=False)
            db.query(User).filter(User.id == origin_id).delete(
                synchronize_session=False
            )
            db.commit()


def test_sync_change_rejects_originator_without_company_membership(api_context):
    suffix = uuid.uuid4().hex[:12]
    outsider = User(
        username=f"sync_outsider_{suffix}",
        password_hash="test-only-not-a-real-password-hash",
        is_active=True,
    )
    with SessionLocal() as db:
        db.add(outsider)
        db.commit()
        outsider_id = outsider.id

    try:
        device = _register_device(api_context)
        change = _change()
        change["origin_user_id"] = str(outsider_id)

        response = client.post(
            f"/api/v1/sync/devices/{device['id']}/changes",
            headers=_device_headers(api_context, device),
            json={"changes": [change]},
        )
        assert response.status_code == 422

        with SessionLocal() as db:
            stored = db.scalar(
                select(SyncChange).where(
                    SyncChange.device_id == uuid.UUID(device["id"]),
                    SyncChange.change_id == uuid.UUID(change["change_id"]),
                )
            )
            assert stored is None
    finally:
        with SessionLocal() as db:
            db.query(User).filter(User.id == outsider_id).delete()
            db.commit()



def test_sync_device_cannot_be_used_by_another_company_member(api_context):
    from app.models import AuthSession, MembershipRole
    from app.security import hash_password

    device = _register_device(api_context)
    company_id = uuid.UUID(api_context["company"]["id"])
    secondary_user_id = None
    secondary_membership_id = None

    try:
        suffix = uuid.uuid4().hex[:12]
        password = "Secondary-Test-Password-2026!"

        with SessionLocal() as db:
            secondary_user = User(
                username=f"sync_other_{suffix}",
                email=f"sync_other_{suffix}@example.invalid",
                password_hash=hash_password(password),
                is_active=True,
            )
            db.add(secondary_user)
            db.flush()

            secondary_membership = CompanyMembership(
                user_id=secondary_user.id,
                company_id=company_id,
                is_active=True,
            )
            db.add(secondary_membership)
            db.flush()

            db.add(
                MembershipRole(
                    company_id=company_id,
                    membership_id=secondary_membership.id,
                    role_id=uuid.UUID(api_context["role_id"]),
                    scope_type="company",
                )
            )
            db.commit()

            secondary_user_id = secondary_user.id
            secondary_membership_id = secondary_membership.id

        login = client.post(
            "/api/v1/auth/login",
            json={
                "identifier": f"sync_other_{suffix}",
                "password": password,
            },
        )
        assert login.status_code == 200, login.text

        response = client.post(
            f"/api/v1/sync/devices/{device['id']}/changes",
            headers={
                "Authorization": f"Bearer {login.json()['access_token']}",
                "X-Sync-Device-Token": device["_client_credential"],
            },
            json={"changes": [_change()]},
        )

        # Device ownership is intentionally concealed from another company
        # member, so the endpoint returns not-found rather than forbidden.
        assert response.status_code == 404, response.text

    finally:
        if secondary_user_id is not None:
            with SessionLocal() as db:
                db.execute(
                    delete(AuthSession).where(
                        AuthSession.user_id == secondary_user_id
                    )
                )
                if secondary_membership_id is not None:
                    db.execute(
                        delete(MembershipRole).where(
                            MembershipRole.membership_id
                            == secondary_membership_id
                        )
                    )
                    db.execute(
                        delete(CompanyMembership).where(
                            CompanyMembership.id == secondary_membership_id
                        )
                    )
                db.execute(
                    delete(User).where(User.id == secondary_user_id)
                )
                db.commit()


def test_invalid_sync_device_credential_is_audited(api_context):
    device = _register_device(api_context)
    url = f"/api/v1/sync/devices/{device['id']}/changes"
    invalid_credential = secrets.token_urlsafe(32)

    response = client.post(
        url,
        headers={
            **api_context["headers"],
            "X-Sync-Device-Token": invalid_credential,
        },
        json={"changes": [_change()]},
    )

    assert response.status_code == 401

    with SessionLocal() as db:
        events = db.scalars(
            select(AuditLog).where(
                AuditLog.action == "sync.device_authentication_failed",
                AuditLog.entity_id == device["id"],
            )
        ).all()

        assert len(events) == 1
        assert events[0].details == {"reason": "invalid_credential"}
        assert events[0].actor_user_id is not None
        assert events[0].company_id == uuid.UUID(
            api_context["company"]["id"]
        )
        assert invalid_credential not in str(events[0].details)



def test_reference_sync_event_helpers_reject_model_entity_mismatches():
    with pytest.raises(ValueError, match="registered reference entity"):
        record_organisation_reference_sync_event(
            None,
            record=SimpleNamespace(),
            entity_type="site",
            actor_user_id=uuid.uuid4(),
            operation_type="create",
        )
    with pytest.raises(ValueError, match="registered reference-data entity"):
        record_reference_data_sync_event(
            None,
            record=SimpleNamespace(),
            entity_type="reference_item",
            actor_user_id=uuid.uuid4(),
        )
    with pytest.raises(ValueError, match="registered project relationship entity"):
        record_project_relationship_sync_event(
            None,
            record=SimpleNamespace(),
            entity_type="project_site_assignment",
            actor_user_id=uuid.uuid4(),
            operation_type="create",
        )


def test_sync_entity_policy_is_registered_and_android_remains_disabled():
    site = get_sync_entity_policy("SITE")
    department = get_sync_entity_policy("department")
    position = get_sync_entity_policy("position")
    reference_category = get_sync_entity_policy("reference_category")
    reference_item = get_sync_entity_policy("reference_item")
    reference_item_version = get_sync_entity_policy("reference_item_version")
    employment_assignment = get_sync_entity_policy("employment_assignment")
    project_site_assignment = get_sync_entity_policy("project_site_assignment")
    project_department_assignment = get_sync_entity_policy("project_department_assignment")
    project_team_appointment = get_sync_entity_policy("project_team_appointment")
    employee = get_sync_entity_policy("EMPLOYEE")
    project = get_sync_entity_policy("project")
    task = get_sync_entity_policy("task")
    task_history = get_sync_entity_policy("task_status_history")
    task_dependency = get_sync_entity_policy("task_dependency")
    task_contributor = get_sync_entity_policy("task_contributor")
    task_assignment_history = get_sync_entity_policy("task_assignment_history")

    assert site.delivery_permission == "sync.delivery.site"
    assert site.read_permission == "sites.read"
    assert site.scope_kind == "site"
    assert site.android_enabled is False
    assert site.inbound_enabled is False
    assert department.delivery_permission == "sync.delivery.department"
    assert department.read_permission == "departments.read"
    assert department.scope_kind == "department"
    assert department.android_enabled is False
    assert department.inbound_enabled is False
    assert position.delivery_permission == "sync.delivery.position"
    assert position.read_permission == "positions.read"
    assert position.scope_kind == "position"
    assert position.android_enabled is False
    assert position.inbound_enabled is False
    assert position.create_fields == frozenset({
        "code", "name", "description", "rain_day_eligible",
    })
    assert position.update_fields == frozenset({
        "code", "name", "description", "rain_day_eligible", "is_active",
    })
    for policy in (
        reference_category, reference_item, reference_item_version
    ):
        assert policy.read_permission == "reference_data.read"
        assert policy.android_enabled is False
        assert policy.inbound_enabled is False
    assert reference_category.delivery_permission == "sync.delivery.reference_category"
    assert reference_category.update_fields == frozenset({"is_active"})
    assert reference_item.delivery_permission == "sync.delivery.reference_item"
    assert reference_item.update_permission is None
    assert reference_item_version.delivery_permission == "sync.delivery.reference_item_version"
    assert reference_item_version.update_permission is None
    assert "change_reason" in reference_item_version.create_fields
    assert employment_assignment.delivery_permission == "sync.delivery.employment_assignment"
    assert employment_assignment.read_permission == "assignments.read"
    assert employment_assignment.create_fields == frozenset({
        "employee_id", "site_id", "department_id", "project_id",
        "position_id", "start_date", "end_date",
    })
    assert "notes" not in employment_assignment.create_fields
    assert employment_assignment.android_enabled is False
    assert employment_assignment.inbound_enabled is False
    for policy in (
        project_site_assignment,
        project_department_assignment,
        project_team_appointment,
    ):
        assert policy.android_enabled is False
        assert policy.inbound_enabled is False
    assert project_site_assignment.read_permission == "projects.read"
    assert "site_id" in project_site_assignment.create_fields
    assert project_department_assignment.read_permission == "projects.read"
    assert "department_id" in project_department_assignment.create_fields
    assert project_team_appointment.read_permission == "project_teams.read"
    assert "scope_of_responsibility" in project_team_appointment.create_fields
    assert "notes" not in project_team_appointment.create_fields
    assert employee.delivery_permission == "sync.delivery.employee"
    assert employee.read_permission == "employees.read"
    assert employee.scope_kind == "employee"
    assert employee.android_enabled is False
    assert project.delivery_permission == "sync.delivery.project"
    assert project.read_permission == "projects.read"
    assert project.scope_kind == "project"
    assert project.android_enabled is False
    assert task.delivery_permission == "sync.delivery.task"
    assert task.read_permission == "tasks.read"
    assert task.scope_kind == "task"
    assert task.android_enabled is False
    assert task.inbound_enabled is False
    assert task_history.delivery_permission == "sync.delivery.task_status_history"
    assert task_history.read_permission == "tasks.read"
    assert task_history.scope_kind == "task_status_history"
    assert task_history.android_enabled is False
    assert task_history.inbound_enabled is False
    assert task_dependency.delivery_permission == "sync.delivery.task_dependency"
    assert task_dependency.read_permission == "tasks.read"
    assert task_dependency.scope_kind == "task_dependency"
    assert task_dependency.android_enabled is False
    assert task_dependency.inbound_enabled is False
    assert task_contributor.delivery_permission == "sync.delivery.task_contributor"
    assert task_contributor.read_permission == "tasks.read"
    assert task_contributor.scope_kind == "task_contributor"
    assert task_contributor.android_enabled is False
    assert task_contributor.inbound_enabled is False
    assert task_assignment_history.delivery_permission == "sync.delivery.task_assignment_history"
    assert task_assignment_history.read_permission == "tasks.read"
    assert task_assignment_history.scope_kind == "task_assignment_history"
    assert task_assignment_history.android_enabled is False
    assert task_assignment_history.inbound_enabled is False
    assert get_sync_write_permission("employee", "create") == "employees.create"
    assert get_sync_write_permission("project", "update") == "projects.manage"
    assert get_sync_write_permission("project", "delete") == "projects.manage"

    for policy in (
        site, department, position,
        reference_category, reference_item, reference_item_version,
        employment_assignment,
        project_site_assignment,
        project_department_assignment,
        project_team_appointment,
    ):
        with pytest.raises(ValueError, match="Inbound changes are disabled"):
            validate_sync_payload(
                policy.entity_type, "update", {"name": "Offline edit"}
            )
    with pytest.raises(ValueError, match="no registered delivery policy"):
        get_sync_entity_policy("payroll_rate")
    with pytest.raises(ValueError, match="not supported"):
        get_sync_write_permission("employee", "delete")

    assert set(SYNC_ENTITY_POLICIES) == {
        "site", "department", "position", "reference_category", "reference_item",
        "reference_item_version", "employment_assignment", "employment_period", "employment_status_event", "inventory_item", "inventory_location", "inventory_stock_transaction", "inventory_reorder_threshold", "inventory_reorder_alert_acknowledgement", "inventory_goods_receipt", "inventory_stock_count", "inventory_stock_adjustment", "inventory_container_reclassification", "inventory_stock_request", "inventory_stock_reservation", "inventory_stock_issue", "inventory_stock_return", "inventory_stock_transfer", "inventory_stock_transfer_receipt", "inventory_stock_transfer_discrepancy", "inventory_tool_asset", "inventory_tool_event",
        "inventory_tool_custody_handover", "inventory_tool_missing_investigation",
        "project_site_assignment",
        "project_department_assignment", "project_team_appointment", "employee",
        "project", "task", "task_status_history",
        "task_dependency",
        "task_contributor", "task_assignment_history", "task_workforce_requirement",
    }


def test_sync_employee_payload_rejects_sensitive_fields():
    with pytest.raises(ValueError, match="not approved"):
        validate_sync_payload(
            "employee",
            "update",
            {"first_name": "Test", "tin": "restricted"},
        )
    with pytest.raises(ValueError, match="not approved"):
        validate_sync_payload(
            "employee",
            "update",
            {"last_name": "Test", "npf_number": "restricted"},
        )
    with pytest.raises(ValueError, match="not approved"):
        validate_sync_payload(
            "employee",
            "update",
            {"preferred_name": "Test", "medical_notes": "restricted"},
        )


def test_sync_change_rejects_unregistered_entity_type(api_context):
    device = _register_device(api_context)
    change = _change()
    change["entity_type"] = "payroll_rate"
    change["payload"] = {"amount": "100.00"}

    response = client.post(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=_device_headers(api_context, device),
        json={"changes": [change]},
    )
    assert response.status_code == 422, response.text


def test_sync_change_rejects_sensitive_employee_payload_fields(api_context):
    device = _register_device(api_context)
    change = _change()
    change["payload"] = {
        "first_name": "Test",
        "tin": "restricted",
        "npf_number": "restricted",
    }

    response = client.post(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=_device_headers(api_context, device),
        json={"changes": [change]},
    )
    assert response.status_code == 422, response.text


def test_inventory_item_sync_event_uses_exact_allowlist_and_excludes_creator(monkeypatch):
    from app.models import InventoryItem
    import app.services.sync_events as sync_events

    item = InventoryItem(
        id=uuid.uuid4(), company_id=uuid.uuid4(), item_code="DIESEL-200L",
        name="Diesel 200 L Drum", description="Bulk fuel",
        category="fuel", manufacturer=None, manufacturer_part_number=None,
        barcode=None, stock_method="full_empty_containers", base_unit="drum",
        package_description=None, container_capacity_litres=Decimal("200"),
        minimum_stock_threshold=Decimal("2"), is_active=True,
        created_by_user_id=uuid.uuid4(),
    )
    captured = {}

    def capture(db, **kwargs):
        captured.update(kwargs)
        return kwargs

    monkeypatch.setattr(sync_events, "record_sync_outbox_event", capture)
    actor_id = uuid.uuid4()
    result = record_inventory_item_sync_event(None, item=item, actor_user_id=actor_id)

    assert result["entity_type"] == "inventory_item"
    assert result["entity_id"] == item.id
    assert result["operation_type"] == "create"
    assert result["actor_user_id"] == actor_id
    assert result["payload"]["item_code"] == "DIESEL-200L"
    assert result["payload"]["container_capacity_litres"] == "200.000"
    assert "created_by_user_id" not in result["payload"]
    assert "minimum_stock_threshold" in result["payload"]



def test_gm_device_bootstraps_atomic_full_snapshot_before_delta_pull(api_context, monkeypatch):
    company_id = uuid.UUID(api_context["company"]["id"])
    actor_id = uuid.UUID(api_context["user_id"])
    role_id = uuid.UUID(api_context["role_id"])
    device = _register_device(api_context)
    headers = _device_headers(api_context, device)

    # The test role receives the complete company-wide GM projection
    # entitlement and every entity delivery gate explicitly. Production
    # company-admin roles must be reconciled deliberately; legacy roles are
    # not silently broadened by the sync.delivery seeding rule.
    from dataclasses import replace
    from app.sync_policy import SYNC_ENTITY_POLICIES
    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        "project",
        replace(SYNC_ENTITY_POLICIES["project"], delivery_schema_version=2),
    )
    with SessionLocal() as db:
        _grant_complete_gm_replica_permissions(db, role_id)
        project = Project(
            company_id=company_id,
            code=f"SNAP-{uuid.uuid4().hex[:8]}",
            name="Inactive historical project",
            status="completed",
            priority="normal",
            is_active=False,
        )
        site = Site(
            company_id=company_id,
            code=f"SITE-{uuid.uuid4().hex[:8]}",
            name="Snapshot camp",
            description="GM baseline test",
            is_active=True,
        )
        db.add_all([project, site])
        db.flush()
        now = datetime.now(timezone.utc)
        project_event = record_sync_outbox_event(
            db, company_id=company_id, entity_type="project",
            entity_id=project.id, operation_type="create",
            payload={"name": project.name}, actor_user_id=actor_id,
            occurred_at=now,
        )
        site_event = record_sync_outbox_event(
            db, company_id=company_id, entity_type="site",
            entity_id=site.id, operation_type="create",
            payload={"code": site.code, "name": site.name, "description": site.description},
            actor_user_id=actor_id,
            occurred_at=now + timedelta(seconds=1),
        )
        assert set(project_event.payload) == SYNC_ENTITY_POLICIES["project"].delivery_fields
        assert project_event.payload["id"] == str(project.id)
        assert project_event.payload["company_id"] == str(company_id)
        assert project_event.payload["name"] == "Inactive historical project"
        assert project_event.schema_version == 2
        assert set(site_event.payload) == SYNC_ENTITY_POLICIES["site"].delivery_fields
        assert site_event.payload["id"] == str(site.id)
        assert site_event.payload["company_id"] == str(company_id)
        project_id, site_id = project.id, site.id
        db.commit()

    created = client.post(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots",
        headers=headers,
    )
    assert created.status_code == 201, created.text
    snapshot = created.json()
    assert snapshot["company_id"] == str(company_id)
    assert snapshot["device_id"] == device["id"]
    assert snapshot["item_count"] == 2
    assert snapshot["snapshot_revision"] == 2

    # A write committed after snapshot revision 2 must remain a delta, not
    # mutate the immutable staged baseline while pages are being downloaded.
    with SessionLocal() as db:
        project = db.get(Project, project_id)
        project.name = "Changed after GM snapshot"
        db.flush()
        record_sync_outbox_event(
            db, company_id=company_id, entity_type="project",
            entity_id=project_id, operation_type="update",
            payload={"name": project.name}, actor_user_id=actor_id,
            occurred_at=datetime.now(timezone.utc),
        )
        db.commit()

    # Read through a new session: the original event must remain frozen in
    # PostgreSQL after the entity's later update has committed.
    with SessionLocal() as db:
        original_create = db.scalar(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == company_id,
                SyncOutboxEvent.entity_type == "project",
                SyncOutboxEvent.entity_id == project_id,
                SyncOutboxEvent.operation_type == "create",
            )
        )
        assert original_create.payload["name"] == "Inactive historical project"

    page = client.get(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots/{snapshot['snapshot_id']}/pages",
        headers=headers,
        params={"offset": 0},
    )
    assert page.status_code == 200, page.text
    items = page.json()["items"]
    assert [item["ordinal"] for item in items] == [0, 1]
    assert {item["entity_type"] for item in items} == {"project", "site"}
    project_item = next(item for item in items if item["entity_type"] == "project")
    assert project_item["entity_id"] == str(project_id)
    assert project_item["payload"]["is_active"] is False
    assert project_item["payload"]["name"] == "Inactive historical project"
    assert project_item["schema_version"] == 2
    assert project_item["entity_revision"] == 1
    site_item = next(item for item in items if item["entity_type"] == "site")
    assert site_item["schema_version"] == 1
    assert site_item["entity_revision"] == 1
    assert "assigned_by_user_id" not in str(items)

    acknowledged = client.post(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots/{snapshot['snapshot_id']}/acknowledge",
        headers=headers,
        json={
            "item_count": snapshot["item_count"],
            "manifest_sha256": snapshot["manifest_sha256"],
        },
    )
    assert acknowledged.status_code == 200, acknowledged.text
    assert acknowledged.json()["acknowledged"] is True
    assert acknowledged.json()["snapshot_required"] is False

    # If the server committed the acknowledgement but its response was lost,
    # retrying the exact same acknowledgement must return success without
    # changing the already-active device cursor.
    retried_acknowledgement = client.post(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots/"
        f"{snapshot['snapshot_id']}/acknowledge",
        headers=headers,
        json={
            "item_count": snapshot["item_count"],
            "manifest_sha256": snapshot["manifest_sha256"],
        },
    )
    assert retried_acknowledgement.status_code == 200, retried_acknowledgement.text
    assert retried_acknowledgement.json()["acknowledged"] is True
    assert retried_acknowledgement.json()["snapshot_required"] is False

    # Idempotence must not turn a different manifest into a successful retry.
    altered_acknowledgement = client.post(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots/"
        f"{snapshot['snapshot_id']}/acknowledge",
        headers=headers,
        json={
            "item_count": snapshot["item_count"],
            "manifest_sha256": "0" * 64,
        },
    )
    assert altered_acknowledgement.status_code == 200, altered_acknowledgement.text
    assert altered_acknowledgement.json()["acknowledged"] is False
    assert altered_acknowledgement.json()["snapshot_required"] is True

    with SessionLocal() as db:
        stored_device = db.get(SyncDevice, uuid.UUID(device["id"]))
        stored_snapshot = db.get(SyncDeviceSnapshot, uuid.UUID(snapshot["snapshot_id"]))
        assert stored_device.last_delivered_revision == 2
        assert stored_device.last_acknowledged_revision == 2
        assert stored_snapshot.status == "acknowledged"

    # The legacy GM feed now begins strictly after the installed baseline.
    delta = client.get(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=headers,
    )
    assert delta.status_code == 200, delta.text
    assert delta.json()["after_revision"] == 2
    assert delta.json()["through_revision"] == 3
    assert [change["company_revision"] for change in delta.json()["changes"]] == [3]
    assert delta.json()["changes"][0]["payload"] == {"name": "Changed after GM snapshot"}
    assert delta.json()["changes"][0]["entity_revision"] == 2

    # An incomplete create must not be delivered or advance the cursor.
    with SessionLocal() as db:
        incomplete_project = Project(
            company_id=company_id,
            code=f"INCOMPLETE-{uuid.uuid4().hex[:8]}",
            name="Incomplete create projection",
            status="planned",
            priority="normal",
            is_active=True,
        )
        db.add(incomplete_project)
        db.flush()
        # Simulate a legacy partial create by inserting an already-malformed
        # historical row. The append-only trigger correctly forbids mutating an
        # event after insertion, so this test must not UPDATE the outbox row.
        db.add(
            SyncOutboxEvent(
                company_id=company_id,
                company_revision=4,
                entity_type="project",
                entity_id=incomplete_project.id,
                entity_revision=1,
                operation_type="create",
                is_tombstone=False,
                schema_version=SYNC_ENTITY_POLICIES["project"].delivery_schema_version,
                payload={"name": incomplete_project.name},
                actor_user_id=actor_id,
                occurred_at=datetime.now(timezone.utc),
            )
        )
        db.commit()

    blocked_create = client.get(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=headers,
    )
    assert blocked_create.status_code == 409, blocked_create.text
    assert "registered entity projection contract" in blocked_create.json()["detail"]
    with SessionLocal() as db:
        stored_device = db.get(SyncDevice, uuid.UUID(device["id"]))
        assert stored_device.last_delivered_revision == 3

    # A changed effective permission set invalidates the GM delta baseline.
    with SessionLocal() as db:
        delivery_gate = db.scalar(
            select(Permission).where(Permission.code == "sync.delivery.site")
        )
        assert delivery_gate is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == delivery_gate.id,
            )
        )
        db.commit()

    stale_delta = client.get(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=headers,
    )
    assert stale_delta.status_code == 409, stale_delta.text

    stale_ack = client.post(
        f"/api/v1/sync/devices/{device['id']}/acknowledge",
        headers=headers,
        json={"through_revision": 3},
    )
    assert stale_ack.status_code == 409, stale_ack.text

    # Simulate an already-acknowledged legacy snapshot whose stored fingerprint
    # was created under an incomplete permission set. Matching fingerprints
    # must not substitute for the complete company-wide entitlement check.
    with SessionLocal() as db:
        inventory_tools_read = db.scalar(
            select(Permission).where(Permission.code == "inventory.tools.read")
        )
        delivery_gate = db.scalar(
            select(Permission).where(Permission.code == "sync.delivery.site")
        )
        assert inventory_tools_read is not None
        assert delivery_gate is not None
        db.add(RolePermission(
            role_id=role_id, permission_id=delivery_gate.id
        ))
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == inventory_tools_read.id,
            )
        )
        scoped_role = Role(
            company_id=company_id,
            code=f"gm_scoped_tools_{uuid.uuid4().hex[:8]}",
            name="Project-scoped tool reader",
            is_system_role=False,
        )
        db.add(scoped_role)
        db.flush()
        db.add_all([
            RolePermission(
                role_id=scoped_role.id,
                permission_id=inventory_tools_read.id,
            ),
            MembershipRole(
                company_id=company_id,
                membership_id=uuid.UUID(api_context["membership_id"]),
                role_id=scoped_role.id,
                scope_type="project",
                project_id=project_id,
                is_active=True,
            ),
        ])
        db.flush()
        from app.services.sync_delivery_ledger import build_device_policy_fingerprint
        current_fingerprint = build_device_policy_fingerprint(
            db,
            user_id=actor_id,
            company_id=company_id,
        )
        # Represent a pre-existing legacy acknowledged snapshot using the
        # database's permitted lifecycle. New rows must begin as building,
        # then transition through ready before acknowledgement. The historical
        # incomplete-permission fingerprint is fixed at insertion.
        previous_snapshot = db.get(
            SyncDeviceSnapshot, uuid.UUID(snapshot["snapshot_id"])
        )
        legacy_created_at = datetime.now(timezone.utc)
        legacy_snapshot = SyncDeviceSnapshot(
            id=uuid.uuid4(),
            device_id=uuid.UUID(device["id"]),
            company_id=company_id,
            policy_epoch=previous_snapshot.policy_epoch,
            policy_fingerprint=current_fingerprint,
            snapshot_revision=2,
            status="building",
            item_count=2,
            manifest_sha256="a" * 64,
            created_at=legacy_created_at,
            expires_at=legacy_created_at + timedelta(days=1),
        )
        db.add(legacy_snapshot)
        db.flush()
        legacy_snapshot.status = "ready"
        db.flush()
        legacy_snapshot.status = "acknowledged"
        legacy_snapshot.acknowledged_at = datetime.now(timezone.utc)
        db.commit()

    blocked_incomplete_delta = client.get(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=headers,
    )
    assert blocked_incomplete_delta.status_code == 403, blocked_incomplete_delta.text

    blocked_incomplete_ack = client.post(
        f"/api/v1/sync/devices/{device['id']}/acknowledge",
        headers=headers,
        json={"through_revision": 3},
    )
    assert blocked_incomplete_ack.status_code == 403, blocked_incomplete_ack.text

    with SessionLocal() as db:
        stored_device = db.get(SyncDevice, uuid.UUID(device["id"]))
        assert stored_device.last_delivered_revision == 3
        assert stored_device.last_acknowledged_revision == 2

    # Android devices cannot use the full-company GM bootstrap route.
    android_credential = secrets.token_urlsafe(32)
    android_registration = client.post(
        f"/api/v1/sync/companies/{company_id}/devices",
        headers=api_context["headers"],
        json={
            "installation_id": str(uuid.uuid4()),
            "device_name": "Android scope test",
            "device_type": "android",
            "platform": "Android",
            "app_version": "test",
            "device_credential": android_credential,
        },
    )
    assert android_registration.status_code == 201, android_registration.text
    android_snapshot = client.post(
        f"/api/v1/sync/devices/{android_registration.json()['id']}/gm-snapshots",
        headers={**api_context["headers"], "X-Sync-Device-Token": android_credential},
    )
    assert android_snapshot.status_code == 403



def test_gm_snapshot_requires_full_replica_permission(api_context):
    device = _register_device(api_context)
    company_id = uuid.UUID(api_context["company"]["id"])
    role_id = uuid.UUID(api_context["role_id"])
    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "sync.replica.full")
        )
        assert permission is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission.id,
            )
        )
        db.commit()

    response = client.post(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots",
        headers=_device_headers(api_context, device),
    )
    assert response.status_code == 403, response.text
    with SessionLocal() as db:
        assert db.scalar(
            select(SyncDeviceSnapshot.id).where(
                SyncDeviceSnapshot.device_id == uuid.UUID(device["id"])
            )
        ) is None

def test_gm_projection_permission_contract_covers_every_policy_and_catalogue_entry():
    from app.access_control_catalogue import PERMISSIONS
    from app.services.sync_delivery_ledger import (
        GM_REQUIRED_REFERENCE_PERMISSIONS,
        gm_replica_required_permissions,
    )

    required = gm_replica_required_permissions()
    assert len(required) == 28
    assert {
        policy.read_permission for policy in SYNC_ENTITY_POLICIES.values()
    } <= required
    assert set(GM_REQUIRED_REFERENCE_PERMISSIONS) <= required
    assert required <= set(PERMISSIONS)


@pytest.mark.parametrize(
    "permission_code",
    sorted(gm_replica_required_permissions()),
)
def test_gm_snapshot_requires_every_company_wide_projection_read_permission(
    api_context, permission_code
):
    device = _register_device(api_context)
    role_id = uuid.UUID(api_context["role_id"])

    with SessionLocal() as db:
        _grant_complete_gm_replica_permissions(db, role_id)
        permission = db.scalar(
            select(Permission).where(Permission.code == permission_code)
        )
        assert permission is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission.id,
            )
        )
        db.commit()

    response = client.post(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots",
        headers=_device_headers(api_context, device),
    )
    assert response.status_code == 403, response.text

    with SessionLocal() as db:
        assert db.scalar(
            select(SyncDeviceSnapshot.id).where(
                SyncDeviceSnapshot.device_id == uuid.UUID(device["id"])
            )
        ) is None


def test_gm_snapshot_pages_and_acknowledgement_recheck_company_read_entitlement(api_context):
    device = _register_device(api_context)
    role_id = uuid.UUID(api_context["role_id"])

    with SessionLocal() as db:
        _grant_complete_gm_replica_permissions(db, role_id)
        db.commit()

    created = client.post(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots",
        headers=_device_headers(api_context, device),
    )
    assert created.status_code == 201, created.text
    snapshot = created.json()

    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "inventory.tools.read")
        )
        assert permission is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission.id,
            )
        )
        db.commit()

    blocked_page = client.get(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots/"
        f"{snapshot['snapshot_id']}/pages",
        headers=_device_headers(api_context, device),
        params={"offset": 0},
    )
    assert blocked_page.status_code == 403, blocked_page.text

    # Restore the complete grant to prove the snapshot can still be paged,
    # then remove it again before acknowledgement.
    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "inventory.tools.read")
        )
        assert permission is not None
        db.add(RolePermission(
            role_id=role_id, permission_id=permission.id
        ))
        db.commit()

    page = client.get(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots/"
        f"{snapshot['snapshot_id']}/pages",
        headers=_device_headers(api_context, device),
        params={"offset": 0},
    )
    assert page.status_code == 200, page.text

    with SessionLocal() as db:
        permission = db.scalar(
            select(Permission).where(Permission.code == "inventory.tools.read")
        )
        assert permission is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission.id,
            )
        )
        db.commit()

    blocked_acknowledgement = client.post(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots/"
        f"{snapshot['snapshot_id']}/acknowledge",
        headers=_device_headers(api_context, device),
        json={
            "item_count": snapshot["item_count"],
            "manifest_sha256": snapshot["manifest_sha256"],
        },
    )
    assert blocked_acknowledgement.status_code == 403, blocked_acknowledgement.text


def test_gm_snapshot_rejects_project_scoped_only_projection_read_permission(api_context):
    device = _register_device(api_context)
    company_id = uuid.UUID(api_context["company"]["id"])
    role_id = uuid.UUID(api_context["role_id"])
    membership_id = uuid.UUID(api_context["membership_id"])

    with SessionLocal() as db:
        _grant_complete_gm_replica_permissions(db, role_id)
        permission = db.scalar(
            select(Permission).where(Permission.code == "inventory.tools.read")
        )
        assert permission is not None
        db.execute(
            delete(RolePermission).where(
                RolePermission.role_id == role_id,
                RolePermission.permission_id == permission.id,
            )
        )
        project = Project(
            company_id=company_id,
            code=f"SCOPED-{uuid.uuid4().hex[:8]}",
            name="Scoped permission test project",
            status="planned",
            priority="normal",
            is_active=True,
        )
        db.add(project)
        db.flush()
        scoped_role = Role(
            company_id=company_id,
            code=f"gm_scoped_{uuid.uuid4().hex[:8]}",
            name="Scoped inventory reader",
            is_system_role=False,
        )
        db.add(scoped_role)
        db.flush()
        db.add_all([
            RolePermission(role_id=scoped_role.id, permission_id=permission.id),
            MembershipRole(
                company_id=company_id,
                membership_id=membership_id,
                role_id=scoped_role.id,
                scope_type="project",
                project_id=project.id,
                is_active=True,
            ),
        ])
        db.commit()

    response = client.post(
        f"/api/v1/sync/devices/{device['id']}/gm-snapshots",
        headers=_device_headers(api_context, device),
    )
    assert response.status_code == 403, response.text





def test_employment_history_outbox_events_exclude_private_hr_fields(api_context):
    company_id = uuid.UUID(api_context["company"]["id"])
    actor_user_id = uuid.UUID(api_context["user_id"])
    suffix = uuid.uuid4().hex[:10]
    now = datetime.now(timezone.utc)

    with SessionLocal() as db:
        employee = Employee(
            company_id=company_id,
            employee_number=f"SYNC-HR-{suffix}",
            first_name="History",
            last_name="Projection",
        )
        db.add(employee)
        db.flush()

        period = EmploymentPeriod(
            company_id=company_id,
            employee_id=employee.id,
            start_date=datetime(2020, 1, 1).date(),
            end_date=datetime(2024, 6, 1).date(),
            status="resigned",
            status_changed_at=now,
            status_changed_by_user_id=actor_user_id,
            status_reason="Confidential HR narrative",
        )
        db.add(period)
        db.flush()
        record_employment_period_sync_event(
            db, period=period, actor_user_id=actor_user_id,
            operation_type="create",
        )
        record_employment_period_sync_event(
            db, period=period, actor_user_id=actor_user_id,
            operation_type="update",
            changed_fields={"end_date", "status", "status_changed_at", "updated_at"},
        )

        event = EmploymentStatusEvent(
            company_id=company_id,
            employee_id=employee.id,
            employment_period_id=period.id,
            event_type="resigned",
            from_status="active",
            to_status="resigned",
            effective_date=period.end_date,
            actor_user_id=actor_user_id,
            reason="Confidential HR narrative",
        )
        db.add(event)
        db.flush()
        record_employment_status_event_sync_event(
            db, event=event, actor_user_id=actor_user_id
        )
        db.commit()

        rows = db.scalars(
            select(SyncOutboxEvent).where(
                SyncOutboxEvent.company_id == company_id,
                SyncOutboxEvent.entity_type.in_(
                    ("employment_period", "employment_status_event")
                ),
            ).order_by(SyncOutboxEvent.company_revision)
        ).all()

    assert [row.entity_type for row in rows] == [
        "employment_period", "employment_period", "employment_status_event"
    ]
    for row in rows:
        assert "reason" not in row.payload
        assert "status_reason" not in row.payload
        assert "actor_user_id" not in row.payload
        assert "status_changed_by_user_id" not in row.payload
    assert rows[0].payload["employee_id"] == str(employee.id)
    assert rows[2].payload["employment_period_id"] == str(period.id)



def test_sync_snapshot_serialization_conflict_retries_once():
    from app.api.sync import _retry_sync_snapshot_serialization

    attempts = {"count": 0}
    db = SimpleNamespace(rollback_count=0)

    def rollback():
        db.rollback_count += 1

    db.rollback = rollback

    @_retry_sync_snapshot_serialization
    def operation(*, db):
        attempts["count"] += 1
        if attempts["count"] == 1:
            raise DBAPIError(
                "SELECT FOR UPDATE",
                {},
                SimpleNamespace(sqlstate="40001"),
            )
        return "snapshot-ready"

    assert operation(db=db) == "snapshot-ready"
    assert attempts["count"] == 2
    assert db.rollback_count == 1


def test_sync_snapshot_serialization_conflict_returns_retryable_503_after_second_failure():
    from app.api.sync import _retry_sync_snapshot_serialization
    from fastapi import HTTPException

    attempts = {"count": 0}
    db = SimpleNamespace(rollback_count=0)

    def rollback():
        db.rollback_count += 1

    db.rollback = rollback

    @_retry_sync_snapshot_serialization
    def operation(*, db):
        attempts["count"] += 1
        raise DBAPIError(
            "SELECT FOR UPDATE",
            {},
            SimpleNamespace(pgcode="40001"),
        )

    with pytest.raises(HTTPException) as error:
        operation(db=db)
    assert error.value.status_code == 503
    assert "Retry the request" in error.value.detail
    assert attempts["count"] == 2
    assert db.rollback_count == 2

def test_repeatable_read_device_lock_conflict_is_postgres_serialization_failure(api_context):
    from sqlalchemy import text, update

    from app.api.sync import _is_postgres_serialization_failure

    device = _register_device(api_context)
    device_id = uuid.UUID(device["id"])

    with SessionLocal() as first, SessionLocal() as second:
        first.execute(text("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"))
        observed_company_id = first.scalar(
            select(SyncDevice.company_id).where(SyncDevice.id == device_id)
        )
        assert str(observed_company_id) == api_context["company"]["id"]

        second.execute(
            update(SyncDevice)
            .where(SyncDevice.id == device_id)
            .values(last_seen_at=datetime.now(timezone.utc))
        )
        second.commit()

        with pytest.raises(DBAPIError) as conflict:
            first.scalar(
                select(SyncDevice)
                .where(SyncDevice.id == device_id)
                .with_for_update()
            )
        assert _is_postgres_serialization_failure(conflict.value)
        first.rollback()


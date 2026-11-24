import uuid

from datetime import datetime, timezone

from sqlalchemy import select

from app.database import SessionLocal
from app.models import SyncChange, SyncDevice
from tests.test_api import api_context, client


def _register_device(context, installation_id=None):
    installation_id = installation_id or uuid.uuid4()
    response = client.post(
        f"/api/v1/sync/companies/{context['company']['id']}/devices",
        headers=context["headers"],
        json={
            "installation_id": str(installation_id),
            "device_name": "Test GM Computer",
            "device_type": "gm_desktop",
            "platform": "Linux",
            "app_version": "test",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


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
        },
    )
    assert same.status_code == 200, same.text
    assert same.json()["id"] == device["id"]
    assert same.json()["device_name"] == "Renamed GM Computer"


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
        },
    )
    assert response.status_code == 409


def test_conflicting_batch_is_rolled_back_atomically(api_context):
    device = _register_device(api_context)
    url = f"/api/v1/sync/devices/{device['id']}/changes"

    original = _change()
    first = client.post(
        url, headers=api_context["headers"], json={"changes": [original]}
    )
    assert first.status_code == 200, first.text

    new_change = _change()
    altered_existing = dict(original)
    altered_existing["payload"] = {"first_name": "Changed"}

    response = client.post(
        url,
        headers=api_context["headers"],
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


def test_sync_change_receipt_is_idempotent(api_context):
    device = _register_device(api_context)
    change = _change()
    url = f"/api/v1/sync/devices/{device['id']}/changes"

    first = client.post(
        url, headers=api_context["headers"], json={"changes": [change]}
    )
    assert first.status_code == 200, first.text
    assert first.json()["results"][0]["status"] == "received"
    assert first.json()["results"][0]["duplicate"] is False

    second = client.post(
        url, headers=api_context["headers"], json={"changes": [change]}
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


def test_sync_change_id_cannot_be_reused_with_different_payload(api_context):
    device = _register_device(api_context)
    change = _change()
    url = f"/api/v1/sync/devices/{device['id']}/changes"

    first = client.post(
        url, headers=api_context["headers"], json={"changes": [change]}
    )
    assert first.status_code == 200, first.text

    altered = dict(change)
    altered["payload"] = {"first_name": "Different"}
    second = client.post(
        url, headers=api_context["headers"], json={"changes": [altered]}
    )
    assert second.status_code == 409


def test_revoked_device_cannot_submit_changes(api_context):
    device = _register_device(api_context)
    revoke = client.post(
        f"/api/v1/sync/companies/{api_context['company']['id']}"
        f"/devices/{device['id']}/revoke",
        headers=api_context["headers"],
    )
    assert revoke.status_code == 200, revoke.text
    assert revoke.json()["revoked_at"] is not None

    response = client.post(
        f"/api/v1/sync/devices/{device['id']}/changes",
        headers=api_context["headers"],
        json={"changes": [_change()]},
    )
    assert response.status_code == 403

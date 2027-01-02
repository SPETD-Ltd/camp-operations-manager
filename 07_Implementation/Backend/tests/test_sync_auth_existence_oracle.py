import uuid

import pytest
from fastapi import HTTPException

pytest_plugins = ("test_api",)

from test_api import client

from app.services import sync_auth


def test_sync_device_auth_hides_device_existence_before_company_authorisation(
    api_context,
    monkeypatch,
):
    company_id = api_context["company"]["id"]
    credential = "sync-existence-oracle-test-device-credential-2027"
    registration = client.post(
        f"/api/v1/sync/companies/{company_id}/devices",
        headers=api_context["headers"],
        json={
            "installation_id": str(uuid.uuid4()),
            "device_name": "Existence oracle test device",
            "device_type": "gm_desktop",
            "platform": "Linux",
            "app_version": "test",
            "device_credential": credential,
        },
    )
    assert registration.status_code == 201, registration.text

    def deny_company_access(*args, **kwargs):
        raise HTTPException(status_code=403, detail="Permission denied.")

    monkeypatch.setattr(sync_auth, "require_company_permission", deny_company_access)
    headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": credential,
    }

    existing = client.get(
        f"/api/v1/sync/devices/{registration.json()['id']}/changes",
        headers=headers,
    )
    missing = client.get(
        f"/api/v1/sync/devices/{uuid.uuid4()}/changes",
        headers=headers,
    )

    assert existing.status_code == missing.status_code == 404
    assert existing.json() == missing.json() == {"detail": "Device not found."}

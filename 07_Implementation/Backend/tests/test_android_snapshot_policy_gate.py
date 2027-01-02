import uuid
from dataclasses import replace

import pytest

pytest_plugins = ("test_api",)

from test_api import client

from app.api.sync import SYNC_ENTITY_POLICIES


def test_android_snapshot_routes_fail_closed_until_an_entity_policy_is_enabled(
    api_context,
    monkeypatch,
):
    company_id = api_context["company"]["id"]
    credential = "android-snapshot-policy-gate-test-credential-2027"
    headers = {
        **api_context["headers"],
        "X-Sync-Device-Token": credential,
    }
    registration = client.post(
        f"/api/v1/sync/companies/{company_id}/devices",
        headers=api_context["headers"],
        json={
            "installation_id": str(uuid.uuid4()),
            "device_name": "Android snapshot policy gate test device",
            "device_type": "android",
            "platform": "Android",
            "app_version": "test",
            "device_credential": credential,
        },
    )
    assert registration.status_code == 201, registration.text
    device_id = registration.json()["id"]
    snapshot_url = f"/api/v1/sync/devices/{device_id}/snapshots"

    disabled = client.post(snapshot_url, headers=headers)
    assert disabled.status_code == 403, disabled.text

    supported_scope_kinds = {
        "employee",
        "project",
        "task",
        "task_status_history",
        "task_dependency",
        "task_contributor",
        "task_assignment_history",
        "task_workforce_requirement",
    }
    entity_type, original_policy = next(
        (entity_type, policy)
        for entity_type, policy in SYNC_ENTITY_POLICIES.items()
        if policy.scope_kind in supported_scope_kinds
    )
    monkeypatch.setitem(
        SYNC_ENTITY_POLICIES,
        entity_type,
        replace(original_policy, android_enabled=True),
    )
    staged = client.post(snapshot_url, headers=headers)
    assert staged.status_code == 201, staged.text
    snapshot = staged.json()

    monkeypatch.setitem(SYNC_ENTITY_POLICIES, entity_type, original_policy)

    page = client.get(
        f"{snapshot_url}/{snapshot['snapshot_id']}/pages",
        headers=headers,
    )
    assert page.status_code == 403, page.text

    acknowledgement = client.post(
        f"{snapshot_url}/{snapshot['snapshot_id']}/acknowledge",
        headers=headers,
        json={
            "item_count": snapshot["item_count"],
            "manifest_sha256": snapshot["manifest_sha256"],
        },
    )
    assert acknowledgement.status_code == 403, acknowledgement.text

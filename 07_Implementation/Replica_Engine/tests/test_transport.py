from __future__ import annotations

import http
import io
import json
import sys
from types import SimpleNamespace
import urllib.error
import urllib.parse
import uuid

import pytest

import camp_replica.key_store as key_store
from camp_replica.device_credentials import DeviceCredentialStore, SERVICE_NAME
from camp_replica.transport import (
    GMReplicaHTTPTransport,
    SyncHTTPError,
    SyncTransportError,
)


DEVICE_ID = "11111111-1111-4111-8111-111111111111"
SNAPSHOT_ID = "22222222-2222-4222-8222-222222222222"


class FakeResponse:
    def __init__(self, payload: object, status: int = 200):
        self.status = status
        self.body = json.dumps(payload).encode("utf-8")
        self.closed = False

    def read(self, size: int = -1) -> bytes:
        return self.body if size < 0 else self.body[:size]

    def close(self) -> None:
        self.closed = True


class FakeOpener:
    def __init__(self, payload: object):
        self.response = FakeResponse(payload)
        self.request = None
        self.timeout = None

    def open(self, request, timeout):
        self.request = request
        self.timeout = timeout
        return self.response


def transport(opener=None, **kwargs):
    return GMReplicaHTTPTransport(
        base_url="https://sync.example.test",
        device_id=DEVICE_ID,
        bearer_token="bearer-secret",
        device_token="dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
        opener=opener or FakeOpener({"ok": True}),
        **kwargs,
    )


def transport_with_store(opener, credential_store):
    return GMReplicaHTTPTransport.from_credential_store(
        base_url="https://sync.example.test",
        device_id=DEVICE_ID,
        bearer_token="bearer-secret",
        credential_store=credential_store,
        opener=opener,
    )


def test_transport_requires_https_except_loopback():
    with pytest.raises(ValueError, match="HTTPS"):
        GMReplicaHTTPTransport(
            base_url="http://sync.example.test", device_id=DEVICE_ID,
            bearer_token="a", device_token="dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
        )
    local = GMReplicaHTTPTransport(
        base_url="http://127.0.0.1:8000", device_id=DEVICE_ID,
        bearer_token="a", device_token="dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
    )
    assert local
    ipv6_local = GMReplicaHTTPTransport(
        base_url="http://[::1]:8000", device_id=DEVICE_ID,
        bearer_token="a", device_token="dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
    )
    assert ipv6_local


def test_integer_timeout_is_normalized_to_float():
    client = transport(timeout=5)
    assert client._timeout == 5.0
    assert isinstance(client._timeout, float)


def test_snapshot_create_sends_both_credentials_and_closes_response():
    opener = FakeOpener({"snapshot_id": SNAPSHOT_ID})
    result = transport(opener).create_snapshot()

    assert result == {"snapshot_id": SNAPSHOT_ID}
    assert opener.request.method == "POST"
    assert opener.request.full_url.endswith(f"/sync/devices/{DEVICE_ID}/gm-snapshots")
    assert opener.request.get_header("Authorization") == "Bearer bearer-secret"
    assert opener.request.get_header("X-sync-device-token") == "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd"
    assert opener.response.closed
    assert opener.timeout == 30.0


def test_device_registration_omits_device_header_and_persists_after_server_confirmation():
    class CredentialStore:
        def __init__(self):
            self.saved = []

        def store_credential(self, device_id, credential):
            self.saved.append((device_id, credential))

    company_id = "33333333-3333-4333-8333-333333333333"
    installation_id = "44444444-4444-4444-8444-444444444444"
    registered_id = "55555555-5555-4555-8555-555555555555"
    credential = "z" * 64
    opener = FakeOpener({
        "id": registered_id,
        "company_id": company_id,
        "installation_id": installation_id,
        "device_type": "gm_desktop",
        "credential_version": 0,
        "revoked_at": None,
    })
    store = CredentialStore()

    client, result = GMReplicaHTTPTransport.register_device(
        base_url="https://sync.example.test",
        company_id=company_id,
        installation_id=installation_id,
        device_name="Nick's GM desktop",
        bearer_token="fresh-user-bearer",
        device_credential=credential,
        credential_store=store,
        platform="Linux",
        app_version="0.1.0",
        opener=opener,
    )

    assert client.device_id == registered_id
    assert client._device_token == credential
    assert result["credential_version"] == 0
    assert opener.request.method == "POST"
    assert opener.request.full_url.endswith(f"/sync/companies/{company_id}/devices")
    assert opener.request.get_header("Authorization") == "Bearer fresh-user-bearer"
    assert opener.request.get_header("X-sync-device-token") is None
    assert json.loads(opener.request.data) == {
        "installation_id": installation_id,
        "device_name": "Nick's GM desktop",
        "device_type": "gm_desktop",
        "device_credential": credential,
        "platform": "Linux",
        "app_version": "0.1.0",
    }
    assert store.saved == [(registered_id, credential)]


def test_device_registration_can_retry_exact_request_after_vault_failure():
    class CredentialStore:
        def __init__(self):
            self.calls = 0
            self.saved = None

        def store_credential(self, device_id, credential):
            self.calls += 1
            if self.calls == 1:
                raise RuntimeError("keyring unavailable")
            self.saved = (device_id, credential)

    class SequenceOpener:
        def __init__(self):
            self.requests = []

        def open(self, request, timeout):
            self.requests.append(request)
            return FakeResponse({
                "id": "55555555-5555-4555-8555-555555555555",
                "company_id": "33333333-3333-4333-8333-333333333333",
                "installation_id": "44444444-4444-4444-8444-444444444444",
                "device_type": "gm_desktop",
                "credential_version": 0,
                "revoked_at": None,
            })

    store = CredentialStore()
    opener = SequenceOpener()
    kwargs = {
        "base_url": "https://sync.example.test",
        "company_id": "33333333-3333-4333-8333-333333333333",
        "installation_id": "44444444-4444-4444-8444-444444444444",
        "device_name": "GM desktop",
        "bearer_token": "fresh-user-bearer",
        "device_credential": "z" * 64,
        "credential_store": store,
        "opener": opener,
    }
    with pytest.raises(RuntimeError, match="keyring unavailable"):
        GMReplicaHTTPTransport.register_device(**kwargs)

    client, _ = GMReplicaHTTPTransport.register_device(**kwargs)

    assert client.device_id == "55555555-5555-4555-8555-555555555555"
    assert store.saved == ("55555555-5555-4555-8555-555555555555", "z" * 64)
    assert len(opener.requests) == 2
    assert opener.requests[0].data == opener.requests[1].data


def test_device_registration_rejects_mismatched_server_identity_before_vault_write():
    class CredentialStore:
        saved = False

        def store_credential(self, device_id, credential):
            self.saved = True

    store = CredentialStore()
    opener = FakeOpener({
        "id": "55555555-5555-4555-8555-555555555555",
        "company_id": "66666666-6666-4666-8666-666666666666",
        "installation_id": "44444444-4444-4444-8444-444444444444",
        "device_type": "gm_desktop",
        "credential_version": 0,
        "revoked_at": None,
    })
    with pytest.raises(SyncTransportError, match="unexpected device registration"):
        GMReplicaHTTPTransport.register_device(
            base_url="https://sync.example.test",
            company_id="33333333-3333-4333-8333-333333333333",
            installation_id="44444444-4444-4444-8444-444444444444",
            device_name="GM desktop",
            bearer_token="fresh-user-bearer",
            device_credential="z" * 64,
            credential_store=store,
            opener=opener,
        )
    assert not store.saved


def test_generated_device_credential_has_contract_length_and_printable_entropy():
    from camp_replica.transport import generate_device_credential

    credential = generate_device_credential()
    assert 32 <= len(credential) <= 128
    assert credential.isascii()
    assert all(33 <= ord(character) <= 126 for character in credential)


def test_transport_loads_device_token_from_credential_store():
    class CredentialStore:
        def __init__(self):
            self.requested_device = None

        def load_credential(self, device_id):
            self.requested_device = device_id
            return "vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv"

    credentials = CredentialStore()
    opener = FakeOpener({"snapshot_id": SNAPSHOT_ID})
    client = GMReplicaHTTPTransport.from_credential_store(
        base_url="https://sync.example.test",
        device_id=DEVICE_ID,
        bearer_token="fresh-user-bearer",
        credential_store=credentials,
        opener=opener,
    )

    assert credentials.requested_device == DEVICE_ID
    assert client.device_id == DEVICE_ID
    client.create_snapshot()
    assert opener.request.get_header("Authorization") == "Bearer fresh-user-bearer"
    assert opener.request.get_header("X-sync-device-token") == "vvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvvv"


def test_transport_rejects_missing_credential_store_interface():
    with pytest.raises(TypeError, match="credential store"):
        GMReplicaHTTPTransport.from_credential_store(
            base_url="https://sync.example.test",
            device_id=DEVICE_ID,
            bearer_token="fresh-user-bearer",
            credential_store=object(),
        )


def test_credential_rotation_updates_server_before_local_vault():
    class CredentialStore:
        def __init__(self):
            self.value = "a" * 64
            self.rotations = []

        def load_credential(self, device_id):
            assert device_id == DEVICE_ID
            return self.value

        def rotate_credential(self, device_id, credential):
            self.rotations.append((device_id, credential))
            self.value = credential

    credentials = CredentialStore()
    opener = FakeOpener({
        "id": DEVICE_ID,
        "company_id": "33333333-3333-4333-8333-333333333333",
        "credential_version": 5,
    })
    client = transport_with_store(opener, credentials)
    result = client.rotate_device_credential(
        company_id="33333333-3333-4333-8333-333333333333",
        credential_store=credentials,
        new_credential="b" * 64,
        expected_version=4,
    )

    assert result["credential_version"] == 5
    assert opener.request.method == "POST"
    assert opener.request.full_url.endswith(
        f"/sync/companies/33333333-3333-4333-8333-333333333333/devices/{DEVICE_ID}/credential/rotate"
    )
    assert json.loads(opener.request.data) == {
        "current_credential": "a" * 64,
        "new_credential": "b" * 64,
        "expected_version": 4,
    }
    assert credentials.value == "b" * 64
    assert credentials.rotations == [(DEVICE_ID, "b" * 64)]
    assert client._device_token == "b" * 64


def test_credential_rotation_can_be_retried_after_local_vault_failure():
    class CredentialStore:
        def __init__(self):
            self.value = "a" * 64
            self.fail_once = True

        def load_credential(self, device_id):
            return self.value

        def rotate_credential(self, device_id, credential):
            if self.fail_once:
                self.fail_once = False
                raise RuntimeError("keyring temporarily unavailable")
            self.value = credential

    class SequenceOpener:
        def __init__(self):
            self.requests = []

        def open(self, request, timeout):
            self.requests.append(request)
            return FakeResponse({
                "id": DEVICE_ID,
                "company_id": "33333333-3333-4333-8333-333333333333",
                "credential_version": 5,
            })

    credentials = CredentialStore()
    opener = SequenceOpener()
    client = transport_with_store(opener, credentials)

    kwargs = {
        "company_id": "33333333-3333-4333-8333-333333333333",
        "credential_store": credentials,
        "new_credential": "b" * 64,
        "expected_version": 4,
    }
    with pytest.raises(RuntimeError, match="keyring temporarily unavailable"):
        client.rotate_device_credential(**kwargs)

    assert credentials.value == "a" * 64
    assert client._device_token == "a" * 64

    client.rotate_device_credential(**kwargs)

    assert credentials.value == "b" * 64
    assert len(opener.requests) == 2
    assert json.loads(opener.requests[1].data)["current_credential"] == "a" * 64


def test_credential_rotation_recovers_when_keyring_write_persisted_before_error():
    class CredentialStore:
        def __init__(self):
            self.value = "a" * 64
            self.fail_after_write = True
            self.writes = []

        def load_credential(self, device_id):
            return self.value

        def rotate_credential(self, device_id, credential):
            self.value = credential
            self.writes.append(credential)
            if self.fail_after_write:
                self.fail_after_write = False
                raise RuntimeError("keyring read-back failed")

    class SequenceOpener:
        def __init__(self):
            self.requests = []

        def open(self, request, timeout):
            self.requests.append(request)
            return FakeResponse({
                "id": DEVICE_ID,
                "company_id": "33333333-3333-4333-8333-333333333333",
                "credential_version": 5,
            })

    credentials = CredentialStore()
    opener = SequenceOpener()
    client = transport_with_store(opener, credentials)
    kwargs = {
        "company_id": "33333333-3333-4333-8333-333333333333",
        "credential_store": credentials,
        "new_credential": "b" * 64,
        "expected_version": 4,
    }

    with pytest.raises(RuntimeError, match="keyring read-back failed"):
        client.rotate_device_credential(**kwargs)

    assert credentials.value == "b" * 64
    assert client._device_token == "a" * 64

    result = client.rotate_device_credential(**kwargs)

    assert result["credential_version"] == 5
    assert client._device_token == "b" * 64
    assert len(opener.requests) == 2
    retry_payload = json.loads(opener.requests[1].data)
    assert retry_payload == {
        "current_credential": "b" * 64,
        "new_credential": "b" * 64,
        "expected_version": 4,
    }


def test_credential_rotation_rejects_unexpected_server_result_before_local_write():
    class CredentialStore:
        def __init__(self):
            self.rotated = False

        def load_credential(self, device_id):
            return "a" * 64

        def rotate_credential(self, device_id, credential):
            self.rotated = True

    credentials = CredentialStore()
    opener = FakeOpener({
        "id": DEVICE_ID,
        "company_id": "33333333-3333-4333-8333-333333333333",
        "credential_version": 99,
    })
    client = transport_with_store(opener, credentials)
    with pytest.raises(SyncTransportError, match="unexpected device credential"):
        client.rotate_device_credential(
            company_id="33333333-3333-4333-8333-333333333333",
            credential_store=credentials,
            new_credential="b" * 64,
            expected_version=4,
        )
    assert not credentials.rotated


def test_device_revocation_confirms_server_before_deleting_local_credential():
    class CredentialStore:
        def __init__(self):
            self.deleted = []

        def delete_credential(self, device_id):
            self.deleted.append(device_id)

    company_id = "33333333-3333-4333-8333-333333333333"
    store = CredentialStore()
    opener = FakeOpener({
        "id": DEVICE_ID,
        "company_id": company_id,
        "revoked_at": "2026-12-17T00:00:00Z",
    })
    result = transport(opener).revoke_device(company_id=company_id, credential_store=store)
    assert result["revoked_at"] is not None
    assert opener.request.method == "POST"
    assert opener.request.full_url.endswith(
        f"/sync/companies/{company_id}/devices/{DEVICE_ID}/revoke"
    )
    assert store.deleted == [DEVICE_ID]


def test_device_revocation_can_retry_local_delete_after_server_success():
    class CredentialStore:
        def __init__(self):
            self.fail_once = True
            self.deleted = False

        def delete_credential(self, device_id):
            if self.fail_once:
                self.fail_once = False
                raise RuntimeError("keyring unavailable")
            self.deleted = True

    class SequenceOpener:
        def __init__(self):
            self.calls = 0

        def open(self, request, timeout):
            self.calls += 1
            return FakeResponse({
                "id": DEVICE_ID,
                "company_id": "33333333-3333-4333-8333-333333333333",
                "revoked_at": "2026-12-17T00:00:00Z",
            })

    store = CredentialStore()
    opener = SequenceOpener()
    client = transport(opener)
    with pytest.raises(RuntimeError, match="keyring unavailable"):
        client.revoke_device(company_id="33333333-3333-4333-8333-333333333333", credential_store=store)
    assert not store.deleted
    client.revoke_device(company_id="33333333-3333-4333-8333-333333333333", credential_store=store)
    assert store.deleted
    assert opener.calls == 2


def test_device_revocation_does_not_delete_credential_for_unexpected_server_result():
    class CredentialStore:
        deleted = False

        def delete_credential(self, device_id):
            self.deleted = True

    store = CredentialStore()
    opener = FakeOpener({
        "id": DEVICE_ID,
        "company_id": "66666666-6666-4666-8666-666666666666",
        "revoked_at": "2026-12-17T00:00:00Z",
    })
    with pytest.raises(SyncTransportError, match="unexpected device revocation"):
        transport(opener).revoke_device(
            company_id="33333333-3333-4333-8333-333333333333",
            credential_store=store,
        )
    assert not store.deleted


def test_snapshot_page_uses_encoded_offset_and_ack_posts_exact_contract():
    opener = FakeOpener({"items": []})
    client = transport(opener)
    client.get_snapshot_page(SNAPSHOT_ID, offset=500)
    assert urllib.parse.urlsplit(opener.request.full_url).path.endswith(
        f"/gm-snapshots/{SNAPSHOT_ID}/pages"
    )
    assert urllib.parse.parse_qs(urllib.parse.urlsplit(opener.request.full_url).query) == {
        "offset": ["500"]
    }

    client.acknowledge_snapshot(
        SNAPSHOT_ID, item_count=3, manifest_sha256="a" * 64
    )
    assert opener.request.method == "POST"
    assert json.loads(opener.request.data) == {
        "item_count": 3, "manifest_sha256": "a" * 64
    }


def test_delta_pull_and_ack_use_legacy_gm_company_revision_contract():
    opener = FakeOpener({"changes": []})
    client = transport(opener)
    client.pull_changes(after_revision=19, limit=250)
    query = urllib.parse.parse_qs(urllib.parse.urlsplit(opener.request.full_url).query)
    assert query == {"after_revision": ["19"], "limit": ["250"]}

    client.acknowledge_changes(through_revision=24)
    assert json.loads(opener.request.data) == {"through_revision": 24}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"base_url": "https://user:pass@example.test"},
        {"base_url": "https://@example.test"},
        {"base_url": "https:///missing-host"},
        {"base_url": "https://:443"},
        {"base_url": "ftp://sync.example.test"},
        {"base_url": "https://example.test?token=x"},
        {"base_url": "https://example.test#fragment"},
        {"base_url": "https://example.test?"},
        {"base_url": "https://example.test#"},
        {"base_url": "https://example.test:"},
        {"base_url": "https://example.test:invalid"},
        {"base_url": "https://example.test:65536"},
        {"base_url": "https://example.test:0"},
        {"base_url": "https://[::1"},
        {"base_url": "https://example.test\\@attacker.test"},
        {"base_url": "https://example.test/path with spaces"},
        {"base_url": None},
        {"base_url": 123},
        {"device_id": "not-a-uuid"},
        {"bearer_token": ""},
        {"device_token": ""},
        {"device_token": "too-short"},
        {"bearer_token": "token with spaces"},
        {"bearer_token": "token\r\nInjected: yes"},
        {"device_token": "non-ascii-£"},
        {"device_token": "x" * 8193},
        {"timeout": float("nan")},
        {"timeout": float("inf")},
        {"timeout": 10**10000},
        {"timeout": 0},
        {"timeout": -1},
        {"timeout": "5"},
        {"timeout": None},
        {"timeout": True},
        {"max_response_bytes": True},
        {"max_response_bytes": sys.maxsize},
        {"max_response_bytes": 10**10000},
    ],
)
def test_constructor_rejects_unsafe_or_incomplete_configuration(kwargs):
    values = {
        "base_url": "https://sync.example.test",
        "device_id": DEVICE_ID,
        "bearer_token": "a",
        "device_token": "dddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddddd",
    }
    values.update(kwargs)
    with pytest.raises(ValueError):
        GMReplicaHTTPTransport(**values)


def test_max_response_size_accepts_platform_safe_read_boundary():
    client = transport(FakeOpener({}), max_response_bytes=sys.maxsize - 1)
    assert client._max_response_bytes == sys.maxsize - 1


def test_request_rejects_oversized_non_object_and_non_standard_json_responses():
    opener = FakeOpener({"payload": "x" * 2000})
    client = transport(opener, max_response_bytes=1024)
    with pytest.raises(SyncTransportError, match="size limit"):
        client.create_snapshot()

    opener = FakeOpener(["not", "an", "object"])
    with pytest.raises(SyncTransportError, match="response shape"):
        transport(opener).create_snapshot()

    class RawResponse(FakeResponse):
        def __init__(self, body: bytes):
            self.status = 200
            self.body = body
            self.closed = False

    opener = FakeOpener({})
    opener.response = RawResponse(b'{"revision": NaN}')
    with pytest.raises(SyncTransportError, match="invalid JSON"):
        transport(opener).create_snapshot()
    assert opener.response.closed


def test_json_nesting_limit_accepts_exact_boundary_and_ignores_string_delimiters():
    boundary_body = b'{"nested":' + b"[" * 63 + b"0" + b"]" * 63 + b"}"
    opener = FakeOpener({})
    opener.response = RawBodyResponseForTest(boundary_body)
    result = transport(opener).create_snapshot()
    nested = result["nested"]
    for _ in range(63):
        nested = nested[0]
    assert nested == 0
    assert opener.response.closed

    string_body = json.dumps({
        "text": 'brackets: [{]} and an escaped quote: "',
    }).encode("utf-8")
    opener = FakeOpener({})
    opener.response = RawBodyResponseForTest(string_body)
    assert transport(opener).create_snapshot() == {"text": 'brackets: [{]} and an escaped quote: "'}
    assert opener.response.closed


def test_json_nesting_limit_rejects_first_level_over_boundary():
    body = b"[" * 65 + b"0" + b"]" * 65
    opener = FakeOpener({})
    opener.response = RawBodyResponseForTest(body)
    with pytest.raises(SyncTransportError, match="invalid JSON"):
        transport(opener).create_snapshot()
    assert opener.response.closed


class RawBodyResponseForTest(FakeResponse):
    def __init__(self, body: bytes):
        self.status = 200
        self.body = body
        self.closed = False


def test_http_error_is_sanitized_and_reports_status():
    opener = FakeOpener({})
    def reject(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url, 403, "Forbidden", {},
            io.BytesIO(b'{"detail":"Not authorised"}'),
        )
    opener.open = reject
    with pytest.raises(SyncHTTPError, match="HTTP 403: request rejected") as error:
        transport(opener).create_snapshot()
    assert error.value.status_code == 403


def test_invalid_limits_and_identifiers_are_rejected_before_network():
    client = transport()
    with pytest.raises(ValueError):
        client.pull_changes(after_revision=-1)
    with pytest.raises(ValueError):
        client.pull_changes(after_revision=0, limit=501)
    with pytest.raises(ValueError):
        client.get_snapshot_page("bad-id", offset=0)
    with pytest.raises(ValueError):
        client.get_snapshot_page(SNAPSHOT_ID, offset=-1)
    with pytest.raises(ValueError):
        client.acknowledge_snapshot(
            SNAPSHOT_ID, item_count=0, manifest_sha256="A" * 64
        )



def test_http_error_response_stream_is_closed_without_exposing_body():
    opener = FakeOpener({})
    error_body = io.BytesIO(b'{"detail":"sensitive server response"}')

    def reject(request, timeout):
        raise urllib.error.HTTPError(
            request.full_url, 302, "Found",
            {"Location": "https://attacker.example.test/collect"},
            error_body,
        )

    opener.open = reject
    with pytest.raises(SyncHTTPError) as error:
        transport(opener).create_snapshot()

    assert error.value.status_code == 302
    assert str(error.value) == "Sync server returned HTTP 302: request rejected"
    assert error_body.closed


def test_success_response_close_failure_does_not_mask_valid_response():
    class CloseFailureResponse(FakeResponse):
        def close(self):
            raise OSError("private response cleanup diagnostic")

    opener = FakeOpener({"snapshot_id": SNAPSHOT_ID})
    opener.response = CloseFailureResponse({"snapshot_id": SNAPSHOT_ID})

    assert transport(opener).create_snapshot() == {"snapshot_id": SNAPSHOT_ID}


def test_http_error_close_failure_does_not_mask_sanitized_status():
    class CloseFailureHTTPError(urllib.error.HTTPError):
        def close(self):
            raise OSError("private HTTP error cleanup diagnostic")

    opener = FakeOpener({})

    def reject(request, timeout):
        raise CloseFailureHTTPError(
            request.full_url, 403, "Forbidden", {},
            io.BytesIO(b'{"detail":"sensitive server response"}'),
        )

    opener.open = reject
    with pytest.raises(SyncHTTPError) as error:
        transport(opener).create_snapshot()

    assert error.value.status_code == 403
    assert str(error.value) == "Sync server returned HTTP 403: request rejected"
    assert "private" not in str(error.value)
    assert "sensitive" not in str(error.value)


@pytest.mark.parametrize(
    "failure",
    [
        http.client.RemoteDisconnected("private connection diagnostic"),
        http.client.IncompleteRead(b"partial response", 100),
    ],
)
def test_http_protocol_failures_are_sanitized(failure):
    opener = FakeOpener({})

    def reject(request, timeout):
        raise failure

    opener.open = reject
    with pytest.raises(SyncTransportError, match="Could not reach the sync server") as error:
        transport(opener).create_snapshot()

    assert "private" not in str(error.value)
    assert "partial response" not in str(error.value)


@pytest.mark.parametrize(
    "revoked_at",
    [None, "", "not-a-timestamp", "2026-12-17T00:00:00", 123, True],
)
def test_device_revocation_rejects_missing_or_invalid_timestamp_before_local_delete(
    revoked_at,
):
    class CredentialStore:
        deleted = False

        def delete_credential(self, device_id):
            self.deleted = True

    company_id = "33333333-3333-4333-8333-333333333333"
    store = CredentialStore()
    opener = FakeOpener({
        "id": DEVICE_ID,
        "company_id": company_id,
        "revoked_at": revoked_at,
    })

    with pytest.raises(SyncTransportError, match="unexpected device revocation"):
        transport(opener).revoke_device(
            company_id=company_id,
            credential_store=store,
        )

    assert not store.deleted


class IntegrationKeyring:
    __module__ = "keyring.backends.SecretService"
    __qualname__ = "Keyring"
    priority = 5

    def __init__(self):
        self.values = {}
        self.writes = 0

    def get_password(self, service, account):
        return self.values.get((service, account))

    def set_password(self, service, account, password):
        self.writes += 1
        self.values[(service, account)] = password

    def delete_password(self, service, account):
        self.values.pop((service, account), None)


def _integration_credential_store(monkeypatch, backend, backend_type, lock_path):
    def import_test_backend(module_name):
        if module_name == "keyring.backends.SecretService":
            return SimpleNamespace(Keyring=backend_type)
        raise ImportError(module_name)

    monkeypatch.setattr(key_store, "import_module", import_test_backend)
    return DeviceCredentialStore(backend, lock_path=lock_path)


class SequenceResponseOpener:
    def __init__(self, payloads):
        self.payloads = list(payloads)
        self.requests = []

    def open(self, request, timeout):
        self.requests.append(request)
        return FakeResponse(self.payloads[len(self.requests) - 1])


def test_real_credential_vault_and_transport_complete_device_lifecycle(
    tmp_path, monkeypatch
):
    company_id = "33333333-3333-4333-8333-333333333333"
    installation_id = "44444444-4444-4444-8444-444444444444"
    registered_id = "55555555-5555-4555-8555-555555555555"
    initial = "a" * 64
    replacement = "b" * 64
    backend = IntegrationKeyring()
    store = _integration_credential_store(
        monkeypatch, backend, IntegrationKeyring, tmp_path / "credential.lock"
    )
    opener = SequenceResponseOpener([
        {
            "id": registered_id,
            "company_id": company_id,
            "installation_id": installation_id,
            "device_type": "gm_desktop",
            "credential_version": 0,
            "revoked_at": None,
        },
        {
            "id": registered_id,
            "company_id": company_id,
            "credential_version": 1,
        },
        {
            "id": registered_id,
            "company_id": company_id,
            "revoked_at": "2026-12-17T00:00:00Z",
        },
    ])

    client, registration = GMReplicaHTTPTransport.register_device(
        base_url="https://sync.example.test",
        company_id=company_id,
        installation_id=installation_id,
        device_name="GM desktop",
        bearer_token="fresh-user-bearer",
        device_credential=initial,
        credential_store=store,
        opener=opener,
    )
    assert registration["id"] == registered_id
    assert store.load_credential(registered_id) == initial

    client.rotate_device_credential(
        company_id=company_id,
        credential_store=store,
        new_credential=replacement,
        expected_version=0,
    )
    assert store.load_credential(registered_id) == replacement
    assert client._device_token == replacement

    client.revoke_device(company_id=company_id, credential_store=store)
    assert (SERVICE_NAME, registered_id) not in backend.values

    assert len(opener.requests) == 3
    assert opener.requests[0].get_header("X-sync-device-token") is None
    assert opener.requests[1].get_header("X-sync-device-token") == initial
    assert opener.requests[2].get_header("X-sync-device-token") == replacement


def test_real_vault_registration_retry_recovers_after_uncertain_readback(
    tmp_path, monkeypatch
):
    class ReadbackOnceKeyring(IntegrationKeyring):
        def __init__(self):
            super().__init__()
            self.fail_next_read = False
            self.failed_once = False

        def set_password(self, service, account, password):
            super().set_password(service, account, password)
            if not self.failed_once:
                self.failed_once = True
                self.fail_next_read = True

        def get_password(self, service, account):
            if self.fail_next_read:
                self.fail_next_read = False
                raise RuntimeError("private keyring read-back diagnostic")
            return super().get_password(service, account)

    company_id = "33333333-3333-4333-8333-333333333333"
    installation_id = "44444444-4444-4444-8444-444444444444"
    registered_id = "55555555-5555-4555-8555-555555555555"
    credential = "z" * 64
    backend = ReadbackOnceKeyring()
    store = _integration_credential_store(
        monkeypatch, backend, ReadbackOnceKeyring, tmp_path / "credential.lock"
    )
    registration_result = {
        "id": registered_id,
        "company_id": company_id,
        "installation_id": installation_id,
        "device_type": "gm_desktop",
        "credential_version": 0,
        "revoked_at": None,
    }
    opener = SequenceResponseOpener([registration_result, registration_result])
    kwargs = {
        "base_url": "https://sync.example.test",
        "company_id": company_id,
        "installation_id": installation_id,
        "device_name": "GM desktop",
        "bearer_token": "fresh-user-bearer",
        "device_credential": credential,
        "credential_store": store,
        "opener": opener,
    }

    from camp_replica.device_credentials import DeviceCredentialError

    with pytest.raises(DeviceCredentialError, match="Could not read"):
        GMReplicaHTTPTransport.register_device(**kwargs)

    client, _ = GMReplicaHTTPTransport.register_device(**kwargs)

    assert client.device_id == registered_id
    assert store.load_credential(registered_id) == credential
    assert backend.writes == 1
    assert opener.requests[0].data == opener.requests[1].data
    assert opener.requests[0].get_header("X-sync-device-token") is None
    assert opener.requests[1].get_header("X-sync-device-token") is None


@pytest.mark.parametrize("status", [None, "200", True, 99, 600])
def test_invalid_http_status_is_rejected_and_response_is_closed(status):
    class InvalidStatusResponse(FakeResponse):
        def __init__(self, payload, status):
            super().__init__(payload)
            self.status = status
            self.read_called = False

        def read(self, size=-1):
            self.read_called = True
            return super().read(size)

    opener = FakeOpener({})
    opener.response = InvalidStatusResponse({}, status)

    with pytest.raises(SyncTransportError, match="unexpected response status"):
        transport(opener).create_snapshot()

    assert opener.response.closed
    assert not opener.response.read_called


@pytest.mark.parametrize("body", ["{}", None, bytearray(b"{}")])
def test_non_bytes_http_response_body_is_rejected(body):
    class NonBytesResponse(FakeResponse):
        def read(self, size=-1):
            return body

    opener = FakeOpener({})
    opener.response = NonBytesResponse({})

    with pytest.raises(SyncTransportError, match="invalid response body"):
        transport(opener).create_snapshot()

    assert opener.response.closed


@pytest.mark.parametrize(
    "body",
    [
        b'{"ok":true,"ok":false}',
        b'{"outer":{"revision":1,"revision":2}}',
        b'[' * 2000 + b'0' + b']' * 2000,
    ],
)
def test_ambiguous_or_excessively_nested_json_is_rejected_and_closed(body):
    class RawBodyResponse(FakeResponse):
        def read(self, size=-1):
            return body if size < 0 else body[:size]

    opener = FakeOpener({})
    opener.response = RawBodyResponse({})

    with pytest.raises(SyncTransportError, match="invalid JSON"):
        transport(opener).create_snapshot()

    assert opener.response.closed


@pytest.mark.parametrize(
    "call",
    [
        lambda client: client.get_snapshot_page(SNAPSHOT_ID, offset=2**63),
        lambda client: client.acknowledge_snapshot(
            SNAPSHOT_ID, item_count=100_001, manifest_sha256="a" * 64
        ),
        lambda client: client.pull_changes(after_revision=2**63),
        lambda client: client.acknowledge_changes(through_revision=2**63),
    ],
)
def test_transport_rejects_protocol_integers_outside_supported_ranges(call):
    opener = FakeOpener({})
    client = transport(opener)
    with pytest.raises(ValueError):
        call(client)
    assert opener.request is None


def test_credential_rotation_rejects_version_that_cannot_be_incremented_safely():
    class CredentialStore:
        def load_credential(self, device_id):
            return "c" * 64

        def rotate_credential(self, device_id, credential):
            raise AssertionError("Credential storage must not be changed.")

    client = transport(FakeOpener({}))
    with pytest.raises(ValueError, match="Expected credential version"):
        client.rotate_device_credential(
            company_id="33333333-3333-4333-8333-333333333333",
            credential_store=CredentialStore(),
            new_credential="n" * 64,
            expected_version=2**63 - 1,
        )

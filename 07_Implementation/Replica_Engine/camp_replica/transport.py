"""Authenticated HTTP transport for the GM desktop replica protocol.

This module deliberately contains no replica-store logic. It provides a small,
stdlib-only HTTP boundary that can be tested with an injected opener.
"""
from __future__ import annotations

import http.client
import json
import math
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime
from typing import Any

DEFAULT_TIMEOUT_SECONDS = 30.0
DEFAULT_MAX_RESPONSE_BYTES = 8 * 1024 * 1024
MAX_JSON_NESTING_DEPTH = 64
MAX_PROTOCOL_INTEGER = (1 << 63) - 1


def generate_device_credential() -> str:
    """Generate a high-entropy printable credential for device enrollment."""
    return secrets.token_urlsafe(48)


def _reject_json_constant(value: str) -> Any:
    raise ValueError(f"Non-standard JSON numeric constant: {value}")


def _reject_duplicate_json_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    """Reject ambiguous JSON objects instead of silently keeping the last value."""
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON object key.")
        result[key] = value
    return result


def _reject_excessive_json_nesting(value: str) -> None:
    """Reject deeply nested JSON before the decoder builds recursive objects."""
    depth = 0
    in_string = False
    escaped = False
    for character in value:
        if in_string:
            if escaped:
                escaped = False
            elif character == "\\":
                escaped = True
            elif character == '"':
                in_string = False
            continue
        if character == '"':
            in_string = True
        elif character in "[{":
            depth += 1
            if depth > MAX_JSON_NESTING_DEPTH:
                raise ValueError("JSON nesting depth exceeded.")
        elif character in "]}":
            depth -= 1


def _close_response(response: Any) -> None:
    """Close an HTTP response best-effort without masking its primary result."""
    close = getattr(response, "close", None)
    if callable(close):
        try:
            close()
        except Exception:
            # Response cleanup must not replace a parsed response or HTTP error.
            pass


def _is_aware_iso_timestamp(value: Any) -> bool:
    """Return whether a value is a non-empty, timezone-aware ISO timestamp."""
    if not isinstance(value, str) or not value.strip():
        return False
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return False
    return parsed.tzinfo is not None and parsed.utcoffset() is not None


class SyncTransportError(RuntimeError):
    """A safe-to-display transport or protocol failure."""


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Never forward sync credentials to a redirect target."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class SyncHTTPError(SyncTransportError):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        super().__init__(f"Sync server returned HTTP {status_code}: {message}")


class GMReplicaHTTPTransport:
    """Calls the authenticated GM snapshot and company-revision endpoints."""

    def __init__(
        self, *, base_url: str, device_id: str, bearer_token: str,
        device_token: str, timeout: float = DEFAULT_TIMEOUT_SECONDS,
        max_response_bytes: int = DEFAULT_MAX_RESPONSE_BYTES,
        opener: Any | None = None,
    ) -> None:
        if (
            not isinstance(base_url, str)
            or not base_url
            or base_url != base_url.strip()
            or any(character.isspace() or ord(character) < 33 or ord(character) == 127 for character in base_url)
            or "\\" in base_url
            or "?" in base_url
            or "#" in base_url
        ):
            raise ValueError("Sync base URL must be a valid absolute HTTP(S) URL.")
        try:
            parsed = urllib.parse.urlsplit(base_url)
            host = (parsed.hostname or "").casefold()
            port = parsed.port
        except ValueError as exc:
            raise ValueError("Sync base URL must be a valid absolute HTTP(S) URL.") from exc
        if parsed.scheme not in {"https", "http"} or not parsed.netloc or not host:
            raise ValueError("Sync base URL must be an absolute HTTP(S) URL.")
        if (
            parsed.username is not None
            or parsed.password is not None
            or parsed.query
            or parsed.fragment
            or parsed.netloc.endswith(":")
            or (port is not None and not 1 <= port <= 65535)
        ):
            raise ValueError("Sync base URL cannot contain credentials, query, fragment, or an invalid port.")
        if parsed.scheme != "https" and host not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Sync requires HTTPS except for loopback development.")
        if isinstance(timeout, bool) or not isinstance(timeout, (int, float)):
            raise ValueError("Sync timeout must be a finite positive number.")
        try:
            normalized_timeout = float(timeout)
        except (OverflowError, ValueError):
            raise ValueError("Sync timeout must be a finite positive number.") from None
        if not math.isfinite(normalized_timeout) or normalized_timeout <= 0:
            raise ValueError("Sync timeout must be a finite positive number.")
        if (
            isinstance(max_response_bytes, bool)
            or not isinstance(max_response_bytes, int)
            or max_response_bytes < 1024
            or max_response_bytes > sys.maxsize - 1
        ):
            raise ValueError("Maximum response size must be between 1024 bytes and the platform-safe read limit.")
        try:
            self._device_id = str(uuid.UUID(device_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("Device ID must be a UUID.") from exc
        if (
            not isinstance(bearer_token, str)
            or not bearer_token
            or len(bearer_token) > 8192
            or not bearer_token.isascii()
            or any(ord(character) < 33 or ord(character) > 126 for character in bearer_token)
        ):
            raise ValueError(
                "Bearer credential must be non-empty printable ASCII without whitespace."
            )
        if (
            not isinstance(device_token, str)
            or not 32 <= len(device_token) <= 128
            or not device_token.isascii()
            or any(ord(character) < 33 or ord(character) > 126 for character in device_token)
        ):
            raise ValueError(
                "Device credential must be 32 to 128 printable ASCII characters."
            )
        self._base_url = base_url.rstrip("/")
        self._bearer_token = bearer_token
        self._device_token = device_token
        self._timeout = normalized_timeout
        self._max_response_bytes = max_response_bytes
        self._opener = opener or urllib.request.build_opener(_NoRedirectHandler())

    @classmethod
    def from_credential_store(
        cls,
        *,
        base_url: str,
        device_id: str,
        bearer_token: str,
        credential_store: Any,
        **transport_options: Any,
    ) -> "GMReplicaHTTPTransport":
        """Build a transport using the device token held in the OS keyring.

        The caller supplies the short-lived user bearer token separately.
        The opaque device credential is loaded only when constructing the
        transport and is never copied into application configuration.
        """
        load_credential = getattr(credential_store, "load_credential", None)
        if not callable(load_credential):
            raise TypeError("A device credential store is required.")
        device_token = load_credential(device_id)
        return cls(
            base_url=base_url,
            device_id=device_id,
            bearer_token=bearer_token,
            device_token=device_token,
            **transport_options,
        )

    @classmethod
    def register_device(
        cls,
        *,
        base_url: str,
        company_id: str,
        installation_id: str,
        device_name: str,
        bearer_token: str,
        device_credential: str,
        credential_store: Any,
        platform: str | None = None,
        app_version: str | None = None,
        **transport_options: Any,
    ) -> tuple["GMReplicaHTTPTransport", dict[str, Any]]:
        """Register a desktop installation and securely enroll its credential.

        Keep the caller-generated credential in memory and reuse the exact
        value with the same installation ID if local vault persistence fails.
        The backend treats that exact registration retry as idempotent.
        """
        company_id = cls._uuid(company_id, "company ID")
        installation_id = cls._uuid(installation_id, "installation ID")
        if not isinstance(device_name, str) or not device_name.strip() or len(device_name) > 120:
            raise ValueError("Device name must contain 1 to 120 characters.")
        if platform is not None and (not isinstance(platform, str) or len(platform) > 80):
            raise ValueError("Platform must contain at most 80 characters.")
        if app_version is not None and (not isinstance(app_version, str) or len(app_version) > 40):
            raise ValueError("Application version must contain at most 40 characters.")
        if (
            not isinstance(device_credential, str)
            or not 32 <= len(device_credential) <= 128
            or not device_credential.isascii()
            or any(ord(character) < 33 or ord(character) > 126 for character in device_credential)
        ):
            raise ValueError("Device credential must be 32 to 128 printable ASCII characters.")
        store_credential = getattr(credential_store, "store_credential", None)
        if not callable(store_credential):
            raise TypeError("A device credential store is required.")

        registration_client = cls(
            base_url=base_url,
            device_id="00000000-0000-4000-8000-000000000000",
            bearer_token=bearer_token,
            device_token="r" * 64,
            **transport_options,
        )
        payload: dict[str, Any] = {
            "installation_id": installation_id,
            "device_name": device_name.strip(),
            "device_type": "gm_desktop",
            "device_credential": device_credential,
        }
        if platform is not None:
            payload["platform"] = platform
        if app_version is not None:
            payload["app_version"] = app_version
        result = registration_client._request(
            "POST", f"/sync/companies/{company_id}/devices", payload,
            include_device_credential=False,
        )
        try:
            registered_id = cls._uuid(result.get("id"), "registered device ID")
            returned_company = cls._uuid(result.get("company_id"), "registered company ID")
            returned_installation = cls._uuid(result.get("installation_id"), "registered installation ID")
        except (ValueError, TypeError):
            raise SyncTransportError("Sync server returned an invalid device registration result.") from None
        if (
            returned_company != company_id
            or returned_installation != installation_id
            or result.get("device_type") != "gm_desktop"
            or result.get("revoked_at") is not None
            or isinstance(result.get("credential_version"), bool)
            or not isinstance(result.get("credential_version"), int)
            or result.get("credential_version") != 0
        ):
            raise SyncTransportError("Sync server returned an unexpected device registration result.")

        store_credential(registered_id, device_credential)
        transport = cls(
            base_url=base_url,
            device_id=registered_id,
            bearer_token=bearer_token,
            device_token=device_credential,
            **transport_options,
        )
        return transport, result

    @property
    def device_id(self) -> str:
        return self._device_id

    def create_snapshot(self) -> dict[str, Any]:
        return self._request("POST", self._device_path("gm-snapshots"))

    def get_snapshot_page(self, snapshot_id: str, *, offset: int) -> dict[str, Any]:
        snapshot_id = self._uuid(snapshot_id, "snapshot ID")
        if isinstance(offset, bool) or not isinstance(offset, int) or not 0 <= offset <= MAX_PROTOCOL_INTEGER:
            raise ValueError("Snapshot page offset must be a non-negative integer.")
        query = urllib.parse.urlencode({"offset": offset})
        return self._request(
            "GET", self._device_path(f"gm-snapshots/{snapshot_id}/pages") + "?" + query
        )

    def acknowledge_snapshot(
        self, snapshot_id: str, *, item_count: int, manifest_sha256: str
    ) -> dict[str, Any]:
        snapshot_id = self._uuid(snapshot_id, "snapshot ID")
        if isinstance(item_count, bool) or not isinstance(item_count, int) or not 0 <= item_count <= 100_000:
            raise ValueError("Snapshot item count must be non-negative.")
        if (
            not isinstance(manifest_sha256, str) or len(manifest_sha256) != 64
            or any(char not in "0123456789abcdef" for char in manifest_sha256)
        ):
            raise ValueError("Snapshot manifest digest must be lowercase SHA-256.")
        return self._request(
            "POST", self._device_path(f"gm-snapshots/{snapshot_id}/acknowledge"),
            {"item_count": item_count, "manifest_sha256": manifest_sha256},
        )

    def pull_changes(self, *, after_revision: int, limit: int = 100) -> dict[str, Any]:
        if isinstance(after_revision, bool) or not isinstance(after_revision, int) or not 0 <= after_revision <= MAX_PROTOCOL_INTEGER:
            raise ValueError("Change cursor must be a non-negative integer.")
        if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 500:
            raise ValueError("Change limit must be between 1 and 500.")
        query = urllib.parse.urlencode({"after_revision": after_revision, "limit": limit})
        return self._request("GET", self._device_path("changes") + "?" + query)

    def acknowledge_changes(self, *, through_revision: int) -> dict[str, Any]:
        if isinstance(through_revision, bool) or not isinstance(through_revision, int) or not 0 <= through_revision <= MAX_PROTOCOL_INTEGER:
            raise ValueError("Acknowledged revision must be non-negative.")
        return self._request(
            "POST", self._device_path("acknowledge"),
            {"through_revision": through_revision},
        )

    def rotate_device_credential(
        self,
        *,
        company_id: str,
        credential_store: Any,
        new_credential: str,
        expected_version: int,
    ) -> dict[str, Any]:
        """Rotate server credential, then persist it locally.

        The server endpoint is idempotent for the exact proposed credential
        and expected version. If the response is lost or local keyring update
        fails, retrying this same operation safely completes local persistence.
        """
        company_id = self._uuid(company_id, "company ID")
        if (
            isinstance(expected_version, bool)
            or not isinstance(expected_version, int)
            or not 0 <= expected_version < MAX_PROTOCOL_INTEGER
        ):
            raise ValueError("Expected credential version must be non-negative.")
        if (
            not isinstance(new_credential, str)
            or not 32 <= len(new_credential) <= 128
            or not new_credential.isascii()
            or any(
                ord(character) < 33 or ord(character) > 126
                for character in new_credential
            )
        ):
            raise ValueError("New device credential must be 32 to 128 printable ASCII characters.")
        load_credential = getattr(credential_store, "load_credential", None)
        rotate_credential = getattr(credential_store, "rotate_credential", None)
        if not callable(load_credential) or not callable(rotate_credential):
            raise TypeError("A device credential store is required.")

        current_credential = load_credential(self._device_id)
        if (
            not isinstance(current_credential, str)
            or not 32 <= len(current_credential) <= 128
            or not current_credential.isascii()
            or any(
                ord(character) < 33 or ord(character) > 126
                for character in current_credential
            )
        ):
            raise SyncTransportError("Stored device credential is invalid.")
        result = self._request(
            "POST",
            f"/sync/companies/{company_id}/devices/{self._device_id}/credential/rotate",
            {
                "current_credential": current_credential,
                "new_credential": new_credential,
                "expected_version": expected_version,
            },
        )
        returned_version = result.get("credential_version")
        if (
            result.get("id") != self._device_id
            or result.get("company_id") != company_id
            or isinstance(returned_version, bool)
            or not isinstance(returned_version, int)
            or not 0 <= returned_version <= MAX_PROTOCOL_INTEGER
            or returned_version != expected_version + 1
        ):
            raise SyncTransportError(
                "Sync server returned an unexpected device credential rotation result."
            )

        # Persist only after the server confirms the new version. If this
        # write fails, a retry with the same new credential is server-idempotent.
        rotate_credential(self._device_id, new_credential)
        self._device_token = new_credential
        return result

    def revoke_device(
        self,
        *,
        company_id: str,
        credential_store: Any,
    ) -> dict[str, Any]:
        """Revoke server access before deleting the local device credential.

        The server revoke endpoint is idempotent. If local deletion fails,
        retrying safely confirms revocation and completes vault deletion.
        """
        company_id = self._uuid(company_id, "company ID")
        delete_credential = getattr(credential_store, "delete_credential", None)
        if not callable(delete_credential):
            raise TypeError("A device credential store is required.")
        result = self._request(
            "POST",
            f"/sync/companies/{company_id}/devices/{self._device_id}/revoke",
        )
        if (
            result.get("id") != self._device_id
            or result.get("company_id") != company_id
            or not _is_aware_iso_timestamp(result.get("revoked_at"))
        ):
            raise SyncTransportError(
                "Sync server returned an unexpected device revocation result."
            )
        delete_credential(self._device_id)
        return result

    def _device_path(self, suffix: str) -> str:
        return f"/sync/devices/{self._device_id}/{suffix}"

    @staticmethod
    def _uuid(value: str, label: str) -> str:
        try:
            return str(uuid.UUID(value))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError(f"{label} must be a UUID.") from exc

    def _request(
        self, method: str, path: str, body: dict[str, Any] | None = None,
        *, include_device_credential: bool = True,
    ) -> dict[str, Any]:
        data = None if body is None else json.dumps(
            body, separators=(",", ":"), allow_nan=False
        ).encode("utf-8")
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self._bearer_token}",
            "User-Agent": "CampOperations-GMReplica/0.1",
        }
        if include_device_credential:
            headers["X-Sync-Device-Token"] = self._device_token
        if data is not None:
            headers["Content-Type"] = "application/json"
        request = urllib.request.Request(
            self._base_url + path, data=data, headers=headers, method=method
        )
        try:
            response = self._opener.open(request, timeout=self._timeout)
            try:
                status_code = getattr(response, "status", 200)
                if (
                    isinstance(status_code, bool)
                    or not isinstance(status_code, int)
                    or not 100 <= status_code <= 599
                ):
                    raise SyncTransportError(
                        "Sync server returned an unexpected response status."
                    )
                raw = response.read(self._max_response_bytes + 1)
            finally:
                _close_response(response)
        except urllib.error.HTTPError as exc:
            # HTTPError is also a response stream. Close it even though its
            # body is deliberately not read or exposed to the caller.
            _close_response(exc)
            raise SyncHTTPError(exc.code, "request rejected") from None
        except (urllib.error.URLError, http.client.HTTPException, TimeoutError, OSError):
            # Never expose exception text: URL handlers may include request details.
            raise SyncTransportError("Could not reach the sync server.") from None

        if status_code < 200 or status_code >= 300:
            raise SyncHTTPError(status_code, "unexpected response status")
        if not isinstance(raw, bytes):
            raise SyncTransportError("Sync server returned an invalid response body.")
        if len(raw) > self._max_response_bytes:
            raise SyncTransportError("Sync response exceeded the configured size limit.")
        try:
            decoded = raw.decode("utf-8")
            _reject_excessive_json_nesting(decoded)
            result = json.loads(
                decoded,
                parse_constant=_reject_json_constant,
                object_pairs_hook=_reject_duplicate_json_keys,
            )
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError, RecursionError):
            raise SyncTransportError("Sync server returned invalid JSON.") from None
        if not isinstance(result, dict):
            raise SyncTransportError("Sync server returned an unexpected response shape.")
        return result

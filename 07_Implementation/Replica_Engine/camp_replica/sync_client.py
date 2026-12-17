"""Crash-safe orchestration for GM desktop snapshot and delta synchronisation."""
from __future__ import annotations

from typing import Any
from contextlib import contextmanager
import fcntl
import os

_fstat = os.fstat
from pathlib import Path
import stat
import threading
import uuid

from .store import ReplicaIntegrityError, ReplicaStore
from .transport import GMReplicaHTTPTransport, MAX_PROTOCOL_INTEGER, SyncHTTPError


class ReplicaSyncError(RuntimeError):
    """The remote response or local sync state violates the protocol."""


class _SnapshotRestartRequired(RuntimeError):
    """The server invalidated or expired a specific snapshot."""

    def __init__(self, message: str, *, snapshot_id: str) -> None:
        super().__init__(message)
        self.snapshot_id = snapshot_id


def _require_int(value: Any, label: str, *, minimum: int = 0) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= MAX_PROTOCOL_INTEGER:
        raise ReplicaSyncError(f"Sync response contains an invalid {label}.")
    return value


def _require_text(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value:
        raise ReplicaSyncError(f"Sync response contains an invalid {label}.")
    return value


class GMReplicaSyncClient:
    """Installs a complete GM snapshot, then applies and acknowledges deltas.

    The local database commit always precedes a server acknowledgement. If an
    acknowledgement response is lost, the next run retries the durable local
    applied cursor before requesting more events.
    """

    def __init__(
        self, *, store: ReplicaStore, transport: GMReplicaHTTPTransport,
        company_id: str, delta_batch_size: int = 100,
    ) -> None:
        if (
            isinstance(delta_batch_size, bool)
            or not isinstance(delta_batch_size, int)
            or not 1 <= delta_batch_size <= 500
        ):
            raise ValueError("Delta batch size must be an integer between 1 and 500.")
        try:
            self.company_id = str(uuid.UUID(company_id))
        except (ValueError, TypeError, AttributeError) as exc:
            raise ValueError("Company ID must be a UUID.") from exc
        self.store = store
        self.transport = transport
        self.delta_batch_size = delta_batch_size
        self._thread_sync_lock = threading.Lock()

    @contextmanager
    def _exclusive_sync_lock(self):
        """Serialize sync across threads and processes sharing one replica file."""
        database_path = getattr(self.store, "database_path", None)
        with self._thread_sync_lock:
            if not database_path:
                yield
                return
            lock_path = Path(f"{database_path}.sync.lock")
            flags = os.O_CREAT | os.O_RDWR
            if hasattr(os, "O_NOFOLLOW"):
                flags |= os.O_NOFOLLOW
            if hasattr(os, "O_NONBLOCK"):
                flags |= os.O_NONBLOCK
            try:
                descriptor = os.open(lock_path, flags, 0o600)
            except OSError:
                raise ReplicaSyncError(
                    "Could not securely open the replica sync coordination lock."
                ) from None

            locked = False
            try:
                try:
                    metadata = _fstat(descriptor)
                    if not stat.S_ISREG(metadata.st_mode):
                        raise ReplicaSyncError(
                            "Replica sync coordination lock is not a regular file."
                        )
                    if metadata.st_nlink != 1:
                        raise ReplicaSyncError(
                            "Replica sync coordination lock must not have hard-linked aliases."
                        )
                    os.fchmod(descriptor, 0o600)
                    fcntl.flock(descriptor, fcntl.LOCK_EX)
                    locked = True
                except ReplicaSyncError:
                    raise
                except OSError:
                    raise ReplicaSyncError(
                        "Could not acquire the replica sync coordination lock."
                    ) from None
                yield
            finally:
                # Lock release is cleanup. Never let an unlock or close failure
                # replace a sync operation's primary result or exception.
                if locked:
                    try:
                        fcntl.flock(descriptor, fcntl.LOCK_UN)
                    except OSError:
                        pass
                try:
                    os.close(descriptor)
                except OSError:
                    pass

    def sync_once(self, *, max_delta_batches: int = 10) -> dict[str, Any]:
        with self._exclusive_sync_lock():
            return self._sync_once(max_delta_batches=max_delta_batches)

    def _sync_once(self, *, max_delta_batches: int = 10) -> dict[str, Any]:
        if (
            isinstance(max_delta_batches, bool)
            or not isinstance(max_delta_batches, int)
            or not 1 <= max_delta_batches <= 100
        ):
            raise ValueError("Maximum delta batches must be an integer between 1 and 100.")

        snapshot_installed = False
        metadata = self.store.metadata()
        if metadata is not None:
            self._require_replica_identity(metadata)
            self._validate_replica_cursors(metadata)
        if metadata is None:
            self._bootstrap_snapshot()
            snapshot_installed = True
            metadata = self.store.metadata()
        elif metadata["state"] == "awaiting_snapshot_ack":
            self._finish_snapshot_with_recovery(metadata)
            snapshot_installed = True
            metadata = self.store.metadata()
        elif metadata["state"] == "ready":
            self._discard_abandoned_receiving_snapshots()
        else:
            raise ReplicaSyncError("Local replica is in an unsupported recovery state.")

        if metadata is None or metadata["state"] != "ready":
            raise ReplicaSyncError("Local replica did not reach the ready state.")

        # Recover a lost server acknowledgement before asking for another page.
        # A 409 or 422 here can mean this local database was restored from a
        # backup that no longer matches the server's durable device cursor.
        # Replace it with a current server snapshot rather than moving the cursor back.
        cursor_recovery_attempted = False
        if metadata["last_applied_company_revision"] > metadata["last_acknowledged_company_revision"]:
            applied = metadata["last_applied_company_revision"]
            try:
                self._acknowledge_changes(applied)
            except SyncHTTPError as exc:
                # 409 means the server cursor moved ahead; 422 means the
                # server no longer recognises this locally committed revision
                # as delivered (for example, after a server restore).
                if exc.status_code not in {409, 422}:
                    raise
                self._recover_from_server_cursor_conflict()
                cursor_recovery_attempted = True
                snapshot_installed = True
            else:
                self.store.mark_acknowledged(applied)
            metadata = self.store.metadata()

        batches = 0
        events_applied = 0
        server_has_more = False
        while batches < max_delta_batches:
            metadata = self.store.metadata()
            cursor = metadata["last_acknowledged_company_revision"]
            try:
                pulled = self.transport.pull_changes(
                    after_revision=cursor, limit=self.delta_batch_size
                )
            except SyncHTTPError as exc:
                if exc.status_code != 409:
                    raise
                if cursor_recovery_attempted:
                    raise ReplicaSyncError(
                        "The server cursor still conflicts after a replacement snapshot; "
                        "sync stopped for explicit recovery."
                    ) from exc
                self._recover_from_server_cursor_conflict()
                cursor_recovery_attempted = True
                snapshot_installed = True
                # The replacement baseline supersedes any batches applied
                # earlier in this sync_once call.
                batches = 0
                events_applied = 0
                server_has_more = False
                continue
            if not isinstance(pulled, dict):
                raise ReplicaSyncError("Change-feed response is not an object.")
            if pulled.get("device_id") != self.transport.device_id:
                raise ReplicaSyncError("Change-feed response belongs to a different device.")
            if not isinstance(pulled.get("changes"), list):
                raise ReplicaSyncError("Change-feed response has no changes list.")
            changes = pulled["changes"]
            if len(changes) > self.delta_batch_size:
                raise ReplicaSyncError("Change-feed response exceeds the requested batch size.")
            if any(not isinstance(change, dict) for change in changes):
                raise ReplicaSyncError("Change-feed response contains an invalid event.")
            through = _require_int(pulled.get("through_revision"), "through revision")
            after_revision = _require_int(
                pulled.get("after_revision"), "after revision"
            )
            if after_revision != cursor:
                raise ReplicaSyncError("Change-feed response cursor does not match the request.")
            if not isinstance(pulled.get("has_more"), bool):
                raise ReplicaSyncError("Change-feed response has an invalid has_more flag.")
            server_has_more = pulled["has_more"]
            if not changes:
                if through != cursor:
                    raise ReplicaSyncError("An empty change batch advanced the company revision.")
                if pulled["has_more"]:
                    raise ReplicaSyncError("An empty change batch cannot advertise more events.")
                break
            previous_event_revision = cursor
            for index, change in enumerate(changes):
                event_revision = _require_int(
                    change.get("company_revision"),
                    f"event {index} company revision",
                )
                if event_revision != previous_event_revision + 1:
                    raise ReplicaSyncError(
                        "Change-feed event revisions must be contiguous, strictly increasing, "
                        "and greater than the requested cursor."
                    )
                previous_event_revision = event_revision

            final_event_revision = previous_event_revision
            if final_event_revision != through:
                raise ReplicaSyncError("Change-feed through revision does not match its final event.")

            # apply_delta_batch is a single durable transaction. No remote
            # acknowledgement is attempted if validation or commit fails.
            try:
                committed = self.store.apply_delta_batch(changes)
            except ReplicaIntegrityError:
                raise
            if committed != through:
                raise ReplicaSyncError("Local committed cursor does not match the delivered batch.")

            self._acknowledge_changes(through)
            self.store.mark_acknowledged(through)
            events_applied += len(changes)
            batches += 1
            if not pulled["has_more"]:
                break

        final = self.store.metadata()
        return {
            "snapshot_installed": snapshot_installed,
            "delta_batches": batches,
            "events_applied": events_applied,
            "has_more_deltas": server_has_more,
            "last_applied_revision": final["last_applied_company_revision"],
            "last_acknowledged_revision": final["last_acknowledged_company_revision"],
            "has_pending_deltas": (
                final["last_applied_company_revision"]
                != final["last_acknowledged_company_revision"]
            ),
        }

    def _require_replica_identity(self, metadata: dict[str, Any]) -> None:
        """Fail closed if this local database belongs to another company or device."""
        stored_company_id = _require_text(
            metadata.get("company_id"), "local replica company ID"
        )
        stored_device_id = _require_text(
            metadata.get("device_id"), "local replica device ID"
        )
        if (
            stored_company_id != self.company_id
            or stored_device_id != self.transport.device_id
        ):
            raise ReplicaSyncError(
                "Local replica belongs to a different company or device."
            )

    def _validate_replica_cursors(self, metadata: dict[str, Any]) -> None:
        """Reject impossible durable cursor state before any network activity."""
        applied = _require_int(
            metadata.get("last_applied_company_revision"),
            "local applied company revision",
        )
        acknowledged = _require_int(
            metadata.get("last_acknowledged_company_revision"),
            "local acknowledged company revision",
        )
        if acknowledged > applied:
            raise ReplicaSyncError(
                "Local acknowledged revision is ahead of the applied revision."
            )

    def _discard_abandoned_receiving_snapshots(self) -> None:
        """Remove incomplete stages left behind after a ready replica restarted.

        A receiving snapshot is only authoritative during initial bootstrap or
        while a replacement snapshot is being installed. If the durable replica
        is already ready, an interrupted replacement can be safely discarded:
        the next server cursor check will request a fresh baseline if needed.
        """
        for staged in self.store.list_receiving_snapshots():
            snapshot_id = _require_text(
                staged.get("snapshot_id"), "staged snapshot ID"
            )
            if (
                staged.get("company_id") != self.company_id
                or staged.get("device_id") != self.transport.device_id
            ):
                raise ReplicaSyncError(
                    "Abandoned snapshot stage belongs to a different company or device."
                )
            self.store.abort_snapshot(snapshot_id)

    def _recover_from_server_cursor_conflict(self) -> None:
        """Replace a stale local baseline after the server rejects its cursor.

        The server snapshot is staged at the current company revision and the
        server refuses to acknowledge a snapshot older than its device cursor.
        ReplicaStore also refuses a snapshot older than the locally committed
        cursor, so this path cannot silently roll either side backwards.
        """
        self._create_snapshot_with_recovery()
        metadata = self.store.metadata()
        if metadata is None or metadata["state"] != "awaiting_snapshot_ack":
            raise ReplicaSyncError("Replacement snapshot was not installed.")
        self._finish_snapshot_with_recovery(metadata)

    def _acknowledge_changes(self, through_revision: int) -> None:
        response = self.transport.acknowledge_changes(
            through_revision=through_revision
        )
        if not isinstance(response, dict):
            raise ReplicaSyncError("Server acknowledgement response is not an object.")
        delivered_revision = _require_int(
            response.get("last_delivered_revision"),
            "last delivered revision",
        )
        acknowledged_revision = _require_int(
            response.get("last_acknowledged_revision"),
            "last acknowledged revision",
        )
        if (
            response.get("device_id") != self.transport.device_id
            or delivered_revision < through_revision
            or acknowledged_revision != through_revision
        ):
            raise ReplicaSyncError(
                "Server acknowledgement does not confirm the requested device revision."
            )

    def _bootstrap_snapshot(self) -> None:
        receiving = self.store.list_receiving_snapshots()
        if len(receiving) > 1:
            raise ReplicaSyncError(
                "More than one incomplete local snapshot exists; explicit recovery is required."
            )
        if receiving:
            local = receiving[0]
            snapshot_id = local["snapshot_id"]
            manifest = self.store.snapshot_metadata(snapshot_id)
            if manifest is None:
                raise ReplicaSyncError("Receiving snapshot metadata is missing.")
            if (
                manifest["company_id"] != self.company_id
                or manifest["device_id"] != self.transport.device_id
            ):
                raise ReplicaSyncError("Receiving snapshot belongs to a different company or device.")
            try:
                self._download_snapshot_pages(
                    snapshot_id, manifest, local["received_page_offsets"]
                )
                self.store.install_snapshot(snapshot_id)
            except (_SnapshotRestartRequired, SyncHTTPError) as exc:
                if isinstance(exc, SyncHTTPError) and exc.status_code not in {404, 409, 410}:
                    raise
                # The server snapshot expired or its entitlement was invalidated.
                # Discard only the incomplete local stage and obtain a fresh,
                # independently authorised baseline.
                self.store.abort_snapshot(snapshot_id)
                self._create_snapshot_with_recovery()
        else:
            self._create_snapshot_with_recovery()

        metadata = self.store.metadata()
        if metadata is None:
            raise ReplicaSyncError("Snapshot installation did not create replica metadata.")
        if metadata["state"] == "awaiting_snapshot_ack":
            self._finish_snapshot_with_recovery(metadata)

    def _finish_snapshot_with_recovery(self, metadata: dict[str, Any]) -> None:
        try:
            self._finish_snapshot_acknowledgement(metadata)
        except _SnapshotRestartRequired:
            # The local install is durable but the server rejected activation
            # because the staged snapshot expired or its entitlement changed.
            # Replace it with a fresh, fully authorised baseline.
            self._create_snapshot_with_recovery()
            replacement = self.store.metadata()
            if replacement is None or replacement["state"] != "awaiting_snapshot_ack":
                raise ReplicaSyncError("Replacement snapshot was not installed.")
            self._finish_snapshot_acknowledgement(replacement)

    def _create_snapshot_with_recovery(self) -> None:
        """Retry once when the server invalidates a snapshot during transfer."""
        try:
            self._create_and_download_snapshot()
        except _SnapshotRestartRequired as exc:
            self.store.abort_snapshot(exc.snapshot_id)
            # Retry exactly once. A second invalidation is surfaced to the caller
            # rather than creating an unbounded snapshot loop.
            self._create_and_download_snapshot()

    def _create_and_download_snapshot(self) -> None:
        remote = self.transport.create_snapshot()
        if not isinstance(remote, dict):
            raise ReplicaSyncError("Snapshot manifest response is not an object.")
        snapshot_id = _require_text(remote.get("snapshot_id"), "snapshot ID")
        company_id = _require_text(remote.get("company_id"), "company ID")
        device_id = _require_text(remote.get("device_id"), "device ID")
        if company_id != self.company_id or device_id != self.transport.device_id:
            raise ReplicaSyncError("Snapshot was issued for a different company or device.")
        revision = _require_int(remote.get("snapshot_revision"), "snapshot revision")
        # A replacement snapshot must never silently roll back a durable local
        # baseline. A full server restore can legitimately produce an older
        # snapshot; that requires an explicit operator recovery procedure.
        local_metadata = self.store.metadata()
        if local_metadata is not None:
            local_cursor = max(
                _require_int(
                    local_metadata.get("last_applied_company_revision"),
                    "local applied company revision",
                ),
                _require_int(
                    local_metadata.get("last_acknowledged_company_revision"),
                    "local acknowledged company revision",
                ),
            )
            if revision < local_cursor:
                raise ReplicaSyncError(
                    "Server snapshot revision is older than the local committed cursor; "
                    "automatic recovery stopped to prevent data rollback. "
                    "Explicit operator recovery is required."
                )
        item_count = _require_int(remote.get("item_count"), "snapshot item count")
        page_size = _require_int(remote.get("page_size"), "snapshot page size", minimum=1)
        digest = _require_text(remote.get("manifest_sha256"), "snapshot digest")
        if len(digest) != 64 or any(c not in "0123456789abcdef" for c in digest):
            raise ReplicaSyncError("Snapshot manifest digest is not lowercase SHA-256.")
        self.store.begin_snapshot(
            company_id=self.company_id, device_id=device_id, snapshot_id=snapshot_id,
            snapshot_revision=revision, item_count=item_count,
            manifest_digest=digest, page_size=page_size,
        )
        manifest = self.store.snapshot_metadata(snapshot_id)
        if manifest is None:
            raise ReplicaSyncError("New snapshot staging metadata could not be read.")
        try:
            self._download_snapshot_pages(snapshot_id, manifest, [])
        except SyncHTTPError as exc:
            if exc.status_code not in {404, 409, 410}:
                raise
            raise _SnapshotRestartRequired(
                "Server no longer accepts the snapshot during page transfer.",
                snapshot_id=snapshot_id,
            ) from exc
        self.store.install_snapshot(snapshot_id)

    def _download_snapshot_pages(
        self, snapshot_id: str, manifest: dict[str, Any],
        received_offsets: list[int],
    ) -> None:
        required = {
            "company_id", "device_id", "snapshot_revision", "item_count",
            "manifest_sha256", "page_size", "status",
        }
        if manifest is None or set(manifest) != required:
            raise ReplicaSyncError("Snapshot staging manifest is incomplete.")
        if (
            manifest["company_id"] != self.company_id
            or manifest["device_id"] != self.transport.device_id
            or manifest["status"] != "receiving"
        ):
            raise ReplicaSyncError(
                "Snapshot staging manifest belongs to a different identity or state."
            )
        staged_digest = _require_text(
            manifest["manifest_sha256"], "staged snapshot digest"
        )
        if len(staged_digest) != 64 or any(
            character not in "0123456789abcdef" for character in staged_digest
        ):
            raise ReplicaSyncError("Staged snapshot digest is not lowercase SHA-256.")
        snapshot_revision = _require_int(
            manifest["snapshot_revision"], "staged snapshot revision"
        )
        item_count = _require_int(manifest["item_count"], "staged snapshot item count")
        page_size = _require_int(
            manifest["page_size"], "staged snapshot page size", minimum=1
        )
        received_offsets = [
            _require_int(offset, "received snapshot page offset")
            for offset in received_offsets
        ]
        expected_offsets = list(range(0, item_count, page_size))
        received = set(received_offsets)
        if not received.issubset(set(expected_offsets)):
            raise ReplicaSyncError("Local snapshot staging contains an unexpected page offset.")

        for offset in expected_offsets:
            if offset in received:
                continue
            page = self.transport.get_snapshot_page(snapshot_id, offset=offset)
            if not isinstance(page, dict):
                raise ReplicaSyncError("Snapshot page response is not an object.")
            if (
                page.get("invalidated") is True
                and page.get("snapshot_id") == snapshot_id
            ):
                raise _SnapshotRestartRequired(
                    "Server invalidated the snapshot during page transfer.",
                    snapshot_id=snapshot_id,
                )
            page_revision = _require_int(
                page.get("snapshot_revision"), "snapshot page revision"
            )
            page_item_count = _require_int(
                page.get("item_count"), "snapshot page item count"
            )
            page_offset = _require_int(page.get("offset"), "snapshot page offset")
            returned_page_size = _require_int(
                page.get("page_size"), "snapshot page size", minimum=1
            )
            if (
                page.get("snapshot_id") != snapshot_id
                or page_revision != snapshot_revision
                or page_item_count != item_count
                or page.get("manifest_sha256") != manifest["manifest_sha256"]
                or page_offset != offset
                or returned_page_size != page_size
            ):
                raise ReplicaSyncError("Snapshot page metadata does not match its manifest.")
            items = page.get("items")
            if not isinstance(items, list):
                raise ReplicaSyncError("Snapshot page does not contain an item list.")
            expected_next = offset + len(items)
            expected_next = expected_next if expected_next < item_count else None
            returned_next = page.get("next_offset")
            if returned_next is not None:
                returned_next = _require_int(
                    returned_next, "snapshot page continuation offset"
                )
            if returned_next != expected_next:
                raise ReplicaSyncError("Snapshot page continuation offset is invalid.")
            self.store.add_snapshot_page(
                snapshot_id=snapshot_id, offset=offset, page_size=page_size,
                snapshot_revision=manifest["snapshot_revision"],
                item_count=item_count, manifest_digest=manifest["manifest_sha256"],
                items=items,
            )

    def _finish_snapshot_acknowledgement(self, replica_metadata: dict[str, Any]) -> None:
        snapshot_id = replica_metadata["active_snapshot_id"]
        manifest = self.store.snapshot_metadata(snapshot_id)
        if manifest is None or manifest["status"] != "installed":
            raise ReplicaSyncError("Installed snapshot manifest is unavailable.")
        try:
            response = self.transport.acknowledge_snapshot(
                snapshot_id,
                item_count=manifest["item_count"],
                manifest_sha256=manifest["manifest_sha256"],
            )
        except SyncHTTPError as exc:
            if exc.status_code in {404, 409, 410}:
                # The server may have expired, invalidated, or removed the
                # installed snapshot while the client was offline. Its local
                # install is durable but cannot become the active sync
                # baseline, so replace it with a fresh authorised snapshot.
                raise _SnapshotRestartRequired(
                    "Server no longer accepts the installed snapshot.",
                    snapshot_id=snapshot_id,
                ) from exc
            raise
        if (
            not isinstance(response, dict)
            or response.get("snapshot_id") != snapshot_id
            or response.get("acknowledged") is not True
        ):
            raise _SnapshotRestartRequired(
                "Server no longer accepts the installed snapshot.",
                snapshot_id=snapshot_id,
            )
        self.store.mark_snapshot_acknowledged(
            snapshot_id=snapshot_id, manifest_digest=manifest["manifest_sha256"]
        )

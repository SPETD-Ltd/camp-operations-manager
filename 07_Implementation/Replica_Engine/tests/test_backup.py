import hashlib
import json
import multiprocessing
import os
import stat
from pathlib import Path

import pytest

fcntl = pytest.importorskip("fcntl")

from sqlcipher3 import dbapi2 as sqlcipher

import camp_replica.backup as backup_module

from camp_replica import (
    ReplicaBackupError,
    ReplicaStore,
    create_encrypted_backup,
)

pytestmark = pytest.mark.skipif(
    os.name == "nt",
    reason="Production replica installation locks currently require POSIX flock",
)


KEY = bytes(range(32))
WRONG_KEY = bytes(reversed(range(32)))
INSTALLATION_ID = "00000000-0000-4000-8000-000000000123"
SCHEMAS = {"employee": {1}}
MARKER = "BACKUP-CONSISTENCY-PROBE-7f2a9c"


class HeldInstallationLock:
    def __init__(self, directory, installation_id, *, acquire=True):
        self.directory = Path(directory)
        self.installation_id = installation_id
        self.path = self.directory / f"replica-{installation_id}.lock"
        self._fd = os.open(
            self.path,
            os.O_CREAT | os.O_RDWR | getattr(os, "O_CLOEXEC", 0),
            0o600,
        )
        self.locked = False
        if acquire:
            fcntl.flock(self._fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.locked = True

    def release(self):
        if self._fd is not None:
            if self.locked:
                fcntl.flock(self._fd, fcntl.LOCK_UN)
                self.locked = False
            os.close(self._fd)
            self._fd = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.release()


class FakeInstallationLock:
    def __init__(self, directory, installation_id, *, locked=True):
        self.directory = directory
        self.installation_id = installation_id
        self.locked = locked


def _open_store(directory):
    return ReplicaStore.open_encrypted(
        directory / "replica.db",
        key=KEY,
        installation_id=INSTALLATION_ID,
        supported_schemas=SCHEMAS,
    )


def _create_backup(store, destination_directory, *, key=KEY):
    with HeldInstallationLock(
        store._database_path.parent, INSTALLATION_ID
    ) as lock:
        return create_encrypted_backup(
            store,
            key=key,
            destination_directory=destination_directory,
            installation_lock=lock,
        )


def test_encrypted_backup_is_consistent_encrypted_and_manifested(tmp_path):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    store = _open_store(app_directory)
    try:
        store._db.execute("CREATE TABLE backup_probe (value TEXT NOT NULL)")
        store._db.execute("INSERT INTO backup_probe VALUES (?)", (MARKER,))
        store._db.execute(
            "INSERT INTO replica_metadata VALUES (1, ?, ?, ?, ?, ?, ?, 'ready')",
            (
                "00000000-0000-4000-8000-000000000234",
                "00000000-0000-4000-8000-000000000345",
                "00000000-0000-4000-8000-000000000456",
                "a" * 64,
                10,
                8,
            ),
        )
        # Leave the write in the database's WAL mode. The online backup API
        # must include committed content without copying the WAL file itself.
        backup_directory = tmp_path / "external-backups"
        backup_directory.mkdir(mode=0o700)
        os.chmod(backup_directory, 0o700)

        manifest = _create_backup(store, backup_directory)

        database_path = backup_directory / manifest.backup_filename
        manifest_path = backup_directory / manifest.backup_filename.replace(
            ".sqlcipher", ".manifest.json"
        )
        assert database_path.is_file()
        assert manifest_path.is_file()
        assert manifest.database_size == database_path.stat().st_size
        assert manifest.database_sha256 == hashlib.sha256(database_path.read_bytes()).hexdigest()

        inventory = backup_module.inspect_encrypted_backup_directory(
            backup_directory,
            source_directory=app_directory,
        )
        assert inventory.manifest_consistent_pairs == (
            (database_path.name, manifest_path.name),
        )
        assert inventory.orphan_databases == ()
        assert inventory.orphan_manifests == ()
        assert inventory.invalid_pairs == ()

        saved_manifest = json.loads(manifest_path.read_text("utf-8"))
        assert saved_manifest == manifest.as_dict()
        assert KEY.hex() not in manifest_path.read_text("utf-8")
        assert {item.name for item in backup_directory.iterdir()} == {
            database_path.name,
            manifest_path.name,
        }
        assert manifest.last_applied_company_revision == 10
        assert manifest.last_acknowledged_company_revision == 8
        assert manifest.replica_state == "ready"
        assert "key" not in saved_manifest
        assert MARKER.encode() not in database_path.read_bytes()

        if os.name == "posix":
            assert stat.S_IMODE(backup_directory.stat().st_mode) == 0o700
            assert stat.S_IMODE(database_path.stat().st_mode) == 0o600
            assert stat.S_IMODE(manifest_path.stat().st_mode) == 0o600

        restored = ReplicaStore.open_encrypted(
            database_path,
            key=KEY,
            installation_id=INSTALLATION_ID,
            supported_schemas=SCHEMAS,
        )
        try:
            assert restored._db.execute(
                "SELECT value FROM backup_probe"
            ).fetchall() == [(MARKER,)]
            assert restored.installation_id == INSTALLATION_ID
            assert restored.key_version == 1
        finally:
            restored.close()

        wrong = sqlcipher.connect(str(database_path), isolation_level=None)
        try:
            wrong.execute(f'PRAGMA key = "x\'{WRONG_KEY.hex()}\'"')
            with pytest.raises(sqlcipher.DatabaseError):
                wrong.execute("SELECT count(*) FROM sqlite_master").fetchone()
        finally:
            wrong.close()
    finally:
        store.close()


def test_backup_requires_matching_held_installation_lock(tmp_path):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    store = _open_store(app_directory)
    try:
        fake_lock = FakeInstallationLock(app_directory, INSTALLATION_ID, locked=True)
        with pytest.raises(ReplicaBackupError, match="matching installation lock"):
            create_encrypted_backup(
                store,
                key=KEY,
                destination_directory=tmp_path / "backups",
                installation_lock=fake_lock,
            )

        unheld_lock = HeldInstallationLock(
            app_directory, INSTALLATION_ID, acquire=False
        )
        try:
            with pytest.raises(ReplicaBackupError, match="matching installation lock"):
                create_encrypted_backup(
                    store,
                    key=KEY,
                    destination_directory=tmp_path / "backups",
                    installation_lock=unheld_lock,
                )
        finally:
            unheld_lock.release()
    finally:
        store.close()


def test_backup_refuses_to_create_missing_destination_directory(tmp_path):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    store = _open_store(app_directory)
    missing_destination = tmp_path / "unmounted-backup-drive"
    try:
        with pytest.raises(ReplicaBackupError, match="mount the external backup storage first"):
            _create_backup(store, missing_destination)
        assert not missing_destination.exists()
    finally:
        store.close()


def test_backup_rejects_destination_inside_live_application_data(tmp_path):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    store = _open_store(app_directory)
    try:
        backup_directory = app_directory / "backups"
        backup_directory.mkdir(mode=0o700)
        with pytest.raises(ReplicaBackupError, match="outside the live replica"):
            _create_backup(store, backup_directory)
    finally:
        store.close()


@pytest.mark.skipif(os.name == "nt", reason="Windows open-file rename semantics")
@pytest.mark.skipif(os.name != "posix", reason="POSIX directory permissions")
def test_backup_rejects_source_directory_that_became_public(tmp_path):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    store = _open_store(app_directory)
    try:
        with HeldInstallationLock(
            app_directory, INSTALLATION_ID
        ) as lock:
            os.chmod(app_directory, 0o755)
            with pytest.raises(ReplicaBackupError, match="no longer private"):
                create_encrypted_backup(
                    store,
                    key=KEY,
                    destination_directory=tmp_path / "backups",
                    installation_lock=lock,
                )
    finally:
        os.chmod(app_directory, 0o700)
        store.close()


@pytest.mark.skipif(os.name == "nt", reason="Windows open-file rename semantics")
def test_backup_rejects_source_database_path_replacement(tmp_path):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    store = _open_store(app_directory)
    try:
        original = app_directory / "replica-original.db"
        (app_directory / "replica.db").rename(original)
        (app_directory / "replica.db").write_bytes(b"substituted path")
        os.chmod(app_directory / "replica.db", 0o600)

        backup_directory = tmp_path / "backups"
        backup_directory.mkdir(mode=0o700)
        with pytest.raises(ReplicaBackupError, match="changed after it was opened"):
            _create_backup(store, backup_directory)
        assert not list((tmp_path / "backups").glob("replica-*.sqlcipher"))
    finally:
        store.close()


def test_backup_never_publishes_into_replacement_destination_directory(
    tmp_path, monkeypatch
):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    backup_directory = tmp_path / "external-backups"
    backup_directory.mkdir(mode=0o700)
    os.chmod(backup_directory, 0o700)
    moved_directory = tmp_path / "original-backups"
    replacement_directory = tmp_path / "replacement-backups"
    replacement_directory.mkdir(mode=0o700)
    os.chmod(replacement_directory, 0o700)
    store = _open_store(app_directory)

    original_verify = backup_module.AnchoredBackupDirectory.verify_path_identity
    calls = 0

    def replace_after_open(self):
        nonlocal calls
        calls += 1
        if calls == 2:
            backup_directory.rename(moved_directory)
            replacement_directory.rename(backup_directory)
        return original_verify(self)

    monkeypatch.setattr(
        backup_module.AnchoredBackupDirectory,
        "verify_path_identity",
        replace_after_open,
    )
    try:
        with pytest.raises(ReplicaBackupError, match="replaced"):
            _create_backup(store, backup_directory)
        assert list(backup_directory.iterdir()) == []
        assert list(moved_directory.iterdir()) == []
    finally:
        store.close()


def test_sqlcipher_never_writes_through_replaced_destination_path(
    tmp_path, monkeypatch
):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    backup_directory = tmp_path / "external-backups"
    backup_directory.mkdir(mode=0o700)
    os.chmod(backup_directory, 0o700)
    moved_directory = tmp_path / "original-backups"
    replacement_directory = tmp_path / "replacement-backups"
    replacement_directory.mkdir(mode=0o700)
    os.chmod(replacement_directory, 0o700)
    store = _open_store(app_directory)

    original_connect = sqlcipher.connect
    replaced = False

    def connect_then_replace(path, *args, **kwargs):
        nonlocal replaced
        connection = original_connect(path, *args, **kwargs)
        if not replaced and str(path).endswith(".database.tmp"):
            replaced = True
            backup_directory.rename(moved_directory)
            replacement_directory.rename(backup_directory)
        return connection

    monkeypatch.setattr(sqlcipher, "connect", connect_then_replace)
    try:
        with pytest.raises(ReplicaBackupError):
            _create_backup(store, backup_directory)
        assert replaced
        assert list(backup_directory.iterdir()) == []
        assert list(moved_directory.iterdir()) == []
    finally:
        store.close()


def _crash_after_database_publication(app_directory, backup_directory):
    original_publish = backup_module.AnchoredBackupDirectory.publish_no_replace

    def crash_after_publish(self, temporary_name, final_name):
        original_publish(self, temporary_name, final_name)
        if final_name.endswith(".sqlcipher"):
            os._exit(73)

    backup_module.AnchoredBackupDirectory.publish_no_replace = crash_after_publish
    store = _open_store(app_directory)
    try:
        _create_backup(store, backup_directory)
    finally:
        store.close()


def test_process_death_after_database_publication_leaves_detectable_orphan(tmp_path):
    if not hasattr(os, "fork"):
        pytest.skip("Subprocess crash test requires POSIX fork semantics")
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    backup_directory = tmp_path / "external-backups"
    backup_directory.mkdir(mode=0o700)
    os.chmod(backup_directory, 0o700)

    context = multiprocessing.get_context("fork")
    process = context.Process(
        target=_crash_after_database_publication,
        args=(app_directory, backup_directory),
    )
    process.start()
    process.join(30)
    if process.is_alive():
        process.terminate()
        process.join(5)
        pytest.fail("Crash-injection subprocess did not terminate in time")

    assert process.exitcode == 73
    inventory = backup_module.inspect_encrypted_backup_directory(
        backup_directory,
        source_directory=app_directory,
    )
    assert len(inventory.orphan_databases) == 1
    assert inventory.orphan_manifests == ()
    assert inventory.manifest_consistent_pairs == ()


def test_backup_inventory_classifies_a_valid_orphan_manifest(tmp_path):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    backup_directory = tmp_path / "external-backups"
    backup_directory.mkdir(mode=0o700)
    os.chmod(backup_directory, 0o700)
    store = _open_store(app_directory)
    try:
        manifest = _create_backup(store, backup_directory)
    finally:
        store.close()

    database_path = backup_directory / manifest.backup_filename
    manifest_path = backup_directory / manifest.backup_filename.replace(
        ".sqlcipher", ".manifest.json"
    )
    database_path.unlink()

    inventory = backup_module.inspect_encrypted_backup_directory(
        backup_directory,
        source_directory=app_directory,
    )
    assert inventory.orphan_manifests == (manifest_path.name,)
    assert inventory.invalid_pairs == ()


@pytest.mark.parametrize(
    "corruption",
    ["malformed-json", "duplicate-field", "symlink"],
)
def test_backup_inventory_rejects_invalid_orphan_manifest(tmp_path, corruption):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    backup_directory = tmp_path / "external-backups"
    backup_directory.mkdir(mode=0o700)
    os.chmod(backup_directory, 0o700)
    store = _open_store(app_directory)
    try:
        manifest = _create_backup(store, backup_directory)
    finally:
        store.close()

    database_path = backup_directory / manifest.backup_filename
    manifest_path = backup_directory / manifest.backup_filename.replace(
        ".sqlcipher", ".manifest.json"
    )
    database_path.unlink()
    if corruption == "malformed-json":
        manifest_path.write_bytes(b"{not-json")
    elif corruption == "duplicate-field":
        payload = manifest_path.read_text("utf-8")
        payload = payload.replace(
            '"format_version":1,',
            '"format_version":1,"format_version":1,',
            1,
        )
        manifest_path.write_text(payload, encoding="utf-8")
    else:
        external_file = tmp_path / "external-manifest.json"
        external_file.write_bytes(manifest_path.read_bytes())
        manifest_path.unlink()
        manifest_path.symlink_to(external_file)

    inventory = backup_module.inspect_encrypted_backup_directory(
        backup_directory,
        source_directory=app_directory,
    )
    assert inventory.orphan_manifests == ()
    assert len(inventory.invalid_pairs) == 1
    assert inventory.invalid_pairs[0][0] == ""
    assert inventory.invalid_pairs[0][1] == manifest_path.name


@pytest.mark.parametrize("created_at", ["not-a-timestamp", "2026-12-14T10:00:00"])
def test_backup_inventory_rejects_invalid_or_timezone_naive_manifest_timestamp(
    tmp_path, created_at
):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    backup_directory = tmp_path / "external-backups"
    backup_directory.mkdir(mode=0o700)
    os.chmod(backup_directory, 0o700)
    store = _open_store(app_directory)
    try:
        manifest = _create_backup(store, backup_directory)
    finally:
        store.close()

    manifest_path = backup_directory / manifest.backup_filename.replace(
        ".sqlcipher", ".manifest.json"
    )
    payload = json.loads(manifest_path.read_text("utf-8"))
    payload["created_at"] = created_at
    manifest_path.write_text(
        json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\\n",
        encoding="utf-8",
    )

    inventory = backup_module.inspect_encrypted_backup_directory(
        backup_directory,
        source_directory=app_directory,
    )
    assert inventory.manifest_consistent_pairs == ()
    assert inventory.orphan_databases == ()
    assert len(inventory.invalid_pairs) == 1
    assert inventory.invalid_pairs[0][0] == manifest.backup_filename
    assert inventory.invalid_pairs[0][1] == manifest_path.name


def _crash_at_publication_boundary(app_directory, backup_directory, boundary):
    original_publish = backup_module.AnchoredBackupDirectory.publish_no_replace

    def crash_at_boundary(self, temporary_name, final_name):
        is_database = final_name.endswith(".sqlcipher")
        is_manifest = final_name.endswith(".manifest.json")
        if boundary == "before_database" and is_database:
            os._exit(72)
        original_publish(self, temporary_name, final_name)
        if boundary == "after_manifest" and is_manifest:
            os._exit(74)

    backup_module.AnchoredBackupDirectory.publish_no_replace = crash_at_boundary
    store = _open_store(app_directory)
    try:
        _create_backup(store, backup_directory)
    finally:
        store.close()


def _run_crash_boundary(tmp_path, boundary, expected_exit):
    if not hasattr(os, "fork"):
        pytest.skip("Subprocess crash test requires POSIX fork semantics")
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    backup_directory = tmp_path / "external-backups"
    backup_directory.mkdir(mode=0o700)
    os.chmod(backup_directory, 0o700)

    context = multiprocessing.get_context("fork")
    process = context.Process(
        target=_crash_at_publication_boundary,
        args=(app_directory, backup_directory, boundary),
    )
    process.start()
    process.join(30)
    if process.is_alive():
        process.terminate()
        process.join(5)
        pytest.fail(f"Crash-injection subprocess did not stop at {boundary}")

    assert process.exitcode == expected_exit
    inventory = backup_module.inspect_encrypted_backup_directory(
        backup_directory,
        source_directory=app_directory,
    )
    return inventory


def _crash_after_no_replace_link(app_directory, backup_directory, target_suffix):
    original_publish = backup_module.AnchoredBackupDirectory.publish_no_replace

    def crash_after_link(self, temporary_name, final_name):
        if final_name.endswith(target_suffix):
            os.link(
                temporary_name,
                final_name,
                src_dir_fd=self.fd,
                dst_dir_fd=self.fd,
                follow_symlinks=False,
            )
            os._exit(75)
        original_publish(self, temporary_name, final_name)

    backup_module.AnchoredBackupDirectory.publish_no_replace = crash_after_link
    store = _open_store(app_directory)
    try:
        _create_backup(store, backup_directory)
    finally:
        store.close()


@pytest.mark.parametrize(
    ("target_suffix", "expected_orphan", "expected_pair", "expected_temp_suffix"),
    [
        (".sqlcipher", True, False, ".database.tmp"),
        (".manifest.json", False, True, ".manifest.tmp"),
    ],
)
def test_process_death_after_no_replace_link_is_recoverably_inventoried(
    tmp_path,
    target_suffix,
    expected_orphan,
    expected_pair,
    expected_temp_suffix,
):
    if not hasattr(os, "fork"):
        pytest.skip("Crash-injection subprocess requires POSIX fork semantics")
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    backup_directory = tmp_path / "external-backups"
    backup_directory.mkdir(mode=0o700)
    os.chmod(backup_directory, 0o700)

    context = multiprocessing.get_context("fork")
    process = context.Process(
        target=_crash_after_no_replace_link,
        args=(app_directory, backup_directory, target_suffix),
    )
    process.start()
    process.join(30)
    if process.is_alive():
        process.terminate()
        process.join(5)
        pytest.fail("Crash-injection subprocess did not stop after hard-link publication")

    assert process.exitcode == 75
    inventory = backup_module.inspect_encrypted_backup_directory(
        backup_directory,
        source_directory=app_directory,
    )
    assert len(inventory.orphan_databases) == int(expected_orphan)
    assert len(inventory.manifest_consistent_pairs) == int(expected_pair)
    assert inventory.orphan_manifests == ()
    assert inventory.invalid_pairs == ()
    assert inventory.unexpected_entries == ()
    assert len(inventory.temporary_artifacts) == 1
    assert inventory.temporary_artifacts[0].endswith(expected_temp_suffix)


def test_process_death_before_database_publication_leaves_temporary_artifact(tmp_path):
    inventory = _run_crash_boundary(tmp_path, "before_database", 72)
    assert len(inventory.temporary_artifacts) == 1
    assert inventory.orphan_databases == ()
    assert inventory.manifest_consistent_pairs == ()


def test_process_death_after_manifest_publication_leaves_consistent_pair(tmp_path):
    inventory = _run_crash_boundary(tmp_path, "after_manifest", 74)
    assert len(inventory.manifest_consistent_pairs) == 1
    assert inventory.orphan_databases == ()
    assert inventory.orphan_manifests == ()
    assert inventory.temporary_artifacts == ()


def test_backup_rejects_wrong_key_and_creates_no_artifacts(tmp_path):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    store = _open_store(app_directory)
    backup_directory = tmp_path / "backups"
    backup_directory.mkdir(mode=0o700)
    try:
        with pytest.raises(ReplicaBackupError, match="does not match the key used to open"):
            _create_backup(store, backup_directory, key=WRONG_KEY)
        assert not list(backup_directory.glob("replica-*.sqlcipher"))
        assert not list(backup_directory.glob("replica-*.manifest.json"))
        assert not list(backup_directory.glob(".*.tmp"))
    finally:
        store.close()

def test_backup_rejects_store_without_in_memory_key_verifier(tmp_path):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    store = _open_store(app_directory)
    backup_directory = tmp_path / "backups"
    backup_directory.mkdir(mode=0o700)
    try:
        store._backup_key_check = None
        with pytest.raises(ReplicaBackupError, match="does not match the key used to open"):
            _create_backup(store, backup_directory)
        assert list(backup_directory.iterdir()) == []
    finally:
        store.close()


def test_manifest_publication_failure_preserves_database_for_reconciliation(
    tmp_path, monkeypatch
):
    app_directory = tmp_path / "application-data"
    app_directory.mkdir(mode=0o700)
    os.chmod(app_directory, 0o700)
    backup_directory = tmp_path / "external-backups"
    backup_directory.mkdir(mode=0o700)
    os.chmod(backup_directory, 0o700)
    store = _open_store(app_directory)

    original_write = backup_module.AnchoredBackupDirectory.write_exclusive

    def fail_manifest_write(self, name, payload):
        if name.endswith(".manifest.tmp"):
            raise OSError("simulated manifest publication failure")
        return original_write(self, name, payload)

    monkeypatch.setattr(
        backup_module.AnchoredBackupDirectory,
        "write_exclusive",
        fail_manifest_write,
    )
    try:
        with pytest.raises(ReplicaBackupError, match="filesystem operation failed"):
            _create_backup(store, backup_directory)

        names = {item.name for item in backup_directory.iterdir()}
        assert any(name.endswith(".sqlcipher") for name in names)
        assert not any(name.endswith(".manifest.json") for name in names)
        assert not any(name.endswith(".tmp") for name in names)
        inventory = backup_module.inspect_encrypted_backup_directory(
            backup_directory,
            source_directory=app_directory,
        )
        assert inventory.orphan_databases == tuple(
            name for name in names if name.endswith(".sqlcipher")
        )
        assert inventory.manifest_consistent_pairs == ()
    finally:
        store.close()

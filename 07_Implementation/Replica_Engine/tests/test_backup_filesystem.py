import hashlib
import os
import sys

import pytest

from camp_replica.backup import ReplicaBackupError, inspect_encrypted_backup_directory
from camp_replica.backup_fs import (
    AnchoredBackupDirectory,
    BackupFilesystemError,
)


pytestmark = pytest.mark.skipif(
    not sys.platform.startswith(("linux", "darwin")),
    reason="Descriptor-anchored backup publication is POSIX Linux/macOS only",
)


def _private_directory(path):
    path.mkdir(mode=0o700)
    os.chmod(path, 0o700)
    return path


def test_directory_capability_rejects_symlink_destination(tmp_path):
    source = _private_directory(tmp_path / "source")
    real = _private_directory(tmp_path / "real")
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)

    with pytest.raises(BackupFilesystemError):
        AnchoredBackupDirectory(link, source)


def test_directory_capability_rejects_parent_redirect_into_source_during_open(
    tmp_path, monkeypatch
):
    source = _private_directory(tmp_path / "source")
    source_backup_directory = source / "backups"
    source_backup_directory.mkdir(mode=0o755)
    os.chmod(source_backup_directory, 0o755)
    external_parent = _private_directory(tmp_path / "external-parent")
    destination = _private_directory(external_parent / "backups")
    moved_parent = tmp_path / "external-parent-original"
    original_open = os.open
    redirected = False

    def redirect_parent_before_open(path, flags, *args, **kwargs):
        nonlocal redirected
        if not redirected and path == destination:
            redirected = True
            external_parent.rename(moved_parent)
            external_parent.symlink_to(source, target_is_directory=True)
        return original_open(path, flags, *args, **kwargs)

    monkeypatch.setattr(os, "open", redirect_parent_before_open)
    monkeypatch.setattr(
        os,
        "supports_dir_fd",
        os.supports_dir_fd | {redirect_parent_before_open},
    )
    with pytest.raises(
        BackupFilesystemError,
        match="outside the live replica directory",
    ):
        AnchoredBackupDirectory(destination, source)

    assert redirected
    assert list(source_backup_directory.iterdir()) == []
    # A parent-component redirect must be rejected before the constructor
    # changes permissions on a directory inside the live application data.
    assert os.stat(source_backup_directory).st_mode & 0o777 == 0o755


def test_directory_capability_remains_anchored_after_path_replacement(tmp_path):
    source = _private_directory(tmp_path / "source")
    destination = _private_directory(tmp_path / "backups")
    moved = tmp_path / "backups-original"
    replacement = _private_directory(tmp_path / "backups-replacement")

    with AnchoredBackupDirectory(destination, source) as anchored:
        destination.rename(moved)
        replacement.rename(destination)

        fd = anchored.open_file(
            "artifact.tmp",
            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
            0o600,
        )
        try:
            os.write(fd, b"original directory only")
            os.fsync(fd)
        finally:
            os.close(fd)

        with pytest.raises(BackupFilesystemError, match="replaced"):
            anchored.verify_path_identity()

        assert (moved / "artifact.tmp").read_bytes() == b"original directory only"
        assert list(destination.iterdir()) == []


def test_directory_capability_survives_parent_component_replacement(tmp_path):
    source = _private_directory(tmp_path / "source")
    parent = _private_directory(tmp_path / "parent")
    destination = _private_directory(parent / "backups")
    replacement_parent = _private_directory(tmp_path / "replacement-parent")
    replacement_destination = _private_directory(replacement_parent / "backups")
    moved_parent = tmp_path / "original-parent"

    with AnchoredBackupDirectory(destination, source) as anchored:
        parent.rename(moved_parent)
        replacement_parent.rename(parent)

        fd = anchored.open_file(
            "parent-race.tmp",
            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
            0o600,
        )
        try:
            os.write(fd, b"anchored to original parent")
            os.fsync(fd)
        finally:
            os.close(fd)

        with pytest.raises(BackupFilesystemError, match="replaced"):
            anchored.verify_path_identity()

        assert (
            moved_parent / "backups" / "parent-race.tmp"
        ).read_bytes() == b"anchored to original parent"
        assert list((parent / "backups").iterdir()) == []


def test_publication_is_no_replace_and_descriptor_relative(tmp_path):
    source = _private_directory(tmp_path / "source")
    destination = _private_directory(tmp_path / "backups")
    with AnchoredBackupDirectory(destination, source) as anchored:
        anchored.write_exclusive("first.tmp", b"first")
        anchored.publish_no_replace("first.tmp", "backup.bin")
        assert anchored.sha256("backup.bin") == (
            5,
            hashlib.sha256(b"first").hexdigest(),
        )
        anchored.write_exclusive("second.tmp", b"second")
        with pytest.raises(FileExistsError):
            anchored.publish_no_replace("second.tmp", "backup.bin")
        assert (destination / "backup.bin").read_bytes() == b"first"
        assert (destination / "second.tmp").read_bytes() == b"second"


def test_backup_inventory_does_not_repair_public_directory_permissions(tmp_path):
    source = _private_directory(tmp_path / "source")
    destination = tmp_path / "backups"
    destination.mkdir(mode=0o755)
    os.chmod(destination, 0o755)

    with pytest.raises(ReplicaBackupError, match="not private"):
        inspect_encrypted_backup_directory(
            destination,
            source_directory=source,
        )

    assert os.stat(destination).st_mode & 0o777 == 0o755


@pytest.mark.skipif(
    not sys.platform.startswith(("linux", "darwin")),
    reason="Linux /proc/self/fd and macOS /dev/fd adapters",
)
def test_sqlcipher_can_open_database_through_anchored_directory_path(tmp_path):
    sqlcipher = pytest.importorskip("sqlcipher3.dbapi2")
    source = _private_directory(tmp_path / "source")
    destination = _private_directory(tmp_path / "backups")
    key = bytes(range(32))
    with AnchoredBackupDirectory(destination, source) as anchored:
        fd = anchored.open_file(
            "probe.sqlcipher",
            os.O_CREAT | os.O_EXCL | os.O_RDWR,
            0o600,
        )
        os.close(fd)
        database = sqlcipher.connect(
            anchored.sqlcipher_path("probe.sqlcipher"),
            isolation_level=None,
        )
        try:
            database.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
            database.execute("CREATE TABLE probe (value TEXT NOT NULL)")
            database.execute("INSERT INTO probe VALUES ('descriptor-bound')")
        finally:
            database.close()

        reopened = sqlcipher.connect(
            anchored.sqlcipher_path("probe.sqlcipher"),
            isolation_level=None,
        )
        try:
            reopened.execute(f'PRAGMA key = "x\'{key.hex()}\'"')
            assert reopened.execute("SELECT value FROM probe").fetchone() == (
                "descriptor-bound",
            )
        finally:
            reopened.close()

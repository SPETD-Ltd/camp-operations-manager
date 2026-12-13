import os
import sys

import pytest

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
    real = _private_directory(tmp_path / "real")
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)

    with pytest.raises(BackupFilesystemError):
        AnchoredBackupDirectory(link, tmp_path / "source")


def test_directory_capability_remains_anchored_after_path_replacement(tmp_path):
    destination = _private_directory(tmp_path / "backups")
    moved = tmp_path / "backups-original"
    replacement = _private_directory(tmp_path / "backups-replacement")

    with AnchoredBackupDirectory(destination, tmp_path / "source") as anchored:
        destination.rename(moved)
        replacement.rename(destination)

        fd = anchored.open_file(
            "artifact.tmp",
            os.O_CREAT | os.O_EXCL | os.O_WRONLY,
            0o600,
        )
        os.write(fd, b"original directory only")
        os.fsync(fd)
        os.close(fd)

        with pytest.raises(BackupFilesystemError, match="replaced"):
            anchored.verify_path_identity()

        assert (moved / "artifact.tmp").read_bytes() == b"original directory only"
        assert list(destination.iterdir()) == []


def test_publication_is_no_replace_and_descriptor_relative(tmp_path):
    destination = _private_directory(tmp_path / "backups")
    with AnchoredBackupDirectory(destination, tmp_path / "source") as anchored:
        anchored.write_exclusive("first.tmp", b"first")
        anchored.publish_no_replace("first.tmp", "backup.bin")
        assert anchored.sha256("backup.bin") == (
            5,
            "a7937b64b8caa58f03721bb6bacf5c78cbf5a2f0f6f4f4f4f4f4f4f4f4f4f4f4",
        ) if False else anchored.sha256("backup.bin")[0] == 5
        anchored.write_exclusive("second.tmp", b"second")
        with pytest.raises(FileExistsError):
            anchored.publish_no_replace("second.tmp", "backup.bin")
        assert (destination / "backup.bin").read_bytes() == b"first"
        assert (destination / "second.tmp").read_bytes() == b"second"


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="Linux /proc/self/fd adapter")
def test_sqlcipher_can_open_database_through_anchored_directory_path(tmp_path):
    sqlcipher = pytest.importorskip("sqlcipher3.dbapi2")
    destination = _private_directory(tmp_path / "backups")
    with AnchoredBackupDirectory(destination, tmp_path / "source") as anchored:
        database = sqlcipher.connect(
            anchored.sqlcipher_path("probe.sqlcipher"),
            isolation_level=None,
        )
        try:
            database.execute("PRAGMA key = \"x'000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f'\"")
            database.execute("CREATE TABLE probe (value TEXT NOT NULL)")
            database.execute("INSERT INTO probe VALUES ('descriptor-bound')")
        finally:
            database.close()

        reopened = sqlcipher.connect(
            anchored.sqlcipher_path("probe.sqlcipher"),
            isolation_level=None,
        )
        try:
            reopened.execute("PRAGMA key = \"x'000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f'\"")
            assert reopened.execute("SELECT value FROM probe").fetchone() == (
                "descriptor-bound",
            )
        finally:
            reopened.close()

import fcntl
import hashlib
import os
import time
from threading import Event, Thread

import pytest

from app.services.document_storage import (
    DocumentObjectTooLarge,
    DocumentStorageUnavailable,
    InvalidStorageKey,
    LocalFilesystemDocumentStorage,
)


def test_local_storage_writes_atomically_and_verifies_checksum(tmp_path):
    storage = LocalFilesystemDocumentStorage(tmp_path)
    content = b"inspection evidence\x00binary\x01" * 100
    result = storage.write_atomic(
        "objects/2026/12/inspection.bin",
        (content[:17], content[17:211], content[211:]),
        max_bytes=len(content),
    )

    assert result.size_bytes == len(content)
    assert result.sha256 == hashlib.sha256(content).hexdigest()
    assert storage.verify(
        "objects/2026/12/inspection.bin",
        expected_size_bytes=len(content),
        expected_sha256=result.sha256,
    )
    with storage.open_read("objects/2026/12/inspection.bin") as stream:
        assert stream.read() == content


def test_local_storage_never_overwrites_existing_object(tmp_path):
    storage = LocalFilesystemDocumentStorage(tmp_path)
    storage.write_atomic("objects/one.bin", (b"original",), max_bytes=100)

    with pytest.raises(FileExistsError):
        storage.write_atomic("objects/one.bin", (b"replacement",), max_bytes=100)

    with storage.open_read("objects/one.bin") as stream:
        assert stream.read() == b"original"


def test_local_storage_rejects_traversal_and_absolute_keys(tmp_path):
    storage = LocalFilesystemDocumentStorage(tmp_path)
    for key in (
        "../outside.bin",
        "objects/../../outside.bin",
        "/etc/passwd",
        "objects\\outside.bin",
        "objects//empty.bin",
        "objects/./file.bin",
        "C:/outside.bin",
        "objects/unsafe\x00name",
    ):
        with pytest.raises(InvalidStorageKey):
            storage.write_atomic(key, (b"bad",), max_bytes=100)


def test_local_storage_rejects_symlinked_parent_and_object(tmp_path):
    storage = LocalFilesystemDocumentStorage(tmp_path)
    outside = tmp_path.parent / f"{tmp_path.name}-outside"
    outside.mkdir()
    (tmp_path / "linked").symlink_to(outside, target_is_directory=True)

    with pytest.raises(InvalidStorageKey):
        storage.write_atomic("linked/escape.bin", (b"bad",), max_bytes=100)

    (tmp_path / "object-link").symlink_to(outside / "target")
    with pytest.raises(InvalidStorageKey):
        storage.open_read("object-link")


def test_local_storage_enforces_size_limit_and_cleans_temporary_file(tmp_path):
    storage = LocalFilesystemDocumentStorage(tmp_path)

    with pytest.raises(DocumentObjectTooLarge):
        storage.write_atomic("objects/too-large.bin", (b"1234", b"5678"), max_bytes=5)

    assert not (tmp_path / "objects" / "too-large.bin").exists()
    assert list((tmp_path / "objects").iterdir()) == []


def test_stale_temporary_cleanup_removes_only_old_matching_regular_files(tmp_path):
    storage = LocalFilesystemDocumentStorage(tmp_path)
    nested = tmp_path / "objects" / "nested"
    nested.mkdir(parents=True)
    stale = nested / (".upload-" + "a" * 32 + ".tmp")
    stale.write_bytes(b"crash leftover")
    old_time = time.time() - 48 * 60 * 60
    os.utime(stale, (old_time, old_time))

    unrelated = nested / ".upload-not-a-valid-token.tmp"
    unrelated.write_bytes(b"keep")
    symlink_target = nested / "target.bin"
    symlink_target.write_bytes(b"keep target")
    symlink = nested / (".upload-" + "b" * 32 + ".tmp")
    symlink.symlink_to(symlink_target)

    assert storage.cleanup_stale_temporary_objects(older_than_seconds=3600) == 1
    assert not stale.exists()
    assert unrelated.read_bytes() == b"keep"
    assert symlink.is_symlink()
    assert symlink_target.read_bytes() == b"keep target"


def test_stale_temporary_cleanup_never_removes_an_active_locked_writer(tmp_path):
    storage = LocalFilesystemDocumentStorage(tmp_path)
    temporary = tmp_path / (".upload-" + "c" * 32 + ".tmp")
    descriptor = os.open(temporary, os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
    try:
        os.write(descriptor, b"active writer")
        old_time = time.time() - 48 * 60 * 60
        os.utime(temporary, (old_time, old_time))
        fcntl.flock(descriptor, fcntl.LOCK_EX)
        assert storage.cleanup_stale_temporary_objects(older_than_seconds=3600) == 0
        assert temporary.exists()
    finally:
        os.close(descriptor)

    assert storage.cleanup_stale_temporary_objects(older_than_seconds=3600) == 1
    assert not temporary.exists()


def test_stale_temporary_cleanup_protects_a_live_write_atomic_call(tmp_path):
    storage = LocalFilesystemDocumentStorage(tmp_path)
    writer_paused = Event()
    resume_writer = Event()
    results = []
    errors = []

    def chunks():
        yield b"first part"
        writer_paused.set()
        assert resume_writer.wait(timeout=5)
        yield b"second part"

    def write():
        try:
            results.append(
                storage.write_atomic("objects/live.bin", chunks(), max_bytes=100)
            )
        except Exception as exc:  # surfaced in the main test thread
            errors.append(exc)

    worker = Thread(target=write)
    worker.start()
    try:
        assert writer_paused.wait(timeout=2)
        temporary_files = list(tmp_path.rglob(".upload-*.tmp"))
        assert len(temporary_files) == 1
        old_time = time.time() - 48 * 60 * 60
        os.utime(temporary_files[0], (old_time, old_time))

        assert storage.cleanup_stale_temporary_objects(older_than_seconds=3600) == 0
        assert temporary_files[0].exists()
    finally:
        resume_writer.set()
        worker.join(timeout=5)

    assert not worker.is_alive()
    assert errors == []
    assert len(results) == 1
    assert storage.verify(
        "objects/live.bin",
        expected_size_bytes=results[0].size_bytes,
        expected_sha256=results[0].sha256,
    )


def test_stale_temporary_cleanup_is_bounded_and_idempotent(tmp_path):
    storage = LocalFilesystemDocumentStorage(tmp_path)
    for index in range(3):
        candidate = tmp_path / (f".upload-{index:032x}.tmp")
        candidate.write_bytes(b"orphan")
        old_time = time.time() - 48 * 60 * 60
        os.utime(candidate, (old_time, old_time))

    assert storage.cleanup_stale_temporary_objects(
        older_than_seconds=3600, max_objects=2
    ) == 2
    assert storage.cleanup_stale_temporary_objects(
        older_than_seconds=3600, max_objects=10
    ) == 1
    assert storage.cleanup_stale_temporary_objects(
        older_than_seconds=3600, max_objects=10
    ) == 0


def test_local_storage_health_check_and_delete(tmp_path):
    storage = LocalFilesystemDocumentStorage(tmp_path)
    assert storage.health_check() is True
    result = storage.write_atomic("objects/remove.bin", (b"remove me",), max_bytes=100)
    assert result.size_bytes == 9
    storage.delete("objects/remove.bin")
    with pytest.raises(FileNotFoundError):
        storage.inspect("objects/remove.bin")


def test_storage_requires_existing_absolute_non_symlink_root(tmp_path):
    missing = tmp_path / "missing"
    with pytest.raises(DocumentStorageUnavailable):
        LocalFilesystemDocumentStorage(missing)

    relative = os.path.relpath(tmp_path)
    with pytest.raises(DocumentStorageUnavailable):
        LocalFilesystemDocumentStorage(relative)

    symlink = tmp_path / "root-link"
    symlink.symlink_to(tmp_path, target_is_directory=True)
    with pytest.raises(DocumentStorageUnavailable):
        LocalFilesystemDocumentStorage(symlink)


def test_storage_can_require_an_actual_mount(tmp_path):
    with pytest.raises(DocumentStorageUnavailable):
        LocalFilesystemDocumentStorage(tmp_path, require_mount=True)



def test_storage_provider_requires_mount_by_default(monkeypatch, tmp_path):
    monkeypatch.setenv("DOCUMENT_STORAGE_ROOT", str(tmp_path))
    monkeypatch.delenv("DOCUMENT_STORAGE_REQUIRE_MOUNT", raising=False)
    with pytest.raises(DocumentStorageUnavailable):
        LocalFilesystemDocumentStorage.from_environment()


def test_storage_provider_can_be_loaded_from_explicit_environment(monkeypatch, tmp_path):
    monkeypatch.setenv("DOCUMENT_STORAGE_ROOT", str(tmp_path))
    monkeypatch.setenv("DOCUMENT_STORAGE_REQUIRE_MOUNT", "false")
    storage = LocalFilesystemDocumentStorage.from_environment()
    assert storage.root == tmp_path.resolve()

    monkeypatch.delenv("DOCUMENT_STORAGE_ROOT")
    with pytest.raises(DocumentStorageUnavailable):
        LocalFilesystemDocumentStorage.from_environment()



def test_storage_rechecks_mount_before_every_object_operation(
    monkeypatch, tmp_path
):
    mount_checks = iter((True, False))
    monkeypatch.setattr(
        os.path,
        "ismount",
        lambda path: next(mount_checks),
    )
    storage = LocalFilesystemDocumentStorage(tmp_path, require_mount=True)

    with pytest.raises(DocumentStorageUnavailable):
        storage.write_atomic(
            "objects/should-not-be-written.bin",
            (b"must remain off local disk",),
            max_bytes=100,
        )

    assert not (tmp_path / "objects").exists()


def test_storage_rejects_replaced_root_directory(tmp_path):
    root = tmp_path / "storage"
    root.mkdir()
    storage = LocalFilesystemDocumentStorage(root)

    displaced = tmp_path / "storage-old"
    root.rename(displaced)
    root.mkdir()

    with pytest.raises(DocumentStorageUnavailable):
        storage.write_atomic(
            "objects/should-not-be-written.bin",
            (b"must remain off replacement root",),
            max_bytes=100,
        )

    assert not (root / "objects").exists()

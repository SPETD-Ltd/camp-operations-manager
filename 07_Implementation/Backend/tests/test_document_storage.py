import hashlib
import os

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

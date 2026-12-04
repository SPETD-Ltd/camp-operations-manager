"""Private filesystem provider for document objects.

The provider stores opaque relative keys only. It never accepts client paths,
creates the configured storage root, or serves files through a public web root.
"""

from __future__ import annotations

import fcntl
import hashlib
import os
import re
import secrets
import stat
import time
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO, Iterable, Protocol


class DocumentStorageUnavailable(RuntimeError):
    """Configured document storage is not safely available."""


class InvalidStorageKey(ValueError):
    """A storage key is not a safe relative object key."""


class DocumentObjectTooLarge(ValueError):
    """An object exceeds the configured storage limit."""


@dataclass(frozen=True)
class StoredObject:
    size_bytes: int
    sha256: str


@dataclass(frozen=True)
class StorageObjectInfo:
    size_bytes: int
    modified_at_ns: int


class DocumentStorageProvider(Protocol):
    """Provider contract used by upload, download and verification services."""

    def write_atomic(
        self, storage_key: str, chunks: Iterable[bytes], *, max_bytes: int
    ) -> StoredObject: ...

    def open_read(self, storage_key: str) -> BinaryIO: ...

    def inspect(self, storage_key: str) -> StorageObjectInfo: ...

    def verify(
        self, storage_key: str, *, expected_size_bytes: int, expected_sha256: str
    ) -> bool: ...

    def delete(self, storage_key: str) -> None: ...

    def health_check(self) -> bool: ...


class LocalFilesystemDocumentStorage:
    """Atomic local/NAS-mounted filesystem object provider.

    The root must already exist. This is deliberate: automatically creating a
    missing mount point could silently write operational files onto the server's
    local disk while the NAS is disconnected.

    All object operations are relative to open directory descriptors and use
    O_NOFOLLOW. This prevents a symlink inserted beneath the storage root from
    redirecting an object operation outside the configured root.
    """

    _TEMPORARY_NAME = re.compile(r"^\.upload-[0-9a-f]{32}\.tmp$")

    def __init__(self, root: str | Path, *, require_mount: bool = False):
        configured_root = Path(root).expanduser()
        if not configured_root.is_absolute():
            raise DocumentStorageUnavailable(
                "Document storage root must be an absolute configured path."
            )
        try:
            root_stat = configured_root.lstat()
        except FileNotFoundError as exc:
            raise DocumentStorageUnavailable(
                "Configured document storage root does not exist."
            ) from exc
        if stat.S_ISLNK(root_stat.st_mode) or not stat.S_ISDIR(root_stat.st_mode):
            raise DocumentStorageUnavailable(
                "Configured document storage root must be a real directory."
            )
        self.root = configured_root.resolve(strict=True)
        if require_mount and not os.path.ismount(self.root):
            raise DocumentStorageUnavailable(
                "Configured document storage root is not a mounted filesystem."
            )
        if not os.access(self.root, os.R_OK | os.W_OK | os.X_OK):
            raise DocumentStorageUnavailable(
                "Configured document storage root is not accessible."
            )
        self.require_mount = require_mount
        root_identity = os.stat(self.root, follow_symlinks=False)
        self._root_identity = (root_identity.st_dev, root_identity.st_ino)
        self._directory_flags = os.O_RDONLY
        self._directory_flags |= getattr(os, "O_DIRECTORY", 0)
        self._directory_flags |= getattr(os, "O_NOFOLLOW", 0)
        self._nofollow_flag = getattr(os, "O_NOFOLLOW", 0)

    @classmethod
    def from_environment(cls) -> "LocalFilesystemDocumentStorage":
        root = os.getenv("DOCUMENT_STORAGE_ROOT")
        if not root:
            raise DocumentStorageUnavailable(
                "DOCUMENT_STORAGE_ROOT is not configured."
            )
        require_mount = os.getenv(
            "DOCUMENT_STORAGE_REQUIRE_MOUNT", "true"
        ).strip().casefold() in {"1", "true", "yes", "on"}
        return cls(root, require_mount=require_mount)

    @staticmethod
    def validate_key(storage_key: str) -> tuple[str, ...]:
        if (
            not isinstance(storage_key, str)
            or not storage_key
            or "\x00" in storage_key
            or "\\" in storage_key
            or storage_key.startswith("/")
            or len(storage_key) > 700
        ):
            raise InvalidStorageKey("Invalid relative document storage key.")
        parts = tuple(storage_key.split("/"))
        if any(part in {"", ".", ".."} for part in parts):
            raise InvalidStorageKey("Invalid relative document storage key.")
        if ":" in parts[0]:
            raise InvalidStorageKey("Invalid relative document storage key.")
        return parts

    def _open_parent(
        self, storage_key: str, *, create_parents: bool = False
    ) -> tuple[int, str]:
        parts = self.validate_key(storage_key)
        directory_fd = os.open(self.root, self._directory_flags)
        try:
            root_stat = os.fstat(directory_fd)
            if (root_stat.st_dev, root_stat.st_ino) != self._root_identity:
                raise DocumentStorageUnavailable(
                    "Configured document storage root changed after provider initialisation."
                )
            if self.require_mount and not os.path.ismount(self.root):
                raise DocumentStorageUnavailable(
                    "Configured document storage mount is no longer available."
                )
            for part in parts[:-1]:
                try:
                    next_fd = os.open(
                        part,
                        self._directory_flags,
                        dir_fd=directory_fd,
                    )
                except FileNotFoundError:
                    if not create_parents:
                        raise
                    try:
                        os.mkdir(part, mode=0o700, dir_fd=directory_fd)
                    except FileExistsError:
                        pass
                    next_fd = os.open(
                        part,
                        self._directory_flags,
                        dir_fd=directory_fd,
                    )
                except OSError as exc:
                    raise InvalidStorageKey(
                        "Document storage key traverses an unsafe directory."
                    ) from exc
                os.close(directory_fd)
                directory_fd = next_fd
            return directory_fd, parts[-1]
        except Exception:
            os.close(directory_fd)
            raise

    @staticmethod
    def _require_regular_file(directory_fd: int, name: str) -> os.stat_result:
        try:
            object_stat = os.stat(
                name,
                dir_fd=directory_fd,
                follow_symlinks=False,
            )
        except FileNotFoundError:
            raise
        if not stat.S_ISREG(object_stat.st_mode):
            raise InvalidStorageKey(
                "Document storage key refers to an unsafe object."
            )
        return object_stat

    def write_atomic(
        self,
        storage_key: str,
        chunks: Iterable[bytes],
        *,
        max_bytes: int,
    ) -> StoredObject:
        if max_bytes < 1:
            raise ValueError("max_bytes must be positive.")
        directory_fd, target_name = self._open_parent(
            storage_key, create_parents=True
        )
        temporary_name = f".upload-{secrets.token_hex(16)}.tmp"
        flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | self._nofollow_flag
        descriptor = None
        digest = hashlib.sha256()
        total = 0
        try:
            try:
                self._require_regular_file(directory_fd, target_name)
            except FileNotFoundError:
                pass
            else:
                raise FileExistsError("Document storage object already exists.")

            descriptor = os.open(
                temporary_name,
                flags,
                0o600,
                dir_fd=directory_fd,
            )
            # Keep an advisory lock for the entire lifetime of the temporary
            # object. The stale-object sweeper must acquire the same lock before
            # it can unlink a candidate, so an active writer is never reaped.
            fcntl.flock(descriptor, fcntl.LOCK_EX)
            with os.fdopen(descriptor, "wb", closefd=True) as stream:
                descriptor = None
                for chunk in chunks:
                    if not isinstance(chunk, bytes):
                        raise TypeError("Document storage chunks must be bytes.")
                    if not chunk:
                        continue
                    total += len(chunk)
                    if total > max_bytes:
                        raise DocumentObjectTooLarge(
                            "The document exceeds the configured size limit."
                        )
                    digest.update(chunk)
                    stream.write(chunk)
                stream.flush()
                os.fsync(stream.fileno())

            # link() atomically creates the final name without overwriting.
            os.link(
                temporary_name,
                target_name,
                src_dir_fd=directory_fd,
                dst_dir_fd=directory_fd,
                follow_symlinks=False,
            )
            os.unlink(temporary_name, dir_fd=directory_fd)
            os.fsync(directory_fd)
            return StoredObject(size_bytes=total, sha256=digest.hexdigest())
        except Exception:
            if descriptor is not None:
                os.close(descriptor)
            try:
                os.unlink(temporary_name, dir_fd=directory_fd)
            except FileNotFoundError:
                pass
            raise
        finally:
            os.close(directory_fd)

    def cleanup_stale_temporary_objects(
        self,
        *,
        older_than_seconds: int = 24 * 60 * 60,
        max_objects: int = 10_000,
        max_depth: int = 16,
    ) -> int:
        """Remove only old, unlocked provider temporary files.

        Candidates must match the provider's exact random temporary-name
        pattern, be regular files, exceed the age threshold, and permit a
        non-blocking exclusive advisory lock. Writers hold that lock from file
        creation until the temporary name is removed. This protects long-running
        active writes regardless of their duration. Traversal is descriptor-
        relative and refuses symlinked directories and files.

        The bounded scan can be run repeatedly; it never touches final object
        names or files outside this provider's exact temporary-name namespace.
        """
        if older_than_seconds < 1:
            raise ValueError("older_than_seconds must be positive.")
        if max_objects < 1 or max_depth < 0:
            raise ValueError("Cleanup bounds must be positive (depth may be zero).")

        cutoff_ns = time.time_ns() - older_than_seconds * 1_000_000_000
        root_fd = os.open(self.root, self._directory_flags)
        deleted = 0
        visited = 0
        stack: list[tuple[int, int]] = [(root_fd, 0)]
        try:
            root_stat = os.fstat(root_fd)
            if (root_stat.st_dev, root_stat.st_ino) != self._root_identity:
                raise DocumentStorageUnavailable(
                    "Configured document storage root changed before temporary cleanup."
                )
            if self.require_mount and not os.path.ismount(self.root):
                raise DocumentStorageUnavailable(
                    "Configured document storage mount is no longer available."
                )

            while stack and visited < max_objects:
                directory_fd, depth = stack.pop()
                try:
                    for name in os.listdir(directory_fd):
                        if visited >= max_objects:
                            break
                        visited += 1
                        try:
                            item_stat = os.stat(
                                name, dir_fd=directory_fd, follow_symlinks=False
                            )
                        except FileNotFoundError:
                            continue

                        if stat.S_ISDIR(item_stat.st_mode):
                            if depth >= max_depth:
                                continue
                            try:
                                child_fd = os.open(
                                    name, self._directory_flags, dir_fd=directory_fd
                                )
                            except (FileNotFoundError, NotADirectoryError, OSError):
                                continue
                            stack.append((child_fd, depth + 1))
                            continue

                        if (
                            not self._TEMPORARY_NAME.fullmatch(name)
                            or not stat.S_ISREG(item_stat.st_mode)
                            or item_stat.st_mtime_ns > cutoff_ns
                        ):
                            continue

                        descriptor = None
                        try:
                            descriptor = os.open(
                                name,
                                os.O_RDONLY | self._nofollow_flag,
                                dir_fd=directory_fd,
                            )
                            try:
                                fcntl.flock(
                                    descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB
                                )
                            except BlockingIOError:
                                continue
                            opened_stat = os.fstat(descriptor)
                            current_stat = os.stat(
                                name, dir_fd=directory_fd, follow_symlinks=False
                            )
                            if (
                                not stat.S_ISREG(opened_stat.st_mode)
                                or opened_stat.st_dev != item_stat.st_dev
                                or opened_stat.st_ino != item_stat.st_ino
                                or current_stat.st_dev != opened_stat.st_dev
                                or current_stat.st_ino != opened_stat.st_ino
                                or current_stat.st_mtime_ns > cutoff_ns
                            ):
                                continue
                            os.unlink(name, dir_fd=directory_fd)
                            os.fsync(directory_fd)
                            deleted += 1
                        except (FileNotFoundError, PermissionError, OSError):
                            # A concurrently removed, replaced, or inaccessible
                            # candidate is left for a later bounded pass.
                            continue
                        finally:
                            if descriptor is not None:
                                os.close(descriptor)
                finally:
                    os.close(directory_fd)
            return deleted
        finally:
            for directory_fd, _ in stack:
                os.close(directory_fd)

    def open_read(self, storage_key: str) -> BinaryIO:
        directory_fd, object_name = self._open_parent(storage_key)
        try:
            self._require_regular_file(directory_fd, object_name)
            descriptor = os.open(
                object_name,
                os.O_RDONLY | self._nofollow_flag,
                dir_fd=directory_fd,
            )
            object_stat = os.fstat(descriptor)
            if not stat.S_ISREG(object_stat.st_mode):
                os.close(descriptor)
                raise InvalidStorageKey(
                    "Document storage object is not a regular file."
                )
            return os.fdopen(descriptor, "rb", closefd=True)
        finally:
            os.close(directory_fd)

    def inspect(self, storage_key: str) -> StorageObjectInfo:
        with self.open_read(storage_key) as stream:
            object_stat = os.fstat(stream.fileno())
        return StorageObjectInfo(
            size_bytes=object_stat.st_size,
            modified_at_ns=object_stat.st_mtime_ns,
        )

    def verify(
        self,
        storage_key: str,
        *,
        expected_size_bytes: int,
        expected_sha256: str,
    ) -> bool:
        digest = hashlib.sha256()
        total = 0
        with self.open_read(storage_key) as stream:
            while chunk := stream.read(1024 * 1024):
                total += len(chunk)
                digest.update(chunk)
        return (
            total == expected_size_bytes
            and secrets.compare_digest(digest.hexdigest(), expected_sha256)
        )

    def delete(self, storage_key: str) -> None:
        directory_fd, object_name = self._open_parent(storage_key)
        try:
            self._require_regular_file(directory_fd, object_name)
            os.unlink(object_name, dir_fd=directory_fd)
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)

    def health_check(self) -> bool:
        marker_key = f".health/{secrets.token_hex(16)}.check"
        result = self.write_atomic(
            marker_key,
            (b"camp-operations-storage-health",),
            max_bytes=128,
        )
        healthy = self.verify(
            marker_key,
            expected_size_bytes=result.size_bytes,
            expected_sha256=result.sha256,
        )
        self.delete(marker_key)
        return healthy

"""Descriptor-anchored filesystem primitives for encrypted backup publication.

All artifact operations are relative to one verified destination directory
descriptor. The SQLCipher pathname adapter is intentionally limited to Linux
and macOS and must be exercised with the pinned native driver on both.
"""
from __future__ import annotations

import hashlib
import os
import stat
import sys
from pathlib import Path


class BackupFilesystemError(RuntimeError):
    """The platform or filesystem cannot provide the required guarantees."""


def _require_dir_fd_support() -> None:
    required = (os.open, os.stat, os.unlink, os.link)
    if any(function not in os.supports_dir_fd for function in required):
        raise BackupFilesystemError(
            "This platform lacks required descriptor-relative filesystem operations."
        )
    if not hasattr(os, "O_DIRECTORY") or not hasattr(os, "O_NOFOLLOW"):
        raise BackupFilesystemError(
            "This platform lacks no-follow directory-open primitives."
        )


def _leaf(name: str) -> str:
    if (
        not isinstance(name, str)
        or not name
        or name in {".", ".."}
        or "/" in name
        or "\\" in name
        or os.path.basename(name) != name
    ):
        raise BackupFilesystemError("Backup artifact names must be simple filenames.")
    return name


class AnchoredBackupDirectory:
    """A verified directory capability with descriptor-relative artifact I/O."""

    def __init__(
        self,
        path: str | os.PathLike[str],
        source_directory: Path,
        *,
        restrict_permissions: bool = True,
    ):
        _require_dir_fd_support()
        self.path = Path(os.fspath(path))
        self.source_directory = Path(os.fspath(source_directory))
        if not self.path.is_absolute():
            raise BackupFilesystemError("Backup destination directory must be absolute.")
        if not self.source_directory.is_absolute():
            raise BackupFilesystemError("The live replica directory must be absolute.")
        try:
            self._verify_outside_source_directory()
            flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
            flags |= getattr(os, "O_CLOEXEC", 0)
            self.fd = os.open(self.path, flags)
            info = os.fstat(self.fd)
            if not stat.S_ISDIR(info.st_mode):
                raise BackupFilesystemError("The backup destination is not a directory.")
            if info.st_uid != os.getuid():
                raise BackupFilesystemError("The backup destination is not owned by this user.")

            # The path may have been redirected through a replaced parent
            # component between the initial containment check and open().
            # Verify that the descriptor still names the requested external
            # directory before changing even its permissions.
            self.identity = (info.st_dev, info.st_ino)
            self._closed = False
            self._verify_outside_source_directory()
            path_info = os.stat(self.path, follow_symlinks=False)
            if (
                not stat.S_ISDIR(path_info.st_mode)
                or (path_info.st_dev, path_info.st_ino) != self.identity
                or path_info.st_uid != os.getuid()
            ):
                raise BackupFilesystemError(
                    "The backup destination path changed while it was being opened."
                )

            if stat.S_IMODE(info.st_mode) & 0o077:
                if not restrict_permissions:
                    raise BackupFilesystemError(
                        "The backup destination directory is not private."
                    )
                os.fchmod(self.fd, 0o700)
                info = os.fstat(self.fd)
            if stat.S_IMODE(info.st_mode) != 0o700:
                raise BackupFilesystemError("The backup destination could not be restricted to mode 0700.")
            self.verify_path_identity()
        except BackupFilesystemError:
            if getattr(self, "fd", None) is not None:
                os.close(self.fd)
                self.fd = None
            raise
        except FileNotFoundError as exc:
            if getattr(self, "fd", None) is not None:
                os.close(self.fd)
                self.fd = None
            raise BackupFilesystemError(
                "The backup destination must already exist; mount the external backup storage first."
            ) from exc
        except OSError as exc:
            if getattr(self, "fd", None) is not None:
                os.close(self.fd)
                self.fd = None
            raise BackupFilesystemError(
                "The backup destination could not be opened and anchored safely."
            ) from exc

    def _check_open(self) -> None:
        if self._closed:
            raise BackupFilesystemError("The backup destination capability is closed.")

    def _verify_outside_source_directory(self) -> None:
        try:
            resolved_destination = self.path.resolve(strict=True)
            resolved_source = self.source_directory.resolve(strict=True)
        except FileNotFoundError as exc:
            raise BackupFilesystemError(
                "The backup destination must already exist; mount the external backup storage first."
            ) from exc
        except OSError as exc:
            raise BackupFilesystemError(
                "The backup destination or live replica directory could not be resolved safely."
            ) from exc
        if resolved_destination.is_relative_to(resolved_source):
            raise BackupFilesystemError(
                "The backup destination must be outside the live replica directory."
            )

    def verify_path_identity(self) -> None:
        self._check_open()
        self._verify_outside_source_directory()
        try:
            path_info = os.stat(self.path, follow_symlinks=False)
            fd_info = os.fstat(self.fd)
        except OSError as exc:
            raise BackupFilesystemError(
                "The backup destination path can no longer be verified."
            ) from exc
        if (
            not stat.S_ISDIR(path_info.st_mode)
            or (path_info.st_dev, path_info.st_ino) != self.identity
            or (fd_info.st_dev, fd_info.st_ino) != self.identity
        ):
            raise BackupFilesystemError(
                "The backup destination directory was replaced during publication."
            )
        if (
            path_info.st_uid != os.getuid()
            or stat.S_IMODE(path_info.st_mode) != 0o700
        ):
            raise BackupFilesystemError(
                "The backup destination directory ownership or permissions changed."
            )

    def sqlcipher_path(self, name: str) -> str:
        """Return a descriptor-anchored path for SQLite/SQLCipher's path API."""
        self._check_open()
        name = _leaf(name)
        if sys.platform.startswith("linux"):
            prefix = f"/proc/self/fd/{self.fd}"
        elif sys.platform == "darwin":
            prefix = f"/dev/fd/{self.fd}"
        else:
            raise BackupFilesystemError(
                "SQLCipher descriptor-path backup is supported only on Linux and macOS."
            )
        return f"{prefix}/{name}"

    def open_file(self, name: str, flags: int, mode: int = 0o600) -> int:
        self._check_open()
        return os.open(_leaf(name), flags | getattr(os, "O_NOFOLLOW", 0),
                       mode, dir_fd=self.fd)

    def stat_file(self, name: str) -> os.stat_result:
        self._check_open()
        return os.stat(_leaf(name), dir_fd=self.fd, follow_symlinks=False)

    def list_names(self) -> tuple[str, ...]:
        self._check_open()
        if os.listdir not in os.supports_fd:
            raise BackupFilesystemError(
                "This platform cannot enumerate the anchored backup directory."
            )
        return tuple(sorted(os.listdir(self.fd)))

    def _open_readonly_artifact(
        self, name: str, *, link_alias: str | None = None
    ) -> tuple[int, int | None, os.stat_result]:
        """Open a private artifact and, when present, verify its crash alias.

        Publication uses link+unlink to provide no-overwrite semantics. A
        process can die after link creation but before unlinking the temporary
        name. In that narrow state the final name and its matching temporary
        alias must be the same inode with exactly two links.
        """
        flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | os.O_NOFOLLOW
        fd = self.open_file(name, flags)
        alias_fd: int | None = None
        try:
            info = os.fstat(fd)
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.getuid()
                or stat.S_IMODE(info.st_mode) & 0o077
            ):
                raise BackupFilesystemError(
                    "The backup artifact is not a private regular file."
                )
            if link_alias is None:
                if info.st_nlink != 1:
                    raise BackupFilesystemError(
                        "The backup artifact has an unexpected hard-link count."
                    )
            else:
                alias_fd = self.open_file(link_alias, flags)
                alias_info = os.fstat(alias_fd)
                if (
                    not stat.S_ISREG(alias_info.st_mode)
                    or alias_info.st_uid != os.getuid()
                    or stat.S_IMODE(alias_info.st_mode) & 0o077
                    or (alias_info.st_dev, alias_info.st_ino)
                    != (info.st_dev, info.st_ino)
                    or info.st_nlink != 2
                    or alias_info.st_nlink != 2
                ):
                    raise BackupFilesystemError(
                        "The temporary artifact is not the matching publication hard link."
                    )
            return fd, alias_fd, info
        except Exception:
            if alias_fd is not None:
                os.close(alias_fd)
            os.close(fd)
            raise

    def read_bytes(
        self,
        name: str,
        *,
        maximum_size: int = 65536,
        link_alias: str | None = None,
    ) -> bytes:
        self._check_open()
        fd, alias_fd, info = self._open_readonly_artifact(
            name, link_alias=link_alias
        )
        try:
            if info.st_size > maximum_size:
                raise BackupFilesystemError(
                    "The backup manifest is not a private, bounded regular file."
                )
            chunks = []
            remaining = maximum_size + 1
            while remaining:
                chunk = os.read(fd, min(remaining, 8192))
                if not chunk:
                    break
                chunks.append(chunk)
                remaining -= len(chunk)
            payload = b"".join(chunks)
            if len(payload) > maximum_size:
                raise BackupFilesystemError("The backup manifest exceeds the size limit.")
            return payload
        finally:
            if alias_fd is not None:
                os.close(alias_fd)
            os.close(fd)

    def publish_no_replace(self, temporary_name: str, final_name: str) -> None:
        """Atomically expose a completed artifact without overwriting a name.

        A hard-link publication is used instead of rename: link creation is
        atomic and fails if the final name already exists. A crash before the
        temporary unlink leaves two names for the same verified inode, which
        recovery can identify without risking replacement of an older backup.
        """
        self._check_open()
        temporary_name = _leaf(temporary_name)
        final_name = _leaf(final_name)
        source_info = os.stat(
            temporary_name, dir_fd=self.fd, follow_symlinks=False
        )
        if (
            not stat.S_ISREG(source_info.st_mode)
            or source_info.st_uid != os.getuid()
            or source_info.st_nlink != 1
            or stat.S_IMODE(source_info.st_mode) & 0o077
        ):
            raise BackupFilesystemError(
                "The temporary backup artifact is not a private regular file."
            )
        os.link(
            temporary_name,
            final_name,
            src_dir_fd=self.fd,
            dst_dir_fd=self.fd,
            follow_symlinks=False,
        )
        published_info = os.stat(
            final_name, dir_fd=self.fd, follow_symlinks=False
        )
        if (
            not stat.S_ISREG(published_info.st_mode)
            or (published_info.st_dev, published_info.st_ino)
            != (source_info.st_dev, source_info.st_ino)
            or published_info.st_uid != os.getuid()
            or published_info.st_nlink != 2
        ):
            raise BackupFilesystemError(
                "The published backup artifact identity could not be verified."
            )
        os.unlink(temporary_name, dir_fd=self.fd)

    def unlink(self, name: str, *, missing_ok: bool = False) -> None:
        self._check_open()
        try:
            os.unlink(_leaf(name), dir_fd=self.fd)
        except FileNotFoundError:
            if not missing_ok:
                raise

    def sha256(
        self, name: str, *, link_alias: str | None = None
    ) -> tuple[int, str]:
        self._check_open()
        fd, alias_fd, info = self._open_readonly_artifact(
            name, link_alias=link_alias
        )
        digest = hashlib.sha256()
        try:
            with os.fdopen(fd, "rb", closefd=False) as stream:
                while True:
                    chunk = stream.read(1024 * 1024)
                    if not chunk:
                        break
                    digest.update(chunk)
            return info.st_size, digest.hexdigest()
        finally:
            if alias_fd is not None:
                os.close(alias_fd)
            os.close(fd)

    def fsync_file(self, name: str) -> None:
        self._check_open()
        flags = os.O_RDWR | getattr(os, "O_CLOEXEC", 0) | os.O_NOFOLLOW
        fd = self.open_file(name, flags)
        try:
            info = os.fstat(fd)
            if not stat.S_ISREG(info.st_mode):
                raise BackupFilesystemError("The backup artifact is not a regular file.")
            if info.st_uid != os.getuid() or info.st_nlink != 1:
                raise BackupFilesystemError("The backup artifact ownership or link count is unsafe.")
            if stat.S_IMODE(info.st_mode) != 0o600:
                os.fchmod(fd, 0o600)
            os.fsync(fd)
        finally:
            os.close(fd)

    def write_exclusive(self, name: str, payload: bytes) -> None:
        self._check_open()
        flags = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_CLOEXEC", 0)
        fd = self.open_file(name, flags, 0o600)
        try:
            view = memoryview(payload)
            while view:
                written = os.write(fd, view)
                if written <= 0:
                    raise OSError("Short write while persisting backup manifest.")
                view = view[written:]
            os.fsync(fd)
        finally:
            os.close(fd)

    def fsync_directory(self) -> None:
        self._check_open()
        self.verify_path_identity()
        os.fsync(self.fd)

    def close(self) -> None:
        if not self._closed:
            os.close(self.fd)
            self._closed = True

    def __enter__(self) -> "AnchoredBackupDirectory":
        return self

    def __exit__(self, exc_type, exc_value, traceback) -> None:
        self.close()

"""Fail-closed ClamAV adapter for quarantined document streams.

The durable scan worker consumes this adapter. It never promotes documents
or changes upload state; promotion remains a separate verified workflow.
"""

from __future__ import annotations

import os
import socket
import stat
import struct
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import StrEnum
from pathlib import Path
from typing import Iterable, Protocol


MAX_SCANNER_REPLY_BYTES = 4096
DEFAULT_SCAN_CHUNK_BYTES = 64 * 1024
DEFAULT_SCANNER_TIMEOUT_SECONDS = 120
MAX_SIGNATURE_DATABASE_AGE = timedelta(hours=48)
SCANNER_POLICY_VERSION = "clamav-signature-freshness-v1"


class MalwareScanVerdict(StrEnum):
    CLEAN = "clean"
    INFECTED = "infected"
    ERROR = "error"


class MalwareScannerUnavailable(RuntimeError):
    """The configured scanner cannot safely accept a scan request."""


class MalwareScannerProtocolError(RuntimeError):
    """The scanner returned an invalid or unsupported protocol response."""


class MalwareScannerTimeout(RuntimeError):
    """The scanner did not complete within its configured time limit."""


class MalwareScanInputTooLarge(ValueError):
    """The input stream exceeds the configured scanner size ceiling."""


@dataclass(frozen=True)
class MalwareScanResult:
    verdict: MalwareScanVerdict
    scanner_name: str
    engine_version: str
    signature_version: str
    signature_name: str | None = None
    signature_database_built_at: datetime | None = None


class DocumentMalwareScanner(Protocol):
    """Protocol for a scanner that consumes a bounded binary stream."""

    def scan(self, chunks: Iterable[bytes]) -> MalwareScanResult: ...


class ClamAVUnixSocketScanner:
    """Stream bytes to a local clamd daemon using its INSTREAM protocol.

    Only a Unix domain socket is supported. clamd's TCP protocol is neither
    authenticated nor encrypted, so this adapter intentionally has no TCP mode.
    """

    def __init__(
        self,
        socket_path: str | Path,
        *,
        max_bytes: int,
        chunk_bytes: int = DEFAULT_SCAN_CHUNK_BYTES,
        timeout_seconds: int = DEFAULT_SCANNER_TIMEOUT_SECONDS,
    ) -> None:
        path = Path(socket_path).expanduser()
        if not path.is_absolute():
            raise ValueError("ClamAV socket path must be absolute.")
        if len(os.fsencode(path)) > 107:
            raise ValueError("ClamAV Unix socket path is too long.")
        if max_bytes < 1:
            raise ValueError("Scanner maximum byte size must be positive.")
        if not 1 <= chunk_bytes <= 1024 * 1024:
            raise ValueError("Scanner chunk size is outside the safe range.")
        if not 1 <= timeout_seconds <= 900:
            raise ValueError("Scanner timeout must be between 1 and 900 seconds.")
        self.socket_path = path
        self.max_bytes = max_bytes
        self.chunk_bytes = chunk_bytes
        self.timeout_seconds = timeout_seconds

    def _connect(self) -> socket.socket:
        try:
            socket_stat = self.socket_path.lstat()
        except FileNotFoundError as exc:
            raise MalwareScannerUnavailable(
                "The configured ClamAV Unix socket does not exist."
            ) from exc
        if not stat.S_ISSOCK(socket_stat.st_mode):
            raise MalwareScannerUnavailable(
                "The configured ClamAV endpoint is not a Unix socket."
            )

        connection = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        connection.settimeout(self.timeout_seconds)
        try:
            connection.connect(str(self.socket_path))
        except OSError as exc:
            connection.close()
            raise MalwareScannerUnavailable(
                "The local ClamAV daemon is unavailable."
            ) from exc
        return connection

    @staticmethod
    def _receive_record(connection: socket.socket) -> str:
        response = bytearray()
        while len(response) <= MAX_SCANNER_REPLY_BYTES:
            try:
                part = connection.recv(512)
            except (socket.timeout, TimeoutError) as exc:
                raise MalwareScannerTimeout(
                    "The ClamAV daemon response exceeded its configured timeout."
                ) from exc
            except OSError as exc:
                raise MalwareScannerUnavailable(
                    "The ClamAV daemon did not complete its response."
                ) from exc
            if not part:
                raise MalwareScannerProtocolError(
                    "The ClamAV daemon closed the connection before replying."
                )
            terminator = part.find(b"\x00")
            if terminator >= 0:
                response.extend(part[:terminator])
                try:
                    return response.decode("utf-8", errors="strict")
                except UnicodeDecodeError as exc:
                    raise MalwareScannerProtocolError(
                        "The ClamAV daemon returned a non-UTF-8 response."
                    ) from exc
            response.extend(part)
        raise MalwareScannerProtocolError(
            "The ClamAV daemon response exceeded the configured limit."
        )

    @staticmethod
    def parse_version_response(
        response: str,
        *,
        now: datetime | None = None,
    ) -> tuple[str, str, datetime]:
        if not response.startswith("ClamAV "):
            raise MalwareScannerProtocolError(
                "The connected Unix socket did not identify as ClamAV."
            )
        version = response.removeprefix("ClamAV ").strip()
        if not version or len(version) > 256:
            raise MalwareScannerProtocolError(
                "The ClamAV version response is invalid."
            )
        engine_version, separator, signature_version = version.partition("/")
        database_version, timestamp_separator, timestamp_text = (
            signature_version.partition("/")
        )
        if (
            not separator
            or not engine_version
            or not timestamp_separator
            or not database_version.isdigit()
            or not timestamp_text
        ):
            raise MalwareScannerProtocolError(
                "The ClamAV VERSION response lacks a database version/build timestamp."
            )
        try:
            # clamd formats CL_ENGINE_DB_TIME with ctime(), in the daemon host's
            # local timezone. The worker runs on that same host and inherits its
            # system timezone, so astimezone() converts that local value to UTC.
            built_at = datetime.strptime(
                timestamp_text, "%a %b %d %H:%M:%S %Y"
            ).astimezone(timezone.utc)
        except ValueError as exc:
            raise MalwareScannerProtocolError(
                "The ClamAV signature database build timestamp is unrecognised."
            ) from exc

        now = now or datetime.now(timezone.utc)
        if now.tzinfo is None or now.utcoffset() is None:
            raise ValueError("now must be timezone-aware.")
        now = now.astimezone(timezone.utc)
        if built_at > now:
            raise MalwareScannerProtocolError(
                "The ClamAV signature database build timestamp is in the future."
            )
        if now - built_at > MAX_SIGNATURE_DATABASE_AGE:
            raise MalwareScannerUnavailable(
                "The ClamAV signature database is older than the 48-hour policy."
            )
        return engine_version[:80], signature_version[:160], built_at

    def _version(self) -> tuple[str, str, datetime]:
        connection = self._connect()
        try:
            connection.sendall(b"zVERSION\x00")
            response = self._receive_record(connection)
            return self.parse_version_response(response)
        finally:
            connection.close()

    def scan(self, chunks: Iterable[bytes]) -> MalwareScanResult:
        # clamd's ordinary command mode is one command per connection. VERSION
        # and INSTREAM therefore use separate sockets. A second VERSION check
        # detects a signature database reload while the file was being scanned.
        (
            engine_version,
            signature_version,
            signature_database_built_at,
        ) = self._version()

        connection = self._connect()
        try:
            connection.sendall(b"zINSTREAM\x00")
            total = 0
            for source_chunk in chunks:
                if not isinstance(source_chunk, bytes):
                    raise TypeError("Malware scanner input chunks must be bytes.")
                view = memoryview(source_chunk)
                while view:
                    part = view[: self.chunk_bytes]
                    total += len(part)
                    if total > self.max_bytes:
                        raise MalwareScanInputTooLarge(
                            "The document exceeds the configured scanner size limit."
                        )
                    connection.sendall(struct.pack("!I", len(part)))
                    connection.sendall(part)
                    view = view[len(part) :]
            connection.sendall(struct.pack("!I", 0))
            response = self._receive_record(connection)
        except (socket.timeout, TimeoutError) as exc:
            raise MalwareScannerTimeout(
                "The ClamAV scan exceeded its configured timeout."
            ) from exc
        except OSError as exc:
            raise MalwareScannerUnavailable(
                "The ClamAV scan connection failed."
            ) from exc
        finally:
            connection.close()

        post_scan_version = self._version()
        if post_scan_version != (
            engine_version,
            signature_version,
            signature_database_built_at,
        ):
            raise MalwareScannerUnavailable(
                "ClamAV signature databases changed during the document scan."
            )

        if response == "stream: OK":
            return MalwareScanResult(
                verdict=MalwareScanVerdict.CLEAN,
                scanner_name="clamav",
                engine_version=engine_version,
                signature_version=signature_version,
                signature_database_built_at=signature_database_built_at,
            )
        if response.endswith(" FOUND"):
            prefix = "stream: "
            if not response.startswith(prefix):
                raise MalwareScannerProtocolError(
                    "The ClamAV detection response has an unexpected format."
                )
            signature = response[len(prefix) : -len(" FOUND")].strip()
            if not signature or len(signature) > 200:
                raise MalwareScannerProtocolError(
                    "The ClamAV detection identifier is invalid."
                )
            return MalwareScanResult(
                verdict=MalwareScanVerdict.INFECTED,
                scanner_name="clamav",
                engine_version=engine_version,
                signature_version=signature_version,
                signature_name=signature,
                signature_database_built_at=signature_database_built_at,
            )
        if response.endswith(" ERROR"):
            return MalwareScanResult(
                verdict=MalwareScanVerdict.ERROR,
                scanner_name="clamav",
                engine_version=engine_version,
                signature_version=signature_version,
                signature_database_built_at=signature_database_built_at,
            )
        raise MalwareScannerProtocolError(
            "The ClamAV daemon returned an unrecognised scan verdict."
        )

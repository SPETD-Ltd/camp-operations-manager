from __future__ import annotations

import socket
import struct
import threading
from datetime import datetime, timezone

import pytest

from app.services.document_scanning import (
    ClamAVUnixSocketScanner,
    MalwareScanInputTooLarge,
    MalwareScannerProtocolError,
    MalwareScannerTimeout,
    MalwareScannerUnavailable,
    MalwareScanVerdict,
)

_FAKE_BUILT_AT = datetime.now().astimezone().replace(microsecond=0)
_FAKE_BUILD_TEXT = _FAKE_BUILT_AT.strftime("%a %b %d %H:%M:%S %Y")
_FAKE_VERSION_REPLY = f"ClamAV 1.4.2/28123/{_FAKE_BUILD_TEXT}".encode()


def _read_exact(connection: socket.socket, size: int) -> bytes:
    received = bytearray()
    while len(received) < size:
        part = connection.recv(size - len(received))
        if not part:
            raise AssertionError("client closed the socket early")
        received.extend(part)
    return bytes(received)


def _read_record(connection: socket.socket) -> bytes:
    received = bytearray()
    while not received.endswith(b"\x00"):
        part = connection.recv(1)
        if not part:
            raise AssertionError("client closed before command terminator")
        received.extend(part)
    return bytes(received)


def _fake_clamd(
    tmp_path,
    verdict: bytes,
    expected_content: bytes,
    *,
    allow_disconnect: bool = False,
    second_version_reply: bytes | None = None,
):
    socket_path = tmp_path / "clamd.sock"
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(str(socket_path))
    listener.listen(3)
    errors: list[BaseException] = []
    version_reply = _FAKE_VERSION_REPLY

    def serve():
        try:
            # VERSION is a separate non-session command/connection.
            connection, _ = listener.accept()
            with connection:
                assert _read_record(connection) == b"zVERSION\x00"
                connection.sendall(version_reply + b"\x00")

            # INSTREAM uses its own connection.
            connection, _ = listener.accept()
            with connection:
                assert _read_record(connection) == b"zINSTREAM\x00"
                content = bytearray()
                try:
                    while True:
                        length = struct.unpack("!I", _read_exact(connection, 4))[0]
                        if length == 0:
                            break
                        content.extend(_read_exact(connection, length))
                except AssertionError:
                    if allow_disconnect:
                        assert bytes(content) == expected_content
                        return
                    raise
                assert bytes(content) == expected_content
                connection.sendall(verdict + b"\x00")

            # A second VERSION query detects a signature reload during scanning.
            connection, _ = listener.accept()
            with connection:
                assert _read_record(connection) == b"zVERSION\x00"
                connection.sendall(
                    (second_version_reply or version_reply) + b"\x00"
                )
        except BaseException as exc:  # surfaced in the test thread
            errors.append(exc)
        finally:
            listener.close()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    return socket_path, thread, errors


@pytest.mark.parametrize(
    ("reply", "expected_verdict", "expected_signature"),
    [
        (b"stream: OK", MalwareScanVerdict.CLEAN, None),
        (
            b"stream: Eicar-Test-Signature FOUND",
            MalwareScanVerdict.INFECTED,
            "Eicar-Test-Signature",
        ),
        (b"stream: archive scan ERROR", MalwareScanVerdict.ERROR, None),
    ],
)
def test_clamav_stream_protocol_returns_structured_verdicts(
    tmp_path, reply, expected_verdict, expected_signature
):
    content = b"document-content-that-is-not-a-real-file"
    socket_path, thread, errors = _fake_clamd(tmp_path, reply, content)
    scanner = ClamAVUnixSocketScanner(
        socket_path,
        max_bytes=1024,
        chunk_bytes=5,
        timeout_seconds=5,
    )

    result = scanner.scan((content[:3], content[3:17], content[17:]))

    thread.join(timeout=5)
    assert not thread.is_alive()
    assert not errors
    assert result.verdict == expected_verdict
    assert result.scanner_name == "clamav"
    assert result.engine_version == "1.4.2"
    assert result.signature_version.startswith("28123/")
    assert result.signature_name == expected_signature


def test_clamav_scanner_rejects_missing_daemon(tmp_path):
    scanner = ClamAVUnixSocketScanner(
        tmp_path / "missing.sock",
        max_bytes=1024,
        timeout_seconds=1,
    )
    with pytest.raises(MalwareScannerUnavailable):
        scanner.scan((b"content",))


def test_clamav_scanner_rejects_non_socket_endpoint(tmp_path):
    endpoint = tmp_path / "not-a-socket"
    endpoint.write_text("not a socket")
    scanner = ClamAVUnixSocketScanner(endpoint, max_bytes=1024)
    with pytest.raises(MalwareScannerUnavailable):
        scanner.scan((b"content",))


def test_clamav_scanner_enforces_size_limit_before_sending_extra_bytes(tmp_path):
    content = b"123456"
    socket_path, thread, errors = _fake_clamd(
        tmp_path,
        b"stream: OK",
        b"1234",
        allow_disconnect=True,
    )
    scanner = ClamAVUnixSocketScanner(
        socket_path,
        max_bytes=4,
        chunk_bytes=2,
        timeout_seconds=5,
    )

    with pytest.raises(MalwareScanInputTooLarge):
        scanner.scan((content,))

    thread.join(timeout=5)
    assert not thread.is_alive()
    assert not errors


def test_clamav_scanner_rejects_invalid_version_response(tmp_path):
    socket_path = tmp_path / "clamd.sock"
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(str(socket_path))
    listener.listen(1)

    def serve():
        connection, _ = listener.accept()
        with connection:
            assert _read_record(connection) == b"zVERSION\x00"
            connection.sendall(b"Not ClamAV\x00")
        listener.close()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    scanner = ClamAVUnixSocketScanner(
        socket_path, max_bytes=1024, timeout_seconds=5
    )
    with pytest.raises(MalwareScannerProtocolError):
        scanner.scan((b"content",))
    thread.join(timeout=5)
    assert not thread.is_alive()



def test_clamav_scanner_does_not_accept_unknown_ok_response(tmp_path):
    content = b"document-content"
    socket_path, thread, errors = _fake_clamd(
        tmp_path,
        b"unexpected-source: OK",
        content,
    )
    scanner = ClamAVUnixSocketScanner(
        socket_path, max_bytes=1024, timeout_seconds=5
    )
    with pytest.raises(MalwareScannerProtocolError):
        scanner.scan((content,))
    thread.join(timeout=5)
    assert not thread.is_alive()
    assert not errors


def test_clamav_scanner_classifies_daemon_timeout_separately(tmp_path):
    socket_path = tmp_path / "clamd.sock"
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(str(socket_path))
    listener.listen(1)

    def serve():
        connection, _ = listener.accept()
        with connection:
            assert _read_record(connection) == b"zVERSION\x00"
            # Deliberately withhold the version response until the client times out.
            connection.recv(1)
        listener.close()

    thread = threading.Thread(target=serve, daemon=True)
    thread.start()
    scanner = ClamAVUnixSocketScanner(
        socket_path, max_bytes=1024, timeout_seconds=1
    )
    with pytest.raises(MalwareScannerTimeout):
        scanner.scan((b"content",))
    thread.join(timeout=3)
    assert not thread.is_alive()


def test_clamav_scanner_records_loaded_signature_database_timestamp(tmp_path):
    content = b"document-content"
    socket_path, thread, errors = _fake_clamd(
        tmp_path,
        b"stream: OK",
        content,
    )
    scanner = ClamAVUnixSocketScanner(
        socket_path,
        max_bytes=1024,
        timeout_seconds=5,
    )
    result = scanner.scan((content,))

    thread.join(timeout=5)
    assert not thread.is_alive()
    assert not errors
    assert result.verdict == MalwareScanVerdict.CLEAN
    assert result.signature_database_built_at == _FAKE_BUILT_AT.astimezone(timezone.utc)


def test_clamav_version_parser_rejects_stale_signature_database():
    from datetime import datetime, timezone

    with pytest.raises(MalwareScannerUnavailable):
        ClamAVUnixSocketScanner.parse_version_response(
            "ClamAV 1.4.2/28123/Thu Dec  3 08:00:00 2026",
            now=datetime(2027, 1, 1, tzinfo=timezone.utc),
        )


def test_clamav_version_parser_rejects_unknown_or_future_timestamp():
    from datetime import datetime, timezone

    with pytest.raises(MalwareScannerProtocolError):
        ClamAVUnixSocketScanner.parse_version_response(
            "ClamAV 1.4.2/28123/not-a-date"
        )
    with pytest.raises(MalwareScannerProtocolError):
        ClamAVUnixSocketScanner.parse_version_response(
            "ClamAV 1.4.2/28123/Thu Dec  3 23:59:00 2026",
            now=datetime(2026, 12, 3, 0, 0, tzinfo=timezone.utc),
        )



def test_clamav_scanner_rejects_signature_database_reload_during_scan(tmp_path):
    content = b"document-content"
    socket_path, thread, errors = _fake_clamd(
        tmp_path,
        b"stream: OK",
        content,
        second_version_reply=(
            f"ClamAV 1.4.2/28124/{_FAKE_BUILD_TEXT}".encode()
        ),
    )
    scanner = ClamAVUnixSocketScanner(
        socket_path,
        max_bytes=1024,
        timeout_seconds=5,
    )

    with pytest.raises(MalwareScannerUnavailable):
        scanner.scan((content,))

    thread.join(timeout=5)
    assert not thread.is_alive()
    assert not errors

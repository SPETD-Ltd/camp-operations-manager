from starlette.requests import Request

from app.request_context import get_client_ip


def make_request(client, headers=None):
    return Request({
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [
            (key.lower().encode(), value.encode())
            for key, value in (headers or {}).items()
        ],
        "client": client,
        "server": ("testserver", 80),
        "scheme": "http",
    })


def test_client_ip_uses_asgi_client_not_forwarded_header():
    request = make_request(
        ("192.0.2.10", 12345),
        {"X-Forwarded-For": "198.51.100.99"},
    )

    assert get_client_ip(request) == "192.0.2.10"


def test_client_ip_returns_none_when_unavailable():
    request = make_request(None)

    assert get_client_ip(request) is None

from fastapi import Request


def get_client_ip(request: Request) -> str | None:
    """Return the client address supplied by the ASGI server.

    Forwarded headers are deliberately not parsed here. If Uvicorn's
    ProxyHeadersMiddleware is enabled, it updates request.client only
    when the connection comes from a configured trusted proxy.
    """
    return request.client.host if request.client else None

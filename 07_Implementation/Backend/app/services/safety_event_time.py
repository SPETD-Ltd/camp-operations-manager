"""Shared validation for caller-supplied safety event timestamps."""

from datetime import datetime, timedelta, timezone

from fastapi import HTTPException


MAX_SAFETY_EVENT_FUTURE_SKEW = timedelta(minutes=5)


def require_safety_event_time_not_future(value: datetime, *, label: str) -> datetime:
    """Reject implausibly future-dated safety events and return server receipt time.

    Historical event times remain valid. The small future allowance accommodates
    ordinary device/server clock skew without allowing future events to poison
    chronological registers or masquerade as completed approvals.
    """
    if value.tzinfo is None or value.utcoffset() is None:
        raise HTTPException(
            status_code=422,
            detail=f"{label} must include a timezone.",
        )
    recorded_at = datetime.now(timezone.utc)
    if value > recorded_at + MAX_SAFETY_EVENT_FUTURE_SKEW:
        raise HTTPException(
            status_code=422,
            detail=f"{label} cannot be more than five minutes in the future.",
        )
    return recorded_at

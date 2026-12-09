"""5-timezone global market session status (reference context only; never blocks trading)."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from zoneinfo import ZoneInfo


@dataclass(frozen=True)
class SessionInfo:
    id: str
    city: str
    timezone: str
    local_time: str
    utc_offset: str
    is_open: bool
    window_local: str
    reference_only: bool = True


_SESSIONS = (
    ("myt", "Kuala Lumpur (MYT)", "Asia/Kuala_Lumpur", 9, 17, "09:00-17:00"),
    ("tokyo", "Tokyo", "Asia/Tokyo", 9, 18, "09:00-18:00"),
    ("sydney", "Sydney", "Australia/Sydney", 8, 17, "08:00-17:00"),
    ("london", "London", "Europe/London", 8, 17, "08:00-17:00"),
    ("new_york", "New York", "America/New_York", 8, 17, "08:00-17:00"),
)


def get_market_sessions(now_utc: datetime | None = None) -> dict[str, object]:
    """Return current local times and open/closed indicators across 5 key market zones.

    This information is strictly reference-only and never blocks trade execution.
    """
    current_utc = now_utc or datetime.now(UTC)
    if current_utc.tzinfo is None:
        current_utc = current_utc.replace(tzinfo=UTC)

    items: list[dict[str, object]] = []
    open_count = 0
    for sid, city, tz_name, open_hour, close_hour, window in _SESSIONS:
        tz = ZoneInfo(tz_name)
        local_dt = current_utc.astimezone(tz)
        is_weekday = local_dt.weekday() < 5
        is_open = is_weekday and (open_hour <= local_dt.hour < close_hour)
        if is_open:
            open_count += 1
        offset = local_dt.strftime("%z")
        formatted_offset = f"UTC{offset[:3]}:{offset[3:]}" if len(offset) == 5 else "UTC"
        items.append(
            asdict(
                SessionInfo(
                    id=sid,
                    city=city,
                    timezone=tz_name,
                    local_time=local_dt.strftime("%H:%M:%S"),
                    utc_offset=formatted_offset,
                    is_open=is_open,
                    window_local=window,
                )
            )
        )

    return {
        "utc_timestamp": current_utc.isoformat(),
        "mode": "reference_only",
        "open_sessions": open_count,
        "sessions": items,
    }

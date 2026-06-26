"""Date & time tool — gives the agent a real clock (LLMs have none)."""

from __future__ import annotations

from datetime import datetime, timezone
from zoneinfo import ZoneInfo, available_timezones

from langchain_core.tools import tool

from agent.config import Settings

from .registry import register_tool


def _now(tz_name: str) -> str:
    if tz_name.upper() == "UTC":
        tz = timezone.utc
    else:
        if tz_name not in available_timezones():
            return f"Unknown timezone {tz_name!r}. Use an IANA name like 'Europe/London' or 'UTC'."
        tz = ZoneInfo(tz_name)
    now = datetime.now(tz)
    return (
        f"{now.isoformat()} "
        f"({now.strftime('%A, %d %B %Y, %H:%M:%S')} {tz_name})"
    )


@register_tool
def make_datetime_tool(settings: Settings):
    """Factory for the current-datetime tool."""

    @tool
    def current_datetime(timezone: str = "UTC") -> str:
        """Return the current date and time.

        Use this whenever the task involves "today", "now", recent events, day
        of week, or any relative date/time reasoning. Pass an IANA timezone name
        (e.g. "UTC", "Europe/London", "America/New_York"); defaults to UTC.
        """
        return _now(timezone)

    return current_datetime

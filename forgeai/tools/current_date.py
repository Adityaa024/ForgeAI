"""Current date/time tool — supports UTC and IANA timezones."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from forgeai.tools.registry import ToolSchema

CURRENT_DATE_SCHEMA = ToolSchema(
    tool_id="current_date",
    name="Current Date/Time",
    description="Returns the current date and time in UTC or a requested IANA timezone.",
    category="utility",
    input_schema={"type": "object", "properties": {"timezone_name": {"type": "string", "default": "UTC"}}},
    capabilities=["today", "current date", "as of today", "active contract validity", "effective date", "current year"],
    risk_level="low",
)


def current_date_tool(timezone_name: str = "UTC") -> dict[str, Any]:
    """Get current date and time in UTC or specified IANA timezone."""
    try:
        tz = timezone.utc if timezone_name.upper() == "UTC" else ZoneInfo(timezone_name)
    except ZoneInfoNotFoundError:
        tz = timezone.utc
        timezone_name = "UTC"
    now = datetime.now(tz)
    return {
        "timezone": timezone_name,
        "utc": now.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "iso": now.isoformat(),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "year": now.year,
        "day_of_week": now.strftime("%A"),
    }

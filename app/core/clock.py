"""Tells the time. Code asks a clock it was given, so tests can pass a fake one.

The rule for the whole app (docs/data-model.md, "Dates and times"): moments are in UTC, and
days ("today", "this month", a work date) are days in Sri Lanka.
"""

from collections.abc import Callable
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

Clock = Callable[[], datetime]

SRI_LANKA = ZoneInfo("Asia/Colombo")


def utc_now() -> datetime:
    """The real time, in UTC."""
    return datetime.now(UTC)


def today(clock: Clock) -> date:
    """The day it is now in Sri Lanka. From 00:00 to 05:30 there, UTC is still a day behind."""
    return clock().astimezone(SRI_LANKA).date()

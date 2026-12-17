"""T2.4: "today" is the day in Sri Lanka, also when UTC has another day, month or year."""

from datetime import UTC, date, datetime

import pytest

from app.core.clock import today


@pytest.mark.parametrize(
    ("utc", "day"),
    [
        (datetime(2026, 11, 30, 18, 29, 59, tzinfo=UTC), date(2026, 11, 30)),  # 23:59:59
        (datetime(2026, 11, 30, 18, 30, tzinfo=UTC), date(2026, 12, 1)),  # midnight
        (datetime(2026, 12, 1, 0, 0, tzinfo=UTC), date(2026, 12, 1)),  # 05:30
        (datetime(2026, 12, 31, 20, 0, tzinfo=UTC), date(2027, 1, 1)),  # New Year, 01:30
        (datetime(2028, 2, 28, 18, 30, tzinfo=UTC), date(2028, 2, 29)),  # leap year
    ],
    ids=str,
)
def test_T2_4_today_is_the_day_in_sri_lanka(utc: datetime, day: date) -> None:
    assert today(lambda: utc) == day

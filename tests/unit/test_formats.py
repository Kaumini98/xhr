"""P2-U3: amounts, days, months and codes, shown in each language (T2.9). No database."""

import json
from datetime import UTC, date, datetime, time
from decimal import Decimal

import pytest

from app.adapters.hr.interface import AttendanceDay, RosterDay
from app.core.formats import code_name, day, fact, lkr, month
from app.core.language import LANGUAGES, Language
from app.tools.schemas import to_model_text


@pytest.mark.parametrize(
    ("amount", "shown"),
    [
        ("43042.42", "LKR 43,042.42"),
        ("0", "LKR 0.00"),
        ("2000", "LKR 2,000.00"),
        ("1234567.5", "LKR 1,234,567.50"),
        ("0.1", "LKR 0.10"),  # 0.1 is exact as a Decimal; as a float it would not be
        ("999.99", "LKR 999.99"),
    ],
)
def test_P2_U3_lkr_has_commas_and_two_decimals(amount: str, shown: str) -> None:
    assert lkr(Decimal(amount)) == shown


def test_P2_U3_lkr_never_rounds_an_amount() -> None:
    with pytest.raises(ValueError):
        lkr(Decimal("43042.425"))


@pytest.mark.parametrize(
    ("language", "shown_day", "shown_month"),
    [
        ("english", "18 December 2026", "November 2026"),
        ("sinhala", "2026 දෙසැම්බර් 18", "2026 නොවැම්බර්"),
        ("tamil", "18 டிசம்பர் 2026", "நவம்பர் 2026"),
        ("singlish", "2026 December 18", "2026 November"),
    ],
)
def test_P2_U3_day_and_month_in_each_language(
    language: Language, shown_day: str, shown_month: str
) -> None:
    assert day(date(2026, 12, 18), language) == shown_day
    assert month(date(2026, 11, 1), language) == shown_month
    assert month(date(2026, 11, 30), language) == shown_month  # any day of the month
    # Facts of tool errors (T2.7c) arrive as "2026-12-18" and "2026-11".
    assert fact("day", "2026-12-18", language) == shown_day
    assert fact("offer_month", "2026-11", language) == shown_month


@pytest.mark.parametrize("language", LANGUAGES)
def test_P2_U3_every_month_has_a_name_in_each_language(language: Language) -> None:
    names = [
        month(date(2026, number, 1), language).replace("2026", "").strip()
        for number in range(1, 13)
    ]
    assert len(set(names)) == 12 and all(names)


@pytest.mark.parametrize("language", LANGUAGES)
def test_P2_U3_codes_have_names_in_each_language(language: Language) -> None:
    codes = "basic overtime epf_employee advance meals welfare annual casual sick present absent"
    names = [code_name(code, language) for code in [*codes.split(), "leave"]]
    assert len(set(names)) == len(names)
    assert all(name and "_" not in name for name in names)
    assert code_name("new_code", language) == "new code"  # unknown: readable, never an error


def test_P2_U3_tool_text_shows_times_in_sri_lanka_and_in_the_language() -> None:
    # 00:25 UTC is 05:55 in Sri Lanka.
    came = AttendanceDay(
        date(2026, 12, 16), "present", None, datetime(2026, 12, 16, 0, 25, tzinfo=UTC), None
    )
    shift = RosterDay(date(2026, 12, 21), "Morning", time(6), time(14))

    shown = json.loads(to_model_text([came, shift], "tamil"))

    assert shown[0]["work_date"] == "16 டிசம்பர் 2026"
    assert shown[0]["check_in"] == "16 டிசம்பர் 2026 05:55"
    assert shown[0]["status"] == "present"  # codes stay codes for the model
    assert (shown[1]["starts_at"], shown[1]["ends_at"]) == ("06:00", "14:00")

"""T2.7b: the number check, the language check and the safe reply. No database."""

from datetime import date

import pytest

from app.core import replies
from app.core.language import Language, matches
from app.core.number_check import allowed_numbers, numbers_match
from app.core.safe_reply import safe_reply
from app.core.tool_loop import ToolResult

TODAY = date(2026, 12, 18)
# The November payslip as the model sees it (tool result text).
PAYSLIP = (
    '{"month": "2026-11-01", "gross": "30808.03", "net": "26406.43", '
    '"lines": [{"code": "advance", "amount": "2000.00"}]}'
)
ATTENDANCE = '[{"work_date": "2026-12-16", "check_in": "2026-12-16 05:55"}]'
ALLOWED = allowed_numbers([PAYSLIP, ATTENDANCE], TODAY)


@pytest.mark.parametrize(
    "reply",
    [
        "Your net pay for 2026-11 was 26406.43.",
        "Net pay: 26,406.43. Advance: 2,000.",  # commas and missing ".00" are fine
        "In November 2026 you got 30808.03 before deductions.",
        "On 16 December you came at 5:55.",  # the parts of a date, and a time
        "Today is 2026-12-18.",
        "I have no numbers for you.",
    ],
)
def test_T2_7b_commas_and_trailing_zeros_still_match(reply: str) -> None:
    assert numbers_match(reply, ALLOWED)


def test_T2_7b_rounded_amount_fails() -> None:
    assert not numbers_match("Your net pay was 26406.", ALLOWED)
    assert not numbers_match("Your net pay was about 26,400.", ALLOWED)


def test_T2_7b_date_not_in_tool_data_fails() -> None:
    assert not numbers_match("You were absent on 2026-12-15.", ALLOWED)
    assert not numbers_match("Your next payslip comes on 2026-12-31.", ALLOWED)


def test_T2_7b_number_only_typed_by_worker_fails() -> None:
    # The worker asked "why was 2,500 cut?": the tools never gave 2,500.
    assert not numbers_match("2,500 was cut for meals.", ALLOWED)


def test_T2_7b_numbers_from_an_error_are_not_allowed() -> None:
    # Only the results of tools that answered count: an error has no data.
    assert not numbers_match("Your net pay was 26406.43.", allowed_numbers([], TODAY))


# Tool data with a 10 (the 10th of December) and a 2: a plain 10 or 2 is allowed, a rate is not.
WITH_TEN = allowed_numbers(['{"work_date": "2026-12-10", "taken_days": 2}'], TODAY)


@pytest.mark.parametrize(
    ("reply", "expected"),
    [
        ("EPF is 8% of your basic pay.", True),
        ("Your employer pays 12% to EPF and 3 % to ETF.", True),
        ("EPF is 8 percent of your basic.", True),
        ("OT is paid at 1.5x the hourly rate.", True),
        ("OT is paid at 1.5 times the hourly rate.", True),
        ("On 10 December you took 2 days.", True),  # plain numbers from the data
        ("10% of your basic pay was cut.", False),
        ("10 percent of your basic pay was cut.", False),
        ("OT is paid at 2x the hourly rate.", False),
        ("1.5% was cut.", False),
    ],
)
def test_T2_7c_only_rule_percentages_are_allowed(reply: str, expected: bool) -> None:
    assert numbers_match(reply, WITH_TEN) is expected


@pytest.mark.parametrize(
    ("reply", "language", "expected"),
    [
        ("Oyage November OT paya 3.5 yi, mudala 788.03 yi.", "singlish", True),
        # The reply from the T2.7a browser test: no Singlish word at all.
        ("2026 wage leave balance: annual 0 days left.", "singlish", False),
        ("ඔබේ OT පැය 3.5 යි.", "singlish", False),
        ("ඔබේ OT පැය 3.5 යි.", "sinhala", True),
        ("Your OT was 3.5 hours.", "sinhala", False),
        ("உங்கள் OT 3.5 மணி நேரம்.", "tamil", True),
        ("Your OT was 3.5 hours.", "tamil", False),
        ("Your OT was 3.5 hours.", "english", True),
        ("Done.", "english", True),
        ("Oyage OT paya 3.5 yi, mudala 788.03 kiyala thiyenawa.", "english", False),
    ],
)
def test_T2_7b_language_matches(reply: str, language: Language, expected: bool) -> None:
    assert matches(reply, language) is expected


def test_T2_7b_safe_reply_shows_lists_and_skips_empty_ones() -> None:
    leave = '[{"leave_type": "annual", "entitled_days": 14, "taken_days": 14, "days_left": 0}]'
    roster = (
        '{"first_day": "2026-12-20", "last_day": "2026-12-20", "shifts": [], '
        '"free_days": ["2026-12-20"], "unknown_days": []}'
    )
    results = [
        ToolResult("get_leave_balance", [], None, leave),
        ToolResult("get_shift_roster", {}, None, roster),
        ToolResult("get_payslip", None, "not_available", '{"error": "not_available"}'),
    ]

    lines = safe_reply("sinhala", results).splitlines()

    assert lines == [
        replies.SAFE_OPENING["sinhala"],
        "- වාර්ෂික නිවාඩු: හිමි දින 14, ගත් දින 14, ඉතිරි දින 0",  # T2.9: code name
        "සිට: 2026-12-20",
        "දක්වා: 2026-12-20",
        "නිවාඩු දින:",
        "- 2026-12-20",
    ]
    assert numbers_match("\n".join(lines), allowed_numbers([leave, roster], TODAY))


def test_T2_9_number_check_accepts_lkr_and_formatted_dates() -> None:
    # Tool text as the model sees it since T2.9, here in Sinhala.
    shown = '{"month": "2026 නොවැම්බර්", "net": "LKR 43,042.42", "work_date": "2026 දෙසැම්බර් 16"}'
    allowed = allowed_numbers([shown], TODAY)

    assert numbers_match("ඔබේ 2026 නොවැම්බර් ශුද්ධ වැටුප LKR 43,042.42 යි.", allowed)
    assert numbers_match("Net pay: LKR 43042.42, on 16 December 2026.", allowed)
    assert not numbers_match("ශුද්ධ වැටුප LKR 43,042 යි.", allowed)  # rounded
    assert not numbers_match("2026 නොවැම්බර් 30", allowed)  # a day that is not in the data


def test_T2_9_safe_reply_names_codes_and_keeps_the_day_of_a_leave() -> None:
    attendance = (
        '[{"work_date": "15 December 2026", "status": "leave", "leave_type": "sick", '
        '"check_in": null, "check_out": null}]'
    )
    results = [ToolResult("get_attendance", [], None, attendance)]

    assert safe_reply("english", results).splitlines()[1:] == [
        "- 15 December 2026: status On leave, type Sick leave"
    ]

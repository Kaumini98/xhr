"""A reply built only from the tool data, in the worker's language (T2.7b).

The chat sends it instead of the model's reply when that reply has a number that is not in the
tool results, or is in the wrong language. It is plain on purpose: one line per fact, with every
number copied from the tool result text that the model saw.

    Here is exactly what your records show:
    Month: November 2026
    Net pay: LKR 26,406.43
    Deductions:
    - Salary advance: LKR 2,000.00

Amounts and dates come already shown from the tool text (T2.9); codes get their name here.
When you change a label, change all four, and let someone who reads the language check it.
"""

import json
from typing import Any

from app.core import replies
from app.core.formats import code_name
from app.core.language import Language
from app.core.tool_loop import ToolResult

# The order of the labels below. Not LANGUAGES, which starts with Sinhala.
_COLUMNS: tuple[Language, ...] = ("english", "sinhala", "tamil", "singlish")
# Key in the tool result -> its label in English, Sinhala, Tamil and Singlish.
_LABELS: dict[str, tuple[str, str, str, str]] = {
    "month": ("Month", "මාසය", "மாதம்", "Masaya"),
    "gross": ("Gross pay", "මුළු වැටුප", "மொத்த சம்பளம்", "Mulu padiya"),
    "total_deductions": ("Total deductions", "මුළු අඩු කිරීම්", "மொத்தக் கழிவுகள்", "Mulu adu kirim"),
    "net": ("Net pay", "ශුද්ධ වැටුප", "நிகர சம்பளம்", "Athata ena padiya"),
    "lines": ("Payslip lines", "පඩි පත්‍රයේ පේළි", "சம்பளச் சீட்டு விவரங்கள்", "Payslip eke peli"),
    "deductions": ("Deductions", "අඩු කිරීම්", "கழிவுகள்", "Adu kirim"),
    "hours": ("Hours", "පැය", "மணி நேரம்", "Paya"),
    "amount": ("Amount", "මුදල", "தொகை", "Mudala"),
    "entitled_days": ("days entitled", "හිමි දින", "உரிய நாட்கள்", "himi dawas"),
    "taken_days": ("days taken", "ගත් දින", "எடுத்த நாட்கள்", "gaththa dawas"),
    "days_left": ("days left", "ඉතිරි දින", "மீதமுள்ள நாட்கள்", "ithuru dawas"),
    "status": ("status", "තත්ත්වය", "நிலை", "thathwaya"),
    "leave_type": ("type", "වර්ගය", "வகை", "wargaya"),
    "check_in": ("in", "පැමිණි වේලාව", "வருகை நேரம்", "awa welawa"),
    "check_out": ("out", "පිටවූ වේලාව", "வெளியேறிய நேரம்", "giya welawa"),
    "worked_days": ("Worked days", "වැඩ කළ දින", "வேலை செய்த நாட்கள்", "Wada karapu dawas"),
    "first_day": ("From", "සිට", "முதல்", "Sita"),
    "last_day": ("To", "දක්වා", "வரை", "Dakwa"),
    "shifts": ("Shifts", "ෂිෆ්ට්", "ஷிஃப்ட்கள்", "Shift"),
    "shift_name": ("shift", "ෂිෆ්ට් එක", "ஷிஃப்ட்", "shift eka"),
    "starts_at": ("starts", "ආරම්භය", "தொடக்கம்", "patan ganna welawa"),
    "ends_at": ("ends", "අවසානය", "முடிவு", "iwara wena welawa"),
    "free_days": ("Free days", "නිවාඩු දින", "விடுமுறை நாட்கள்", "Free dawas"),
    "unknown_days": (
        "Not planned yet",
        "තවම සැලසුම් කර නැති දින",
        "இன்னும் திட்டமிடப்படாத நாட்கள்",
        "Thawama plan karala nathi dawas",
    ),
    "last_month": (
        "Counted until",
        "ගණන් කළේ මේ මාසය දක්වා",
        "கணக்கிடப்பட்ட கடைசி மாதம்",
        "Ganan kale me masaya dakwa",
    ),
}
# In a list, the item is named by the first of these keys that it has, e.g. "- Meals: LKR 500.00".
_NAME_KEYS = ("code", "work_date", "leave_type")
# Values that are codes, shown by their name in the worker's language (T2.9).
_CODE_KEYS = frozenset({"code", "leave_type", "status"})
# Left out: English text from the tool, or a key that adds nothing for the worker.
_SKIPPED = frozenset({"reason", "line_type"})
# Error code -> the kind text for it, filled in with the error's facts (T2.7c).
_GAPS = {"no_record_day": replies.NO_RECORD_DAY, "payslip_not_ready": replies.PAYSLIP_NOT_READY}


def _label(key: str, language: Language) -> str:
    labels = _LABELS.get(key)
    return labels[_COLUMNS.index(language)] if labels else key.replace("_", " ")


def _value(key: str, value: Any, language: Language) -> str:
    """Amounts and dates are already shown in the tool text (T2.9); codes get their name."""
    return code_name(value, language) if key in _CODE_KEYS else str(value)


def _item(item: Any, language: Language) -> str:
    """One list item on one line, e.g. "- Annual leave: days entitled 14, days left 0"."""
    if not isinstance(item, dict):
        return f"- {item}"
    name_key = next((key for key in _NAME_KEYS if key in item), "")
    facts = []
    for key, value in item.items():
        if key in _SKIPPED or key == name_key or value is None:
            continue
        shown = _value(key, value, language)
        facts.append(shown if key == "amount" else f"{_label(key, language)} {shown}")
    text = ", ".join(facts)
    if not name_key:
        return f"- {text}"
    return f"- {_value(name_key, item[name_key], language)}: {text}"


def _lines(data: Any, language: Language) -> list[str]:
    if isinstance(data, list):
        return [_item(item, language) for item in data]
    lines = []
    for key, value in data.items():
        if key in _SKIPPED or value is None or value == []:
            continue
        if isinstance(value, list):
            lines.append(f"{_label(key, language)}:")
            lines.extend(_item(item, language) for item in value)
        else:
            lines.append(f"{_label(key, language)}: {_value(key, value, language)}")
    return lines


def safe_reply(language: Language, results: list[ToolResult]) -> str:
    """The facts from every tool that answered, a kind text for each known gap (T2.7c), or "no
    record" if there is neither."""
    facts = [
        line for r in results if r.error is None for line in _lines(json.loads(r.text), language)
    ]
    gaps = [
        _GAPS[r.error][language].format(**r.data) for r in results if r.error in _GAPS and r.data
    ]
    if facts:
        return "\n".join([replies.SAFE_OPENING[language], *facts, *gaps])
    return "\n".join(gaps) or replies.SAFE_NO_RECORD[language]

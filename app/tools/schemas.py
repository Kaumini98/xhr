"""What the model may send to a tool, and how a tool result is shown to the model (T2.7).

- One Pydantic model per kind of arguments. `extra="forbid"`: an unknown argument, e.g.
  "employee_id", refuses the whole call. `strict=True`: only text, no numbers or lists.
- `to_model_text` writes amounts as exact text, never as a float, so the model gets the same
  digits that are in the database. Since T2.9 they are shown as the worker reads them:
  "LKR 30,920.60", "16 December 2026", "November 2026", in the worker's language.
"""

import json
from dataclasses import fields, is_dataclass
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.adapters.hr.interface import LeaveBalance
from app.core.clock import SRI_LANKA
from app.core.formats import day, lkr, month
from app.core.language import Language

# Fields that hold an amount in LKR, and dates that stand for a whole month.
MONEY_KEYS = frozenset({"amount", "gross", "net", "total_deductions", "epf", "etf"})
MONTH_KEYS = frozenset({"month", "last_month"})
# Never sent to the model (T2.8d): who the payslip is for is only shown on the card.
NOT_FOR_MODEL = frozenset({"employee"})

MONTH_HELP = "The month as YYYY-MM, for example 2026-11. Leave it out for this month."
DAY_HELP = "One day as YYYY-MM-DD, for example 2026-12-18."


class ToolArguments(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class MonthArguments(ToolArguments):
    month: str | None = Field(default=None, description=MONTH_HELP)


class AttendanceArguments(ToolArguments):
    month: str | None = Field(default=None, description=MONTH_HELP)
    day: str | None = Field(default=None, description=f"{DAY_HELP} If given, month is not used.")


class RosterArguments(ToolArguments):
    when: str | None = Field(
        default=None,
        description='"today", "tomorrow", "next week", or one day as YYYY-MM-DD. Default: today.',
    )


class NoArguments(ToolArguments):
    pass


def tool_spec(name: str, description: str, arguments: type[ToolArguments]) -> dict[str, Any]:
    """One tool in the format of OpenAI-compatible APIs, which DeepSeek uses too."""
    parameters = arguments.model_json_schema()
    parameters.pop("title", None)
    return {
        "type": "function",
        "function": {"name": name, "description": description, "parameters": parameters},
    }


def _plain(value: Any, language: Language, key: str = "") -> Any:
    """Turn a tool result into JSON values, shown as the worker reads them (T2.9).

    `key` is the field name: it decides if a Decimal is an amount and if a date is a month.
    """
    if isinstance(value, Decimal):
        return lkr(value) if key in MONEY_KEYS else str(value)  # exact, e.g. "3.5"
    if isinstance(value, datetime):  # before date: a datetime is also a date
        local = value.astimezone(SRI_LANKA)
        return f"{day(local.date(), language)} {local:%H:%M}"
    if isinstance(value, date):
        return month(value, language) if key in MONTH_KEYS else day(value, language)
    if isinstance(value, time):
        return value.strftime("%H:%M")
    if isinstance(value, list | tuple):
        return [_plain(item, language, key) for item in value]
    if is_dataclass(value) and not isinstance(value, type):
        plain = {
            f.name: _plain(getattr(value, f.name), language, f.name)
            for f in fields(value)
            if f.name not in NOT_FOR_MODEL
        }
        if isinstance(value, LeaveBalance):
            plain["days_left"] = value.days_left  # a property, so fields() misses it
        return plain
    return value


def to_model_text(result: Any, language: Language) -> str:
    """The tool result as JSON text for the model. Never log it: it has pay data."""
    return json.dumps(_plain(result, language), ensure_ascii=False)

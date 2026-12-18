"""What the model may send to a tool, and how a tool result is shown to the model (T2.7).

- One Pydantic model per kind of arguments. `extra="forbid"`: an unknown argument, e.g.
  "employee_id", refuses the whole call. `strict=True`: only text, no numbers or lists.
- `to_model_text` writes amounts as exact text ("788.03"), never as a float, so the model gets the
  same digits that are in the database.
"""

import json
from dataclasses import fields, is_dataclass
from datetime import date, datetime, time
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.adapters.hr.interface import LeaveBalance
from app.core.clock import SRI_LANKA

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


def _plain(value: Any) -> Any:
    """Turn a tool result into JSON values, keeping every digit."""
    if isinstance(value, Decimal):
        return str(value)  # exact, e.g. "30920.60"
    if isinstance(value, datetime):  # before date: a datetime is also a date
        return value.astimezone(SRI_LANKA).strftime("%Y-%m-%d %H:%M")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, time):
        return value.strftime("%H:%M")
    if isinstance(value, list | tuple):
        return [_plain(item) for item in value]
    if is_dataclass(value) and not isinstance(value, type):
        plain = {item.name: _plain(getattr(value, item.name)) for item in fields(value)}
        if isinstance(value, LeaveBalance):
            plain["days_left"] = value.days_left  # a property, so fields() misses it
        return plain
    return value


def to_model_text(result: Any) -> str:
    """The tool result as JSON text for the model. Never log it: it has pay data."""
    return json.dumps(_plain(result), ensure_ascii=False)

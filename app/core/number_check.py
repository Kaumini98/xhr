"""Every number in a reply about HR records must come from the tools (T2.7b).

The model is told to copy numbers exactly, but it can still round, add up or invent one. So the
chat checks its reply: each amount, hour, date and time in it must be in the tool results of the
same turn. If one is not, the chat sends a safe reply built from the tool data instead.

- "43,042.42" and "43042.42" are the same number, and so are "2000" and "2000.00".
- "788" is not "788.03": a rounded amount fails.
- A date in the tool data also allows its parts: 2026-11-30 allows "2026-11", "2026", "11" and
  "30", so the model may write "30 November 2026".
Never log the numbers: they are pay data.
"""

import re
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

# [0-9] and not \d, which also accepts digits of other scripts. The first match wins, so a date is
# found before its parts.
NUMBER = re.compile(
    r"(?P<day>[0-9]{4}-[0-9]{2}-[0-9]{2})"
    r"|(?P<month>[0-9]{4}-[0-9]{2})"
    r"|(?P<time>[0-9]{1,2}:[0-9]{2})"
    r"|(?P<number>[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?)"
)

# A date, month or time stays text, e.g. "2026-11"; an amount or hours becomes a Decimal.
Number = str | Decimal


def numbers_in(text: str) -> set[Number]:
    """Every number in `text`, written the same way, so that they can be compared."""
    found: set[Number] = set()
    for match in NUMBER.finditer(text):
        if match["time"]:
            hours, minutes = match["time"].split(":")
            found.add(f"{int(hours):02d}:{minutes}")
        elif match["number"]:
            found.add(Decimal(match["number"].replace(",", "")))
        else:
            found.add(match[0])
    return found


def _with_date_parts(numbers: set[Number]) -> set[Number]:
    """Add the month, year and day of every date, e.g. "2026-11", 2026, 11 and 30."""
    parts: set[Number] = set()
    for number in numbers:
        if isinstance(number, str) and "-" in number:
            pieces = number.split("-")
            parts.add("-".join(pieces[:2]))
            parts.update(Decimal(piece) for piece in pieces)
    return numbers | parts


def allowed_numbers(tool_texts: Iterable[str], day: date) -> set[Number]:
    """The numbers a reply may contain: those in the tool results, and today's date `day`."""
    numbers = numbers_in(day.isoformat())
    for text in tool_texts:
        numbers |= numbers_in(text)
    return _with_date_parts(numbers)


def numbers_match(reply: str, allowed: set[Number]) -> bool:
    """True if every number in the reply is one of the allowed numbers."""
    return numbers_in(reply) <= allowed

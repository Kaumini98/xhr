"""Every number in a reply about HR records must come from the tools (T2.7b).

The model is told to copy numbers exactly, but it can still round, add up or invent one. So the
chat checks its reply: each amount, hour, date and time in it must be in the tool results of the
same turn. If one is not, the chat sends a safe reply built from the tool data instead.

- "43,042.42" and "43042.42" are the same number, and so are "2000" and "2000.00".
- "788" is not "788.03": a rounded amount fails.
- A date in the tool data also allows its parts: 2026-11-30 allows "2026-11", "2026", "11" and
  "30", so the model may write "30 November 2026".
- A rate ("8%", "8 percent", "1.5x", "1.5 times") is never taken from the tool data. Only the pay
  rules in RULE_RATES are allowed (T2.7c), so "10% of your basic" fails even if a 10 is in the data.
Never log the numbers: they are pay data.
"""

import re
from collections.abc import Iterable
from datetime import date
from decimal import Decimal

# [0-9] and not \d, which also accepts digits of other scripts. The first match wins, so a date is
# found before its parts, and a rate before its number.
NUMBER = re.compile(
    r"(?P<day>[0-9]{4}-[0-9]{2}-[0-9]{2})"
    r"|(?P<month>[0-9]{4}-[0-9]{2})"
    r"|(?P<time>[0-9]{1,2}:[0-9]{2})"
    r"|(?P<rate>[0-9]+(?:\.[0-9]+)?)\s?(?P<unit>%|(?i:per\s?cent|x|times)\b|×)"
    r"|(?P<number>[0-9]{1,3}(?:,[0-9]{3})+(?:\.[0-9]+)?|[0-9]+(?:\.[0-9]+)?)"
)

# A rate: "%" or "x" (times), and the number.
Rate = tuple[str, Decimal]
# A date, month or time stays text, e.g. "2026-11"; an amount or hours becomes a Decimal.
Number = str | Decimal | Rate

# The pay rules of decision 0010: EPF 8% (worker) and 12% (employer), ETF 3%, OT 1.5 times the
# hourly rate. When a rule changes, change it here too.
RULE_RATES: frozenset[Rate] = frozenset(
    {("%", Decimal(8)), ("%", Decimal(12)), ("%", Decimal(3)), ("x", Decimal("1.5"))}
)


def numbers_in(text: str) -> set[Number]:
    """Every number in `text`, written the same way, so that they can be compared."""
    found: set[Number] = set()
    for match in NUMBER.finditer(text):
        if match["rate"]:
            unit = "%" if match["unit"] == "%" or match["unit"].lower().startswith("per") else "x"
            found.add((unit, Decimal(match["rate"])))
        elif match["time"]:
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
    """The numbers a reply may contain: those in the tool results, today's date `day`, and the
    rule rates. A rate in the tool data is left out: only RULE_RATES decide which rates are true."""
    numbers = numbers_in(day.isoformat())
    for text in tool_texts:
        numbers |= {number for number in numbers_in(text) if not isinstance(number, tuple)}
    return _with_date_parts(numbers) | RULE_RATES


def numbers_match(reply: str, allowed: set[Number]) -> bool:
    """True if every number in the reply is one of the allowed numbers."""
    return numbers_in(reply) <= allowed

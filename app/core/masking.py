"""Hide personal data before it is written to logs.

`install_log_masking()` masks every log line from every library (ours, FastAPI,
uvicorn). It hides runs of 9 or more digits: phone numbers (10 digits), NIC
numbers (9 or 12 digits) and bank accounts. Shorter numbers such as status codes
(404), milliseconds and ports stay readable. Dates are hidden too: they can be a date of
birth. PINs cannot be recognised (4 digits can be anything), so never log one.
"""

import logging
import re
from typing import Any

LONG_DIGITS = re.compile(r"\d{9,}")
# 1990-05-17 or 17/05/1990, also with dots.
DATE = re.compile(r"(?<!\d)(?:\d{4}([-/.])\d{1,2}\1\d{1,2}|\d{1,2}([-/.])\d{1,2}\2\d{4})(?!\d)")


def mask_phone(phone: str) -> str:
    """Keep only the last 4 characters: "94771234567" -> "*******4567"."""
    phone = phone.strip()
    if len(phone) <= 4:
        return "****"
    return "*" * (len(phone) - 4) + phone[-4:]


def mask_text(text: str) -> str:
    """Mask every run of 9+ digits (the last 4 are kept) and every date (nothing is kept)."""
    return DATE.sub("[date]", LONG_DIGITS.sub(lambda m: mask_phone(m.group()), text))


def install_log_masking() -> None:
    """Make every new log record masked. Safe to call more than once."""
    old_factory = logging.getLogRecordFactory()
    if getattr(old_factory, "xhr_masking", False):
        return

    def factory(*args: Any, **kwargs: Any) -> logging.LogRecord:
        record = old_factory(*args, **kwargs)
        try:
            message = record.getMessage()
        except Exception:  # bad format arguments: leave the record unchanged
            return record
        record.msg, record.args = mask_text(message), None
        return record

    factory.xhr_masking = True  # type: ignore[attr-defined]
    logging.setLogRecordFactory(factory)

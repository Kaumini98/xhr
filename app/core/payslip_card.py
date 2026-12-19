"""The payslip card in the chat (T2.8), built only from the payslip that the tool returned.

The model's text is never used here: even if the model wrote a wrong number in its reply, the
card shows the exact amounts from the HR data. Every text is already shown in the worker's
language (formats.py), so the web page only has to place it.

When you change a label, change all four, and let someone who reads the language check it.
"""

from pydantic import BaseModel

from app.adapters.hr.interface import Payslip
from app.core.formats import code_name, lkr, month
from app.core.language import Language

# Label -> English, Sinhala, Tamil, Singlish.
_LABELS: dict[str, tuple[str, str, str, str]] = {
    "title": ("Payslip", "පඩි පත්‍රය", "சம்பளச் சீட்டு", "Payslip eka"),
    "earnings": ("Earnings", "ඉපැයීම්", "வருமானங்கள்", "Labena mudal"),
    "deductions": ("Deductions", "අඩු කිරීම්", "கழிவுகள்", "Adu kirim"),
    "gross": ("Gross pay", "මුළු වැටුප", "மொத்த சம்பளம்", "Mulu padiya"),
    "total_deductions": ("Total deductions", "මුළු අඩු කිරීම්", "மொத்தக் கழிவுகள்", "Mulu adu kirim"),
    "net": ("Net pay", "ශුද්ධ වැටුප", "நிகர சம்பளம்", "Athata ena padiya"),
}
_COLUMNS: tuple[Language, ...] = ("english", "sinhala", "tamil", "singlish")


class CardLine(BaseModel):
    name: str  # e.g. "Salary advance"
    amount: str  # e.g. "LKR 2,000.00"


class CardLabels(BaseModel):
    title: str
    earnings: str
    deductions: str
    gross: str
    total_deductions: str
    net: str


class PayslipCard(BaseModel):
    """Everything is text, ready to show. Never log it: it has pay amounts."""

    month: str  # "2026-11": for the PDF download (T2.8c)
    language: Language
    month_name: str  # e.g. "November 2026"
    labels: CardLabels
    earnings: list[CardLine]
    deductions: list[CardLine]
    gross: str
    total_deductions: str
    net: str


def build_card(payslip: Payslip, language: Language) -> PayslipCard:
    """The card for one payslip from `get_payslip`, in the worker's language."""
    column = _COLUMNS.index(language)
    labels = CardLabels(**{key: names[column] for key, names in _LABELS.items()})

    def lines(line_type: str) -> list[CardLine]:
        return [
            CardLine(name=code_name(line.code, language), amount=lkr(line.amount))
            for line in payslip.lines
            if line.line_type == line_type
        ]

    return PayslipCard(
        month=f"{payslip.month:%Y-%m}",
        language=language,
        month_name=month(payslip.month, language),
        labels=labels,
        earnings=lines("earning"),
        deductions=lines("deduction"),
        gross=lkr(payslip.gross),
        total_deductions=lkr(payslip.total_deductions),
        net=lkr(payslip.net),
    )

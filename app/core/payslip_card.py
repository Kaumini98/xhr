"""The payslip card in the chat (T2.8), built only from the payslip that the tool returned.

The model's text is never used here: even if the model wrote a wrong number in its reply, the
card shows the exact amounts from the HR data. Every text is already shown in the worker's
language (formats.py), so the web page only has to place it. T2.8d: laid out like a standard
payslip, with the company, the employee, the pay period and the worked days.

When you change a label, change all four, and let someone who reads the language check it.
"""

from pydantic import BaseModel

from app.core.formats import code_name, day, lkr, month
from app.core.language import Language
from app.tools.hr import PayslipDetails

# Not in the HR data, and clearly not a real address: the data is synthetic (CLAUDE.md).
ADDRESS = "No. 1, Sample Road, Example Town (sample address)"

# Label -> English, Sinhala, Tamil, Singlish.
_LABELS: dict[str, tuple[str, str, str, str]] = {
    "title": ("PAYSLIP", "පඩි පත්‍රය", "சம்பளச் சீட்டு", "PAYSLIP"),
    "employee_name": ("Employee name", "සේවක නම", "ஊழியர் பெயர்", "Sewakayage nama"),
    "employee_id": ("Employee ID", "සේවක අංකය", "ஊழியர் எண்", "Sewaka ankaya"),
    "section": ("Section", "අංශය", "பிரிவு", "Anshaya"),
    "pay_period": ("Pay period", "වැටුප් කාලය", "சம்பளக் காலம்", "Padi kalaya"),
    "first_day": ("From", "සිට", "முதல்", "Sita"),
    "last_day": ("To", "දක්වා", "வரை", "Dakwa"),
    "worked_days": ("Worked days", "වැඩ කළ දින", "வேலை செய்த நாட்கள்", "Wada karapu dawas"),
    "earnings": ("Earnings", "ඉපැයීම්", "வருமானங்கள்", "Labena mudal"),
    "deductions": ("Deductions", "අඩු කිරීම්", "கழிவுகள்", "Adu kirim"),
    "amount": ("Amount", "මුදල", "தொகை", "Mudala"),
    "total_earnings": ("Total earnings", "මුළු ඉපැයීම්", "மொத்த வருமானம்", "Mulu labena mudal"),
    "total_deductions": ("Total deductions", "මුළු අඩු කිරීම්", "மொத்தக் கழிவுகள்", "Mulu adu kirim"),
    "net": ("Net pay", "ශුද්ධ වැටුප", "நிகர சம்பளம்", "Athata ena padiya"),
}
_COLUMNS: tuple[Language, ...] = ("english", "sinhala", "tamil", "singlish")


class CardLine(BaseModel):
    name: str  # e.g. "Salary advance"
    amount: str  # e.g. "LKR 2,000.00"


class CardLabels(BaseModel):
    title: str
    employee_name: str
    employee_id: str
    section: str
    pay_period: str
    first_day: str
    last_day: str
    worked_days: str
    earnings: str
    deductions: str
    amount: str
    total_earnings: str
    total_deductions: str
    net: str


class CardEmployee(BaseModel):
    name: str
    employee_id: str
    section: str


class PayslipCard(BaseModel):
    """Everything is text, ready to show. Never log it: it has a name and pay amounts."""

    month: str  # "2026-11": for the PDF file name
    language: Language
    month_name: str  # e.g. "November 2026"
    company: str
    address: str
    employee: CardEmployee
    first_day: str  # e.g. "1 November 2026"
    last_day: str
    worked_days: str
    labels: CardLabels
    earnings: list[CardLine]
    deductions: list[CardLine]
    total_earnings: str  # the gross pay
    total_deductions: str
    net: str


def build_card(payslip: PayslipDetails, language: Language) -> PayslipCard:
    """The card for one payslip from `get_payslip`, in the worker's language."""
    column = _COLUMNS.index(language)
    labels = CardLabels(**{key: names[column] for key, names in _LABELS.items()})

    def lines(line_type: str) -> list[CardLine]:
        return [
            CardLine(name=code_name(line.code, language), amount=lkr(line.amount))
            for line in payslip.lines
            if line.line_type == line_type
        ]

    who = payslip.employee
    return PayslipCard(
        month=f"{payslip.month:%Y-%m}",
        language=language,
        month_name=month(payslip.month, language),
        company=who.company,
        address=ADDRESS,
        employee=CardEmployee(name=who.name, employee_id=who.employee_id, section=who.section),
        first_day=day(payslip.first_day, language),
        last_day=day(payslip.last_day, language),
        worked_days=str(payslip.worked_days),
        labels=labels,
        earnings=lines("earning"),
        deductions=lines("deduction"),
        total_earnings=lkr(payslip.gross),
        total_deductions=lkr(payslip.total_deductions),
        net=lkr(payslip.net),
    )

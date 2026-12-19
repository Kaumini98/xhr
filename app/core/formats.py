"""How amounts, days, months and codes are shown to the worker, in each language (T2.9).

    lkr(Decimal("43042.42"))             -> "LKR 43,042.42"
    day(date(2026, 12, 18), "tamil")     -> "18 டிசம்பர் 2026"
    month(date(2026, 11, 1), "sinhala")  -> "2026 නොවැම්බර්"
    code_name("advance", "english")      -> "Salary advance"

Used for the tool results that the model sees, the safe reply, the payslip card and the PDF.
The names do not come from the computer's locale settings, so they are the same everywhere.
When you change a name, change all four, and let someone who reads the language check it.
"""

from datetime import date
from decimal import Decimal

from app.core.language import Language

_ENGLISH_MONTHS = (
    "January February March April May June July August September October November December"
).split()
_MONTHS: dict[Language, tuple[str, ...]] = {
    "english": tuple(_ENGLISH_MONTHS),
    "singlish": tuple(_ENGLISH_MONTHS),  # people type the English names in Singlish
    "sinhala": (
        "ජනවාරි",
        "පෙබරවාරි",
        "මාර්තු",
        "අප්‍රේල්",
        "මැයි",
        "ජූනි",
        "ජූලි",
        "අගෝස්තු",
        "සැප්තැම්බර්",
        "ඔක්තෝබර්",
        "නොවැම්බර්",
        "දෙසැම්බර්",
    ),
    "tamil": (
        "ஜனவரி",
        "பிப்ரவரி",
        "மார்ச்",
        "ஏப்ரல்",
        "மே",
        "ஜூன்",
        "ஜூலை",
        "ஆகஸ்ட்",
        "செப்டம்பர்",
        "அக்டோபர்",
        "நவம்பர்",
        "டிசம்பர்",
    ),
}

# Code from the HR data -> its name in English, Sinhala, Tamil and Singlish.
_CODES: dict[str, tuple[str, str, str, str]] = {
    "basic": ("Basic pay", "මූලික වැටුප", "அடிப்படைச் சம்பளம்", "Mulika padiya"),
    "overtime": ("Overtime (OT)", "අතිකාල (OT)", "மேலதிக நேரம் (OT)", "OT"),
    "epf_employee": ("EPF (your share)", "EPF (ඔබේ කොටස)", "EPF (உங்கள் பங்கு)", "EPF (oyage kotasa)"),
    "advance": ("Salary advance", "වැටුප් අත්තිකාරම", "சம்பள முன்பணம்", "Salary advance eka"),
    "meals": ("Meals", "ආහාර", "உணவு", "Kema"),
    "welfare": ("Welfare", "සුභසාධන", "நலன்புரி", "Welfare"),
    "annual": ("Annual leave", "වාර්ෂික නිවාඩු", "வருடாந்த விடுப்பு", "Annual niwadu"),
    "casual": ("Casual leave", "අනියම් නිවාඩු", "தற்செயல் விடுப்பு", "Casual niwadu"),
    "sick": ("Sick leave", "අසනීප නිවාඩු", "மருத்துவ விடுப்பு", "Asanipa niwadu"),
    "present": ("Present", "පැමිණියා", "வருகை", "Awa"),
    "absent": ("Absent", "නොපැමිණියා", "வரவில்லை", "Awe naha"),
    "leave": ("On leave", "නිවාඩු", "விடுப்பு", "Niwadu"),
}
# The order of the names above. Not LANGUAGES, which starts with Sinhala.
_COLUMNS: tuple[Language, ...] = ("english", "sinhala", "tamil", "singlish")

CENT = Decimal("0.01")


def lkr(amount: Decimal) -> str:
    """An amount in rupees with thousands commas and 2 decimals: "LKR 43,042.42".

    Raises ValueError for more than 2 decimals: an amount of pay is never rounded here.
    """
    if amount != amount.quantize(CENT):
        raise ValueError("An amount in LKR has at most 2 decimals")
    return f"LKR {amount:,.2f}"


def day(value: date, language: Language) -> str:
    """One day, e.g. "18 December 2026", or the year first in Sinhala and Singlish."""
    name = _MONTHS[language][value.month - 1]
    if language in ("sinhala", "singlish"):
        return f"{value.year} {name} {value.day}"
    return f"{value.day} {name} {value.year}"


def month(value: date, language: Language) -> str:
    """The month of `value`, e.g. "November 2026", or "2026 November" in Sinhala and Singlish."""
    name = _MONTHS[language][value.month - 1]
    return f"{value.year} {name}" if language in ("sinhala", "singlish") else f"{name} {value.year}"


def code_name(code: str, language: Language) -> str:
    """The name of a code such as "advance" or "annual". An unknown code: the code, readable."""
    names = _CODES.get(code)
    return names[_COLUMNS.index(language)] if names else code.replace("_", " ")


def fact(key: str, value: str, language: Language) -> str:
    """A fact of a tool error (T2.7c), shown: "day" is "2026-12-20", a month is "2026-11"."""
    if key == "day":
        return day(date.fromisoformat(value), language)
    return month(date.fromisoformat(f"{value}-01"), language)

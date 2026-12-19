"""XHR's fixed replies, in the four languages (T1.5). They do not come from the model.

When you change one, change all four, and let someone who reads the language check it.
Keep HELP true: list only what XHR can do today.
"""

from app.core.language import Language

Texts = dict[Language, str]

# How the language is named to the worker, and to the model in the system prompt.
NAMES: Texts = {"sinhala": "සිංහල", "tamil": "தமிழ்", "english": "English", "singlish": "Singlish"}

RESET: Texts = {
    "english": "Done. I have forgotten our conversation.",
    "sinhala": "හරි. අපේ සංවාදය මම අමතක කළා.",
    "tamil": "சரி. நமது உரையாடலை மறந்துவிட்டேன்.",
    "singlish": "Hari. Ape katha baha mama amathaka kala.",
}

HELP: Texts = {
    "english": (
        "I am XHR, your HR assistant. I can check your own payslip, deductions, OT, leave, "
        "attendance, shifts and EPF/ETF balance, and I remember the last part of our conversation "
        'for a short time. Type "reset" to make me forget our conversation, "language" to choose '
        'a language, or "help" to see this message.'
    ),
    "sinhala": (
        "මම XHR, ඔබේ HR සහායකයා. ඔබේම පඩි පත්‍රය, අඩු කිරීම්, OT, නිවාඩු, පැමිණීම, ෂිෆ්ට් සහ "
        "EPF/ETF ශේෂය මට බලන්න පුළුවන්. අපේ සංවාදයේ අවසාන කොටස මට ටික වේලාවක් මතකයි. සංවාදය "
        'අමතක කරවන්න "reset", භාෂාව තෝරන්න "language", මේ පණිවිඩය බලන්න "help" කියලා ටයිප් '
        "කරන්න."
    ),
    "tamil": (
        "நான் XHR, உங்கள் HR உதவியாளர். உங்கள் சொந்த சம்பளச் சீட்டு, கழிவுகள், OT, விடுப்பு, "
        "வருகை, ஷிஃப்ட் மற்றும் EPF/ETF இருப்பை என்னால் பார்க்க முடியும். நமது உரையாடலின் "
        "கடைசிப் பகுதியைச் சிறிது நேரம் நினைவில் வைத்திருப்பேன். உரையாடலை மறக்கச் செய்ய "
        '"reset", மொழியைத் தேர்வு செய்ய "language", இந்தச் செய்தியைப் பார்க்க "help" என்று '
        "தட்டச்சு செய்யவும்."
    ),
    "singlish": (
        "Mama XHR, oyage HR sahayakaya. Oyage payslip eka, adu kirim, OT, niwadu, attendance, "
        "shift saha EPF/ETF balance eka mata balanna puluwan. Ape katha bahe anthima kotasa mata "
        'tika welawak mathakai. Katha baha amathaka karanna "reset", bhashawa thoranna '
        '"language", me message eka balanna "help" kiyala type karanna.'
    ),
}

NO_ANSWER: Texts = {
    "english": "Sorry, I cannot answer right now. Please try again in a moment.",
    "sinhala": "සමාවෙන්න, මට දැන් පිළිතුරු දෙන්න බැහැ. ටික වේලාවකින් නැවත උත්සාහ කරන්න.",
    "tamil": "மன்னிக்கவும், என்னால் இப்போது பதிலளிக்க முடியவில்லை. சிறிது நேரத்தில் மீண்டும் முயற்சிக்கவும்.",
    "singlish": "Samawenna, mata dan uththara denna baha. Tika welawakin ayeth try karanna.",
}

# The model still wanted tools after 5 steps (T2.7).
TOO_MANY_STEPS: Texts = {
    "english": "Sorry, I could not find the answer this time. Please ask in a shorter way, or "
    "ask the HR office.",
    "sinhala": "සමාවෙන්න, මේ වතාවේ මට පිළිතුර සොයාගන්න බැරි වුණා. කෙටියෙන් අහන්න, නැත්නම් HR කාර්යාලයෙන් අහන්න.",
    "tamil": "மன்னிக்கவும், இந்த முறை பதிலைக் கண்டுபிடிக்க முடியவில்லை. சுருக்கமாகக் கேளுங்கள், "
    "அல்லது HR அலுவலகத்தில் கேளுங்கள்.",
    "singlish": "Samawenna, me parata mata uththaraya hoyaganna bari una. Keteen ahanna, "
    "nathnam HR office eken ahanna.",
}

# The safe reply (T2.7b): the model's reply had a number not in the tool data, or the wrong
# language. SAFE_OPENING comes before the facts from the tools; SAFE_NO_RECORD if there are none.
SAFE_OPENING: Texts = {
    "english": "Here is exactly what your records show:",
    "sinhala": "ඔබේ වාර්තාවල හරියටම තියෙන්නේ මෙයයි:",
    "tamil": "உங்கள் பதிவுகளில் சரியாக உள்ளவை இவை:",
    "singlish": "Oyage records wala hariyatama thiyenne meka:",
}

SAFE_NO_RECORD: Texts = {
    "english": "I could not find this record. Please ask the HR office.",
    "sinhala": "මට මේ වාර්තාව සොයාගන්න බැරි වුණා. කරුණාකර HR කාර්යාලයෙන් අහන්න.",
    "tamil": "இந்தப் பதிவைக் கண்டுபிடிக்க முடியவில்லை. தயவுசெய்து HR அலுவலகத்தில் கேளுங்கள்.",
    "singlish": "Mata me record eka hoyaganna bari una. HR office eken ahanna.",
}

# T2.7c: the safe reply for a day without attendance ({day}) and for this month's payslip before it
# is published ({month}, {offer_month}). Dates stay as 2026-12-20 until T2.9.
NO_RECORD_DAY: Texts = {
    "english": "There is no attendance record for {day}. This is normal for a weekend or a day "
    "off. If you think it is wrong, please ask the HR office.",
    "sinhala": "{day} දිනට පැමිණීමේ වාර්තාවක් නැහැ. සති අන්තයක හෝ නිවාඩු දිනයක මෙය සාමාන්‍යයි. "
    "මෙය වැරදි යැයි ඔබ සිතනවා නම්, කරුණාකර HR කාර්යාලයෙන් අහන්න.",
    "tamil": "{day} அன்று வருகைப் பதிவு இல்லை. வார இறுதி அல்லது விடுமுறை நாளில் இது வழக்கமானது. "
    "இது தவறு என்று நினைத்தால், தயவுசெய்து HR அலுவலகத்தில் கேளுங்கள்.",
    "singlish": "{day} dawasata attendance record ekak naha. Weekend ekaka nathnam niwadu "
    "dawasaka eka sadharanai. Meka waradi kiyala hithenawa nam, HR office eken ahanna.",
}

PAYSLIP_NOT_READY: Texts = {
    "english": "Your payslip for {month} is not ready yet. Would you like to see your payslip "
    "for {offer_month}?",
    "sinhala": "{month} මාසයේ ඔබේ පඩි පත්‍රය තවම සූදානම් නැහැ. {offer_month} මාසයේ පඩි පත්‍රය බලන්න ඕනෑද?",
    "tamil": "{month} மாதத்திற்கான உங்கள் சம்பளச் சீட்டு இன்னும் தயாராகவில்லை. {offer_month} "
    "மாதத்திற்கான சம்பளச் சீட்டைப் பார்க்க விரும்புகிறீர்களா?",
    "singlish": "Oyage {month} payslip eka thawama ready naha. {offer_month} payslip eka balanna "
    "onada?",
}

LANGUAGE_SET: Texts = {
    "english": "Done. I will always reply in English.",
    "sinhala": "හරි. මම හැමවිටම සිංහලෙන් පිළිතුරු දෙන්නම්.",
    "tamil": "சரி. நான் எப்போதும் தமிழில் பதிலளிப்பேன்.",
    "singlish": "Hari. Mama hamawitama Singlish walin uththara dennam.",
}

LANGUAGE_AUTO: Texts = {
    "english": "Done. I will reply in the language of each message.",
    "sinhala": "හරි. ඔබ ලියන භාෂාවෙන්ම මම පිළිතුරු දෙන්නම්.",
    "tamil": "சரி. நீங்கள் எழுதும் மொழியிலேயே பதிலளிப்பேன்.",
    "singlish": "Hari. Oya liyana bhashawenma mama uththara dennam.",
}

# {current} is the worker's choice; {options} is OPTIONS below.
LANGUAGE_MENU: Texts = {
    "english": "Your language now: {current}. To change it, type one of these: {options}.",
    "sinhala": "ඔබේ භාෂාව දැන්: {current}. වෙනස් කරන්න මෙයින් එකක් ටයිප් කරන්න: {options}.",
    "tamil": "உங்கள் மொழி இப்போது: {current}. மாற்ற, இவற்றில் ஒன்றைத் தட்டச்சு செய்யவும்: {options}.",
    "singlish": "Oyage bhashawa dan: {current}. Wenas karanna meyin ekak type karanna: {options}.",
}
OPTIONS = (
    '"language sinhala" (සිංහල), "language tamil" (தமிழ்), "language english", '
    '"language singlish", "language auto"'
)

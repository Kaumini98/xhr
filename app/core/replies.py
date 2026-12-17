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
        "I am XHR, your HR assistant. You can chat with me, and I remember the last part of our "
        "conversation for a short time. I cannot check your pay, leave or other HR records yet. "
        'Type "reset" to make me forget our conversation, "language" to choose a language, or '
        '"help" to see this message.'
    ),
    "sinhala": (
        "මම XHR, ඔබේ HR සහායකයා. ඔබට මා සමඟ කතා කළ හැකියි. අපේ සංවාදයේ අවසාන කොටස මට ටික "
        "වේලාවක් මතකයි. ඔබේ පඩිය, නිවාඩු හෝ වෙනත් HR වාර්තා බලන්න මට තවම බැහැ. සංවාදය අමතක "
        'කරවන්න "reset", භාෂාව තෝරන්න "language", මේ පණිවිඩය බලන්න "help" කියලා ටයිප් කරන්න.'
    ),
    "tamil": (
        "நான் XHR, உங்கள் HR உதவியாளர். நீங்கள் என்னுடன் உரையாடலாம். நமது உரையாடலின் கடைசிப் "
        "பகுதியைச் சிறிது நேரம் நினைவில் வைத்திருப்பேன். உங்கள் சம்பளம், விடுப்பு அல்லது மற்ற HR "
        'பதிவுகளை என்னால் இன்னும் பார்க்க முடியாது. உரையாடலை மறக்கச் செய்ய "reset", மொழியைத் '
        'தேர்வு செய்ய "language", இந்தச் செய்தியைப் பார்க்க "help" என்று தட்டச்சு செய்யவும்.'
    ),
    "singlish": (
        "Mama XHR, oyage HR sahayakaya. Oyata mama ekka katha karanna puluwan. Ape katha bahe "
        "anthima kotasa mata tika welawak mathakai. Oyage padiya, niwadu ho wenath HR records "
        'balanna mata thawama baha. Katha baha amathaka karanna "reset", bhashawa thoranna '
        '"language", me message eka balanna "help" kiyala type karanna.'
    ),
}

NO_ANSWER: Texts = {
    "english": "Sorry, I cannot answer right now. Please try again in a moment.",
    "sinhala": "සමාවෙන්න, මට දැන් පිළිතුරු දෙන්න බැහැ. ටික වේලාවකින් නැවත උත්සාහ කරන්න.",
    "tamil": "மன்னிக்கவும், என்னால் இப்போது பதிலளிக்க முடியவில்லை. சிறிது நேரத்தில் மீண்டும் முயற்சிக்கவும்.",
    "singlish": "Samawenna, mata dan uththara denna baha. Tika welawakin ayeth try karanna.",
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

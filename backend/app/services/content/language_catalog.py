from __future__ import annotations

from typing import Dict, List, TypedDict


class LanguageSpec(TypedDict):
    code: str
    name: str
    native_name: str
    bcp47: str
    script: str
    unicode_range: tuple[int, int] | None
    category: str  # primary | secondary | regional
    greeting: str
    praise: str
    try_again: str
    demo_default: bool


LANGUAGE_CATALOG: List[LanguageSpec] = [
    {
        "code": "en-IN",
        "name": "Indian English",
        "native_name": "English (India)",
        "bcp47": "en-IN",
        "script": "Latin",
        "unicode_range": None,
        "category": "primary",
        "greeting": "Hello friend! Ready to learn and explore together?",
        "praise": "Well done! You are doing a wonderful job!",
        "try_again": "Good try! Let us think together and try once more.",
        "demo_default": False,
    },
    {
        "code": "hi",
        "name": "Hindi",
        "native_name": "हिन्दी",
        "bcp47": "hi-IN",
        "script": "Devanagari",
        "unicode_range": (0x0900, 0x097F),
        "category": "secondary",
        "greeting": "नमस्ते दोस्त! क्या हम आज साथ में कुछ नया सीखें?",
        "praise": "शाबाश! आपने बहुत अच्छा प्रयास किया!",
        "try_again": "बहुत अच्छी कोशिश! चलो एक छोटे से हिंट के साथ फिर से सोचते हैं।",
        "demo_default": False,
    },
    {
        "code": "pa",
        "name": "Punjabi",
        "native_name": "ਪੰਜਾਬੀ",
        "bcp47": "pa-IN",
        "script": "Gurmukhi",
        "unicode_range": (0x0A00, 0x0A7F),
        "category": "regional",
        "greeting": "ਸਤ ਸ੍ਰੀ ਅਕਾਲ ਦੋਸਤ! ਆਓ ਅੱਜ ਕੁਝ ਨਵਾਂ ਸਿੱਖੀਏ।",
        "praise": "ਸ਼ਾਬਾਸ਼! ਤੁਸੀਂ ਬਹੁਤ ਵਧੀਆ ਕੀਤਾ!",
        "try_again": "ਵਧੀਆ ਕੋਸ਼ਿਸ਼! ਆਓ ਇਕੱਠੇ ਦੁਬਾਰਾ ਸੋਚੀਏ।",
        "demo_default": True,
    },
    {
        "code": "ta",
        "name": "Tamil",
        "native_name": "தமிழ்",
        "bcp47": "ta-IN",
        "script": "Tamil",
        "unicode_range": (0x0B80, 0x0BFF),
        "category": "regional",
        "greeting": "வணக்கம் நண்பா! இன்று புதிதாக கற்றுக்கொள்ளலாமா?",
        "praise": "அருமை! நீ மிகச் சிறப்பாகச் செய்தாய்!",
        "try_again": "நல்ல முயற்சி! ஒரு சிறிய குறிப்புடன் மீண்டும் யோசிப்போம்.",
        "demo_default": False,
    },
    {
        "code": "te",
        "name": "Telugu",
        "native_name": "తెలుగు",
        "bcp47": "te-IN",
        "script": "Telugu",
        "unicode_range": (0x0C00, 0x0C7F),
        "category": "regional",
        "greeting": "నమస్కారం మిత్రమా! ఈరోజు కొత్త విషయాలు నేర్చుకుందామా?",
        "praise": "శభాష్! నువ్వు చాలా బాగా చేశావు!",
        "try_again": "మంచి ప్రయత్నం! కలిసి మళ్లీ ఆలోచిద్దాం.",
        "demo_default": False,
    },
    {
        "code": "mr",
        "name": "Marathi",
        "native_name": "मराठी",
        "bcp47": "mr-IN",
        "script": "Devanagari",
        "unicode_range": (0x0900, 0x097F),
        "category": "regional",
        "greeting": "नमस्कार मित्रा! आज आपण काहीतरी नवीन शिकूया का?",
        "praise": "शाब्बास! तू खूप छान केलेस!",
        "try_again": "छान प्रयत्न! चला पुन्हा एकदा विचार करूया.",
        "demo_default": False,
    },
    {
        "code": "bn",
        "name": "Bengali",
        "native_name": "বাংলা",
        "bcp47": "bn-IN",
        "script": "Bengali",
        "unicode_range": (0x0980, 0x09FF),
        "category": "regional",
        "greeting": "নমস্কার বন্ধু! আজ কি নতুন কিছু শিখবে?",
        "praise": "সাবাশ! তুমি দারুণ করেছো!",
        "try_again": "ভালো চেষ্টা! এসো আরেকবার ভাবি।",
        "demo_default": False,
    },
    {
        "code": "gu",
        "name": "Gujarati",
        "native_name": "ગુજરાતી",
        "bcp47": "gu-IN",
        "script": "Gujarati",
        "unicode_range": (0x0A80, 0x0AFF),
        "category": "regional",
        "greeting": "નમસ્તે મિત્ર! ચાલો આજે કંઈક નવું શીખીએ!",
        "praise": "શાબાશ! તેં ખૂબ સરસ કર્યું!",
        "try_again": "સરસ પ્રયાસ! ચાલો ફરીથી વિચારીએ.",
        "demo_default": False,
    },
    {
        "code": "kn",
        "name": "Kannada",
        "native_name": "ಕನ್ನಡ",
        "bcp47": "kn-IN",
        "script": "Kannada",
        "unicode_range": (0x0C80, 0x0CFF),
        "category": "regional",
        "greeting": "ನಮಸ್ಕಾರ ಗೆಳೆಯ! ಇಂದು ಹೊಸದನ್ನು ಕಲಿಯೋಣವೇ?",
        "praise": "ಶಹಬ್ಬಾಸ್! ನೀನು ತುಂಬಾ ಚೆನ್ನಾಗಿ ಮಾಡಿದೆ!",
        "try_again": "ಒಳ್ಳೆಯ ಪ್ರಯತ್ನ! ಮತ್ತೆ ಒಟ್ಟಿಗೆ ಯೋಚಿಸೋಣ.",
        "demo_default": False,
    },
    {
        "code": "ml",
        "name": "Malayalam",
        "native_name": "മലയാളം",
        "bcp47": "ml-IN",
        "script": "Malayalam",
        "unicode_range": (0x0D00, 0x0D7F),
        "category": "regional",
        "greeting": "നമസ്കാരം കൂട്ടുകാരാ! ഇന്ന് പുതിയ കാര്യങ്ങൾ പഠിക്കാം!",
        "praise": "മിടുക്കൻ! നീ വളരെ നന്നായി ചെയ്തു!",
        "try_again": "നല്ല ശ്രമം! നമുക്ക് ഒരുമിച്ച് വീണ്ടും ചിന്തിക്കാം.",
        "demo_default": False,
    },
    {
        "code": "ur",
        "name": "Urdu",
        "native_name": "اردو",
        "bcp47": "ur-IN",
        "script": "Arabic",
        "unicode_range": (0x0600, 0x06FF),
        "category": "regional",
        "greeting": "السلام علیکم دوست! آئیے آج کچھ نیا سیکھتے ہیں۔",
        "praise": "شاباش! آپ نے بہت اچھا کیا!",
        "try_again": "اچھی کوشش! آئیے مل کر دوبارہ سوچتے ہیں۔",
        "demo_default": False,
    },
    {
        "code": "or",
        "name": "Odia",
        "native_name": "ଓଡ଼ିଆ",
        "bcp47": "or-IN",
        "script": "Odia",
        "unicode_range": (0x0B00, 0x0B7F),
        "category": "regional",
        "greeting": "ନମସ୍କାର ବନ୍ଧୁ! ଆସ ଆଜି କିଛି ନୂଆ ଶିଖିବା!",
        "praise": "ଶାବାସ! ତୁମେ ବହୁତ ଭଲ କଲ!",
        "try_again": "ଭଲ ଚେଷ୍ଟା! ଆସ ଆଉ ଥରେ ଭାବିବା।",
        "demo_default": False,
    },
]

LANGUAGE_BY_CODE: Dict[str, LanguageSpec] = {lang["code"]: lang for lang in LANGUAGE_CATALOG}


def get_language_spec(code: str) -> LanguageSpec:
    return LANGUAGE_BY_CODE.get(code, LANGUAGE_BY_CODE["en-IN"])


def get_regional_languages() -> List[LanguageSpec]:
    return [lang for lang in LANGUAGE_CATALOG if lang["category"] == "regional"]

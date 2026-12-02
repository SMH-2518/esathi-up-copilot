"""Complete Vernacular Language Registry for Pan-India (22 Scheduled + English) & UP Dialects (Bhojpuri, Awadhi)."""

from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass(frozen=True)
class LanguageInfo:
    code: str  # ISO-639 / Bhashini code
    name_en: str  # English name
    native_name: str  # Native script name
    edge_tts_voice: Optional[str] = None  # Microsoft Edge Neural Voice fallback
    is_rtl: bool = False  # Right-to-Left writing direction (e.g., Urdu)
    region_label: str = "National"  # Regional or national classification


# Registry of English + all 22 Eighth Schedule Indian Languages + UP Dialects (Bhojpuri, Awadhi)
LANGUAGES_REGISTRY: Dict[str, LanguageInfo] = {
    # Primary UP Official Languages & Dialects
    "hi": LanguageInfo(
        code="hi",
        name_en="Hindi",
        native_name="हिन्दी",
        edge_tts_voice="hi-IN-SwaraNeural",
        region_label="Official UP & National",
    ),
    "bho": LanguageInfo(
        code="bho",
        name_en="Bhojpuri",
        native_name="भोजपुरी",
        edge_tts_voice="hi-IN-MadhurNeural",  # Shared Devanagari phonetics fallback
        region_label="Eastern UP / Purvanchal",
    ),
    "awa": LanguageInfo(
        code="awa",
        name_en="Awadhi",
        native_name="अवधी",
        edge_tts_voice="hi-IN-SwaraNeural",  # Shared Devanagari phonetics fallback
        region_label="Central UP / Awadh",
    ),
    "ur": LanguageInfo(
        code="ur",
        name_en="Urdu",
        native_name="اردو",
        edge_tts_voice="ur-IN-GulNeural",
        is_rtl=True,
        region_label="Second Official UP",
    ),
    "en": LanguageInfo(
        code="en",
        name_en="English",
        native_name="English",
        edge_tts_voice="en-IN-NeerjaNeural",
        region_label="Official / Technical",
    ),
    # Pan-India Eighth Schedule Languages
    "as": LanguageInfo(
        code="as",
        name_en="Assamese",
        native_name="অসমীয়া",
        edge_tts_voice="as-IN-YashashreeNeural",
    ),
    "bn": LanguageInfo(
        code="bn",
        name_en="Bengali",
        native_name="বাংলা",
        edge_tts_voice="bn-IN-TanishaaNeural",
    ),
    "brx": LanguageInfo(
        code="brx",
        name_en="Bodo",
        native_name="बड़ो",
        edge_tts_voice=None,
    ),
    "doi": LanguageInfo(
        code="doi",
        name_en="Dogri",
        native_name="डोगरी",
        edge_tts_voice=None,
    ),
    "gu": LanguageInfo(
        code="gu",
        name_en="Gujarati",
        native_name="ગુજરાતી",
        edge_tts_voice="gu-IN-DhwaniNeural",
    ),
    "kn": LanguageInfo(
        code="kn",
        name_en="Kannada",
        native_name="ಕನ್ನಡ",
        edge_tts_voice="kn-IN-SapnaNeural",
    ),
    "ks": LanguageInfo(
        code="ks",
        name_en="Kashmiri",
        native_name="کٲشُر",
        edge_tts_voice=None,
        is_rtl=True,
    ),
    "gom": LanguageInfo(
        code="gom",
        name_en="Konkani",
        native_name="कोंकणी",
        edge_tts_voice=None,
    ),
    "mai": LanguageInfo(
        code="mai",
        name_en="Maithili",
        native_name="मैथिली",
        edge_tts_voice=None,
    ),
    "ml": LanguageInfo(
        code="ml",
        name_en="Malayalam",
        native_name="മലയാളം",
        edge_tts_voice="ml-IN-SobhanaNeural",
    ),
    "mni": LanguageInfo(
        code="mni",
        name_en="Manipuri / Meitei",
        native_name="মৈতৈলোন্",
        edge_tts_voice=None,
    ),
    "mr": LanguageInfo(
        code="mr",
        name_en="Marathi",
        native_name="मराठी",
        edge_tts_voice="mr-IN-AarohiNeural",
    ),
    "ne": LanguageInfo(
        code="ne",
        name_en="Nepali",
        native_name="नेपाली",
        edge_tts_voice="ne-NP-HemkalaNeural",
    ),
    "or": LanguageInfo(
        code="or",
        name_en="Odia",
        native_name="ଓଡ଼ିଆ",
        edge_tts_voice="or-IN-SubhasiniNeural",
    ),
    "pa": LanguageInfo(
        code="pa",
        name_en="Punjabi",
        native_name="ਪੰਜਾਬੀ",
        edge_tts_voice="pa-IN-OjasNeural",
    ),
    "sa": LanguageInfo(
        code="sa",
        name_en="Sanskrit",
        native_name="संस्कृतम्",
        edge_tts_voice=None,
    ),
    "sat": LanguageInfo(
        code="sat",
        name_en="Santali",
        native_name="ᱥᱟᱱᱛᱟᱲᱤ",
        edge_tts_voice=None,
    ),
    "sd": LanguageInfo(
        code="sd",
        name_en="Sindhi",
        native_name="سنڌي",
        edge_tts_voice=None,
        is_rtl=True,
    ),
    "ta": LanguageInfo(
        code="ta",
        name_en="Tamil",
        native_name="தமிழ்",
        edge_tts_voice="ta-IN-PallaviNeural",
    ),
    "te": LanguageInfo(
        code="te",
        name_en="Telugu",
        native_name="తెలుగు",
        edge_tts_voice="te-IN-ShrutiNeural",
    ),
}

DEFAULT_LANGUAGE_CODE = "hi"


def get_dropdown_label(code: str) -> str:
    """Format dropdown label like 'हिन्दी — Hindi (hi)'."""
    info = LANGUAGES_REGISTRY.get(code)
    if not info:
        return code
    return f"{info.native_name} — {info.name_en} ({info.code})"


def get_dropdown_options() -> List[str]:
    """Get sorted list of dropdown options with UP vernacular languages first."""
    primary_codes = ["hi", "bho", "awa", "ur", "en"]
    other_codes = sorted(
        [c for c in LANGUAGES_REGISTRY if c not in primary_codes],
        key=lambda c: LANGUAGES_REGISTRY[c].name_en,
    )
    all_codes = primary_codes + other_codes
    return [get_dropdown_label(c) for c in all_codes]


def get_code_from_dropdown(label: str) -> str:
    """Extract ISO language code from dropdown label."""
    if "(" in label and label.endswith(")"):
        return label.rsplit("(", 1)[-1].rstrip(")").strip()
    return label.strip()


def get_label_from_code(code: str) -> str:
    """Get the full dropdown label from a language code."""
    return get_dropdown_label(code)


def is_rtl_language(code: str) -> bool:
    """Check if the language uses Right-to-Left writing direction."""
    info = LANGUAGES_REGISTRY.get(code)
    return info.is_rtl if info else False

"""Text-first civic turns. Household facts and scheme tracks come from the audit."""
from datetime import date
import re
import json
from pathlib import Path
from typing import Literal

from fastapi import HTTPException
from pydantic import AliasChoices, BaseModel, Field

from src.family_id import get_family_record, proactive_family_audit
from src.guided_copilot import _evaluate, _records
from src.rule_engine import load_schemes_config
from src.sandbox_auth import grant_for
from src.vernacular_client import policy_subject

LANGS = ("en", "hi", "bho", "awa", "ur")
NEXT_STEP = re.compile(
    r"(?:please\s+)?(?:continue|proceed|apply now|next(?: step)?|what(?:'s| is) next|"
    r"(?:(?:i (?:want|need|would like) to|i(?:'m| am) ready to|(?:where|how) (?:do|can) i|can i|let me|please) )?"
    r"(?:upload|attach)(?: (?:my |the |missing |required |supporting )*(?:documents?|papers?|files?))?|"
    r"(?:generate|prepare|create) (?:my |the |an? )?(?:application )?pack|"
    r"आगे बढ़ें|आगे बढ़ीं|आगे बढ़ौ|अगला कदम|(?:कागज|कागज़|दस्तावेज़?) अपलोड (?:करें|करना है|करीं|करौ)|"
    r"اگلا قدم|آگے بڑھیں|دستاویزات اپ لوڈ کریں)"
)
URDU = json.loads((Path(__file__).resolve().parents[1]/"data/copilot_urdu_labels.json").read_text("utf8"))

# Relationships in the registry are relative to the household head. Match whole
# terms, longest first, so a granddaughter or a son-in-law is never counted as a child.
KIN = {
    "son": ("son", "sons", "beta", "bete", "betwa", "बेटा", "बेटे", "बेटवा", "पुत्र", "लड़का", "بیٹا", "بیٹے"),
    "daughter": ("daughter", "daughters", "beti", "bitiya", "बेटी", "बिटिया", "पुत्री", "लड़की", "بیٹی", "بیٹیاں"),
    "mother": ("mother", "mom", "mum", "maa", "mummy", "माँ", "मां", "माता", "अम्मा", "والدہ", "ماں"),
    "father": ("father", "dad", "papa", "pita", "पिता", "पापा", "बाबूजी", "والد", "ابا"),
    "wife": ("wife", "patni", "पत्नी", "बीवी", "بیوی", "اہلیہ"),
    "husband": ("husband", "pati", "पति", "شوہر"),
    "grandson": ("grandson", "grandsons", "pota", "पोता", "पोते", "پوتا"),
    "granddaughter": ("granddaughter", "granddaughters", "poti", "पोती", "پوتی"),
    "daughter-in-law": ("daughter-in-law", "daughter in law", "bahu", "बहू", "بہو"),
    "son-in-law": ("son-in-law", "son in law", "दामाद", "داماد"),
    "mother-in-law": ("mother-in-law", "mother in law", "सास", "ساس"),
    "father-in-law": ("father-in-law", "father in law", "ससुर", "سسر"),
    "brother": ("brother", "bhai", "भाई", "بھائی"),
    "sister": ("sister", "behen", "बहन", "بہن"),
}
KIN_ALIAS = {word: relation for relation, words in KIN.items() for word in words}
KIN_PATTERN = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(k) for k in sorted(KIN_ALIAS, key=len, reverse=True)) + r")(?!\w)", re.I)
KIN_NAMES = {
    "son": ("a son","बेटा","बेटा","बेटा","بیٹا"), "daughter": ("a daughter","बेटी","बेटी","बिटिया","بیٹی"),
    "mother": ("a mother","माँ","माई","माँ","والدہ"), "father": ("a father","पिता","बाबूजी","पिता","والد"),
    "wife": ("a wife","पत्नी","पत्नी","पत्नी","اہلیہ"), "husband": ("a husband","पति","पति","पति","شوہر"),
    "grandson": ("a grandson","पोता","पोता","पोता","پوتا"), "granddaughter": ("a granddaughter","पोती","पोती","पोती","پوتی"),
    "daughter-in-law": ("a daughter-in-law","बहू","बहू","बहू","بہو"), "son-in-law": ("a son-in-law","दामाद","दामाद","दामाद","داماد"),
    "mother-in-law": ("a mother-in-law","सास","सास","सास","ساس"), "father-in-law": ("a father-in-law","ससुर","ससुर","ससुर","سسر"),
    "brother": ("a brother","भाई","भाई","भाई","بھائی"), "sister": ("a sister","बहन","बहिन","बहिन","بہن"),
}


def localized_reason(reason, lang):
    detail = reason.split(": ", 1)[-1]
    if lang == "en":
        return detail
    # Preserve measured numbers and operators from the actual decision.
    terms = [
        ("Rs.", "₹", "₹"), ("Rural", "ग्रामीण", "دیہی"), ("Urban", "शहरी", "شہری"),
        ("cutoff", "न्यूनतम सीमा", "کم از کم حد"), ("cap", "सीमा", "حد"),
        ("bride age", "वधू आयु", "دلہن کی عمر"), ("minimum", "न्यूनतम", "کم از کم"),
        ("outside", "सीमा से बाहर", "حد سے باہر"), ("range", "", ""), ("bracket", "", ""),
        ("toolkit taken", "टूलकिट मिली", "ٹول کٹ ملی"), ("months ago", "माह पहले", "ماہ پہلے"),
        ("mo cooldown", "माह का अंतर", "ماہ کا وقفہ"), ("age", "आयु", "عمر"),
        ("days", "दिन", "دن"), ("-day hard", " दिन की अंतिम", " دن کی آخری"),
        ("children exceeds 2-child norm", "बच्चे, अधिकतम 2", "بچے، حد 2"),
        ("already receiving another govt pension", "पहले से अन्य सरकारी पेंशन", "پہلے سے دوسری سرکاری پنشن"),
        ("receiving another govt pension", "अन्य सरकारी पेंशन मिल रही है", "دوسری سرکاری پنشن جاری ہے"),
        ("not in 25 notified trades", "25 अधिसूचित व्यवसायों में नहीं", "25 منظور شدہ پیشوں میں شامل نہیں"),
        ("income taxpayer or govt pensioner", "आयकरदाता या सरकारी पेंशन", "انکم ٹیکس یا سرکاری پنشن"),
        ("/mo) exclusion", "/माह) अपवर्जन", "/ماہ) اخراج"),
        ("minimum Class 8 qualification required", "कम से कम कक्षा 8 ज़रूरी", "کم از کم آٹھویں جماعت لازم"),
        ("recognized skill training certificate required", "मान्य कौशल प्रमाणपत्र ज़रूरी", "منظور شدہ ہنر کی سند لازم"),
        ("active central/state loan subsidy present", "केंद्र या राज्य की ऋण सब्सिडी जारी है", "مرکز یا ریاست کی قرض سبسڈی جاری ہے"),
    ]
    for source, hi, ur in sorted(terms, key=lambda term: -len(term[0])):
        detail = detail.replace(source, ur if lang=="ur" else hi)
    return detail.strip()
COPY = {
    "absent": ("I don’t see {relation} listed under this Family ID.", "इस परिवार आईडी में {relation} दर्ज नहीं है।", "ए परिवार आईडी में {relation} दर्ज नइखे।", "ई परिवार आईडी मा {relation} दर्ज नाहीं है।", "اس فیملی آئی ڈی میں {relation} درج نہیں ہے۔"),
    "check_fid": ("Could you check that you’re using the right Family ID? If you meant someone else, tell me their name.", "क्या आप सही परिवार आईडी देख रहे हैं? अगर आपका मतलब किसी और से है, तो उनका नाम बताइए।", "एक बेर परिवार आईडी जाँच लीं। दोसर सदस्य के बारे में पूछत बानी त उनकर नाव बताईं।", "एक बार परिवार आईडी जाँचि लेइ। दूसरे सदस्य की बात होय तो उनका नाँव बतावौ।", "کیا یہ درست فیملی آئی ڈی ہے؟ اگر آپ کسی اور فرد کے بارے میں پوچھ رہے ہیں تو ان کا نام بتائیں۔"),
    "which_member": ("Which family member did you mean?", "आप किस सदस्य की बात कर रहे हैं?", "रउआ कवन सदस्य के बात करत बानी?", "आप कउन सदस्य की बात करत हय?", "آپ کی مراد گھر کے کس فرد سے ہے؟"),
    "by_name": ("Tell me their name and I’ll check their options.", "नाम बताइए, मैं उनकी योजनाएँ देख लूँगा।", "नाव बताईं, हम उनकर योजना देखब।", "नाँव बतावौ, हम उनकी योजना देखब।", "ان کا نام بتائیں، میں ان کے لیے اسکیمیں دیکھوں گا۔"),
    "natural_tracks": ("I found {name} on your household record. Here’s what the scheme check shows.", "आपकी परिवार सूची में {name} दर्ज हैं। उनके लिए योजनाओं की जाँच में यह मिला।", "रउरा परिवार सूची में {name} बाड़ें। उनकर योजना देखनी त ई मिलल।", "आपकी परिवार सूची मा {name} दर्ज हैं। उनकी योजना देखे पर ई मिला।", "آپ کے گھرانے میں {name} درج ہیں۔ ان کے لیے اسکیموں کی جانچ میں یہ سامنے آیا۔"),
    "ask_more": ("What would you like to know about these options?", "आप इन योजनाओं के बारे में क्या जानना चाहेंगे?", "ए योजना के बारे में अउरी का जानल चाहब?", "इन योजनन के बारे मा अउर का जानब चाहत हैं?", "آپ ان اسکیموں کے بارے میں کیا جاننا چاہیں گے؟"),
    "clarify_question": ("I’d like to give you a more specific answer. Which scheme or part of the application do you mean?", "मैं आपका सवाल ठीक से समझना चाहता हूँ। आप किस योजना या आवेदन के किस हिस्से के बारे में पूछ रहे हैं?", "हम रउरा सवाल ठीक से समझे चाहत बानी। कवन योजना भा आवेदन के कवन हिस्सा के बात बा?", "हम आपका सवाल ठीक से समझै चाहित हन। कउन योजना या आवेदन के कउन हिस्से की बात है?", "میں آپ کا سوال بہتر سمجھنا چاہتا ہوں۔ آپ کس اسکیم یا درخواست کے کس حصے کے بارے میں پوچھ رہے ہیں؟"),
    "hello": ("Hello! Who in your family would you like to ask about?", "नमस्ते! आप अपने परिवार में किसके बारे में पूछना चाहते हैं?", "प्रणाम! रउआ परिवार में केकरा बारे में पूछे चाहत बानी?", "परनाम! अपने परिवार मा केहरे बारे मा पूछब चाहत हैं?", "آداب! آپ اپنے گھر کے کس فرد کے بارے میں پوچھنا چاہتے ہیں؟"),
    "thanks": ("You’re welcome. I’m here if another question comes up.", "आपका स्वागत है। कोई और सवाल हो तो पूछिए।", "रउरा स्वागत बा। अउरी कुछ पूछे के होखे त बताईं।", "आपका स्वागत है। अउर कछु पूछना होय त बतावौ।", "خوش آمدید۔ کوئی اور سوال ہو تو پوچھیں۔"),
    "digital_help": ("DigiLocker lets you choose which digital records e-Sathi can read for one member. You can also skip it and upload papers later.", "डिजिलॉकर में आप एक सदस्य के लिए साझा किए जाने वाले डिजिटल रिकॉर्ड चुनते हैं। चाहें तो इसे छोड़कर बाद में कागज़ अपलोड करें।", "डिजिलॉकर में एक सदस्य के कवन कागज साझा होई, ई रउआ चुनीं। बाद में कागज चढ़ावल भी जा सकेला।", "डिजिलॉकर मा एक सदस्य के कउन कागज साझा होइहैं, ई आप चुनत हैं। चाहैं त बाद मा कागज चढ़ावौ।", "ڈیجی لاکر میں آپ طے کرتے ہیں کہ ایک فرد کے کون سے ڈیجیٹل ریکارڈ دکھائے جائیں۔ آپ بعد میں کاغذات بھی اپ لوڈ کر سکتے ہیں۔"),
    "welcome": ("Namaste. Let’s find your household’s schemes.", "नमस्ते। आपके परिवार की योजनाएँ देखते हैं।", "प्रणाम। रउरा परिवार के योजना देखल जाव।", "परनाम। आपके परिवार की योजना देखी।", "آداب۔ آئیے آپ کے گھرانے کی اسکیمیں دیکھیں۔"),
    "enter": ("Type your Family ID, or try the sandbox ID above.", "अपनी परिवार आईडी या ऊपर दी गई नमूना आईडी लिखें।", "आपन परिवार आईडी भा ऊपर वाला नमूना लिखीं।", "आपन परिवार आईडी या ऊपर वाली आईडी लिखौ।", "اپنی فیملی آئی ڈی یا اوپر دی گئی نمونہ آئی ڈی لکھیں۔"),
    "unknown": ("I could not find that sandbox Family ID.", "यह परिवार आईडी सैंडबॉक्स में नहीं मिली।", "ई परिवार आईडी सैंडबॉक्स में ना मिलल।", "ई परिवार आईडी सैंडबॉक्स मा नाहीं मिली।", "یہ فیملی آئی ڈی سینڈ باکس میں نہیں ملی۔"),
    "otp": ("Your Family ID is ready for the sandbox OTP check.", "आपकी परिवार आईडी का परीक्षण ओटीपी सत्यापन तैयार है।", "रउरा परिवार आईडी के जाँच खातिर ओटीपी तइयार बा।", "आपकी परिवार आईडी की जाँच खातिर ओटीपी तैयार अहै।", "آپ کی فیملی آئی ڈی آزمائشی او ٹی پی جانچ کے لیے تیار ہے۔"),
    "boundary": ("Family ID shares the roster, demographics and masked ID only.", "परिवार आईडी से सदस्य सूची, परिचय और छिपी पहचान ही मिलती है।", "परिवार आईडी से सदस्य सूची, परिचय आ ढँकल पहचान मिलेला।", "परिवार आईडी से सदस्य सूची, परिचय अउर ढकी पहचान मिलत है।", "فیملی آئی ڈی سے ارکان کی فہرست، کوائف اور پوشیدہ شناخت ملتی ہے۔"),
    "gateway": ("Open the secure gateway, or type Verify for inline consent.", "सुरक्षित विंडो खोलें या यहीं सहमति देने के लिए हाँ लिखें।", "सुरक्षित विंडो खोलीं भा इहवें सहमति खातिर हाँ लिखीं।", "सुरक्षित विंडो खोलौ या यहीं सहमति खातिर हाँ लिखौ।", "محفوظ ونڈو کھولیں یا یہیں رضامندی دینے کے لیے ہاں لکھیں۔"),
    "roster": ("Your household roster is verified.", "आपकी परिवार सूची सत्यापित है।", "रउरा परिवार के सूची सत्यापित बा।", "आपकी परिवार सूची सत्यापित अहै।", "آپ کے گھرانے کی فہرست کی تصدیق ہو گئی ہے۔"),
    "pick": ("Type the applicant’s name or list number.", "आवेदक का नाम या क्रमांक लिखें।", "आवेदक के नाव भा नंबर लिखीं।", "आवेदक क नाँव या नंबर लिखौ।", "درخواست گزار کا نام یا فہرست نمبر لکھیں۔"),
    "more": ("Type + for the next names.", "अगले नामों के लिए + लिखें।", "अगिला नाव खातिर + लिखीं।", "अगले नाँव खातिर + लिखौ।", "مزید نام دیکھنے کے لیے + لکھیں۔"),
    "consent": ("Let’s check the records for {name}.", "अब {name} के रिकॉर्ड देखें।", "अब {name} के कागज देखल जाव।", "अब {name} के कागज देखी।", "اب {name} کے ریکارڈ دیکھیں۔"),
    "docs": ("DigiLocker can share only the digital certificates you authorize.", "डिजिलॉकर से केवल आपकी सहमति वाले डिजिटल प्रमाणपत्र मिलेंगे।", "डिजिलॉकर से ओही डिजिटल कागज मिली जेकर मंजूरी रउरा देब।", "डिजिलॉकर से वही डिजिटल कागज मिली जेहकी मंजूरी आप देब।", "ڈیجی لاکر صرف آپ کی اجازت والی ڈیجیٹل اسناد فراہم کرے گا۔"),
    "not_proof": ("Income and caste need their own certificates.", "आय और जाति के लिए अलग प्रमाणपत्र चाहिए।", "आय आ जाति खातिर अलग प्रमाणपत्र चाहीं।", "आय अउर जाति खातिर अलग प्रमाणपत्र चाही।", "آمدنی اور ذات کے لیے الگ اسناد درکار ہیں۔"),
    "more_schemes": ("Type + for more schemes.", "और योजनाओं के लिए + लिखें।", "अउरी योजना खातिर + लिखीं।", "अउर योजना खातिर + लिखौ।", "مزید اسکیموں کے لیے + لکھیں۔"),
    "none": ("No matching scheme for this member.", "इस सदस्य के लिए कोई योजना नहीं मिली।", "ए सदस्य खातिर कवनो योजना ना मिलल।", "ई सदस्य खातिर कउनो योजना नाहीं मिली।", "اس رکن کے لیے کوئی موزوں اسکیم نہیں ملی۔"),
    "tracks": ("I checked the scheme options for {name}.", "मैंने {name} के लिए योजनाएँ जाँचीं।", "{name} खातिर योजना जाँच लिहनी।", "{name} खातिर योजना जाँच लीन्हीं।", "میں نے {name} کے لیے اسکیمیں جانچ لی ہیں۔"),
    "a": ("Ready now", "अभी तैयार", "अभी तइयार", "अभी तैयार", "ابھی تیار"),
    "b": ("Upload required", "कागज़ चाहिए", "कागज चाहीं", "कागज चाहीं", "کاغذات درکار"),
    "blocked": ("Statutory block", "नियम की रोक", "नियम के रोक", "नियम की रोक", "قانونی رکاوٹ"),
    "scheme": ("Choose a scheme below to continue, or enter its number here.", "आगे बढ़ने के लिए नीचे योजना चुनें या यहाँ उसका क्रमांक लिखें।", "आगे बढ़े खातिर नीचे योजना चुनीं भा इहाँ ओकर नंबर लिखीं।", "आगे बढ़ै खातिर नीचे योजना चुनौ या हियाँ ओकर नंबर लिखौ।", "آگے بڑھنے کے لیے نیچے اسکیم منتخب کریں یا یہاں اس کا نمبر درج کریں۔"),
    "other": ("Type another member’s name to check their options.", "दूसरे सदस्य की योजनाएँ देखने के लिए उनका नाम लिखें।", "दोसर सदस्य के योजना देखे खातिर ओकर नाव लिखीं।", "दूसरे सदस्य की योजना खातिर उनका नाँव लिखौ।", "دوسرے رکن کی اسکیمیں دیکھنے کے لیے ان کا نام لکھیں۔"),
    "ready": ("Your verified official portal-ready package can be prepared.", "आपका सत्यापित आधिकारिक पोर्टल पैक बनाने के लिए तैयार है।", "रउरा सत्यापित सरकारी पोर्टल पैक बने खातिर तइयार बा।", "आपका सत्यापित सरकारी पोर्टल पैक बनै खातिर तैयार अहै।", "آپ کا تصدیق شدہ سرکاری پورٹل پیک بننے کے لیے تیار ہے۔"),
    "generate": ("Click Generate to prepare the assisted-filing package.", "सहायता से दाखिल करने का पैक बनाने के लिए जनरेट दबाएँ।", "सहायता से दाखिल करे के पैक बनावे खातिर जनरेट दबाईं।", "सहायता से दाखिल करै का पैक बनावै खातिर जनरेट दबावौ।", "معاونت سے جمع کرانے کا پیک بنانے کے لیے جنریٹ دبائیں۔"),
    "upload": ("These physical records are still needed.", "अभी ये कागज़ चाहिए।", "अभी ई कागज चाहीं।", "अभी ई कागज चाहीं।", "یہ کاغذات ابھی درکار ہیں۔"),
    "attach": ("Attach the missing papers below and run the audit.", "नीचे बाकी कागज़ लगाकर जाँच चलाएँ।", "नीचे बाकी कागज लगाईं आ जाँच चलाईं।", "नीचे बाकी कागज लगाय के जाँच चलावौ।", "نیچے باقی کاغذات لگائیں اور جانچ چلائیں۔"),
    "benefit": ("Estimated annual household benefit", "परिवार का अनुमानित वार्षिक लाभ", "परिवार के अनुमानित सालाना लाभ", "परिवार क अनुमानित सालाना लाभ", "گھرانے کا تخمینی سالانہ فائدہ"),
    "years": ("years", "वर्ष", "बरिस", "बरिस", "سال"),
    "policy": ("Here is the sandbox policy.", "यह परीक्षण योजना का नियम है।", "ई परीक्षण योजना के नियम बा।", "ई परीक्षण योजना क नियम अहै।", "یہ آزمائشی اسکیم کا قاعدہ ہے۔"),
}

class PreviousTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=240)


class Turn(BaseModel):
    history_code: str | None = Field(None, max_length=80, repr=False)
    turn_id: str = Field("", max_length=64)
    message: str = Field("", max_length=1000, validation_alias=AliasChoices("message", "query", "text"))
    target_lang: Literal["en", "hi", "bho", "awa", "ur"] = Field("en", validation_alias=AliasChoices("target_lang", "language", "lang"))
    family_id: str = Field("", max_length=80)
    member_id: str = Field("", max_length=80)
    scheme_id: str = Field("", max_length=80)
    topic_scheme_id: str = Field("", max_length=80)
    event: Literal["turn", "authorized", "restore"] = "turn"
    purpose: Literal["family_otp", "digilocker"] | None = None
    consent_token: str | None = Field(None, max_length=2400)
    page: int = Field(0, ge=0, le=30)
    manual_mode: bool = False
    history: list[PreviousTurn] = Field(default_factory=list, max_length=6)


def compact(opening, bullets, prompt, *, limit=True, **data):
    if limit and data.get("action") != "answer" and not data.get("prose"):
        bullets = bullets[:4]
    return {**data, "opening": opening, "bullets": bullets, "prompt": prompt,
            "reply": "\n".join(part for part in [opening, *("• " + b for b in bullets), prompt] if part)}


def turn_reply(req, request, vernacular):
    lang = req.target_lang
    def tr(key, lang, **params):
        return COPY[key][LANGS.index(lang)].format(**params)

    query = req.message.strip()
    wants_next = bool(NEXT_STEP.fullmatch(query.casefold().strip(" .?!؟।")))
    typed = re.search(r"\bUP-FID-[\w-]+", query, re.I)
    fid = typed.group().upper() if typed else req.family_id
    example = "UP-FID-2026-410285 · Harihar Ram"
    data = {"family_id": fid, "member_id": "", "action": "none", "page": 0}

    def result(render, **extra):
        # Resolve the member, consent and scheme exactly once. Only the wording varies.
        views = {code: compact(*render(code)) for code in LANGS}
        return {**data, **extra, **views[lang], "translations": views}

    def policy(question, history, *, action="answer", **context):
        views, translated_bullets = {}, {}
        facts, provider = vernacular.civic_policy_facts(
            question, lang, history, translations=views, translated_bullets=translated_bullets, **context
        )
        translations = {code: compact(lines[0], lines[1:], "", limit=False) for code, lines in views.items()}
        return compact(facts[0], facts[1:], "", **(data | {
            "action": action, "member_id": data["member_id"] or req.member_id,
            "prose": True, "chat_provider": provider, "translations": translations, "translated_bullets": translated_bullets,
        }))

    family = get_family_record(fid) if fid else None
    relations = list(dict.fromkeys(KIN_ALIAS[m.group().casefold()] for m in KIN_PATTERN.finditer(query)))
    def say(key, bullets=(), prompt=""):
        return result(lambda code: (tr(key, code), list(bullets), tr(prompt, code) if prompt else ""),
                      action="answer", member_id=req.member_id, chat_provider="Local rules")
    roster_verified = bool(family and grant_for(request, "family_otp", fid))
    if not roster_verified and not typed and not relations and req.event == "turn" and re.search(
        r"income cap|certificate validity|old.age pension|आय सीमा|आय प्रमाणपत्र|آمدنی کی حد", query, re.I
    ):
        return policy(query, [])
    if not family:
        return result(lambda code: (tr("unknown" if fid else "welcome", code), [example], tr("enter", code)), family_id="")

    if req.event == "authorized" and (not req.purpose or not req.consent_token or not grant_for(request, req.purpose, fid,
            req.member_id if req.purpose == "digilocker" else None, req.consent_token)):
        raise HTTPException(400, "The authorization does not match this conversation.")
    if typed or not roster_verified:
        return result(lambda code: (tr("otp", code), [fid, tr("boundary", code), tr("not_proof", code)],
                                    tr("gateway", code)), action="family_otp")

    audited = proactive_family_audit(fid)
    members = audited["members"]
    roster = [{"member_id": m["member_id"], "name": m["name"], "relationship": m["relationship"], "age": m["age"]} for m in members]
    data["family"] = {"household_head": audited["household_head"], "members": roster,
                      "total_benefit_unlocked_formatted": audited["total_benefit_unlocked_formatted"]}
    member = next((m for m in members if m["member_id"] == req.member_id), None)
    previous = member
    conversational_match = False
    if req.event == "turn" and query:
        words = query.casefold().strip(" .?!؟।")
        if words in {"hi","hello","hey","namaste","नमस्ते","प्रणाम","परनाम","سلام","آداب"}:
            return say("hello")
        if words in {"thanks","thank you","thank you so much","धन्यवाद","शुक्रिया","شکریہ"}:
            return say("thanks")
        # Positive matches must be present on this verified roster, even when a
        # different applicant was selected on the preceding turn.
        def mentioned(name):
            return re.search(r"(?<!\w)" + re.escape(name.casefold()) + r"(?!\w)", words) is not None
        named = [m for m in members if mentioned(m["name"])]
        if not named:
            named = [m for m in members if mentioned(m["name"].split()[0])]
        matches = named
        if relations:
            relatives = [m for m in members if m["relationship"].casefold() in relations]
            missing = [r for r in relations if not any(m["relationship"].casefold() == r for m in relatives)]
            if missing:
                return result(lambda code: (tr("absent", code, relation=KIN_NAMES[missing[0]][LANGS.index(code)]),
                                                [], tr("check_fid", code)),
                              action="answer", member_id=req.member_id, chat_provider="Local rules")
            matches = [m for m in relatives if m in named] if named else relatives
            if not matches:
                return say("which_member", [m["name"] for m in relatives], "by_name")
        if len(matches) > 1:
            return say("which_member", [m["name"] for m in matches], "by_name")
        if matches:
            member = matches[0]
            conversational_match = words not in {member["name"].casefold(), member["name"].split()[0].casefold()}
        elif not member and query.isdecimal() and len(query) < 4 and 0 < int(query) <= len(members):
            member = members[int(query)-1]
        else:
            registry = load_schemes_config()
            exact_scheme = any(words in (s["scheme_id"], s["scheme_name"].casefold(), s["scheme_name_hi"]) for s in registry)
            list_options = bool(re.search(r"\b(which|what|show|list|eligible|qualify)\b.*\b(schemes?|options|qualify|eligible)\b|योजनाएँ|कौन सी योजना|کون سی اسکیم", words))
            if re.search(r"\b(documents?|papers?|proofs?|certificates?|cheques?|passbooks?)\b|कागज|कागज़|दस्तावेज|کاغذ|دستاویز", words):
                list_options = False
            connect = words in {"digilocker","connect digilocker","डिजिलॉकर","डीजीलॉकर","ڈیجی لاکر"}
            if not (wants_next or words.isdecimal() or words == "+" or exact_scheme or list_options or connect):
                if re.search(r"digilocker|डिजिलॉकर|ڈیجی لاکر", words):
                    return say("digital_help")
                # Free prose is an ordinary conversation turn. Only the local
                # router resolves people. The text service sees public scheme facts.
                default_id = req.scheme_id
                if not default_id and member and len(member["eligible_schemes"]) == 1:
                    default_id = member["eligible_schemes"][0]["scheme_id"]
                by_id = {s["scheme_id"]: s for s in registry}
                resolved = policy_subject(registry, query, req.history, by_id.get(req.topic_scheme_id), by_id.get(default_id))
                reply = policy(query, req.history, resolved=resolved)
                topic, _ = resolved
                return {**reply, "topic_scheme_id": topic["scheme_id"] if topic else ""}
    if not member:
        page = ((req.page + int(query == "+")) % ((len(roster)+3)//4)) if roster else 0
        def roster_view(code):
            facts = []
            for i, person in enumerate(roster[4*page:4*page+4], 4*page+1):
                relation = person["relationship"]
                if code != "en":
                    names = KIN_NAMES.get(relation.casefold())
                    if relation.casefold() == "self":
                        names = ("Self", "स्वयं", "खुद", "खुद", "خود")
                    if names:
                        relation = names[LANGS.index(code)]
                facts.append(f"{i}. {person['name']} · {relation} · {person['age']} {tr('years', code)}")
            prompt = tr("pick", code) + (" " + tr("more", code) if len(roster)>4 else "")
            return tr("roster", code), facts, prompt
        return result(roster_view, action="members", page=page)

    mid = member["member_id"]
    data["member_id"] = mid
    scopes = grant_for(request, "digilocker", fid, mid)
    if (not scopes and not req.manual_mode and not conversational_match) or query.casefold().strip() in {"digilocker","connect digilocker","डिजिलॉकर","ڈیجی لاکر"}:
        return result(lambda code: (tr("consent", code, name=member["name"]), [tr("docs", code)],
                                    tr("gateway", code)), action="digilocker")

    today = date.today()
    registry = {s["scheme_id"]: s for s in load_schemes_config()}
    records = _records(mid, scopes or (), today)
    preview = {"track_a_fast_track": [], "track_b_needs_upload": [], "blocked_statutory": list(member["blocked_statutory"])}
    for candidate in member["eligible_schemes"]:
        track, row, _ = _evaluate(registry[candidate["scheme_id"]], family, records, today)
        preview[track].append(row)
    data["preview"] = preview
    choices = preview["track_a_fast_track"] + preview["track_b_needs_upload"]
    def scheme_name(row, lang=lang):
        sid = row["scheme_id"]
        return URDU.get(sid, registry[sid]["scheme_name"]) if lang == "ur" else registry[sid]["scheme_name" if lang == "en" else "scheme_name_hi"]
    if conversational_match and re.search(
        r"documents?|papers?|how much|income (?:cap|limit)|where.*apply|validity|काग[ज़ज]|दस्तावेज|कितन|آمدنی|کاغذ", query, re.I
    ):
        context_scheme = registry[choices[0]["scheme_id"]] if len(choices) == 1 else None
        public_query = query
        for person in members:
            for alias in (person["name"], person["name"].split()[0]):
                public_query = re.sub(r"(?<!\w)" + re.escape(alias) + r"(?!\w)", "", public_query, flags=re.I)
        return policy(public_query, req.history if member == previous else [], action="tracks", scheme=context_scheme)
    idx = int(query)-1 if query.isdecimal() and len(query)<4 else -1
    selected = choices[idx] if 0 <= idx < len(choices) else next((r for r in choices if
            query.casefold() in (r["scheme_id"], r["scheme_name"].casefold(), scheme_name(r).casefold())), None)
    if wants_next:
        selected = next((r for r in choices if r["scheme_id"] == req.scheme_id), None)
        if not selected and len(choices) == 1:
            selected = choices[0]
    if selected and previous == member and req.event == "turn":
        slots = selected["missing_slots"]
        needs_upload = selected in preview["track_b_needs_upload"]

        def selected_view(code):
            facts = []
            for slot in registry[selected["scheme_id"]]["document_slots"]:
                if slot["slot_id"] in slots:
                    label = slot["label_en"]
                    facts.append(URDU.get(label, label) if code == "ur" else label if code == "en" else slot["label_hi"])
            return (tr("upload" if needs_upload else "ready", code), facts or [scheme_name(selected, code)],
                    tr("attach" if needs_upload else "generate", code))

        return result(selected_view, action="upload" if needs_upload else "pack", scheme_id=selected["scheme_id"])

    def track_facts(code):
        facts = []
        for i, row in enumerate(choices, 1):
            track = "b" if row["missing_slots"] else "a"
            label = scheme_name(row, code)
            if conversational_match:
                facts.append(f"{label} — {tr(track, code)}")
            else:
                facts.append(f"{i}. {track.upper()} · {tr(track, code)} · {label}")
        for row in preview["blocked_statutory"]:
            facts.append(f"{tr('blocked', code)} · {scheme_name(row, code)} · {localized_reason(row['reason'], code)}")
        if not facts:
            facts.append(tr("none", code))
        if len(facts) < 4 and not conversational_match:
            facts.append(tr("benefit", code) + " · " + audited["total_benefit_unlocked_formatted"])
        return facts

    count = len(choices) + len(preview["blocked_statutory"])
    page = (req.page + int(query == "+")) % max(1, (count + 3) // 4)

    def track_view(code):
        facts = track_facts(code)
        prompt = tr("scheme" if choices else "other", code)
        if len(facts) > 4:
            prompt += " " + tr("more_schemes", code)
        if conversational_match:
            prompt = tr("ask_more", code)
        return (tr("natural_tracks" if conversational_match else "tracks", code, name=member["name"]),
                facts[4*page:4*page+4], prompt)

    return result(track_view, action="tracks", page=page)

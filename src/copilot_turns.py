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

LANGS = ("en", "hi", "bho", "awa", "ur")
URDU = json.loads((Path(__file__).resolve().parents[1]/"data/copilot_urdu_labels.json").read_text("utf8"))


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
    "scheme": ("Type the scheme number to prepare its pack or upload its missing papers.", "पैक बनाने या बाकी कागज़ अपलोड करने के लिए योजना क्रमांक लिखें।", "पैक बनावे भा बाकी कागज चढ़ावे खातिर योजना नंबर लिखीं।", "पैक बनावै या बाकी कागज चढ़ावै खातिर योजना नंबर लिखौ।", "پیک بنانے یا باقی کاغذات اپ لوڈ کرنے کے لیے اسکیم کا نمبر لکھیں۔"),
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
    message: str = Field("", max_length=1000, validation_alias=AliasChoices("message", "query", "text"))
    target_lang: Literal["en", "hi", "bho", "awa", "ur"] = Field("en", validation_alias=AliasChoices("target_lang", "language", "lang"))
    family_id: str = Field("", max_length=80)
    member_id: str = Field("", max_length=80)
    event: Literal["turn", "authorized", "restore"] = "turn"
    purpose: Literal["family_otp", "digilocker"] | None = None
    consent_token: str | None = Field(None, max_length=2400)
    page: int = Field(0, ge=0, le=30)
    manual_mode: bool = False
    history: list[PreviousTurn] = Field(default_factory=list, max_length=6)


def compact(opening, bullets, prompt, **data):
    bullets = bullets[:4]
    return {**data, "opening": opening, "bullets": bullets, "prompt": prompt,
            "reply": "\n".join([opening, *("• " + b for b in bullets), prompt])}


def turn_reply(req, request, vernacular):
    lang = req.target_lang
    def tr(key, **params):
        return COPY[key][LANGS.index(lang)].format(**params)

    query = req.message.strip()
    typed = re.search(r"\bUP-FID-[\w-]+", query, re.I)
    fid = typed.group().upper() if typed else req.family_id
    example = "UP-FID-2026-410285 · Harihar Ram"
    data = {"family_id": fid, "member_id": "", "action": "none", "page": 0}

    def result(opening, bullets, prompt, **extra):
        return compact(opening, bullets, prompt, **(data | extra))

    family = get_family_record(fid) if fid else None
    policy_question = bool(re.search(r"[?؟]|income cap|validity|आय सीमा|آمدنی کی حد", query, re.I))
    if policy_question and not typed and req.event == "turn":
        answer = vernacular.civic_policy_facts(query, lang, req.history)
        if answer:
            return result(tr("policy"), answer, tr("other") if req.member_id else tr("enter"),
                          action="policy", member_id=req.member_id)
    if not family:
        return result(tr("unknown" if fid else "welcome"), [example], tr("enter"), family_id="")

    if req.event == "authorized" and (not req.purpose or not req.consent_token or not grant_for(request, req.purpose, fid,
            req.member_id if req.purpose == "digilocker" else None, req.consent_token)):
        raise HTTPException(400, "The authorization does not match this conversation.")
    if typed or not grant_for(request, "family_otp", fid):
        return result(tr("otp"), [fid, tr("boundary"), tr("not_proof")], tr("gateway"), action="family_otp")

    audited = proactive_family_audit(fid)
    members = audited["members"]
    roster = [{"member_id": m["member_id"], "name": m["name"], "relationship": m["relationship"], "age": m["age"]} for m in members]
    data["family"] = {"household_head": audited["household_head"], "members": roster,
                      "total_benefit_unlocked_formatted": audited["total_benefit_unlocked_formatted"]}
    member = next((m for m in members if m["member_id"] == req.member_id), None)
    previous = member
    if req.event == "turn":
        name = query.casefold()
        aliases = {"son": ("son", "बेटे", "बेटा", "بیٹے"), "daughter": ("daughter", "बेटी", "بیٹی"),
                   "mother": ("mother", "माँ", "माता", "والدہ")}
        matches = [m for m in members if m["name"].casefold() in name or
                   name == m["name"].split()[0].casefold() or any(w in name for w in aliases.get(m["relationship"].lower(), ()))]
        if len(matches) == 1:
            member = matches[0]
        elif not member and query.isdecimal() and 0 < int(query) <= len(members):
            member = members[int(query)-1]
    if not member:
        page = ((req.page + int(query == "+")) % ((len(roster)+3)//4)) if roster else 0
        rel = {"self":("स्वयं","خود"),"son":("पुत्र","بیٹا"),"daughter":("पुत्री","بیٹی"),"mother":("माता","والدہ"),
               "wife":("पत्नी","اہلیہ"),"daughter-in-law":("बहू","بہو"),"granddaughter":("पोती","پوتی"),"father":("पिता","والد")}
        def describe(i, m):
            relation = m["relationship"]
            if lang != "en":
                relation = rel.get(relation.lower(), (relation, relation))[lang == "ur"]
            return f"{i}. {m['name']} · {relation} · {m['age']} {tr('years')}"
        facts = [describe(i,m) for i,m in enumerate(roster[4*page:4*page+4], 4*page+1)]
        return result(tr("roster"), facts, tr("pick") + (" " + tr("more") if len(roster)>4 else ""), action="members", page=page)

    mid = member["member_id"]
    data["member_id"] = mid
    scopes = grant_for(request, "digilocker", fid, mid)
    if (not scopes and not req.manual_mode) or re.search(r"digilocker|डिजिलॉकर|ڈیجی لاکر",query,re.I):
        return result(tr("consent", name=member["name"]), [tr("docs")], tr("gateway"), action="digilocker")

    today = date.today()
    registry = {s["scheme_id"]: s for s in load_schemes_config()}
    records = _records(mid, scopes or (), today)
    preview = {"track_a_fast_track": [], "track_b_needs_upload": [], "blocked_statutory": list(member["blocked_statutory"])}
    for candidate in member["eligible_schemes"]:
        track, row, _ = _evaluate(registry[candidate["scheme_id"]], family, records, today)
        preview[track].append(row)
    data["preview"] = preview
    choices = preview["track_a_fast_track"] + preview["track_b_needs_upload"]
    def scheme_name(row):
        sid = row["scheme_id"]
        return URDU[sid] if lang == "ur" else registry[sid]["scheme_name" if lang == "en" else "scheme_name_hi"]
    idx = int(query)-1 if query.isdecimal() and len(query)<4 else -1
    selected = choices[idx] if 0 <= idx < len(choices) else next((r for r in choices if
            query.casefold() in (r["scheme_id"], r["scheme_name"].casefold(), scheme_name(r).casefold())), None)
    if selected and previous == member and req.event == "turn":
        slots = selected["missing_slots"]
        def slot_name(slot):
            return URDU.get(slot["label_en"], slot["label_en"]) if lang=="ur" else slot["label_en" if lang=="en" else "label_hi"]
        facts = [slot_name(slot) for slot in registry[selected["scheme_id"]]["document_slots"] if slot["slot_id"] in slots] or [scheme_name(selected)]
        return result(tr("upload" if slots else "ready"), facts, tr("attach" if slots else "generate"),
                      action="upload" if slots else "pack", scheme_id=selected["scheme_id"])
    facts = [f"{i}. {'B' if r['missing_slots'] else 'A'} · {tr('b' if r['missing_slots'] else 'a')} · {scheme_name(r)}" for i,r in enumerate(choices,1)]
    for row in preview["blocked_statutory"]:
        reason = row["reason"]
        facts.append(f"{tr('blocked')} · {scheme_name(row)} · {localized_reason(reason, lang)}")
    if not facts:
        facts.append(tr("none"))
    if len(facts)<4:
        facts.append(tr("benefit") + " · " + audited["total_benefit_unlocked_formatted"])
    page = (req.page + int(query == "+")) % max(1,(len(facts)+3)//4)
    prompt = tr("scheme" if choices else "other") + (" " + tr("more_schemes") if len(facts)>4 else "")
    return result(tr("tracks", name=member["name"]), facts[4*page:4*page+4], prompt, action="tracks", page=page)

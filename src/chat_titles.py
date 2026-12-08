"""Short local titles derived from the questions and answers in a saved chat."""

from collections import Counter
from functools import lru_cache
import re

from src.copilot_turns import URDU
from src.rule_engine import load_schemes_config


# Use topic nouns: asking about a pack does not establish that it was filed.
TOPICS = [
    (r"passbook|cancelled cheque|bank proof|पासबुक|चेक|پاس بک|چیک", ("Bank proof", "बैंक प्रमाण", "بینک کا ثبوت")),
    (r"trade (?:certificate|verification)|ट्रेड सत्यापन|پیشے کی تصدیق", ("Trade verification", "ट्रेड सत्यापन", "پیشے کی تصدیق")),
    (r"renew|expir|validity|नवीनीकरण|वैधता|تجدید|میعاد", ("Certificate validity", "प्रमाणपत्र की वैधता", "سند کی میعاد")),
    (r"upload|attach|अपलोड|اپ لوڈ", ("Document uploads", "दस्तावेज़ अपलोड", "دستاویزات اپ لوڈ")),
    (r"document|checklist|papers|marksheet|काग[जज़]|दस्तावेज|کاغذ|دستاویز", ("Documents", "कागज़ात", "کاغذات")),
    (r"eligib|qualif|income (?:limit|cap)|पात्र|आय सीमा|اہلیت|آمدنی کی حد", ("Eligibility", "पात्रता", "اہلیت")),
    (r"amount|benefit|how much|लाभ|कितन|فائد|رقم", ("Benefits", "लाभ", "فوائد")),
    (r"application pack|filing pack|pdf|आवेदन पैक|درخواست پیک", ("Application pack", "आवेदन पैक", "درخواست پیک")),
    (r"receipt|tracking|application status|रसीद|स्थिति|رسید", ("Application tracking", "आवेदन की स्थिति", "درخواست کی حیثیت")),
    (r"mismatch|correction|incorrect|गलत|सुधार|درستی", ("Record corrections", "रिकॉर्ड सुधार", "ریکارڈ کی درستی")),
    (r"digilocker|डिजिलॉकर|ڈیجی لاکر", ("DigiLocker consent", "डिजिलॉकर सहमति", "ڈیجی لاکر کی رضامندی")),
]
GREETING = re.compile(r"(?:hello|hi|hey|thanks(?: a lot)?|thank you(?: so much)?|ok(?:ay)?|नमस्ते|धन्यवाद|शुक्रिया|प्रणाम|شکریہ|سلام)[\s.!?।]*", re.I)


@lru_cache(maxsize=1)
def scheme_names():
    names = []
    for scheme in load_schemes_config():
        sid = scheme["scheme_id"]
        labels = (scheme["scheme_name"], scheme["scheme_name_hi"], URDU.get(sid, scheme["scheme_name"]))
        alias = sid.removeprefix("up_").removesuffix("_2").replace("_", " ")
        names.append((labels, tuple(label.casefold() for label in (*labels, alias))))
    return names


def summarize_chat(entries):
    if not entries:
        return ""
    substantive = [e for e in entries if not GREETING.fullmatch(e["question"].strip())]
    turns = substantive or entries
    lang = turns[-1].get("lang")
    sample = turns[-1]["question"] + " " + turns[-1]["answer"]
    if not lang:
        lang = "ur" if re.search(r"[\u0600-\u06ff]", sample) else "hi" if re.search(r"[\u0900-\u097f]", sample) else "en"
    idx = 2 if lang == "ur" else 1 if lang in ("hi", "awa", "bho") else 0
    if not substantive:
        return ("Getting started", "बातचीत की शुरुआत", "گفتگو کا آغاز")[idx]

    schemes, topics = Counter(), Counter()
    # Recent turns win ties; an explicit question outweighs examples in an answer.
    for turn in reversed(substantive):
        question, answer = turn["question"].casefold(), turn["answer"][:1200].casefold()
        named = [labels[idx] for labels, aliases in scheme_names() if any(alias in question for alias in aliases)]
        if named:
            schemes.update({name: 4 for name in named})
        else:
            mentioned = [labels[idx] for labels, aliases in scheme_names() if any(alias in answer for alias in aliases)]
            if len(mentioned) == 1:
                schemes.update(mentioned)
        asked = [labels[idx] for pattern, labels in TOPICS if re.search(pattern, question)]
        covered = [labels[idx] for pattern, labels in TOPICS if re.search(pattern, answer)]
        topics.update({topic: 4 for topic in asked})
        if not asked or len(covered) == 1:
            topics.update(covered)
    subject = schemes.most_common(1)[0][0] if schemes else ""
    if not subject:
        for pattern, labels in ((r"scholarship|छात्रवृत्ति|وظیف", ("Scholarship", "छात्रवृत्ति", "وظیفہ")),
                                (r"pension|पेंशन|پنشن", ("Pension", "पेंशन", "پنشن"))):
            if any(re.search(pattern, e["question"], re.I) for e in substantive):
                subject = labels[idx]
                break
    activities = [label for label, _ in topics.most_common(2)]
    conjunction = (" and ", " और ", " اور ")[idx]
    if activities:
        detail = conjunction.join([activities[0], *(s.lower() if idx == 0 else s for s in activities[1:])])
        return (subject + " · " if subject else "") + detail
    if subject:
        return subject
    # For an unfamiliar topic, extract the latest substantive request. Remove
    # identifiers before it becomes visible outside the transcript.
    phrase = re.sub(r"\bUP-(?:FID|M)-[\w-]+|\S+@\S+|https?://\S+|\b(?:\d[ -]?){5,}\d\b|\b[\w-]{24,}\b", "", substantive[-1]["question"], flags=re.I)
    phrase = re.sub(r"^(?:please\s+)?(?:can you (?:help me |explain )?|how (?:do|can) i |tell me about |what (?:is|are) )", "", phrase.strip(), flags=re.I)
    phrase = " ".join(phrase.split()).strip(" .?!।؟")
    return (phrase[:64].rsplit(" ", 1)[0] + "…" if len(phrase) > 64 else phrase) or ("Scheme enquiry", "योजना की जानकारी", "اسکیم کی معلومات")[idx]

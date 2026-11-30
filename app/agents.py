"""Bol-Doctor agent pipeline (no external services, no API keys).

Four small cooperating agents, each a plain function with one job:

  1. LanguageAgent   - detect language / script, normalise text
  2. SymptomAgent    - extract symptoms, duration, age, pregnancy, chronic illness
  3. DangerAgent     - red-flag rules and the triage colour (red / amber / green)
  4. AdviceAgent     - write the spoken advice in the patient's language

The pipeline never diagnoses. It routes and records; a doctor decides.
"""
import re

# ----------------------------------------------------------------- language

SCRIPTS = [
    ("ta", re.compile(r"[\u0B80-\u0BFF]")),
    ("bn", re.compile(r"[\u0980-\u09FF]")),
    ("te", re.compile(r"[\u0C00-\u0C7F]")),
    ("hi", re.compile(r"[\u0900-\u097F]")),
]
HINGLISH_HINTS = {
    "hai", "hain", "mujhe", "mera", "meri", "bukhar", "dard", "se", "ko", "nahi",
    "haan", "han", "din", "chakkar", "pet", "sar", "seene", "saans", "kal", "aaj",
    "ho", "raha", "rahi", "lag", "lagta", "lagti", "ghar", "naam", "saal", "umar",
}


EN_HINTS = {"fever", "cough", "pain", "my", "the", "pregnant", "headache", "days", "day", "old", "years", "name", "chest", "breathing", "vomiting"}


def detect_language(text, hint="hi"):
    """Return (lang, script). Handles Hinglish (Hindi in Latin letters)."""
    for lang, rx in SCRIPTS:
        if rx.search(text):
            return lang, "native"
    words = set(re.findall(r"[a-z]+", text.lower()))
    if words & HINGLISH_HINTS:
        return "hi", "latin"
    if hint in ("ta", "bn", "te", "mr") and not words:
        return hint, "native"
    if words & EN_HINTS:
        return "en", "latin"
    return hint, "latin"  # ambiguous Latin text (e.g. just a name): stay in the session language


DIGITS = {}
for _base in (0x0966, 0x0BE6, 0x09E6):
    for _i in range(10):
        DIGITS[_base + _i] = ord("0") + _i


def normalise(text):
    t = text.lower().strip()
    # Devanagari / Tamil / Bengali digits -> ascii
    t = t.translate(DIGITS)
    t = re.sub(r"[\"'.,!?;:()\[\]]", " ", t)
    return re.sub(r"\s+", " ", t)


# ----------------------------------------------------------------- lexicon
# symptom -> keywords in English, Hinglish, Hindi, Tamil, Bengali.
SYMPTOMS = {
    "fever": ["fever", "bukhar", "bukhaar", "tez bukhar", "बुखार", "ज्वर", "காய்ச்சல்", "ஜுரம்", "জ্বর", "jwaram", "jor ", "ज़ोर"],
    "headache": ["headache", "sar dard", "sir dard", "sardard", "sar me dard", "sir me dard", "सिरदर्द", "सर दर्द", "सिर दर्द", "सर में दर्द", "सिर में दर्द", "தலைவலி", "মাথাব্যথা", "মাথা ব্যথা"],
    "dizziness": ["dizzy", "dizziness", "chakkar", "चक्कर", "தலைசுற்றல்", "தலை சுற்று", "মাথা ঘোরা", "মাথা ঘুরছে"],
    "cough": ["cough", "khansi", "khaansi", "खांसी", "खाँसी", "இருமல்", "কাশি"],
    "stomach_pain": ["stomach pain", "pet dard", "pet me dard", "pet mein dard", "पेट दर्द", "पेट में दर्द", "வயிற்று வலி", "வயிறு வலி", "পেটে ব্যথা", "পেট ব্যথা"],
    "vomiting": ["vomit", "ulti", "ulti hai", "उल्टी", "வாந்தி", "বমি"],
    "diarrhoea": ["loose motion", "dast", "diarrhea", "diarrhoea", "दस्त", "வயிற்றுப்போக்கு", "পাতলা পায়খানা", "ডায়রিয়া"],
    "weakness": ["weakness", "kamzori", "kamjori", "कमजोरी", "कमज़ोरी", "பலவீனம்", "দুর্বলতা"],
    "body_pain": ["body pain", "badan toot raha", "बदन टूट", "badan dard", "badan me dard", "बदन दर्द", "शरीर दर्द", "உடல் வலி", "গা ব্যথা"],
}

DANGER = {
    "breathing_trouble": ["saans", "sans ", "सांस", "साँस", "breath", "breathing", "breathless", "மூச்சு", "শ্বাস"],
    "chest_pain": ["seene me dard", "seene mein dard", "chest pain", "chest", "सीने", "छाती", "நெஞ்சு வலி", "நெஞ்சில் வலி", "বুকে ব্যথা", "বুক ব্যথা"],
    "bleeding": ["khoon", "blood", "bleeding", "रक्त", "खून", "இரத்தம்", "ரத்தம்", "রক্ত"],
    "unconscious": ["behosh", "unconscious", "faint", "बेहोश", "மயக்கம்", "অজ্ঞান"],
    "seizure": ["daura", "mirgi", "seizure", "fits", "दौरा", "मिर्गी", "வலிப்பு", "খিঁচুনি"],
}
# "saans" alone is also in ordinary phrases ("saans phoolna"), which is a real red flag too.

PREGNANT = ["pregnant", "garbhvati", "garbhwati", "gharbhavati", "garbh", "गर्भवती", "गर्भ", "கர்ப்பம்", "கர்ப்பிணி", "গর্ভবতী"]
CHRONIC = {
    "diabetes": ["sugar", "diabetes", "madhumeh", "शुगर", "मधुमेह", "சர்க்கரை", "ডায়াবেটিস", "ডায়াবেটিস"],
    "blood_pressure": ["bp", "blood pressure", "बीपी", "उच्च रक्तचाप", "இரத்த அழுத்தம்", "রক্তচাপ"],
}
YES = ["haan", "han", "ha ", "yes", "ji", "हाँ", "हां", "हा ", "जी", "ஆம்", "ஆமா", "হ্যাঁ", "হ্যা", "theek", "sahi", "सही", "ठीक"]
NO = ["nahi", "nahin", "no", "nope", "नहीं", "नही", "இல்லை", "না", "galat", "गलत"]

HINDI_NUM = {
    "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "che": 6, "saat": 7,
    "aath": 8, "nau": 9, "das": 10, "gyarah": 11, "barah": 12, "terah": 13, "chaudah": 14, "pandrah": 15,
    "solah": 16, "satrah": 17, "atharah": 18, "unnis": 19, "bees": 20, "pachchis": 25, "tees": 30,
    "paintis": 35, "chalis": 40, "paintalis": 45, "pachas": 50, "pachpan": 55, "saath": 60, "painsath": 65,
    "sattar": 70, "pachhattar": 75, "assi": 80,
    "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "सात": 7, "आठ": 8, "नौ": 9, "दस": 10,
    "बीस": 20, "पच्चीस": 25, "तीस": 30, "पैंतीस": 35, "चालीस": 40, "पैंतालीस": 45, "पचास": 50, "पचपन": 55,
    "साठ": 60, "पैंसठ": 65, "सत्तर": 70,
    "ஒன்று": 1, "இரண்டு": 2, "மூன்று": 3, "நான்கு": 4, "ஐந்து": 5, "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "பத்து": 10,
    "এক": 1, "দুই": 2, "দুদিন": 2, "তিন": 3, "চার": 4, "পাঁচ": 5, "ছয়": 6, "সাত": 7, "আট": 8, "নয়": 9, "দশ": 10,
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "ten": 10,
}


# ---- added danger signs (WHO / IMNCI / HBNC danger-sign families; mapping pending clinician review)
DANGER["breathing_trouble"] += ["saans nahi aa", "saans nahi le", "sans nahi aa", "सांस नहीं आ", "साँस नहीं आ", "सांस नहीं ले", "साँस नहीं ले",
                                "dam ghut", "दम घुट", "saans ruk", "saans phool", "saans lene me", "saans lene mein", "cannot breathe", "can't breathe", "short of breath", "hanf", "हांफ"]
DANGER["chest_pain"] += ["seene mein", "chaati me dard", "chhati me dard", "dil me dard", "heart pain"]
DANGER["unconscious"] += ["hosh nahi", "होश नहीं", "not responding", "unresponsive", "behoshi"]
DANGER["bleeding"] += ["bahut khoon", "khoon beh", "khoon aa raha", "khoon aa rahi", "heavy bleeding"]
DANGER.update({
    "convulsion": ["convulsion", "jhatke", "jhatka", "ऐंठन", "झटके"],
    "snakebite": ["snake", "saanp", "sanp", "सांप", "साँप", "सर्प", "பாம்பு", "সাপ"],
    "severe_dehydration": ["no urine", "peshab nahi", "pesab nahi", "पेशाब नहीं", "sunken eyes", "aankhen dhans", "आंखें धंस",
                           "paani nahi pi", "unable to drink", "cannot drink", "पानी नहीं पी", "ulti har baar", "vomits everything"],
    "newborn_danger": ["not feeding", "not breastfeeding", "doodh nahi pi", "dudh nahi pi", "feeding nahi", "jaundice", "peela pad",
                       "peeliya", "पीलिया", "baby is cold", "baby cold", "bachcha thanda", "बच्चा ठंडा", "navel pus", "umbilical"],
    "suicidal": ["suicide", "kill myself", "end my life", "marna chahta", "marna chahti", "jaan dena", "jaan de dunga", "jaan de dungi",
                 "jeena nahi", "आत्महत्या", "मरना चाहता", "मरना चाहती", "खुदकुशी", "khudkushi", "atmahatya", "தற்கொலை", "আত্মহত্যা"],
    "stiff_neck": ["stiff neck", "gardan akad", "gardan me akad", "गर्दन अकड़", "गर्दन में अकड़न", "neck stiff"],
    "stroke_signs": ["face droop", "mooh tedha", "munh tedha", "मुंह टेढ़ा", "slurred", "zubaan ladkhada", "one side weak", "ek taraf kamzori",
                     "आधा शरीर", "paralysis", "lakwa", "लकवा"],
    "poisoning": ["poison", "zeher", "zahar", "जहर", "ज़हर", "pesticide", "kida dawa"],
})
SYMPTOMS.update({
    "palpitations": ["ghabrahat", "ghabrahat", "ghabra", "घबराहट", "dhadkan tez", "धड़कन तेज", "palpitation"],
    "body_ache_colloquial": ["badan toot", "badan tut", "बदन टूट", "haath pair dard", "haath-pair dard", "body ache"],
    "blurred_vision": ["blurred vision", "dhundhla", "धुंधला", "nazar dhundhli"],
    "swelling": ["swelling", "sujan", "सूजन", "pair phool", "pairon me sujan"],
})
CHRONIC["tb"] = ["tb", "tuberculosis", "टीबी", "kshay", "क्षय"]
POSTPARTUM = ["delivery", "prasav", "प्रसव", "baccha hua", "bachcha hua", "postpartum", "after birth"]

PRE_NEG = {"no", "not", "without", "never", "bina", "बिना", "koi"}
POST_NEG = {"nahi", "nahin", "nhi", "नहीं", "नही", "இல்லை", "illai", "illa", "না", "no", "not", "nei", "nai"}
UNCERTAIN = {"shayad", "maybe", "perhaps", "lagta", "thoda", "thodi", "kabhi", "kind", "jaisa", "jaisi", "might", "possibly",
             "शायद", "लगता", "थोड़ा", "थोड़ी", "कभी", "ஒருவேளை", "হয়তো", "bit"}
CLAUSE_SPLIT = re.compile(r"[|]|\b(?:par|lekin|magar|but|and|aur|however|though)\b|(?<![\w])(?:पर|लेकिन|मगर|और|परंतु)(?![\w])")
PROXY = ["unki", "uski", "unka", "uska", "meri maa", "mere pita", "mera beta", "meri beti", "bachcha", "baccha", "patient ka", "patient ki",
         "his ", "her ", "my mother", "my father", "my son", "my daughter", "my child", "my baby", "मेरी माँ", "मेरे पिता", "बच्चा", "उनकी", "उसकी"]


def prep(text):
    """Lowercase, ascii digits, keep clause breaks (commas, full stops) as '|'."""
    t = text.lower().strip().translate(DIGITS)
    t = re.sub(r"[,.;!?\n]", " | ", t)
    t = re.sub(r"[\"'():\[\]]", " ", t)
    return re.sub(r"[ \t]+", " ", t)


def scan(text, kws, neg=True):
    """Find keywords in text. Returns (hit, uncertain, negated_only).
    hit: at least one occurrence that is NOT negated.  uncertain: that occurrence was hedged ("shayad", "maybe", "thoda").
    negated_only: keyword present but every occurrence was negated ("no chest pain", "seene me dard nahi")."""
    t = prep(text)
    hit = unc = False
    seen = False
    for clause in CLAUSE_SPLIT.split(t):
        c = " " + clause.strip() + " "
        for kw in kws:
            start = 0
            while True:
                i = c.find(kw, start)
                if i < 0:
                    break
                start = i + max(1, len(kw))
                seen = True
                before = c[:i].split()[-3:]
                after = c[i + len(kw):].split()[:4]
                if neg and (any(w in PRE_NEG for w in before[-2:]) or any(w in POST_NEG for w in after)):
                    continue
                hit = True
                if any(w in UNCERTAIN for w in before + c[i + len(kw):].split()[:3]):
                    unc = True
    return hit, unc, (seen and not hit)


def has_any(text, words):
    return any(w in text for w in words)


def parse_number(text):
    m = re.search(r"\d+", text)
    if m:
        return int(m.group())
    for w, n in sorted(HINDI_NUM.items(), key=lambda kv: -len(kv[0])):
        if re.fullmatch(r"[A-Za-z\u0900-\u097F]+", w):
            if re.search(r"(?<![\w\u0900-\u097F])" + re.escape(w) + r"(?![\w\u0900-\u097F])", text):
                return n
        elif w in text:  # Tamil / Bengali words: plain substring match
            return n
    return None


def parse_yes_no(text):
    t = " " + text + " "
    n = has_any(t, [" " + w.strip() + " " for w in NO] + NO[3:6])
    y = has_any(t, [" " + w.strip() + " " for w in YES])
    if n and not y:
        return False
    if y and not n:
        return True
    return None


# ----------------------------------------------------------------- agent 2

def extract_symptoms(text):
    return [s for s, kws in SYMPTOMS.items() if scan(text, kws)[0]]


def extract_duration_days(text):
    t = normalise(text)
    n = parse_number(t)
    if n is None:
        if has_any(t, ["kal se", "since yesterday", "कल से"]):
            return 1
        if has_any(t, ["aaj", "today", "आज"]):
            return 0
        return None
    if has_any(t, ["hafte", "hafta", "week", "हफ्ते", "हफ़्ता", "வாரம்", "সপ্তাহ"]):
        return n * 7
    if has_any(t, ["mahine", "mahina", "month", "महीने", "மாதம்", "মাস"]):
        return n * 30
    return n


def agent_symptoms(text):
    t = " " + normalise(text) + " "
    return {
        "symptoms": extract_symptoms(text),
        "duration_days": extract_duration_days(text),
        "pregnant": scan(text, PREGNANT)[0],
        "proxy": has_any(" " + normalise(text) + " ", PROXY),
        "chronic": [k for k, kws in CHRONIC.items() if has_any(t, [" " + w + " " if len(w) <= 3 else w for w in kws])],
        "shivering": has_any(t, ["kaanp", "kapkapi", "thand", "shiver", "chills", "कंप", "ठंड", "நடுக்கம்", "কাঁপুনি"]),
    }


# ----------------------------------------------------------------- agent 3

def agent_danger_ex(text):
    """Returns {"found": [...], "uncertain": [...], "negated": [...]}.
    Uncertain mentions ("shayad seene me dard") still count as danger: a missed red is worse than a false red."""
    found, unc, neg = [], [], []
    for k, kws in DANGER.items():
        hit, u, n = scan(text, kws)
        if hit:
            found.append(k)
            if u:
                unc.append(k)
        elif n:
            neg.append(k)
    t = " " + normalise(text) + " "
    if "bleeding" in found and has_any(t, POSTPARTUM):
        found.append("postpartum_bleeding")
    return {"found": sorted(set(found)), "uncertain": sorted(set(unc)), "negated": sorted(set(neg))}


def agent_danger(text):
    return agent_danger_ex(text)["found"]


RULE_SRC = {
    "breathing_trouble": "WHO/IMNCI danger sign family: difficult or fast breathing",
    "chest_pain": "WHO adult emergency triage family: chest pain",
    "bleeding": "WHO danger signs: heavy or abnormal bleeding",
    "postpartum_bleeding": "WHO maternal danger sign family: bleeding after delivery (ASHA/HBNC)",
    "unconscious": "WHO/IMNCI general danger sign: unconscious or lethargic",
    "seizure": "WHO/IMNCI general danger sign: convulsions",
    "convulsion": "WHO/IMNCI general danger sign: convulsions",
    "snakebite": "India national snakebite guidance family: any bite is an emergency",
    "severe_dehydration": "IMNCI dehydration signs: sunken eyes, no urine, unable to drink",
    "newborn_danger": "NHM HBNC newborn danger sign family: not feeding, cold, jaundice, umbilical pus",
    "suicidal": "Mental health emergency: refer now; Tele-MANAS 14416",
    "stiff_neck": "WHO/IMNCI: fever with stiff neck, possible meningitis",
    "stroke_signs": "Stroke warning signs: facial droop, one-sided weakness, slurred speech",
    "poisoning": "Poisoning emergency: any ingestion of poison or pesticide",
}


def triage(rec):
    """rec keys: age, symptoms, duration_days, danger, pregnant, chronic, shivering.
    Returns (level, reasons). Tuned to over-warn: when unsure, go up one level."""
    reasons = []
    danger = rec.get("danger") or []
    if danger:
        unc = set(rec.get("danger_uncertain") or [])
        for d in sorted(set(danger)):
            why = "danger sign: " + d.replace("_", " ") + (" (said with doubt, treated as real)" if d in unc else "")
            if d in RULE_SRC:
                why += " [" + RULE_SRC[d] + "]"
            reasons.append(why)
        return "red", reasons
    if "fever" in (rec.get("symptoms") or []) and (rec.get("symptoms") or []) and "stiff_neck" in danger:
        pass
    s = rec.get("symptoms") or []
    age = rec.get("age")
    dur = rec.get("duration_days")
    level = "green"
    if s:
        level = "green"
    if "fever" in s and (dur or 0) >= 3:
        level = "amber"
        reasons.append("fever for 3 or more days")
    elif "fever" in s and rec.get("shivering"):
        level = "amber"
        reasons.append("fever with shivering")
    if len(s) >= 3:
        level = "amber"
        reasons.append("3 or more symptoms together")
    if "dizziness" in s and "headache" in s:
        level = "amber"
        reasons.append("headache with dizziness")
    if "fever" in s and ("vomiting" in s or "diarrhoea" in s):
        level = "amber"
        reasons.append("fever with vomiting or loose motions")
    if ("vomiting" in s and "diarrhoea" in s):
        level = "amber"
        reasons.append("vomiting with loose motions (dehydration risk)")
    if (dur or 0) >= 7:
        level = "amber"
        reasons.append("symptoms lasting a week or more")
    if age is not None and (age < 5 or age >= 60) and s:
        level = "amber" if level == "green" else level
        reasons.append("age group at higher risk")
    if rec.get("chronic") and s:
        level = "amber"
        reasons.append("existing " + "/".join(rec["chronic"]) + " with new symptoms")
    if rec.get("pregnant") and s:
        # pregnancy with headache+dizziness (possible pre-eclampsia) or any fever is escalated
        if ("headache" in s and "dizziness" in s) or "fever" in s or "stomach_pain" in s:
            reasons.append("pregnancy with warning symptoms")
            return "red", reasons
        level = "amber"
        reasons.append("pregnancy with symptoms")
    if (age is not None and age < 2 and "fever" in s):
        reasons.append("infant with fever")
        return "red", reasons
    # age bands (IMNCI-style: under-5s and infants are escalated sooner)
    if age is not None and age < 1 and s:
        reasons.append("infant (under 1 year) with symptoms")
        return "red", reasons
    if age is not None and age < 5:
        if "fever" in s and (dur or 0) >= 2:
            level = "amber"
            reasons.append("child under 5 with fever for 2 or more days [IMNCI]")
        if "diarrhoea" in s or "vomiting" in s:
            level = "amber"
            reasons.append("child under 5 with diarrhoea or vomiting: dehydration risk, give ORS [IMNCI]")
    if age is not None and age >= 60 and "fever" in s and "cough" in s:
        level = "amber"
        reasons.append("elderly with fever and cough: pneumonia risk")
    # chronic conditions
    ch = rec.get("chronic") or []
    if "tb" in ch or ("cough" in s and (dur or 0) >= 14):
        level = "amber"
        reasons.append("cough for 2 or more weeks or TB history: TB screening advised")
    if "blood_pressure" in ch and "headache" in s and "dizziness" in s:
        reasons.append("known blood pressure with headache and dizziness")
        return "red", reasons
    if rec.get("pregnant") and ("blurred_vision" in s or "swelling" in s or "headache" in s):
        reasons.append("pregnancy with headache, blurred vision or swelling: possible pre-eclampsia [WHO maternal danger signs]")
        return "red", reasons
    # fail-safe: unclear speech never defaults to green
    if (rec.get("unclear") or 0) >= 3 and level == "green":
        level = "amber"
        reasons.append("speech was unclear 3 or more times, escalated for a human check")
    if not s:
        reasons.append("no clear symptom understood, human check advised")
        level = "amber"
    return level, reasons


# ----------------------------------------------------------------- agent 4

ADVICE = {
    "hi": {
        "red": "Aaj hi doctor ko dikhaiye. Aapke lakshan gambhir ho sakte hain. Doctor ko khabar de di gayi hai, wahi pakka batayenge.",
        "amber": "Is hafte apne PHC ya doctor ke paas jaiye. Tab tak aaram kijiye aur paani piyen. Doctor ko khabar de di gayi hai.",
        "green": "Ghar par aaram kijiye, paani aur ORS piyen. Agar dikkat badhe to turant doctor ko dikhaiye. Doctor pakka batayenge.",
    },
    "hi_dev": {
        "red": "आज ही डॉक्टर को दिखाइए। लक्षण गंभीर हो सकते हैं। डॉक्टर को खबर दे दी गई है, वही पक्का बताएँगे।",
        "amber": "इस हफ्ते अपने PHC या डॉक्टर के पास जाइए। तब तक आराम कीजिए और पानी पीजिए। डॉक्टर को खबर दे दी गई है।",
        "green": "घर पर आराम कीजिए, पानी और ORS पीजिए। तकलीफ बढ़े तो तुरंत डॉक्टर को दिखाइए। डॉक्टर पक्का बताएँगे।",
    },
    "ta": {
        "red": "இன்றே மருத்துவரைப் பாருங்கள். அறிகுறிகள் தீவிரமாக இருக்கலாம். மருத்துவருக்குத் தகவல் அனுப்பப்பட்டது, அவரே உறுதி செய்வார்.",
        "amber": "இந்த வாரம் அருகிலுள்ள ஆரம்ப சுகாதார நிலையத்திற்குச் செல்லுங்கள். அதுவரை ஓய்வெடுத்து தண்ணீர் குடியுங்கள்.",
        "green": "வீட்டில் ஓய்வெடுங்கள், தண்ணீர் மற்றும் ORS குடியுங்கள். அதிகமானால் உடனே மருத்துவரைப் பாருங்கள்.",
    },
    "bn": {
        "red": "আজই ডাক্তার দেখান। লক্ষণ গুরুতর হতে পারে। ডাক্তারকে খবর দেওয়া হয়েছে, তিনিই নিশ্চিত করবেন।",
        "amber": "এই সপ্তাহে স্বাস্থ্যকেন্দ্রে বা ডাক্তারের কাছে যান। ততক্ষণ বিশ্রাম নিন ও জল খান।",
        "green": "বাড়িতে বিশ্রাম নিন, জল ও ORS খান। সমস্যা বাড়লে সঙ্গে সঙ্গে ডাক্তার দেখান।",
    },
    "en": {
        "red": "Please see a doctor today. Your symptoms may be serious. The doctor has been alerted and will confirm.",
        "amber": "Please visit your health centre this week. Rest and drink plenty of water until then. The doctor has been informed.",
        "green": "Rest at home, drink water and ORS. If it gets worse, see a doctor right away. A doctor will confirm.",
    },
}

PROMPTS = {
    "hi": {
        "name": "Naam aur umar bataiye.",
        "confirm": "{name}, {age} saal. Theek hai?",
        "ask_age": "Umar kitni hai?",
        "complaint": "Kya taklif hai?",
        "duration": "Kitne din se hai?",
        "breath": "Saans lene me dikkat hai?",
        "chest": "Seene me dard hai?",
        "pregnant": "Kya aap garbhvati hain?",
        "chronic": "Sugar ya BP ki bimari hai?",
        "retry": "Maaf kijiye, dobara bataiye.",
        "sent": "Doctor ko bhej diya gaya.",
    },
    "hi_dev": {
        "name": "नाम और उम्र बताइए।",
        "confirm": "{name}, {age} साल। ठीक है?",
        "ask_age": "उम्र कितनी है?",
        "complaint": "क्या तकलीफ है?",
        "duration": "कितने दिन से है?",
        "breath": "साँस लेने में दिक्कत है?",
        "chest": "सीने में दर्द है?",
        "pregnant": "क्या आप गर्भवती हैं?",
        "chronic": "शुगर या बीपी की बीमारी है?",
        "retry": "माफ़ कीजिए, दोबारा बताइए।",
        "sent": "डॉक्टर को भेज दिया गया।",
    },
    "ta": {
        "name": "பெயர் மற்றும் வயதைச் சொல்லுங்கள்.",
        "confirm": "{name}, {age} வயது. சரியா?",
        "ask_age": "வயது என்ன?",
        "complaint": "என்ன பிரச்சனை?",
        "duration": "எத்தனை நாளாக இருக்கிறது?",
        "breath": "மூச்சு விட சிரமமா?",
        "chest": "நெஞ்சு வலி இருக்கிறதா?",
        "pregnant": "நீங்கள் கர்ப்பமாக இருக்கிறீர்களா?",
        "chronic": "சர்க்கரை அல்லது இரத்த அழுத்த நோய் உள்ளதா?",
        "retry": "மன்னிக்கவும், மீண்டும் சொல்லுங்கள்.",
        "sent": "மருத்துவருக்கு அனுப்பப்பட்டது.",
    },
    "bn": {
        "name": "নাম আর বয়স বলুন।",
        "confirm": "{name}, {age} বছর। ঠিক আছে?",
        "ask_age": "বয়স কত?",
        "complaint": "কী সমস্যা?",
        "duration": "কত দিন ধরে?",
        "breath": "শ্বাস নিতে কষ্ট হচ্ছে?",
        "chest": "বুকে ব্যথা আছে?",
        "pregnant": "আপনি কি গর্ভবতী?",
        "chronic": "সুগার বা প্রেশারের রোগ আছে?",
        "retry": "দুঃখিত, আবার বলুন।",
        "sent": "ডাক্তারকে পাঠানো হয়েছে।",
    },
    "en": {
        "name": "Please tell me the name and age.",
        "confirm": "{name}, {age} years. Is that right?",
        "ask_age": "How old is the patient?",
        "complaint": "What is the problem?",
        "duration": "For how many days?",
        "breath": "Any trouble breathing?",
        "chest": "Any chest pain?",
        "pregnant": "Is the patient pregnant?",
        "chronic": "Any sugar or blood pressure illness?",
        "retry": "Sorry, please say that again.",
        "sent": "Sent to the doctor.",
    },
}

SPEECH_LANG = {"hi": "hi-IN", "hi_dev": "hi-IN", "ta": "ta-IN", "bn": "bn-IN", "te": "te-IN", "en": "en-IN"}


def prompt_key(lang, script):
    if lang == "hi":
        return "hi" if script == "latin" else "hi_dev"
    return lang if lang in PROMPTS else "hi"


def agent_advice(level, lang, script, danger=None):
    key = prompt_key(lang, script)
    if danger and "suicidal" in danger:
        return {"en": "You are not alone. Please stay with the patient and call Tele-MANAS 14416 now. The doctor has been alerted.",
                "hi_dev": "आप अकेले नहीं हैं। मरीज़ के साथ रहिए और अभी टेली-मानस 14416 पर कॉल कीजिए। डॉक्टर को खबर दे दी गई है।"}.get(
            key, "Marij ke saath rahiye aur abhi Tele-MANAS 14416 par call kijiye. Doctor ko khabar de di gayi hai.")
    return ADVICE.get(key, ADVICE["hi"])[level]

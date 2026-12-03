"""Turn a script into scene 'beats'. Rule-based by default; an optional AI plan (from n8n) can override any field.
Only values from the fixed menus below are accepted, so a bad AI answer can never break a render."""
import re

MOODS = "neutral happy laugh sad shock angry worried think tired smirk".split()
SETTINGS = "street room office park void".split()
TIMES = "day dusk night dawn storm".split()
ACTIONS = "walk talk think phone desk celebrate sad crowd show symbol".split()
ICONS = "house money idea question heart book clock check cross star target key phone chart people lock warning".split()
CHARACTERS = "friend woman stranger boss kid elder".split()
EMPIRE_SCENES = "map battle ruler march city sea".split()
ROLES = "sultan janissary soldier archer mughal maratha rajput chola british king knight mongol queen scholar peasant merchant".split()
CREATURES = "shark seal orca whale dolphin croc fish".split()
WATER_SCENES = "creature topdown hud journal deep boat".split()

STOP = set("""a an the and or but if so of to in on at for from with without by as is are was were be been being am do does did
done have has had will would can could shall should may might must not no nor it its this that these those there here then than
he she they we you i me him her them us my your his their our mine yours who whom which what when where why how all any each
every some such only just very too also even still into over under again more most other another about after before between
during through because while until up down out off own same few many much one two first now get got go goes went make made towards toward onto upon
take took say said says tell told know knew think thought see saw come came want let lets like way thing things really
something anything everything nothing someone anyone everyone don doesn didn isn aren wasn weren won wouldn can't don't it's
hai hain tha thi the ka ki ke ko se mein par aur ya jo woh yeh ye wo kya kyun kaise nahi nahin bhi hi toh to na ek do""".split())

TOPICS = [  # (icon, words)
    ("house", "house home property rent tenant landlord estate building land apartment flat valuation agent mortgage room"),
    ("money", "money pay paid salary income profit cost price naira dollar rupee cash fund invest wealth rich poor business sell buy market"),
    ("idea", "idea mind think learn solution create creative discover insight imagine renew change knowledge"),
    ("book", "book study school student class lesson read exam teach teacher education course training workshop"),
    ("clock", "time hour day week month year late early wait deadline schedule soon today tomorrow yesterday moment"),
    ("heart", "love care family friend heart relationship marriage kindness hope faith"),
    ("target", "goal target aim focus plan purpose vision dream mission discipline"),
    ("chart", "grow growth progress improve increase data result performance success rise level"),
    ("lock", "secret hidden lock secure safety protect privacy locked"),
    ("warning", "danger risk fail failure problem mistake fear warning loss lose crisis fraud scam"),
    ("phone", "phone call message online internet social media app video digital"),
    ("people", "people team community group youth audience society leader leadership together mentor"),
    ("key", "key access open door opportunity answer"),
    ("star", "win winner great best excellence talent gift shine achieve award"),
    ("check", "yes done complete right correct start begin ready"),
    ("question", "why how what question wonder doubt unsure confused"),
]
MOOD_WORDS = [
    ("sad", "sad cry lost lose alone lonely pain hurt broke fail failed failure regret died death tired gave quit rejected"),
    ("shock", "suddenly shocked shock surprise unbelievable never impossible crash"),
    ("angry", "angry anger fight hate unfair cheated stole fraud"),
    ("worried", "worry worried afraid fear scared anxious problem risk danger struggle difficult hard"),
    ("happy", "happy joy win won success celebrate great love hope smile thank achieved finally better free"),
    ("think", "think wonder why how question maybe imagine consider decide choose"),
]


def words(s):
    return [w.lower() for w in re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?", s)]


def stem_hit(ws, vocab):
    v = vocab.split()
    return sum(1 for w in ws for k in v if w == k or (len(k) > 3 and w.startswith(k) and len(w) - len(k) <= 3))


def best(ws, table, default=None):
    scored = [(stem_hit(ws, vocab), name) for name, vocab in table]
    n, name = max(scored, key=lambda x: x[0])
    return name if n else default


def label_for(sentence):
    """2-3 meaningful words taken from the sentence itself (never a full subtitle)."""
    chunks, cur = [], []
    for tok in re.findall(r"[^\W_]+(?:'[^\W_]+)?|[,.;:!?—-]", sentence):
        if tok.lower() in STOP or not tok[0].isalnum():
            if cur: chunks.append(cur)
            cur = []
        else:
            cur.append(tok)
    if cur: chunks.append(cur)
    if not chunks: return ""
    top = max(chunks, key=lambda c: (min(len(c), 3), sum(len(w) for w in c[:3])))
    out = " ".join(top[:3])
    return out.upper() if 3 < len(out) <= 28 else (top[0].upper() if len(top[0]) > 3 else "")


def year_in(s):
    m = re.search(r"\b(1[0-9]{3}|20[0-9]{2})\b", s)
    return int(m.group(1)) if m else None


def number_in(s):
    for m in re.finditer(r"\b(\d{1,3}(?:,\d{3})+|\d+(?:\.\d+)?)\s*(%|[A-Za-z/]{1,12})?", s):
        raw, unit = m.group(1), (m.group(2) or "")
        v = float(raw.replace(",", ""))
        if re.fullmatch(r"(1[0-9]{3}|20[0-9]{2})", raw): continue
        unit = unit.upper()
        if re.match(r"\s*(per|an) hour", s[m.end():]) and unit in ("KM", "KILOMETRES", "KILOMETERS", "MILES"): unit = ("MPH" if unit == "MILES" else "KM/H")
        return dict(value=v, unit=unit, decimals=len(raw.split(".")[1]) if "." in raw else 0)
    return None


def clean_ai(b):
    """Keep only well-formed AI fields."""
    out = {}
    if not isinstance(b, dict): return out
    for key, menu in (("mood", MOODS), ("setting", SETTINGS), ("time", TIMES), ("action", ACTIONS), ("icon", ICONS),
                      ("character", CHARACTERS), ("empire_scene", EMPIRE_SCENES), ("role", ROLES),
                      ("creature", CREATURES), ("water_scene", WATER_SCENES)):
        v = b.get(key)
        if isinstance(v, str) and v.lower() in menu: out[key] = v.lower()
    if isinstance(b.get("label"), str) and b["label"].strip():
        out["label"] = " ".join(b["label"].split()[:4])[:30].upper()
    y = b.get("year")
    if isinstance(y, int) and 100 <= y <= 2100: out["year"] = y
    places = []
    for p in (b.get("places") or [])[:3] if isinstance(b.get("places"), list) else []:
        try:
            lon, lat, name = float(p["lon"]), float(p["lat"]), str(p["name"])[:24]
            if -180 <= lon <= 180 and -75 <= lat <= 80 and name: places.append((lon, lat, name))
        except (KeyError, TypeError, ValueError):
            pass
    if places: out["places"] = places
    return out


def beat_for(group, ai_by_index):
    text = " ".join(s["text"] for s in group)
    ws = words(text)
    b = dict(text=text, first=group[0]["text"], label=label_for(group[0]["text"]) or label_for(text),
             mood=best(ws, MOOD_WORDS, "neutral"), icon=best(ws, TOPICS), year=year_in(text), number=number_in(text))
    for s in group:                       # the first sentence of the group that has a plan wins, field by field
        for k, v in clean_ai(ai_by_index.get(s["i"])).items():
            b.setdefault("_ai", {}).setdefault(k, v)
    b.update(b.pop("_ai", {}))
    b["words"] = ws
    return b


def ai_index(plan):
    out = {}
    beats = plan.get("beats") if isinstance(plan, dict) else None
    for b in beats if isinstance(beats, list) else []:
        if isinstance(b, dict) and isinstance(b.get("i"), int): out[b["i"]] = b
    return out

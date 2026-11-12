import os, json, random, subprocess, datetime, base64, time, glob, math, sys, re, io
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance

# =====================================================================
#  SETTINGS  (inhe badalna ho toh ig_config.json badlo, code nahi)
# =====================================================================
GEMINI_KEYS = [k.strip() for k in [os.environ.get("GEMINI_API_KEY", ""), os.environ.get("GEMINI_API_KEY2", "")] if k.strip()]
GEMINI_KEY = GEMINI_KEYS[0]
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
TTS_MODEL = os.environ.get("TTS_MODEL", "gemini-3.8-flash-lite-tts")
TTS_VOICE = os.environ.get("TTS_VOICE", "Arlo")
IMAGE_MODEL = os.environ.get("IMAGE_MODEL", "gemini-3.8-flash-image")
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "").strip()
META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
DATA_FILE = "ig_data.json"
IMG_DIR = "images"
IMG_INDEX = os.path.join(IMG_DIR, "index.json")

DEFAULT_CFG = {
    "handle": "@dilshan.islamicfacts",
    "display_name": "Dilshan",
    "series": "Islamic Facts",
    "tagline": "Roz ek naya Islamic fact",
    "start_day": 1,
    "salam_text": "Assalamualaikum dosto!",
    "intro_text": "Main hoon {name}, aur ye hai {series}.",
    "day_text": "Aaj ka fact, Day {day}.",
    "lead_text": "Chaliye, shuru se shuru karte hain.",
    "cta_text": "Roz ek naya fact ke liye follow karo! Source chahiye toh comment mein SOURCE likho.",
    "music_volume": 0.09,
    "theme": "random",                # "random" = har video alag rang, ya emerald/maroon/midnight/brown/plum
    "animation": True,
    "voice_speed": 1.1,
    "voice_style": ("an expressive, warm, adult male storyteller with natural emotion, "
                    "slightly fast and lively pace, clear Hindi-English (Hinglish) pronunciation"),
    "voice_backup": "skip",
    "tts_gap": 10,
    "sticker_mode": "single",
    "character": "st_explain.png",
    "scene_images": True,             # har scene ke hisaab se alag image
    "gemini_image": False,            # True = Gemini se AI image banwana (PAID, Google ki free limit nahi hai)
    "image_library_max": 300,
    "post_instagram": True,
    "post_story": True,
    "instagram_ai_label": True,
    "post_youtube": False,
    "youtube_privacy": "public",
    "role_stickers": {"hook": "st_serious.png", "opening": "st_welcome1.png", "cta": "st_happy.png"},
    "mood_stickers": {
        "explain": ["st_explain.png", "st_neutral.png"], "serious": ["st_serious.png", "st_explain.png"],
        "wow": ["st_happy.png", "st_welcome2.png"], "happy": ["st_happy.png", "st_welcome1.png"],
        "book": ["st_book.png", "st_neutral.png"], "neutral": ["st_neutral.png", "st_explain.png"],
    },
}


def load_cfg():
    cfg = json.loads(json.dumps(DEFAULT_CFG))
    if os.path.exists("ig_config.json"):
        try:
            with open("ig_config.json", encoding="utf-8") as f:
                user = json.load(f)
            for k, v in user.items():
                if isinstance(v, dict) and isinstance(cfg.get(k), dict):
                    cfg[k].update(v)
                else:
                    cfg[k] = v
        except Exception as e:
            print("ig_config.json padh nahi paya, default use ho raha hai:", e)
    return cfg


CFG = load_cfg()

THEMES = {
    "emerald": dict(canvas=(4, 13, 11), glow=(8, 72, 56), panel=(9, 62, 49), petal=(255, 205, 215), spark=(255, 226, 150)),
    "maroon": dict(canvas=(11, 6, 8), glow=(70, 8, 10), panel=(92, 8, 8), petal=(255, 190, 190), spark=(255, 220, 150)),
    "midnight": dict(canvas=(5, 6, 14), glow=(16, 34, 92), panel=(14, 30, 72), petal=(200, 220, 255), spark=(255, 230, 160)),
    "brown": dict(canvas=(14, 9, 6), glow=(84, 52, 28), panel=(92, 58, 34), petal=(255, 215, 170), spark=(255, 225, 150)),
    "plum": dict(canvas=(12, 5, 14), glow=(76, 22, 84), panel=(70, 20, 70), petal=(255, 200, 235), spark=(255, 225, 160)),
    "teal": dict(canvas=(3, 12, 16), glow=(8, 70, 84), panel=(10, 62, 74), petal=(200, 245, 235), spark=(255, 230, 160)),
    "sand": dict(canvas=(18, 13, 8), glow=(120, 88, 40), panel=(122, 90, 48), petal=(255, 235, 200), spark=(255, 240, 190)),
}
THEME = THEMES["emerald"]
PATTERNS = ["stars", "diamonds", "dots", "waves"]


def set_theme(name):
    global THEME
    THEME = THEMES.get(name, THEMES["emerald"])


def pick_theme(data):
    want = str(CFG.get("theme", "random")).lower()
    if want in THEMES:
        return want
    recent = [v.get("theme") for v in data["videos"][-2:]]
    opts = [t for t in THEMES if t not in recent] or list(THEMES)
    return random.choice(opts)


CATEGORIES = [
    "itihaas: Islamic civilization ki history ke sach aur dilchasp waqiyat",
    "vigyan aur khoj: Muslim scholars/scientists ke invention aur discoveries",
    "imarat aur jagah: mashhoor masjid, mahal, library, university ya shehar ki history",
    "mashhoor shakhsiyat: Muslim scholars, scientists, explorers ya rulers ki zindagi ke sach (Nabi ya sahaba ke baare mein nahi)",
    "ganit aur astronomy: algebra, tare, calendar, naksha aur ginti ki kahaniyan",
    "medicine aur health ki history: hospital, dawa aur doctors ki purani khoj",
    "safar aur explorers: Ibn Battuta jaise musafir, vyapar ke raaste, samundri safar",
    "kitaab, library aur likhai: manuscripts, paper, translation movement ki kahaniyan",
    "kala aur design: calligraphy, tiles, carpet, geometric pattern ke piche ki kahani",
    "khana, vyapar aur roz ki zindagi: bazaar, coffee, khushboo, kapde aur purane daur ki aadatein",
    "engineering: paani ke system, bagh, pul, ghadi aur machine ke ajeeb avishkar",
    "mahila scholars aur daanveer: ilm aur samaj ke liye kaam karne wali auratein",
    "Arabic se aaye shabd: English/Hindi/Urdu mein aaye alfaaz aur unki kahani",
    "duniya bhar mein Islamic virasat: Africa, Asia aur Europe ki mashhoor jagahein aur parampara",
]
REGIONS = ["Baghdad", "Cordoba aur Andalus", "Cairo", "Samarkand aur Bukhara", "Delhi aur Hindustan", "Istanbul/Ottoman",
           "Fez aur Morocco", "Damascus", "Persia/Iran", "Timbuktu aur West Africa", "Mughal daur", "Yemen aur Arab",
           "Indonesia aur Malaysia", "Sicily aur Mediterranean", "Central Asia", "Kashmir aur South Asia"]


class VoiceError(Exception):
    pass


def run(cmd):
    subprocess.run(cmd, check=True)


def dur_of(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).decode().strip())


def find_asset(name):
    if not name:
        return None
    for p in (name, os.path.join("stickers", name), os.path.join("assets", name)):
        if os.path.exists(p):
            return p
    return None


# =====================================================================
#  DATA
# =====================================================================
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f:
            d = json.load(f)
            d.setdefault("videos", [])
            return d
    return {"videos": []}


def save_data(d):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


# =====================================================================
#  GEMINI TEXT
# =====================================================================
def parse_json_loose(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    try:
        return json.loads(text)
    except Exception:
        pass
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1:
        raise ValueError("JSON nahi mila")
    body = text[start:end + 1]
    body = re.sub(r",\s*([}\]])", r"\1", body)
    body = body.replace("\u201c", '"').replace("\u201d", '"')
    try:
        return json.loads(body, strict=False)
    except Exception:
        body = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", body)
        return json.loads(body, strict=False)


def gemini(prompt, temperature=0.8):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    last_err = None
    for attempt in range(4):
        cur_key = GEMINI_KEYS[attempt % len(GEMINI_KEYS)]
        try:
            r = requests.post(url, headers={"x-goog-api-key": cur_key, "Content-Type": "application/json"},
                              json={"contents": [{"parts": [{"text": prompt}]}],
                                    "generationConfig": {"responseMimeType": "application/json",
                                                         "temperature": temperature}}, timeout=120)
        except Exception as e:
            last_err = e
            print("Gemini network error:", str(e)[:120])
            time.sleep(10)
            continue
        if r.status_code in (429, 500, 502, 503, 504):
            print(f"Gemini busy ({r.status_code}), 20s ruk kar dobara...")
            last_err = RuntimeError(f"Gemini {r.status_code}")
            time.sleep(20)
            continue
        if r.status_code != 200:
            print("Gemini error:", r.status_code, r.text[:400])
            r.raise_for_status()
        try:
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return parse_json_loose(text)
        except Exception as e:
            last_err = e
            print(f"Gemini ka jawab padh nahi paye ({str(e)[:100]}), dobara maang rahe hain...")
            temperature = max(0.3, temperature - 0.2)
            time.sleep(3)
    raise RuntimeError(f"Gemini se sahi jawab nahi mila: {last_err}")


# =====================================================================
#  LEARNING: views ke hisaab se topic chunna
# =====================================================================
def score_of(m):
    if not m:
        return 0.0
    views = m.get("views") or m.get("reach") or 0
    return float(views + 10 * (m.get("likes") or 0) + 30 * (m.get("comments") or 0)
                 + 40 * (m.get("shares") or 0) + 40 * (m.get("saved") or 0))


def fetch_metrics(mid, tok):
    out = {}
    for metrics in ("views,reach,likes,comments,shares,saved,total_interactions", "reach,likes,comments,shares,saved"):
        try:
            r = requests.get(f"{META_BASE}/{mid}/insights", params={"metric": metrics, "access_token": tok}, timeout=60)
        except Exception as e:
            print("Insights network error:", str(e)[:100])
            return out
        if r.status_code == 200:
            for it in r.json().get("data", []):
                vals = it.get("values")
                v = vals[0].get("value") if vals else (it.get("total_value") or {}).get("value")
                if isinstance(v, (int, float)):
                    out[it["name"]] = v
            break
        print("Insights nahi mile:", r.status_code, r.text[:160])
    if not out:
        try:
            r = requests.get(f"{META_BASE}/{mid}", params={"fields": "like_count,comments_count", "access_token": tok},
                             timeout=60)
            if r.status_code == 200:
                j = r.json()
                out = {"likes": j.get("like_count", 0), "comments": j.get("comments_count", 0)}
        except Exception:
            pass
    return out


def refresh_metrics(data):
    tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not tok:
        return
    today = str(datetime.date.today())
    for v in data["videos"][-30:]:
        mid = (v.get("posted") or {}).get("instagram")
        if not mid or (v.get("metrics") or {}).get("updated") == today:
            continue
        try:
            m = fetch_metrics(mid, tok)
        except Exception as e:
            print("Metrics fail:", str(e)[:100])
            continue
        if m:
            m["updated"] = today
            v["metrics"] = m
            print(f"Metrics: Day {v.get('day')} {v.get('topic', '')[:40]} -> {m}")


def choose_category(data):
    stats = {}
    for v in data["videos"]:
        if v.get("metrics"):
            stats.setdefault(v.get("category"), []).append(score_of(v["metrics"]))
    avg = {c: sum(s) / len(s) for c, s in stats.items()}
    mx = max(avg.values()) if avg else 0
    last = [v.get("category") for v in data["videos"][-2:]]
    weights = []
    for c in CATEGORIES:
        if c in last:
            w = 0.2
        elif c in avg:
            w = 1 + 3 * (avg[c] / mx if mx > 0 else 0)
        else:
            w = 2.0
        weights.append(w)
    if random.random() < 0.2:
        pool = [c for c in CATEGORIES if c not in last] or CATEGORIES
        return random.choice(pool)
    return random.choices(CATEGORIES, weights)[0]


def performance_hint(data):
    rows = [(score_of(v["metrics"]), v) for v in data["videos"] if v.get("metrics")]
    if len(rows) < 3:
        return ""
    rows.sort(key=lambda x: -x[0])
    top = "; ".join(f"{v['topic']} (score {int(s)})" for s, v in rows[:3])
    low = "; ".join(f"{v['topic']} (score {int(s)})" for s, v in rows[-2:])
    note = data.get("learning", "")
    return (f"Ab tak ke sabse zyada chalne wale topics: {top}. Sabse kam chalne wale: {low}. "
            f"In se seekh (inhi jaisa angle/hook lo, par topic repeat nahi): {note}")


def update_learning(data):
    rows = [v for v in data["videos"] if v.get("metrics")]
    if len(rows) < 5 or len(data["videos"]) - data.get("learning_at", 0) < 7:
        return
    table = [{"topic": v["topic"], "category": v.get("category"), "hook": v.get("hook"), "region": v.get("region"),
              "theme": v.get("theme"), "score": int(score_of(v["metrics"]))} for v in rows[-30:]]
    try:
        res = gemini(f"""Tum ek Instagram Reels growth analyst ho. Mere Islamic facts channel ke videos ka data (JSON):
{json.dumps(table, ensure_ascii=False)}

Dekho kaunsi category, hook ka andaz, region ya theme zyada score la raha hai. Chhote data se pakki baat mat kehna.
Sirf JSON: {{"notes": "Hinglish mein 3-4 line: kya chal raha hai, agle videos mein kya karna chahiye"}}""", temperature=0.3)
        data["learning"] = res.get("notes", "")
        data["learning_at"] = len(data["videos"])
        print("Seekh:", data["learning"])
    except Exception as e:
        print("Learning update fail:", str(e)[:100])


def make_script(category, recent, region, hint):
    prompt = f"""Tum ek Hinglish (Roman script) Islamic facts Instagram Reels creator ho. Audience: Hindi bolne wale log.
Category: {category}
Is baar ka focus (kuch naya aur alag chuno): {region}
Pichle topics (inhe ya inse milte-julte topic bilkul repeat mat karna): {recent}
{hint}

Ek reel ka content likho. Apna topic KHUD chuno (is category aur region ke andar), jo dilchasp aur kam sunne ko mile.
Do hisse hain:
(A) hook: reel ki sabse pehli line (8-14 shabd). Curiosity jagaye aur scroll rokne layak ho, lekin jawab poora na khole.
(B) scenes: fact ki poori kahani SHURU SE (5-7 scenes, kul 45-75 shabd). Hook ki line dohrao mat.
SAKHT RULES (galti ki gunjayish nahi):
- Sirf wahi facts jo itihaas/vigyan ki mashhoor kitaabon mein pakke hon. Agar sure nahi ho toh wo fact mat likho.
- Quran ki aayat ya hadees quote MAT karo. Fatwa, masla, halal/haram, fiqh ka koi zikr nahi.
- Kisi nabi, sahaba ya ahl-e-bait ke baare mein kuch nahi. Kisi firqe ya doosre mazhab ki burai nahi. Rajneeti nahi.
- Saal, naam aur jagah sahi ho. Exact figure pata na ho toh "lagbhag" likho.
- speech: bolne wale andaz mein, Roman Hinglish, chhote vakya. Har scene mein 1-2 vakya (8-14 shabd).
  Bhaav ke liye "..." (ruk kar) aur "!" (josh) ka istemal karo. Har scene mein 1-2 sabse khaas shabdon ko *star* se gher do.
- Aakhir mein CTA mat likhna. Salam/intro bhi mat likhna, wo alag se judta hai.
- emotion_en: English mein awaaz ka bhaav, har scene mein alag (jaise "excited and fast", "hushed and mysterious", "serious and deep", "proud and warm", "amazed").
- mood: EK chuno: explain, serious, wow, happy, book, neutral.
- pause_after: 0.1 se 0.35 second.
- image_query: us scene ko dikhane wali tasveer ka English description (8-15 shabd). SIRF bejaan cheezein: imarat, manuscript, instrument, naksha, registan, bagh, aasman, tiles, shehar ka drishya.
  Insaan, chehra, nabi/sahaba ki tasveer, likha hua text/akshar bilkul NAHI. Har scene ki image alag aur us scene ke bol se mel khati ho.
- image_tags: 3-5 chhote English keywords (jaise "fez", "mosque", "courtyard", "tiles"), taaki wahi image dobara kaam aa sake.

Sirf JSON do:
{{"topic": "...", "caption": "Instagram caption, 2-3 line Hinglish", "hashtags": ["#IslamicFacts", "..."],
 "source_note": "is fact ka source (kitaab/itihaaskaar/museum ka naam)",
 "hook": {{"speech": "...", "emotion_en": "mysterious and curious", "image_query": "...", "image_tags": ["..."]}},
 "scenes": [{{"speech": "...", "emotion_en": "...", "mood": "explain", "pause_after": 0.2,
              "image_query": "...", "image_tags": ["..."]}}]}}"""
    return gemini(prompt)


def fact_check(script):
    text = script["hook"]["speech"] + " " + " ".join(s["speech"] for s in script["scenes"])
    prompt = f"""Tum ek strict fact-checker ho. Neeche ek Islamic itihaas/vigyan reel ka script hai.
Topic: {script['topic']}
Source note: {script['source_note']}
Script: {text}

Har claim (saal, naam, jagah, invention) check karo. Agar koi bhi claim galat, shak wala, ya Quran/hadees/fiqh/nabi-sahaba se juda ho toh ok=false karo.
Sirf JSON: {{"ok": true/false, "issues": ["..."]}}"""
    return gemini(prompt, temperature=0.1)


# =====================================================================
#  VOICE  (ek hi awaaz: kabhi doosri awaaz par switch nahi hota)
# =====================================================================
_tts = {"idx": None}


def _tts_body(idx, text, style):
    gc = {"responseModalities": ["AUDIO"]}
    persona = CFG["voice_style"]
    if idx == 0:
        return {"contents": [{"parts": [{"text": text, "speech_metadata": {"style": f"{persona}. Right now: {style}"}}]}],
                "generationConfig": {**gc, "speechConfig": {"voiceConfig": {"voice": TTS_VOICE}}}}
    return {"contents": [{"parts": [{"text": f"Say this as {persona}. Right now the feeling is {style}. Text: {text}"}]}],
            "generationConfig": {**gc, "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": TTS_VOICE}}}}}


def tts_gemini(text, style, out_wav):
    order = [_tts["idx"]] if _tts["idx"] is not None else [0, 1]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{TTS_MODEL}:generateContent"
    for idx in order:
        for retry in range(8):
            cur_key = GEMINI_KEYS[retry % len(GEMINI_KEYS)]
            try:
                r = requests.post(url, headers={"x-goog-api-key": cur_key, "Content-Type": "application/json"},
                                  json=_tts_body(idx, text, style), timeout=180)
            except Exception as e:
                print("TTS network error:", str(e)[:120])
                time.sleep(15)
                continue
            if r.status_code == 200:
                try:
                    part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                    with open("tmp.pcm", "wb") as f:
                        f.write(base64.b64decode(part["data"]))
                    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1",
                         "-i", "tmp.pcm", out_wav])
                    _tts["idx"] = idx
                    return True
                except Exception as e:
                    print("TTS response samajh nahi aaya:", e)
                    break
            if r.status_code in (429, 500, 502, 503, 504):
                wait = min(20 + 15 * retry, 75)
                print(f"TTS busy/limit ({r.status_code}), {wait}s ruk kar dobara...")
                time.sleep(wait)
                continue
            print(f"TTS attempt {idx} fail:", r.status_code, r.text[:250])
            break
    return False


def tts_backup(text, out_wav):
    from gtts import gTTS
    gTTS(text, lang="en", tld="co.in").save("tmp.mp3")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", "tmp.mp3", out_wav])


def tts_any(text, style, out_wav, force_backup=False):
    clean = text.replace("*", "")
    if force_backup:
        tts_backup(clean, out_wav)
        return "gtts"
    if tts_gemini(clean, style, out_wav):
        time.sleep(float(CFG.get("tts_gap", 10)))
        return "gemini"
    raise VoiceError("Gemini voice (%s) nahi chali" % TTS_VOICE)


# =====================================================================
#  IMAGES: library -> (Gemini image, paid) -> Pixabay -> khud banai Islamic art
# =====================================================================
W, H = 1080, 1920
PANEL = (36, 520, 1044, 1120)
BAR = (36, 1150, 1044, 1156)
GOLD = (212, 175, 55)
FONT_DIRS = ["/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/", "/usr/share/fonts/TTF/", ""]
AVOID_TAGS = {"man", "woman", "boy", "girl", "child", "children", "people", "person", "face", "portrait", "baby", "men",
              "women", "crowd", "family", "couple", "wedding", "model", "selfie", "praying", "prayer", "worship", "kid"}
_img = {"gemini_dead": False}


def font(name, size):
    for d in FONT_DIRS:
        try:
            return ImageFont.truetype(d + name, size)
        except Exception:
            pass
    try:
        return ImageFont.load_default(size)
    except Exception:
        return ImageFont.load_default()


def star(draw, cx, cy, r, fill):
    pts = []
    for k in range(16):
        ang = math.pi / 8 * k - math.pi / 2
        rad = r if k % 2 == 0 else r * 0.62
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=fill)


def load_lib():
    os.makedirs(IMG_DIR, exist_ok=True)
    if os.path.exists(IMG_INDEX):
        try:
            with open(IMG_INDEX, encoding="utf-8") as f:
                lib = json.load(f)
            lib["items"] = [it for it in lib.get("items", []) if os.path.exists(it["file"])]  # delete kiye hue hata do
            return lib
        except Exception:
            pass
    return {"items": []}


def save_lib(lib):
    os.makedirs(IMG_DIR, exist_ok=True)
    with open(IMG_INDEX, "w", encoding="utf-8") as f:
        json.dump(lib, f, ensure_ascii=False, indent=1)


def clean_tags(tags, query=""):
    out = []
    for t in list(tags or []) + re.findall(r"[a-zA-Z]{4,}", query or ""):
        t = str(t).lower().strip()
        if t and t not in out and t not in {"with", "from", "that", "this", "view", "image", "photo", "shot", "wide", "scene"}:
            out.append(t)
    return out[:8]


def lib_find(lib, tags, used):
    tagset = set(tags[:5])
    best = []
    for it in lib["items"]:
        if it["file"] in used:
            continue
        score = len(tagset & set(it["tags"]))
        if score >= 2 or (score >= 1 and len(tagset) <= 2):
            best.append((score - 0.1 * it.get("uses", 0), it))
    if not best:
        return None
    best.sort(key=lambda x: -x[0])
    return random.choice(best[:3])[1]


def lib_add(lib, path, tags, desc, source, extra=None):
    item = {"file": path, "tags": tags, "desc": desc[:160], "source": source, "uses": 0,
            "created": str(datetime.date.today())}
    if extra:
        item.update(extra)
    lib["items"].append(item)
    return item


def lib_prune(lib):
    mx = int(CFG.get("image_library_max", 300))
    while len(lib["items"]) > mx:
        victim = sorted(lib["items"], key=lambda it: (it.get("uses", 0), it.get("created", "")))[0]
        try:
            os.remove(victim["file"])
        except Exception:
            pass
        lib["items"].remove(victim)


def slug(tags, query):
    base = "-".join(tags[:3]) or re.sub(r"[^a-z]+", "-", (query or "img").lower())[:30]
    return re.sub(r"[^a-z0-9-]+", "", base)[:40] or "img"


def unique_path(base):
    os.makedirs(IMG_DIR, exist_ok=True)
    n = 1
    while os.path.exists(os.path.join(IMG_DIR, f"{base}_{n}.jpg")):
        n += 1
    return os.path.join(IMG_DIR, f"{base}_{n}.jpg")


def gen_gemini_image(query, path):
    if _img["gemini_dead"]:
        return None
    prompt = (f"{query}. Wide 16:9 cinematic composition, rich colour, painterly digital illustration, detailed. "
              "No people, no human figures, no faces, no text, no letters, no calligraphy, no logos.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{IMAGE_MODEL}:generateContent"
    try:
        r = requests.post(url, headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
                          json={"contents": [{"parts": [{"text": prompt}]}],
                                "generationConfig": {"responseModalities": ["IMAGE"],
                                                     "imageConfig": {"aspectRatio": "16:9"}}}, timeout=180)
        if r.status_code != 200:
            print("Gemini image fail:", r.status_code, r.text[:200])
            _img["gemini_dead"] = True
            return None
        for part in r.json()["candidates"][0]["content"]["parts"]:
            inline = part.get("inlineData") or part.get("inline_data")
            if inline:
                Image.open(io.BytesIO(base64.b64decode(inline["data"]))).convert("RGB").save(path, quality=85)
                return path
    except Exception as e:
        print("Gemini image error:", str(e)[:150])
        _img["gemini_dead"] = True
    return None


def fetch_pixabay(query, tags, path, lib):
    if not PIXABAY_KEY:
        return None, None
    have = {it.get("pixabay_id") for it in lib["items"] if it.get("pixabay_id")}
    words = tags[:3] or re.findall(r"[a-zA-Z]{4,}", query)[:3]
    tries = [" ".join(words[:3]), " ".join(words[:2]), words[0] if words else ""]
    for q in [t for t in tries if t]:
        try:
            r = requests.get("https://pixabay.com/api/", params={
                "key": PIXABAY_KEY, "q": q, "image_type": "all", "orientation": "horizontal", "safesearch": "true",
                "min_width": 1000, "per_page": 30}, timeout=60)
            if r.status_code != 200:
                print("Pixabay error:", r.status_code, r.text[:120])
                continue
            hits = [h for h in r.json().get("hits", [])
                    if h["id"] not in have and not ({t.strip().lower() for t in h.get("tags", "").split(",")} & AVOID_TAGS)]
            if not hits:
                continue
            h = random.choice(hits[:6])
            data = requests.get(h["largeImageURL"], timeout=90, headers={"User-Agent": "Mozilla/5.0"})
            data.raise_for_status()
            im = Image.open(io.BytesIO(data.content)).convert("RGB")
            im.thumbnail((1400, 1400))
            im.save(path, quality=82)
            return path, h["id"]
        except Exception as e:
            print("Pixabay image fail:", str(e)[:120])
    return None, None


def make_procedural(path, seed):
    """Key ya internet kuch na ho tab bhi: theme ke rang mein khud banai Islamic geometric/skyline art."""
    rnd = random.Random(seed)
    w, h = 1280, 760
    P, G, S = THEME["panel"], THEME["glow"], THEME["spark"]
    c1 = tuple(min(255, int(x * rnd.uniform(1.4, 2.2)) + 25) for x in G)
    c2 = tuple(int(x * 0.55) for x in P)
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line((0, y, w, y), fill=tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)))
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    step = rnd.choice([100, 130, 160])
    for gy in range(0, h + step, step):
        for gx in range(0, w + step, step):
            off = step // 2 if (gy // step) % 2 else 0
            star(od, gx + off, gy, rnd.randint(22, 38), (255, 232, 180, 26))
    img = Image.alpha_composite(img.convert("RGBA"), ov)
    # chaand
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    mx, my, mr = rnd.randint(160, w - 160), rnd.randint(110, 250), rnd.randint(48, 78)
    md.ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=255)
    md.ellipse((mx - mr + 24, my - mr - 8, mx + mr + 24, my + mr - 8), fill=0)
    img.paste(Image.new("RGBA", (w, h), S + (240,)), (0, 0), mask)
    d = ImageDraw.Draw(img)
    for _ in range(rnd.randint(14, 26)):
        star(d, rnd.randint(20, w - 20), rnd.randint(20, 380), rnd.randint(3, 7), S + (210,))
    # shehar ki skyline
    col = tuple(int(x * 0.32) for x in P) + (255,)
    x = rnd.randint(-40, 10)
    while x < w:
        kind = rnd.choice(["dome", "minaret", "block", "dome"])
        bw = rnd.randint(90, 190)
        top = h - rnd.randint(130, 300)
        if kind == "dome":
            d.rectangle((x, top + 60, x + bw, h), fill=col)
            d.pieslice((x, top - 10, x + bw, top + 130), 180, 360, fill=col)
            d.polygon([(x + bw // 2 - 4, top - 10), (x + bw // 2 + 4, top - 10), (x + bw // 2, top - 46)], fill=col)
        elif kind == "minaret":
            mw = rnd.randint(26, 40)
            d.rectangle((x, top - 80, x + mw, h), fill=col)
            d.polygon([(x - 6, top - 80), (x + mw + 6, top - 80), (x + mw // 2, top - 150)], fill=col)
        else:
            d.rectangle((x, top + 30, x + bw, h), fill=col)
        x += bw + rnd.randint(-10, 18)
    img.convert("RGB").save(path, quality=88)
    return path


def get_scene_image(lib, query, tags, used, seed, day):
    tags = clean_tags(tags, query)
    hit = lib_find(lib, tags, used)
    if hit:
        hit["uses"] = hit.get("uses", 0) + 1
        hit["last_day"] = day
        used.add(hit["file"])
        return hit["file"], "library"
    path = unique_path(slug(tags, query))
    source, extra = None, {}
    if CFG.get("gemini_image") and not _img["gemini_dead"]:
        if gen_gemini_image(query, path):
            source = "gemini"
    if not source:
        p, pid = fetch_pixabay(query, tags, path, lib)
        if p:
            source, extra = "pixabay", {"pixabay_id": pid}
    if not source:
        make_procedural(path, seed)
        source = "procedural"
    it = lib_add(lib, path, tags, query, source, extra)
    it["uses"] = 1
    it["last_day"] = day
    used.add(path)
    return path, source


def prep_scene_image(src, out):
    """Panel ke size mein crop, halka dark (text padhne ke liye), theme ka halka rang."""
    im = Image.open(src).convert("RGB")
    tw, th = 1108, 660
    s = max(tw / im.width, th / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    l, t = (im.width - tw) // 2, (im.height - th) // 2
    im = im.crop((l, t, l + tw, t + th))
    im = ImageEnhance.Brightness(im).enhance(0.55)
    im = Image.blend(im, Image.new("RGB", (tw, th), THEME["panel"]), 0.16)
    im.save(out)
    return out


def make_panel_mask(path="panel_mask.png"):
    pw, ph = PANEL[2] - PANEL[0], PANEL[3] - PANEL[1]
    m = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=30, fill=255)
    m.save(path)


# =====================================================================
#  LAYOUT (Pillow se background + frame)
# =====================================================================
def spaced(draw, cx, y, text, fnt, fill, spacing=6):
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += w + spacing


def make_avatar(logo_path, name, size=84):
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    if logo_path and os.path.exists(logo_path):
        try:
            im = Image.open(logo_path).convert("RGBA")
            s = min(im.size)
            im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2))
            im = im.resize((size, size), Image.LANCZOS)
            mask = Image.new("L", (size, size), 0)
            ImageDraw.Draw(mask).ellipse((0, 0, size - 1, size - 1), fill=255)
            out.paste(im, (0, 0), mask)
            return out
        except Exception as e:
            print("Logo padh nahi paya:", e)
    d = ImageDraw.Draw(out)
    d.ellipse((0, 0, size - 1, size - 1), fill=GOLD + (255,))
    ch = (name.strip("@ ") or "?")[0].upper()
    d.text((size / 2, size / 2), ch, font=font("DejaVuSerif-Bold.ttf", int(size * 0.55)), fill=(60, 8, 8), anchor="mm")
    return out


def draw_pattern(pdr, pw, ph, pattern):
    a1, a2 = (255, 220, 160, 16), (255, 220, 160, 12)
    if pattern == "diamonds":
        step = 80
        for gy in range(-step, ph + step, step):
            for gx in range(-step, pw + step, step):
                pdr.polygon([(gx, gy - 30), (gx + 30, gy), (gx, gy + 30), (gx - 30, gy)], outline=a1, width=2)
    elif pattern == "dots":
        for gy in range(0, ph + 40, 44):
            for gx in range(0, pw + 40, 44):
                off = 22 if (gy // 44) % 2 else 0
                pdr.ellipse((gx + off - 4, gy - 4, gx + off + 4, gy + 4), fill=a1)
    elif pattern == "waves":
        for gy in range(10, ph, 36):
            pts = [(x, gy + 9 * math.sin(x / 38 + gy / 20)) for x in range(0, pw + 10, 10)]
            pdr.line(pts, fill=a1, width=2)
    else:
        step = 96
        for gy in range(0, ph + step, step):
            for gx in range(0, pw + step, step):
                star(pdr, gx, gy, 30, a1)
                star(pdr, gx + step // 2, gy + step // 2, 14, a2)


def make_background(day, pattern="stars", glow_y=0, path="bg.png", frame_path="frame.png"):
    series, handle = CFG["series"], CFG["handle"]
    img = Image.new("RGB", (W, H), THEME["canvas"])
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((-200, 380 + glow_y, W + 200, 1260 + glow_y), fill=THEME["glow"])
    img = ImageChops.add(img, glow.filter(ImageFilter.GaussianBlur(160)))
    d = ImageDraw.Draw(img)

    d.text((W / 2, 330), f"DAY {day}", font=font("DejaVuSerif-Bold.ttf", 120), fill=GOLD, anchor="mm")
    spaced(d, W / 2, 410, series.upper(), font("DejaVuSans-Bold.ttf", 28), (225, 205, 160), 9)
    star(d, W / 2, 470, 12, GOLD)
    d.line((W / 2 - 150, 470, W / 2 - 30, 470), fill=GOLD, width=2)
    d.line((W / 2 + 30, 470, W / 2 + 150, 470), fill=GOLD, width=2)

    x0, y0, x1, y1 = PANEL
    pw, ph = x1 - x0, y1 - y0
    P = THEME["panel"]
    panel = Image.new("RGBA", (pw, ph), P + (255,))
    pd = ImageDraw.Draw(panel)
    for yy in range(ph):
        t = 1 - abs(yy - ph / 2) / (ph / 2)
        pd.line((0, yy, pw, yy), fill=(min(255, int(P[0] + 12 * t)), min(255, int(P[1] + 12 * t)),
                                       min(255, int(P[2] + 12 * t)), 255))
    pat = Image.new("RGBA", (pw, ph), (0, 0, 0, 0))
    draw_pattern(ImageDraw.Draw(pat), pw, ph, pattern)
    panel = Image.alpha_composite(panel, pat)
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, pw - 1, ph - 1), radius=30, fill=255)
    img.paste(panel.convert("RGB"), (x0, y0), mask)
    d = ImageDraw.Draw(img)

    d.rounded_rectangle(BAR, radius=3, fill=(60, 40, 40))

    pill_w, pill_h = 600, 116
    px0, py0 = (W - pill_w) // 2, 1262
    d.rounded_rectangle((px0, py0, px0 + pill_w, py0 + pill_h), radius=58, fill=(26, 20, 22),
                        outline=(70, 52, 40), width=2)
    ring = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((0, 0, 95, 95), outline=GOLD + (255,), width=3)
    img.paste(ring, (px0 + 14, py0 + 10), ring)
    av = make_avatar(find_asset("logo.png"), CFG["display_name"], 84)
    img.paste(av, (px0 + 20, py0 + 16), av)
    d.text((px0 + 128, py0 + 34), handle, font=font("DejaVuSans-Bold.ttf", 34), fill=(245, 245, 245), anchor="lm")
    d.text((px0 + 128, py0 + 78), CFG["tagline"], font=font("DejaVuSans.ttf", 25), fill=(160, 150, 150), anchor="lm")
    spaced(d, W / 2, 1480, "ROZ EK NAYA FACT", font("DejaVuSans-Bold.ttf", 26), (150, 125, 90), 8)
    star(d, W / 2, 1545, 10, GOLD)
    img.save(path)

    # frame (sunehri patli line) alag layer, taaki image ke upar bhi dikhe
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fr)
    fd.rounded_rectangle((x0 + 16, y0 + 16, x1 - 17, y1 - 17), radius=18, outline=GOLD + (190,), width=2)
    for cx, cy in ((x0 + 16, y0 + 16), (x1 - 17, y0 + 16), (x0 + 16, y1 - 17), (x1 - 17, y1 - 17)):
        star(fd, cx, cy, 11, GOLD + (255,))
    fr.save(frame_path)
    make_panel_mask()
    return path


# =====================================================================
#  CAPTION TEXT: alag-alag jagah, alag-alag size, khaas shabd bade aur sunehre
# =====================================================================
FONT_SERIF = os.environ.get("CAPTION_FONT", "DejaVu Serif")
LIGHT = "&H00F2F2F2&"
UNSPOKEN = "&H78F2F2F2&"     # abhi na bole gaye shabd: halke/aadhe-saaf
CREAM = "&H00A0CDE1&"
GOLD_ASS = "&H0037AFD4&"

TEMPLATES = {
    "center":   dict(an=5, x=540, y=700, size=74, ml=110, mr=110),
    "topleft":  dict(an=7, x=96, y=585, size=64, ml=96, mr=330),
    "botleft":  dict(an=1, x=96, y=1075, size=56, ml=96, mr=420),
    "topright": dict(an=9, x=984, y=585, size=60, ml=330, mr=96),
    "big":      dict(an=5, x=540, y=770, size=100, ml=100, mr=100),
}
_last_tpl = {"name": None}


def ass_time(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{(cs // 6000) % 60:02d}:{(cs // 100) % 60:02d}.{cs % 100:02d}"


def parse_words(speech):
    out, emph = [], False
    for tok in speech.replace("{", "").replace("}", "").replace("\\", "").split():
        starts = tok.startswith("*")
        ends = tok.rstrip(".,!?;:)\"'\u2026").endswith("*")
        clean = tok.replace("*", "")
        if not clean:
            continue
        if starts:
            emph = True
        out.append((clean, emph))
        if ends:
            emph = False
    return out


def make_pages(words, max_words=5):
    pages, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (w[0].endswith((".", "?", "!")) and len(cur) >= 3):
            pages.append(cur)
            cur = []
    if cur:
        if pages and len(cur) == 1:
            pages[-1] += cur
        else:
            pages.append(cur)
    return pages


def choose_template(nwords):
    if nwords <= 3:
        name = "big"
    else:
        opts = [k for k in ("center", "topleft", "botleft", "topright", "center") if k != _last_tpl["name"]]
        name = random.choice(opts)
    _last_tpl["name"] = name
    return TEMPLATES[name]


ASS_HEAD = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
            "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, "
            "Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n")
ASS_EVENTS = "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"


def make_scene_ass(speech, speech_dur, total_dur, path):
    words = parse_words(speech)
    pages = make_pages(words)
    total_chars = sum(len(w) + 1 for w, _ in words) or 1
    styles = (f"Style: T,{FONT_SERIF},70,{LIGHT},{UNSPOKEN},&H00000000,&H80000000,"
              "-1,0,0,0,100,100,2,0,1,3,1,5,110,110,0,1\n")
    t, lines = 0.1, []
    for k, pg in enumerate(pages):
        tpl = choose_template(len(pg))
        size = tpl["size"]
        pchars = sum(len(w) + 1 for w, _ in pg)
        pdur = speech_dur * pchars / total_chars
        end = total_dur - 0.02 if k == len(pages) - 1 else t + pdur
        txt = ""
        for w, em in pg:
            cs = max(5, int(round(pdur * (len(w) + 1) / pchars * 100)))
            fs = int(size * 1.45) if em else size
            col = GOLD_ASS if em else LIGHT
            txt += "{\\k%d\\fs%d\\1c%s}%s " % (cs, fs, col, w.upper())
        x, y, an = tpl["x"], tpl["y"], tpl["an"]
        anim = random.choice(["pop", "slide", "fade"])
        if anim == "pop":
            eff = "{\\an%d\\pos(%d,%d)\\fscx60\\fscy60\\fad(120,0)\\t(0,260,\\fscx100\\fscy100)}" % (an, x, y)
        elif anim == "slide":
            eff = "{\\an%d\\move(%d,%d,%d,%d,0,300)\\fad(120,0)}" % (an, x, y + 55, x, y)
        else:
            eff = "{\\an%d\\pos(%d,%d)\\fad(220,0)}" % (an, x, y)
        lines.append(f"Dialogue: 0,{ass_time(t)},{ass_time(end)},T,,{tpl['ml']},{tpl['mr']},0,,{eff}{txt.strip()}")
        t += pdur
    with open(path, "w", encoding="utf-8") as f:
        f.write(ASS_HEAD + styles + ASS_EVENTS + "\n".join(lines) + "\n")


def fmt_ms(sec):
    sec = max(0, int(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def make_progress_ass(total, path="prog.ass"):
    styles = (f"Style: C,DejaVu Sans,30,{CREAM},&H000000FF,&H00000000,&H00000000,"
              "-1,0,0,0,100,100,1,0,1,0,0,7,0,0,0,1\n")
    bx0, by0, bx1, by1 = BAR
    bw, bh = bx1 - bx0, by1 - by0
    ms = int(total * 1000)
    lines = [
        f"Dialogue: 1,{ass_time(0)},{ass_time(total)},C,,0,0,0,,"
        "{\\an7\\pos(%d,%d)\\1c%s\\bord0\\shad0\\p1\\fscx1\\t(0,%d,\\fscx100)}m 0 0 l %d 0 %d %d 0 %d{\\p0}"
        % (bx0, by0, GOLD_ASS, ms, bw, bw, bh, bh)
    ]
    for sec in range(int(total) + 1):
        a, b = sec, min(sec + 1, total)
        if b <= a:
            break
        remain = math.ceil(total - sec)
        lines.append(f"Dialogue: 2,{ass_time(a)},{ass_time(b)},C,,0,0,0,,"
                     "{\\an7\\pos(%d,%d)}%s" % (bx0, by1 + 14, fmt_ms(sec)))
        lines.append(f"Dialogue: 2,{ass_time(a)},{ass_time(b)},C,,0,0,0,,"
                     "{\\an9\\pos(%d,%d)}-%s" % (bx1, by1 + 14, fmt_ms(remain)))
    with open(path, "w", encoding="utf-8") as f:
        f.write(ASS_HEAD + styles + ASS_EVENTS + "\n".join(lines) + "\n")


# =====================================================================
#  ANIMATION: girti pankhudiyan / chamakte sitare (seamless loop)
# =====================================================================
def make_particles(path="particles.mp4", kind="both", seed=11, seconds=8, fps=24):
    import random as _r
    rnd = _r.Random(seed)
    pw, ph = 540, 960
    panel = (18, 260, 522, 560)
    petal_c, spark_c = THEME["petal"], THEME["spark"]

    def flower(size):
        S = size * 8
        c = S / 2
        mask = Image.new("L", (S, S), 0)
        for k in range(5):
            p = Image.new("L", (S, S), 0)
            ImageDraw.Draw(p).ellipse((c - S * 0.15, c - S * 0.47, c + S * 0.15, c - S * 0.03), fill=255)
            mask = ImageChops.lighter(mask, p.rotate(k * 72, center=(c, c), resample=Image.BILINEAR))
        centre = Image.new("L", (S, S), 0)
        ImageDraw.Draw(centre).ellipse((c - S * 0.07, c - S * 0.07, c + S * 0.07, c + S * 0.07), fill=255)
        n = size * 2
        mask, centre = mask.resize((n, n), Image.LANCZOS), centre.resize((n, n), Image.LANCZOS)
        rgb = Image.new("RGB", (n, n), petal_c)
        rgb.paste(Image.new("RGB", (n, n), spark_c), (0, 0), centre)
        return rgb, mask

    def sparkle(size):
        n = size * 4
        S = n * 4
        c = S / 2
        big = Image.new("L", (S, S), 0)
        ImageDraw.Draw(big).polygon(
            [(c, c - size * 7.2), (c + size * 1.4, c - size * 1.4), (c + size * 7.2, c), (c + size * 1.4, c + size * 1.4),
             (c, c + size * 7.2), (c - size * 1.4, c + size * 1.4), (c - size * 7.2, c), (c - size * 1.4, c - size * 1.4)],
            fill=255)
        mask = big.resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.5))
        return Image.new("RGB", (n, n), spark_c), mask

    items = []
    if kind in ("both", "flowers"):
        for _ in range(16):
            items.append(dict(kind="petal", spr=flower(rnd.randint(7, 13)), x0=rnd.uniform(0, pw), y0=rnd.uniform(0, ph),
                              k=rnd.choice([1, 1, 2]), amp=rnd.uniform(18, 46), sw=rnd.choice([1, 2]),
                              ph=rnd.uniform(0, 6.28), rot0=rnd.uniform(0, 360), rot=rnd.choice([-1, 1, 1]),
                              alpha=rnd.uniform(0.7, 1.0)))
    for _ in range(26 if kind != "sparkles" else 40):
        items.append(dict(kind="spark", spr=sparkle(rnd.randint(1, 3)), x0=rnd.uniform(0, pw), y0=rnd.uniform(0, ph),
                          n=rnd.choice([2, 3, 4]), ph=rnd.uniform(0, 6.28), drift=rnd.choice([0, 1])))
    margin = 60
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{pw}x{ph}",
           "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(seconds * fps):
        u = f / (seconds * fps)
        img = Image.new("RGB", (pw, ph), (0, 0, 0))
        for it in items:
            rgb, mask = it["spr"]
            if it["kind"] == "petal":
                y = (it["y0"] + it["k"] * (ph + 2 * margin) * u) % (ph + 2 * margin) - margin
                x = it["x0"] + it["amp"] * math.sin(2 * math.pi * it["sw"] * u + it["ph"])
                ang = it["rot0"] + it["rot"] * 360 * u
                rgb = rgb.rotate(ang, resample=Image.BILINEAR, expand=True)
                mask = mask.rotate(ang, resample=Image.BILINEAR, expand=True)
                fac = it["alpha"]
            else:
                drift = (it["drift"] * 40 * u) if it["drift"] else 0
                y = (it["y0"] - drift) % ph
                x = it["x0"]
                fac = 0.12 + 0.88 * (0.5 + 0.5 * math.sin(2 * math.pi * it["n"] * u + it["ph"]))
            if panel[0] < x < panel[2] and panel[1] < y < panel[3]:
                fac *= 0.35
            m = mask.point(lambda v, fac=fac: int(v * fac))
            img.paste(rgb, (int(x - rgb.width / 2), int(y - rgb.height / 2)), m)
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("particles video nahi bani")
    return path


# =====================================================================
#  SCENES -> VIDEO
# =====================================================================
STICKER_ANIMS = ["slide", "rise", "fade"]


def build_scene(i, sc, force_backup=False):
    src = f"v{i}.wav"
    engine = tts_any(sc["speech"], sc.get("emotion_en", "warm and clear"), src, force_backup)
    speed = float(CFG.get("voice_speed", 1.1))
    pause = max(0.1, min(float(sc.get("pause_after", 0.2)), 0.6))
    speech_dur = dur_of(src) / speed + 0.1
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ar", "44100", "-ac", "2",
         "-af", f"atempo={speed},adelay=100|100,apad=pad_dur={pause}", f"a{i}.wav"])
    dur = dur_of(f"a{i}.wav")
    make_scene_ass(sc["speech"], speech_dur, dur, f"s{i}.ass")

    def loop_in(path):
        return ["-loop", "1", "-framerate", "30", "-t", f"{dur:.2f}", "-i", path]

    cmd = ["ffmpeg", "-y", "-loglevel", "error"] + loop_in("bg.png")
    n, cur, fc = 1, "0:v", ""
    img_file = None
    if sc.get("image") and os.path.exists(sc["image"]):
        try:
            img_file = prep_scene_image(sc["image"], f"simg{i}.png")
        except Exception as e:
            print("Scene image prep fail:", str(e)[:100])
    if img_file:
        i_img, i_mask = n, n + 1
        cmd += loop_in(img_file) + loop_in("panel_mask.png")
        n += 2
        kbx = f"50*t/{dur:.2f}" if i % 2 == 0 else f"50-50*t/{dur:.2f}"
        kby = f"30*t/{dur:.2f}" if (i // 2) % 2 == 0 else f"30-30*t/{dur:.2f}"
        fc += (f"[{i_img}:v]crop=1008:600:x='{kbx}':y='{kby}',format=rgba[kb];"
               f"[{i_mask}:v]format=gray[mk];[kb][mk]alphamerge[kbm];"
               f"[{cur}][kbm]overlay=36:520:format=auto[o1];")
        cur = "o1"
    i_fr = n
    cmd += loop_in("frame.png")
    n += 1
    fc += f"[{cur}][{i_fr}:v]overlay=0:0:format=auto[o2];"
    cur = "o2"
    sticker = find_asset(sc.get("sticker"))
    if sticker:
        anim = STICKER_ANIMS[i % len(STICKER_ANIMS)]
        bob = "5*sin(2*PI*t/2.4)"
        if anim == "slide":
            ox, oy = "1016-w+330*max(0,1-t/0.45)", f"826+{bob}"
        elif anim == "rise":
            ox, oy = "1016-w", f"826+300*max(0,1-t/0.45)+{bob}"
        else:
            ox, oy = "1016-w", f"826+{bob}"
        i_st = n
        cmd += loop_in(sticker)
        n += 1
        fc += (f"[{i_st}:v]scale=-1:280:flags=lanczos,format=rgba,fade=t=in:st=0.05:d=0.3:alpha=1[st];"
               f"[{cur}][st]overlay=x='{ox}':y='{oy}':format=auto[o3];")
        cur = "o3"
    cmd += ["-i", f"a{i}.wav"]
    i_a = n
    fc += f"[{cur}]subtitles=s{i}.ass,format=yuv420p[v]"
    cmd += ["-filter_complex", fc, "-map", "[v]", "-map", f"{i_a}:a", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-t", f"{dur:.2f}", f"sc{i}.mp4"]
    run(cmd)
    return dur, engine


def make_ambient(total, out="ambient.wav"):
    d = f"{total + 3:.1f}"
    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for fr in (110, 164.81, 220, 277.18):
        cmd += ["-f", "lavfi", "-i", f"sine=frequency={fr}:duration={d}"]
    cmd += ["-filter_complex",
            "[0][1][2][3]amix=inputs=4:normalize=0,tremolo=f=0.2:d=0.6,lowpass=f=800,"
            "aecho=0.8:0.7:700|1100:0.4|0.3,volume=0.6[a]",
            "-map", "[a]", "-ar", "44100", "-ac", "2", out]
    run(cmd)
    return out


def pick_music(total):
    files = glob.glob("music/*.mp3") + glob.glob("music/*.wav") + glob.glob("music/*.m4a") + glob.glob("*.mp3")
    if files:
        m = random.choice(files)
        print("Music:", m)
        return m
    print("Music file nahi mili, halka ambient music bana rahe hain.")
    return make_ambient(total)


def final_pass(inp, out, particles_kind="both", seed=11):
    total = dur_of(inp)
    make_progress_ass(total)
    music = pick_music(total)
    vol = float(CFG.get("music_volume", 0.09))
    parts = None
    if CFG.get("animation", True):
        try:
            parts = make_particles(kind=particles_kind, seed=seed)
        except Exception as e:
            print("Animation nahi ban paya, bina animation ke aage badh rahe hain:", str(e)[:150])
    audio_fc = (f"[1:a]volume={vol},atrim=0:{total:.2f},afade=t=in:d=1.5,afade=t=out:st={max(total - 2, 0):.2f}:d=2[m];"
                "[0:a][m]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=9[a];")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", inp, "-stream_loop", "-1", "-i", music]
    if parts:
        cmd += ["-stream_loop", "-1", "-i", parts]
        video_fc = ("[0:v]subtitles=prog.ass,format=gbrp[b];[2:v]scale=1080:1920:flags=bilinear,format=gbrp[p];"
                    "[b][p]blend=all_mode=screen:all_opacity=0.9:shortest=1,format=yuv420p[v]")
    else:
        video_fc = "[0:v]subtitles=prog.ass[v]"
    cmd += ["-filter_complex", audio_fc + video_fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
            "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-t", f"{total:.2f}", out]
    run(cmd)


def build_reel(scenes, day, style, out="reel.mp4"):
    make_background(day, pattern=style["pattern"], glow_y=style["glow_y"])
    engines = []
    try:
        for i, sc in enumerate(scenes):
            _, eng = build_scene(i, sc, force_backup=False)
            engines.append(eng)
    except VoiceError as e:
        if CFG.get("voice_backup", "skip") == "gtts":
            print(str(e), "- ek jaisi awaaz ke liye poori reel gTTS (backup) se bana rahe hain.")
            engines = []
            for i, sc in enumerate(scenes):
                _, eng = build_scene(i, sc, force_backup=True)
                engines.append(eng)
        else:
            raise SystemExit(f"{e}. Alag/robotic awaaz na aaye, isliye aaj ka video nahi bana. "
                             "Kal dobara chalega (ya 'voice_backup': 'gtts' set karo).")
    with open("list.txt", "w") as f:
        for i in range(len(scenes)):
            f.write(f"file 'sc{i}.mp4'\n")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "raw.mp4"])
    final_pass("raw.mp4", out, particles_kind=style["particles"], seed=style["seed"])
    print("Voice engines:", engines)
    return out


# =====================================================================
#  SCRIPT -> SCENE LIST (hook, opening, story, cta) + images
# =====================================================================
def assemble_scenes(script, day):
    single = str(CFG.get("sticker_mode", "single")).lower() == "single"
    char = CFG.get("character")
    rs = CFG["role_stickers"]
    name, series = CFG["display_name"], CFG["series"]
    opening = " ".join([CFG["salam_text"], CFG["intro_text"].format(name=name, series=series),
                        CFG["day_text"].format(day=day), CFG["lead_text"]])
    hook = script["hook"]
    scenes = [
        {"kind": "hook", "speech": hook["speech"], "emotion_en": hook.get("emotion_en", "mysterious and curious"),
         "pause_after": 0.35, "sticker": char if single else rs.get("hook"),
         "image_query": hook.get("image_query", ""), "image_tags": hook.get("image_tags", [])},
        {"kind": "opening", "speech": opening, "emotion_en": "warm, friendly and welcoming", "pause_after": 0.25,
         "sticker": char if single else rs.get("opening")},
    ]
    last = None
    for sc in script["scenes"]:
        if single:
            pick = char
        else:
            options = CFG["mood_stickers"].get(sc.get("mood", "neutral"), CFG["mood_stickers"]["neutral"])
            options = [o for o in options if o != last] or options
            pick = random.choice(options)
            last = pick
        scenes.append({"kind": "story", "speech": sc["speech"], "emotion_en": sc.get("emotion_en", "warm and clear"),
                       "pause_after": sc.get("pause_after", 0.2), "sticker": pick,
                       "image_query": sc.get("image_query", ""), "image_tags": sc.get("image_tags", [])})
    scenes.append({"kind": "cta", "speech": CFG["cta_text"], "emotion_en": "warm, proud and inviting",
                   "pause_after": 0.3, "sticker": char if single else rs.get("cta")})
    return scenes


def attach_images(scenes, day, seed):
    """Har scene ke bol ke hisaab se image: library -> (Gemini) -> Pixabay -> khud banai art."""
    if not CFG.get("scene_images", True):
        return []
    lib = load_lib()
    used, names = set(), []
    for k, sc in enumerate(scenes):
        try:
            if sc["kind"] in ("hook", "story") and (sc.get("image_query") or sc.get("image_tags")):
                path, src = get_scene_image(lib, sc.get("image_query", ""), sc.get("image_tags", []), used, seed + k, day)
                sc["image"] = path
                names.append(f"{os.path.basename(path)} ({src})")
            else:  # opening / cta: khud banai theme-art (library mein nahi bharti)
                p = os.path.join("tmp_art_%d.jpg" % k)
                sc["image"] = make_procedural(p, seed * 7 + k)
        except Exception as e:
            print("Scene image fail, bina image ke:", str(e)[:150])
            sc["image"] = None
    lib_prune(lib)
    save_lib(lib)
    print("Images:", names)
    return names


# =====================================================================
#  AUTO-POST: Instagram (Reel + Story) aur YouTube (Shorts)
# =====================================================================
def post_instagram(video_path, caption, media_type="REELS"):
    uid = os.environ.get("IG_USER_ID", "").strip()
    tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not (uid and tok):
        print("Instagram: IG_USER_ID / IG_ACCESS_TOKEN secret nahi mile, auto-post skip.")
        return None
    payload = {"media_type": media_type, "upload_type": "resumable", "access_token": tok}
    if media_type == "REELS":
        payload["caption"] = caption[:2150]
        if CFG.get("instagram_ai_label", True):
            payload["is_ai_generated"] = "true"
    r = requests.post(f"{META_BASE}/{uid}/media", data=payload, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"Instagram {media_type} container nahi bana: {r.status_code} {r.text[:300]}")
    j = r.json()
    cid = j["id"]
    up = j.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{META_VERSION}/{cid}"
    size = os.path.getsize(video_path)
    with open(video_path, "rb") as f:
        r = requests.post(up, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)},
                          data=f, timeout=600)
    if r.status_code != 200:
        raise RuntimeError(f"Instagram video upload fail: {r.status_code} {r.text[:300]}")
    status = ""
    for _ in range(60):
        time.sleep(10)
        s = requests.get(f"{META_BASE}/{cid}", params={"fields": "status_code,status", "access_token": tok}, timeout=60)
        status = s.json().get("status_code", "")
        print(f"Instagram {media_type} processing:", status)
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram processing fail: {s.text[:300]}")
    if status != "FINISHED":
        raise RuntimeError("Instagram processing time par khatam nahi hui")
    p = requests.post(f"{META_BASE}/{uid}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60)
    if p.status_code != 200:
        raise RuntimeError(f"Instagram publish fail: {p.status_code} {p.text[:300]}")
    mid = p.json().get("id")
    print(f"Instagram par {media_type} post ho gaya. Media id:", mid)
    return mid


def post_youtube(video_path, title, description, tags):
    raw = os.environ.get("YT_TOKEN", "").strip()
    if not raw:
        print("YouTube: YT_TOKEN secret nahi mila, auto-post skip.")
        return None
    from google.oauth2.credentials import Credentials
    from google.auth.transport.requests import Request
    from googleapiclient.discovery import build
    from googleapiclient.http import MediaFileUpload
    scopes = ["https://www.googleapis.com/auth/youtube.upload", "https://www.googleapis.com/auth/youtube.readonly"]
    creds = Credentials.from_authorized_user_info(json.loads(raw), scopes)
    if not creds.valid:
        creds.refresh(Request())
    yt = build("youtube", "v3", credentials=creds)
    body = {"snippet": {"title": title[:100], "description": description[:4900], "tags": tags[:15],
                        "categoryId": "27", "defaultLanguage": "hi"},
            "status": {"privacyStatus": CFG.get("youtube_privacy", "public"), "selfDeclaredMadeForKids": False}}
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(video_path, mimetype="video/mp4", resumable=True))
    resp = None
    while resp is None:
        _, resp = req.next_chunk()
    print("YouTube par upload ho gaya: https://youtube.com/watch?v=" + resp["id"])
    return resp["id"]


# =====================================================================
#  MAIN
# =====================================================================
def valid(cand):
    try:
        hook_words = len(cand["hook"]["speech"].split())
        story_words = sum(len(s["speech"].split()) for s in cand["scenes"])
        n = len(cand["scenes"])
        ok = 7 <= hook_words <= 18 and 40 <= story_words <= 85 and 4 <= n <= 8
        if not ok:
            print(f"Script ki lambai theek nahi (hook {hook_words}, story {story_words} shabd, {n} scenes), dobara...")
        return ok
    except Exception as e:
        print("Script ka format galat:", e)
        return False


def main():
    data = load_data()
    try:
        refresh_metrics(data)
        update_learning(data)
    except Exception as e:
        print("Metrics/learning step fail (video phir bhi banega):", str(e)[:150])

    n = len(data["videos"])
    day = int(CFG["start_day"]) + n
    theme = pick_theme(data)
    set_theme(theme)
    style = {"pattern": random.choice(PATTERNS), "glow_y": random.choice([-120, 0, 140]),
             "particles": random.choice(["both", "flowers", "sparkles", "both"]), "seed": random.randint(1, 10 ** 6)}
    category = choose_category(data)
    region = random.choice(REGIONS)
    recent = [v["topic"] for v in data["videos"][-80:]]
    hint = performance_hint(data)
    print(f"Day {day} | theme={theme} pattern={style['pattern']} | category={category[:40]} | region={region}")

    script = None
    for _ in range(5):
        try:
            cand = make_script(category, recent, region, hint)
            if not valid(cand):
                continue
            check = fact_check(cand)
        except Exception as e:
            print("Is koshish mein script/fact-check fail:", str(e)[:200])
            continue
        print("Fact-check:", check)
        if check.get("ok"):
            script = cand
            break
    if not script:
        raise SystemExit("5 koshish ke baad bhi script lambai/fact-check pass nahi hui. Aaj video nahi bana. "
                         "Kal dobara chalega.")

    print("Topic:", script["topic"])
    scenes = assemble_scenes(script, day)
    image_names = attach_images(scenes, day, style["seed"])
    build_reel(scenes, day, style)

    tags = list(script.get("hashtags", []))
    if "#IslamicFacts" not in tags:
        tags.insert(0, "#IslamicFacts")
    caption = (f"Day {day} | {script['topic']}\n\n{script['caption']}\n\nSource: {script['source_note']}\n\n"
               f"Follow: {CFG['handle']}\n\n" + " ".join(tags))
    with open("caption.txt", "w", encoding="utf-8") as f:
        f.write(caption)
    with open("script_review.txt", "w", encoding="utf-8") as f:
        f.write(f"DAY {day}\nTOPIC: {script['topic']}\nCATEGORY: {category}\nTHEME: {theme}\n"
                f"SOURCE: {script['source_note']}\nIMAGES: {image_names}\n\n")
        f.write("\n".join(f"{k + 1}. {s['speech']}" for k, s in enumerate(scenes)))

    posted = {}
    if not os.environ.get("NO_POST"):
        if CFG.get("post_instagram", True):
            try:
                posted["instagram"] = post_instagram("reel.mp4", caption)
                if posted["instagram"] and CFG.get("post_story", True):
                    try:
                        posted["story"] = post_instagram("reel.mp4", "", media_type="STORIES")
                    except Exception as e:
                        print("STORY POST FAIL (reel post ho chuka hai):", e)
            except Exception as e:
                print("INSTAGRAM POST FAIL (video artifact mein save hai, manual daal sakte ho):", e)
        if CFG.get("post_youtube", False):
            try:
                yt_title = f"{script['topic']} | Day {day} #Shorts"
                posted["youtube"] = post_youtube("reel.mp4", yt_title, caption, [t.lstrip("#") for t in tags])
            except Exception as e:
                print("YOUTUBE POST FAIL (video artifact mein save hai, manual daal sakte ho):", e)

    data["videos"].append({"date": str(datetime.date.today()), "day": day, "topic": script["topic"],
                           "category": category, "region": region, "theme": theme, "pattern": style["pattern"],
                           "hook": script["hook"]["speech"], "source_note": script["source_note"],
                           "facts": " ".join(sc["speech"].replace("*", "") for sc in script["scenes"])[:900],
                           "images": image_names, "posted": posted})
    save_data(data)


if __name__ == "__main__":
    main()

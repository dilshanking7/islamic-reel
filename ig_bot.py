import os, json, random, subprocess, datetime, base64, time, glob, math, sys, re, io, difflib
import requests
import common as cm
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageEnhance

# =====================================================================
#  SETTINGS  (inhe badalna ho toh ig_config.json badlo, code nahi)
# =====================================================================
GEMINI_KEYS = [k.strip() for k in (os.environ.get("GEMINI_API_KEY", ""), os.environ.get("GEMINI_API_KEY2", "")) if k and k.strip()]
if not GEMINI_KEYS:
    raise SystemExit("GEMINI_API_KEY secret nahi mila.")
_keyi = {"i": 0}


def gkey():
    return GEMINI_KEYS[_keyi["i"] % len(GEMINI_KEYS)]


def rotate_key():
    """Ek key ki limit khatam ho toh doosri key par chale jaata hai (agar do key hain)."""
    if len(GEMINI_KEYS) > 1:
        _keyi["i"] += 1
        print(f"Gemini key #{_keyi['i'] % len(GEMINI_KEYS) + 1} par switch kiya (limit/quota).")
        return True
    return False
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")
TTS_MODEL = os.environ.get("TTS_MODEL", "gemini-3.8-flash-lite-tts")
TTS_VOICE = os.environ.get("TTS_VOICE", "Arlo")
IMAGE_MODEL = os.environ.get("IMAGE_MODEL", "gemini-2.5-flash-image")
PIXABAY_KEY = os.environ.get("PIXABAY_API_KEY", "").strip()
META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
DATA_FILE = "ig_data.json"
GENERATED_TOPICS_FILE = os.path.join("data", "generated_topics_log.json")
IMG_DIR = "images"
IMG_INDEX = os.path.join(IMG_DIR, "index.json")

DEFAULT_CFG = {
    "handle": "@dilshan.islamicfacts",
    "display_name": "Dilshan",
    "series": "Islamic Facts",
    "tagline": "Roz ek naya Islamic fact",
    "start_day": 1,
    "salam_text": "Assalamualaikum dosto!",
    "max_seconds": 58,                 # thodi lambi kahani ke liye 58s (Meta ke liye safe limit)
    "intro_text": "Main hoon {name}, ye hai {series}.",
    "day_text": "Aaj Day {day}.",
    "lead_text": "Chaliye shuru karte hain.",
    "cta_text": "Daily Islamic reminders ke liye follow karein",
    "cta_text_backup": "Aisi aur videos ke liye page ko follow karein, comment mein apni baat zaroor likhein aur ye reel kisi ko bhi share kar dein.",
    "ambient_fallback": False,         # True = asli music na ho tab banawati music (iski wajah se hiss aa sakti hai)
    "thumb_offset_ms": 1500,           # Reel ka cover is millisecond wale frame se banega
    "tts_style_prefix": "Speak as one consistent Indian male narrator in natural Indian Hindi/Hinglish. Use native Indian pronunciation for every Hindi and English word, a calm conversational delivery, and a slightly relaxed pace. Do not switch accent or voice style.", # consistent Indian narration style
    "hashtags_max": 12,
    "gate_keyword": "NOTES",
    "music_volume": 0.09,
    "theme": "random",                # "random" = har video alag rang, ya emerald/maroon/midnight/brown/plum
    "animation": True,
    "voice_speed": 1.05,
    "voice_style": ("a consistent warm Indian male narrator, natural Indian Hindi/Hinglish accent, "
                    "clear native-sounding Hindi pronunciation, calm conversational storytelling, "
                    "slightly relaxed pace, no foreign or exaggerated English accent"),
    "voice_backup": "skip",
    "tts_gap": 10,
    "sticker_mode": "multi",           # "multi" = scene ke bhaav ke hisaab se alag-alag character, "single" = ek hi
    "fact_check": "warn",              # "warn" = galti dikhe toh bhi video banega (log mein warning), "block" = rok dega, "off"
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
    "charcoal": dict(canvas=(12, 12, 14), glow=(48, 48, 54), panel=(58, 58, 64), petal=(230, 225, 210), spark=(255, 220, 150)),
    "brown": dict(canvas=(14, 9, 6), glow=(84, 52, 28), panel=(92, 58, 34), petal=(255, 215, 170), spark=(255, 225, 150)),
    "plum": dict(canvas=(12, 5, 14), glow=(76, 22, 84), panel=(70, 20, 70), petal=(255, 200, 235), spark=(255, 225, 160)),
    "teal": dict(canvas=(3, 12, 16), glow=(8, 70, 84), panel=(10, 62, 74), petal=(200, 245, 235), spark=(255, 230, 160)),
    "sand": dict(canvas=(18, 13, 8), glow=(120, 88, 40), panel=(122, 90, 48), petal=(255, 235, 200), spark=(255, 240, 190)),
}
THEME = THEMES["emerald"]
THEME_CYCLE = list(THEMES.keys())
PATTERNS = ["stars", "diamonds", "dots", "waves"]


def set_theme(name):
    global THEME
    THEME = THEMES.get(name, THEMES["emerald"])


def pick_theme(data):
    want = str(CFG.get("theme", "random")).lower()
    if want in THEMES:
        return want
    recent = [v.get("theme") for v in data["videos"][-2:]]
    opts = [t for t in THEME_CYCLE if t not in recent] or THEME_CYCLE
    return random.choice(opts)


CATEGORIES = [
    "dua_fazilat: Quranic duas, authentic supplications, meanings, contexts and established virtues",
    "islamic_historical_fact: documented Islamic history, people, places, discoveries and events across the world",
    "prophetic_sunnah: practical Sunnah established by authentic hadith, with exact references",
    "islamic_calendar_occasion: Hijri calendar, Islamic months and date-relevant occasions based on today's date",
]
REGIONS = ["Ajmer Sharif, Rajasthan", "Kichhauchha Sharif, Uttar Pradesh", "Nizamuddin Dargah, Delhi",
           "Fatehpur Sikri, Uttar Pradesh", "Taj Mahal, Agra", "Qutb Minar, Delhi", "Jama Masjid, Delhi",
           "Buland Darwaza, Fatehpur Sikri", "Red Fort, Delhi", "Agra Fort, Uttar Pradesh", "Srinagar, Kashmir",
           "Bhopal, Madhya Pradesh", "Kolkata, West Bengal", "Hyderabad, Telangana", "Lucknow, Uttar Pradesh",
           "Mughal daur, Bharat", "Chishti silsila, Hindustan", "Bharat ki masjidein aur dargahin"]


class VoiceError(Exception):
    pass


def run(cmd):
    subprocess.run(cmd, check=True)


def dur_of(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).decode().strip())


def validate_video(path="reel.mp4"):
    """Studio draft ke liye basic video gate: 9:16, duration, audio aur size."""
    problems = []
    if not os.path.isfile(path):
        return False, ["video file nahi bana"]
    try:
        dur = dur_of(path)
        if dur <= 0:
            problems.append("duration 0")
        if dur > 60:
            problems.append("60 second se lambi video")
    except Exception as e:
        problems.append("duration check fail: " + str(e)[:80])
    try:
        out = subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0",
                                       "-show_entries", "stream=width,height", "-of", "csv=p=0", path],
                                      text=True).strip().splitlines()[0]
        w, h = [int(x) for x in out.split(",")[:2]]
        if abs((w / h) - (9 / 16)) > 0.05:
            problems.append(f"9:16 nahi ({w}x{h})")
    except Exception as e:
        problems.append("video stream check fail: " + str(e)[:80])
    try:
        subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "a:0",
                                 "-show_entries", "stream=codec_name", "-of", "csv=p=0", path], text=True)
    except Exception:
        problems.append("audio stream nahi")
    if os.path.getsize(path) < 10000:
        problems.append("file bahut chhota")
    return (not problems), problems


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

def load_generated_topic_log():
    try:
        with open(GENERATED_TOPICS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else data.get("topics", [])
    except (OSError, ValueError, TypeError):
        return []


def record_generated_topic(script, lane):
    """Save every accepted draft immediately, including no-post/test runs."""
    os.makedirs(os.path.dirname(GENERATED_TOPICS_FILE), exist_ok=True)
    rows = load_generated_topic_log()
    topic = str(script.get("topic") or "").strip()
    title = str(script.get("title") or topic).strip()
    slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-")
    today = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date().isoformat()
    row = {"topic": topic, "title": title, "slug": slug, "lane": lane,
           "date": today, "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    if not any(x.get("slug") == slug for x in rows):
        rows.append(row)
    with open(GENERATED_TOPICS_FILE, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=2)


def topic_is_too_similar(topic, recent_topics):
    def norm(value):
        return re.sub(r"[^a-z0-9 ]", " ", str(value or "").lower()).strip()
    candidate = norm(topic)
    words = set(candidate.split())
    for previous in recent_topics[-30:]:
        other = norm(previous)
        if not candidate or not other:
            continue
        other_words = set(other.split())
        overlap = len(words & other_words) / max(1, len(words | other_words))
        if candidate == other or difflib.SequenceMatcher(None, candidate, other).ratio() >= 0.76 or overlap >= 0.55:
            return True
    return False


def posted_ids(v):
    """v['posted'] kabhi dict, kabhi True/False ho sakta hai. Hamesha dict deta hai."""
    p = v.get("posted") if isinstance(v, dict) else None
    return p if isinstance(p, dict) else {}


def is_posted(v):
    p = v.get("posted") if isinstance(v, dict) else None
    if isinstance(p, dict):
        return any(p.get(k) for k in ("instagram", "story", "youtube"))
    return bool(p)


def count_for_day(data):
    """Auto-post chalu ho toh sirf asli post hue videos ginti mein aate hain (test run Day nahi khate)."""
    vids = [v for v in data["videos"] if isinstance(v, dict)]
    if CFG.get("post_instagram", True) or CFG.get("post_youtube", False):
        return sum(1 for v in vids if is_posted(v) and v.get("counts_for_day", True))
    return sum(1 for v in vids if v.get("counts_for_day", True))


def _record_skip(data, existing, reason, status):
    """Post nahi kiya gaya (aaj ki ya duplicate) — par record rakho, taaki dashboard/runs theek rahe."""
    pid = str(existing.get("id") or "")
    if not pid:
        return False
    for v in data.get("videos", []):
        if isinstance(v, dict) and v.get("posted", {}).get("instagram") == pid:
            return False
    caption = str(existing.get("caption") or "")
    entry = {
        "date": cm.today_ist(),
        "day": None,
        "topic": caption[:160],
        "title": caption.split("\n")[0][:160],
        "category": "skip",
        "status": status,
        "posted": {"instagram": pid},
        "permalink": existing.get("permalink", ""),
        "published_at": existing.get("timestamp", ""),
        "counts_for_day": False,
        "note": reason,
    }
    data.setdefault("videos", []).append(entry)
    save_data(data)
    cm.log_run("reel", "skip", reason)
    return True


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
    """Bounded retry with Retry-After, exponential backoff and safe key rotation."""
    last_err = None
    attempts = 0
    max_attempts = 8
    while attempts < max_attempts:
        attempts += 1
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
        try:
            r = requests.post(
                url,
                headers={"x-goog-api-key": gkey(), "Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": prompt}]}],
                      "generationConfig": {"responseMimeType": "application/json",
                                           "temperature": temperature}},
                timeout=(20, 120),
            )
        except requests.RequestException as e:
            last_err = e
            print(f"Gemini network error (attempt {attempts}/{max_attempts}): {str(e)[:120]}")
            if attempts >= max_attempts:
                break
            delay = min(60, 8 * (2 ** min(attempts - 1, 3))) + random.uniform(0, 2)
            print(f"Gemini network retry in {delay:.1f}s.")
            time.sleep(delay)
            continue

        if r.status_code == 200:
            try:
                text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                return parse_json_loose(text)
            except Exception as e:
                last_err = e
                print(f"Gemini JSON parse error (attempt {attempts}/{max_attempts}): {str(e)[:120]}")
                temperature = max(0.3, temperature - 0.15)
                if attempts < max_attempts:
                    time.sleep(min(12, 2 * attempts))
                    continue
                break

        if r.status_code in (429, 500, 502, 503, 504):
            last_err = RuntimeError(f"Gemini HTTP {r.status_code}")
            retry_after = r.headers.get("Retry-After", "")
            try:
                delay = min(90, max(1, float(retry_after)))
            except (TypeError, ValueError):
                delay = min(60, 8 * (2 ** min(attempts - 1, 3))) + random.uniform(0, 2)
            if len(GEMINI_KEYS) > 1:
                rotate_key()
            print(f"Gemini temporary HTTP {r.status_code} (attempt {attempts}/{max_attempts}); retry in {delay:.1f}s.")
            if attempts < max_attempts:
                time.sleep(delay)
                continue
            break

        print("Gemini non-retryable error:", r.status_code, r.text[:300])
        r.raise_for_status()

    raise RuntimeError(f"Gemini se response nahi mila after {attempts} attempts: {last_err}")

# =====================================================================
#  LEARNING: views ke hisaab se topic chunna
# =====================================================================
def score_of(m):
    if not m:
        return 0.0
    views = m.get("views") or m.get("reach") or 0
    return float(views + 10 * (m.get("likes") or 0) + 30 * (m.get("comments") or 0)
                 + 40 * (m.get("shares") or 0) + 40 * (m.get("saved") or 0))


_ins = {"blocked": False}


def fetch_metrics(mid, tok):
    out = {}
    if not _ins["blocked"]:
        for metrics in ("views,reach,likes,comments,shares,saved,total_interactions", "reach,likes,comments,shares,saved"):
            try:
                r = requests.get(f"{META_BASE}/{mid}/insights", params={"metric": metrics, "access_token": tok}, timeout=60)
            except Exception as e:
                print("Insights network error:", str(e)[:100])
                break
            if r.status_code == 200:
                for it in r.json().get("data", []):
                    vals = it.get("values")
                    v = vals[0].get("value") if vals else (it.get("total_value") or {}).get("value")
                    if isinstance(v, (int, float)):
                        out[it["name"]] = v
                break
            if re.search(r"code[\"']?\s*:\s*(10|200)\b", r.text):
                _ins["blocked"] = True
                print("Views/reach ka data nahi mil sakta (instagram_manage_insights permission nahi). "
                      "Abhi sirf likes/comments se seekhega. Ye normal hai, video par asar nahi.")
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


def list_recent_media(limit=25):
    """Graph API se recent media. Token/status chahiye to None (safe skip)."""
    uid = os.environ.get("IG_USER_ID", "").strip()
    tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not uid or not tok:
        return None
    try:
        r = requests.get(f"{META_BASE}/{uid}/media",
                         params={"fields": "id,caption,media_type,media_product_type,timestamp,permalink",
                                 "limit": int(limit), "access_token": tok}, timeout=30)
        if r.status_code != 200:
            return None
        return r.json().get("data", [])
    except Exception:
        return None


def find_reel_today(media):
    """Aaj (IST) post ki gayi Reel mil gayi to uska item, warna None."""
    if not media:
        return None
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    today = datetime.datetime.now(ist).date()
    for m in media:
        try:
            ts = str(m.get("timestamp") or "").replace("Z", "+00:00")
            dt = datetime.datetime.fromisoformat(ts)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=datetime.timezone.utc)
            dt = dt.astimezone(ist)
        except Exception:
            continue
        if dt.date() == today and (m.get("media_product_type") in ("REELS", None)):
            return m
    return None


def find_recent_duplicate(title, caption, media):
    """Caption/title se pehle se post hui reel dhundh ke duplicate rokta hai."""
    if not media:
        return None
    def norm(s):
        return re.sub(r"[^a-z0-9\u0900-\u097f]+", " ", str(s or "").lower()).strip()
    keys = []
    title_n = norm(title)
    caption_n = norm(caption)
    if len(title_n) >= 8:
        keys.append(title_n)
    if len(caption_n) >= 12:
        keys.append(caption_n)
    if not keys:
        return None
    for m in media:
        c = norm(m.get("caption"))
        if not c:
            continue
        # purani caption nayi ke andar ho ya nayi purane ke andar — dono tarah check
        if any(k in c or (len(c) >= 12 and c in k) for k in keys):
            return m
    return None


def fetch_permalink(mid):
    """Media id ka public link aur timestamp (record ke liye)."""
    tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not mid or not tok:
        return "", ""
    try:
        r = requests.get(f"{META_BASE}/{mid}",
                         params={"fields": "permalink,timestamp", "access_token": tok}, timeout=30)
        if r.status_code != 200:
            return "", ""
        d = r.json()
        return d.get("permalink", ""), d.get("timestamp", "")
    except Exception:
        return "", ""


def refresh_metrics(data):
    tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not tok:
        return
    today = str(datetime.date.today())
    for v in data["videos"][-30:]:
        mid = posted_ids(v).get("instagram")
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


def lane_key(c):
    return str(c).split(":")[0].strip().lower()


def choose_category(data):
    """Four Islamic lanes ko randomly rotate karo; recent lane repeat avoid karo."""
    last = [lane_key(v.get("category", "")) for v in data.get("videos", [])[-2:] if isinstance(v, dict)]
    pool = [c for c in CATEGORIES if lane_key(c) not in last] or list(CATEGORIES)
    return random.choice(pool)


def playbook_hint(data):
    """Hafte ki report se bani 'seekh' jo agle scripts mein jati hai."""
    pb = data.get("playbook")
    if not isinstance(pb, dict):
        return ""
    parts = []
    if pb.get("summary"):
        parts.append("Pichle hafte ki seekh: " + str(pb["summary"])[:400])
    if pb.get("hook_styles"):
        parts.append("Jo hook ke andaz chale: " + "; ".join(str(x) for x in pb["hook_styles"][:4]))
    if pb.get("title_style"):
        parts.append("Title ka jo andaz chala: " + str(pb["title_style"])[:200])
    if pb.get("hashtags_top"):
        parts.append("Jo hashtags achhe chale (inhe lo): " + " ".join(str(x) for x in pb["hashtags_top"][:10]))
    if pb.get("hashtags_avoid"):
        parts.append("In hashtags se bacho: " + " ".join(str(x) for x in pb["hashtags_avoid"][:8]))
    return " ".join(parts)


def coach_hint():
    """AI Coach (data/coach.json) ki salah agle script ke prompt me daalta hai."""
    path = os.path.join("data", "coach.json")
    if not os.path.isfile(path):
        return ""
    try:
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
    except Exception:
        return ""
    if not isinstance(d, dict):
        return ""
    parts = []
    if d.get("summary"):
        parts.append("AI Coach ki seekh: " + str(d["summary"])[:350])
    imp = d.get("what_improve") or []
    if imp:
        parts.append("Improve karna hai: " + "; ".join(str(x)[:130] for x in imp[:3]))
    nxt = d.get("next_topics") or []
    if nxt:
        parts.append("AI Coach ke next topic ideas (inme se koi lo): " + "; ".join(str(x)[:110] for x in nxt[:8]))
    hooks = d.get("hook_ideas") or []
    if hooks:
        parts.append("Hook ke andaz: " + "; ".join(str(x)[:100] for x in hooks[:3]))
    if d.get("hashtag_advice"):
        parts.append("Hashtag salah: " + str(d["hashtag_advice"])[:300])
    if d.get("title_style"):
        parts.append("Title style: " + str(d["title_style"])[:220])
    lanes = ((d.get("stats") or {}).get("by_lane") or {})
    if lanes:
        ranked = sorted(lanes.items(),
                        key=lambda kv: -(kv[1].get("mean") or 0) if isinstance(kv[1], dict) else 0)[:3]
        parts.append("Zyada chalne wale lanes: " + ", ".join(k for k, _ in ranked))
    return " ".join(parts)


def snapshot_followers(data):
    """Roz ek baar followers ginti save karta hai (hafte ki report mein badhat dikhane ke liye)."""
    tok, uid = os.environ.get("IG_ACCESS_TOKEN", "").strip(), os.environ.get("IG_USER_ID", "").strip()
    if not (tok and uid):
        return
    try:
        r = requests.get(f"{META_BASE}/{uid}", params={"fields": "followers_count,media_count", "access_token": tok}, timeout=30)
        if r.status_code != 200:
            return
        j = r.json()
        fl = data.setdefault("followers", [])
        today = str(datetime.date.today())
        if not fl or fl[-1].get("date") != today:
            fl.append({"date": today, "followers": j.get("followers_count"), "media": j.get("media_count")})
        data["followers"] = fl[-120:]
        print("Followers:", j.get("followers_count"))
    except Exception as e:
        print("Followers snapshot fail:", str(e)[:80])


def make_cover(title, day, sticker, path="cover.png"):
    """Cover/thumbnail tasveer (grid mein dikhne wali): bada title, DAY, character. Artifact mein save hoti hai."""
    im = Image.open("bg.png").convert("RGBA")
    d = ImageDraw.Draw(im)
    f = font("DejaVuSerif-Bold.ttf", 82)
    words, lines, cur = str(title).upper().split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) > 860 and cur:
            lines.append(cur)
            cur = w
        else:
            cur = t
    if cur:
        lines.append(cur)
    lines = lines[:4]
    y = 820 - len(lines) * 50
    for ln in lines:
        d.text((540, y), ln, font=f, fill=GOLD + (255,), anchor="mm", stroke_width=4, stroke_fill=(0, 0, 0, 255))
        y += 100
    sp = find_asset(sticker)
    if sp:
        try:
            st = Image.open(sp).convert("RGBA")
            st = st.resize((max(1, int(st.width * 300 / st.height)), 300), Image.LANCZOS)
            im.alpha_composite(st, (1016 - st.width, 800))
        except Exception as e:
            print("Cover sticker fail:", str(e)[:80])
    im.convert("RGB").save(path, quality=92)
    return path


def performance_hint(data):
    rows = [(score_of(v["metrics"]), v) for v in data["videos"] if v.get("metrics")]
    if len(rows) < 3:
        return ""
    rows.sort(key=lambda x: -x[0])
    top = "; ".join(f"{v.get('topic', '')} (score {int(s)})" for s, v in rows[:3])
    low = "; ".join(f"{v.get('topic', '')} (score {int(s)})" for s, v in rows[-2:])
    note = data.get("learning", "")
    return (f"Ab tak ke sabse zyada chalne wale topics: {top}. Sabse kam chalne wale: {low}. "
            f"In se seekh (inhi jaisa angle/hook lo, par topic repeat nahi): {note}")


def update_learning(data):
    rows = [v for v in data["videos"] if v.get("metrics")]
    if len(rows) < 5 or len(data["videos"]) - data.get("learning_at", 0) < 7:
        return
    table = [{"topic": v.get("topic", ""), "category": v.get("category"), "hook": v.get("hook"), "region": v.get("region"),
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


def make_script(category, recent, region, hint, recent_lanes="", custom_topic=""):
    custom_block = ""
    if custom_topic:
        custom_block = ("Is baar ka topic FIXED hai — isi topic par reel banao, apna topic mat badlo: "
                        + str(custom_topic) + "\n"
                        + "Series: Dua Ki Fajilat — har reel ek naya topic; pehla reel dua ki fajilat par. "
                          "Dua ke faida, Nabi (SAW) ki seerat, rozmarra duas, psychology aur real-life examples shamil karo; "
                          "jahan topic se mel khe tuhadith/dua ka zikr karo, warna zaroor nahi. "
                          "Sach/benefit ke liye source ho to source_note mein likho; koi guaranteed material result nahi.\n")
    today_ist = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date()
    prompt = f"""Tum ek careful Islamic facts researcher aur Hinglish (Roman script) Instagram Reels creator ho. Audience: Hindi/Urdu bolne wale log.
Aaj ki Gregorian date: {today_ist.isoformat()}. Hijri date maloom ho to uske mutabiq Islamic calendar ka mauqa samjho; yaqeen na ho to Hijri date/occasion invent mat karo.
Is baar ka mandatory lane: {category}. Isi lane mein ek bilkul naya, specific aur educational topic chuno.
Lanes ka matlab: dua_fazilat = Quran/authentic dua ka meaning aur proven virtue; islamic_historical_fact = documented Islamic history; prophetic_sunnah = authentic hadith se established Sunnah; islamic_calendar_occasion = Hijri month/date aur relevant occasion.
Global Islamic knowledge cover karo; India tak limited mat raho. Topic, person, event, dua ya Sunnah ko pichle topics se repeat ya closely resemble mat karna.
Jagah ka hint (sirf agar topic se relevant ho): {region}
Pichle topics aur generated test drafts (inhe ya inse milte-julte topics repeat mat karna): {recent}
Pichle videos ke lanes: {recent_lanes}. Chaaron lanes mein variety rakho.
{hint}
{custom_block}

Ek reel ka content likho. Chaar hisse:
(A) hook: sabse pehli line (5-9 shabd). Chhoti, tez, scroll rokne wali — ek hi saans mein poori baat mat kholna. Sirf ek raaz/sawal chhodo, jawab aakhir tak chhupa rakho, taaki log poora sunne ke liye rukein.
(B) scenes: poori kahani SHURU SE AAKHIR TAK (6-9 scenes, kul 75-110 shabd). Adhuri ya beech se shuru mat karna. Hook ki line dohrao mat. Isme ek mashhoor hadith ya ek chhoti dua ka zikr bhi ho (topic se mel khaye to), aur uska saaf matlab scenes mein do.
(C) notes: is topic ke 6-9 chhote points, hadith/dua ka matlab aur source, taaki DM mein bheje ja sakein (kul 900 character se kam, har line alag).
(D) title aur hashtags (neeche).

KAHANI POORI AUR TARK WALI HO (sabse zaroori):
- Hook mein jo sawal ya ruchi jagayi, uska jawab aakhir tak SAAF mile. Kahani adhuri chhodna sakht mana hai.
- Scenes ka kram: (1) sandarbh/pehle kya tha, (2) asli baat, (3) "kyun" ya "kaise" ki wajah, (4) ek thos misal ya detail,
  (5) aakhri scene mein poora nichod/seekh jo hook ka jawab de aur baat ko mukammal kare.
- Har scene pichle se judta ho (jaise "isliye", "kyunki", "phir", "is wajah se"). Bina wajah ke dawa mat karo, har baat ke peeche logic ho.
- Har vaakya poora ho aur sahi punctuation (. ? !) par khatam ho. "..." par ya beech mein kaat kar khatam mat karna.
Rules:
- Sirf selected lane ke mutabiq topic rakho; har reel ko zabardasti dua + history ka mix mat banao. Chaar lanes mein meaningful variety ho.
- Islamic history ke liye documented facts; Sunnah/dua ke liye reliable primary reference. Kisi bhi region ya shakhsiyat ko sirf isliye exclude mat karo ke woh India se bahar hai.
- Dua ya hadith sirf tab include karo jab selected lane se naturally relevant ho aur source confidently known ho; har reel mein zabardasti mat jodo. Hadith mashhoor ho, source_note mein kitaab ka naam ho.
- Hadees ya aayat ka zikr karo toh sirf mashhoor, pakki baat. Kitaab ka naam (jaise Sahih Bukhari, Sahih Muslim, Tirmidhi) source_note aur notes mein likho.
  Hadees ka number ya darja pakka na ho toh mat likho. Khud se alfaaz ghadh kar "hadees" mat kaho. Pakka na ho toh topic badal do.
- Nabi Kareem ka zikr aaye toh adab se: pehli baar "Nabi Kareem sallallahu alaihi wasallam", phir "Nabi Kareem".
- Jin masail mein ulama ki raay alag hai wahan ek hi taraf ka faisla mat sunao, "ulama ki raay alag hai" kaho. Apni taraf se fatwa mat do.
- Kisi firqe, mazhab ya insaan ki burai, nafrat aur rajneeti nahi.
- Saal, naam, jagah sahi ho. Exact figure pata na ho toh "lagbhag".
- speech: bolne wale andaz mein, simple Roman Hinglish, chhote vakya. Har scene mein 1 poora vakya (8-14 shabd). Koi emoji ya bracket nahi.
  Har scene mein 1-2 sabse khaas shabdon ko *star* se gher do (sirf screen par bade dikhane ke liye).
- Script mein CTA mat likhna — follow, comment aur share ka CTA alag se judta hai. Hook ke turant baad story shuru karo; salam/intro/Day/lead mat banao.
- emotion_en: har scene ka bhaav English mein (sirf record ke liye). mood: EK chuno: explain, serious, wow, happy, book, neutral.
- pause_after: 0.1 se 0.3 second.
- image_query: us scene ko dikhane wali tasveer ka English description (8-15 shabd). SIRF bejaan cheezein: imarat, kitaab, manuscript, instrument, naksha, registan, bagh, aasman, tiles, noor/roshni, dastarkhwan, shehar ka drishya.
  Insaan, chehra, Nabi/sahaba ki tasveer, likha hua text/akshar bilkul NAHI. Har scene ki image alag aur bol se mel khati ho.
- image_tags: 3-5 simple English shabd, har tag ek alag chhota shabd (jaise "lantern", "dates", "mosque", "tiles"). Shabd jodna mat (galat: "ottomanarchitecture").
- title: 6-10 shabd ka curiosity wala Hinglish title (jaise "Padosi ka ye haq kitne log jaante hain?"). Hook se alag shabdon mein, lekin same baat par.
- hashtags: 9-12. 3 bade (jaise #IslamicReels #IslamicFacts #Islam), 4-6 is topic ke khaas, 2 Hindi/Urdu (jaise #IslamicKnowledgeHindi). Pichli seekh mein jo hashtags achhe bataye gaye unhe lo.

Sirf JSON do:
{{"topic": "...", "title": "...", "caption": "Instagram caption, 2-3 line Hinglish", "hashtags": ["#IslamicFacts", "..."],
 "source_note": "is baat ka source (kitaab/itihaaskaar/museum ka naam)",
 "notes": "- point 1\\n- point 2\\n- ...\\nSource: ...",
 "hook": {{"speech": "...", "emotion_en": "mysterious and curious", "image_query": "...", "image_tags": ["..."]}},
 "scenes": [{{"speech": "...", "emotion_en": "...", "mood": "explain", "pause_after": 0.2,
              "image_query": "...", "image_tags": ["..."]}}]}}"""
    return gemini(prompt)


def fact_check(script):
    text = script["hook"]["speech"] + " " + " ".join(s["speech"] for s in script["scenes"])
    prompt = f"""Tum Islamic itihaas, hadees aur dua ke ek madadgaar fact-checker aur editor ho. Neeche ek reel ka script hai.
Topic: {script['topic']}
Source note: {script['source_note']}
Hook: {script['hook']['speech']}
Poora script: {text}
Notes: {str(script.get('notes', ''))[:700]}

Do kaam (sirf pakki galti par rokna hai, chhoti baat par nahi):
1. FACTS: sirf tab issue do jab naam, saal, jagah, ya hadees/aayat ka matlab ya darja pakka galat ho, ya koi firqana/burai wali baat ho.
   Mashhoor Islamic baat, kahani ka bayan, "lagbhag" wala andaza, aur dua/hadees ka aam matlab — agar source_note mein kitaab/dua ka naam hai to ye theek hai. Chhoti tafseel ya style par video rokne ki zarurat nahi. Sab theek ya halki si shak ho to ok=true.
2. KAHANI POORI HAI?: kya hook ka jawab aakhir tak mil jata hai? Kya baat ka kram logical hai (sandarbh -> asli baat -> wajah -> misal -> nichod)?
   Kya koi vaakya adhura ya beech mein kata hua hai? Kya aakhri scene baat ko mukammal karta hai? Sab theek ho toh complete=true, warna false aur reason issues mein likho.
Sirf JSON: {{"ok": true/false, "complete": true/false, "issues": ["..."]}}"""
    return gemini(prompt, temperature=0.1)


# =====================================================================
#  VOICE  (ek hi awaaz: kabhi doosri awaaz par switch nahi hota)
# =====================================================================
_tts = {"idx": None}


def clean_for_tts(text):
    """TTS ko sirf saaf bolne wala text do: koi *, emoji, '...' nahi, aakhir mein punctuation."""
    t = str(text).replace("*", "")
    t = t.replace("...", ", ").replace("\u2026", ", ")
    t = re.sub(r"[^\w\s,.!?'\-:;()\u0900-\u097F]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\s+([,.!?])", r"\1", t)
    t = re.sub(r"[,;:\-]+$", "", t).strip()
    if t and t[-1] not in ".!?":
        t += "."
    return t


def _tts_body(idx, transcript):
    """Sirf script ka text jata hai (koi instruction nahi), taaki awaaz kabhi instruction na padhe."""
    prefix = str(CFG.get("tts_style_prefix", "")).strip()
    text = f"{prefix}: {transcript}" if prefix else transcript
    gc = {"responseModalities": ["AUDIO"]}
    if idx == 0:
        return {"contents": [{"parts": [{"text": text}]}],
                "generationConfig": {**gc, "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": TTS_VOICE}}}}}
    return {"contents": [{"parts": [{"text": text}]}],
            "generationConfig": {**gc, "speechConfig": {"voiceConfig": {"voice": TTS_VOICE}}}}


def tts_gemini(transcript, out_wav):
    order = [_tts["idx"]] if _tts["idx"] is not None else [0, 1]
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{TTS_MODEL}:generateContent"
    words = max(1, len(transcript.split()))
    odd = 0
    for idx in order:
        rotated = 0
        for retry in range(10):
            try:
                r = requests.post(url, headers={"x-goog-api-key": gkey(), "Content-Type": "application/json"},
                                  json=_tts_body(idx, transcript), timeout=240)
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
                    d = dur_of(out_wav)
                    spw = d / words
                    if not (0.18 <= spw <= 0.95):      # bahut chhoti/lambi = kuch ajeeb bana, dobara
                        odd += 1
                        print(f"TTS awaaz ajeeb lagi ({d:.1f}s, {spw:.2f}s/shabd), dobara bana rahe hain ({odd}/3)")
                        if odd >= 3:
                            return False
                        time.sleep(5)
                        continue
                    _tts["idx"] = idx
                    return True
                except Exception as e:
                    print("TTS response samajh nahi aaya:", e)
                    break
            if r.status_code == 429 and rotated < len(GEMINI_KEYS) - 1 and rotate_key():
                rotated += 1
                continue
            if r.status_code in (429, 500, 502, 503, 504):
                wait = min(20 + 15 * retry, 75)
                print(f"TTS busy/limit ({r.status_code}), {wait}s ruk kar dobara...")
                time.sleep(wait)
                continue
            print(f"TTS attempt {idx} fail:", r.status_code, r.text[:250])
            break
    return False


def tts_backup(transcript, out_wav):
    from gtts import gTTS
    gTTS(transcript, lang="en", tld="co.in").save("tmp.mp3")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", "tmp.mp3", "-ar", "24000", "-ac", "1", out_wav])


def synth_voice(scenes, force_backup=False):
    """Poori script EK hi baar mein bolwata hai (ek jaisi, lagataar awaaz). Return: 'gemini' ya 'gtts'."""
    transcript = "\n".join(clean_for_tts(sc["speech"]) for sc in scenes)
    if not force_backup and tts_gemini(transcript, "voice_raw.wav"):
        return "gemini"
    if force_backup or CFG.get("voice_backup", "skip") == "gtts":
        tts_backup(transcript, "voice_raw.wav")
        return "gtts"
    raise VoiceError("Gemini voice (%s) nahi chali" % TTS_VOICE)


def voice_postprocess(src, dst, speed):
    """Halka saaf-safai (hiss kam), speed, aur shuru/aakhir mein thodi khaali jagah. Ek hi lagataar track."""
    base = f"highpass=f=70,lowpass=f=11000,{{dn}}atempo={speed:.3f},aresample=44100,adelay=150:all=1,apad=pad_dur=0.6"
    for dn in ("afftdn=nr=10,", ""):
        try:
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-af", base.format(dn=dn), "-ac", "1", dst])
            return dst
        except subprocess.CalledProcessError:
            continue
    raise RuntimeError("voice postprocess fail")


def detect_silences(wav, noise="-38dB", d=0.14):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", wav, "-af", f"silencedetect=noise={noise}:d={d}",
                        "-f", "null", "-"], capture_output=True, text=True)
    out, start = [], None
    for line in p.stderr.splitlines():
        m = re.search(r"silence_start: ([\d.]+)", line)
        if m:
            start = float(m.group(1))
            continue
        m = re.search(r"silence_end: ([\d.]+)", line)
        if m and start is not None:
            out.append((start, float(m.group(1))))
            start = None
    if start is not None:
        out.append((start, None))
    return out


def split_points(sil, total, weights):
    """Ek lagataar awaaz ko scenes mein baantne ke liye sahi 'ruk-ne wali jagah' chunta hai (lambi khaamoshi, aur
    text ke hisaab se jahan hone chahiye uske paas). Na mile toh text ke anupaat se kaat deta hai."""
    n = len(weights)
    if n <= 1:
        return []
    wts = [w + 5 for w in weights]          # har vaakya ke baad ka thoda ruk-na bhi ginte hain
    tw = float(sum(wts)) or 1.0
    exp, acc = [], 0.0
    for w in wts[:-1]:
        acc += w
        exp.append(total * acc / tw)
    cands = []
    for s, e in sil:
        if e is None:
            continue
        mid = (s + e) / 2
        if 0.35 < mid < total - 0.35:
            cands.append({"start": s, "end": e, "mid": mid, "real": True})
    kn = n - 1
    INF = 1e9
    options = []
    for k in range(kn):
        opts = list(cands) + [{"start": exp[k], "end": exp[k], "mid": exp[k], "real": False}]
        options.append(sorted(opts, key=lambda c: c["mid"]))

    def cost(k, c):
        if not c["real"]:
            return 1.2
        return (abs(c["mid"] - exp[k]) / (0.06 * total)) ** 2 - min(c["end"] - c["start"], 0.6) / 0.3

    dp = [[INF] * len(options[k]) for k in range(kn)]
    back = [[-1] * len(options[k]) for k in range(kn)]
    for j, c in enumerate(options[0]):
        dp[0][j] = cost(0, c)
    for k in range(1, kn):
        for j, c in enumerate(options[k]):
            best, bi = INF, -1
            for i, p in enumerate(options[k - 1]):
                if p["mid"] + 0.6 <= c["mid"] and dp[k - 1][i] < best:
                    best, bi = dp[k - 1][i], i
            if bi >= 0:
                dp[k][j] = best + cost(k, c)
                back[k][j] = bi
    j = min(range(len(options[-1])), key=lambda x: dp[-1][x])
    if dp[-1][j] >= INF:
        return [{"start": e, "end": e, "mid": e, "real": False} for e in exp]
    path = [None] * kn
    for k in range(kn - 1, -1, -1):
        path[k] = options[k][j]
        j = back[k][j] if k > 0 else -1
    return path


def plan_timing(bounds, total, sil):
    cuts = [0.0] + [b["mid"] for b in bounds] + [total]
    n = len(cuts) - 1
    out = []
    for i in range(n):
        dur = cuts[i + 1] - cuts[i]
        lead = 0.15 if i == 0 else max(0.0, bounds[i - 1]["end"] - bounds[i - 1]["mid"])
        if i < n - 1:
            tail = max(0.0, bounds[i]["mid"] - bounds[i]["start"])
        else:
            tail = 0.4
            for s, e in sil:
                if e is None or e >= total - 0.05:
                    tail = max(0.1, total - s)
                    break
        out.append({"dur": dur, "lead": lead + 0.03, "speech_dur": max(0.8, dur - lead - tail)})
    return out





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


STOP = {"with", "from", "that", "this", "view", "image", "photo", "shot", "wide", "scene", "intricate", "details", "detail",
        "historical", "ancient", "beautiful", "traditional", "showing", "featuring", "depicting", "illustration"}


def clean_tags(tags, query=""):
    """Gemini kabhi 'ottomanarchitecture' jaise jude hue tags deta hai. Unhe hata kar query ke asli shabd lete hain."""
    out = []
    pool = [str(t).lower().strip() for t in (tags or [])] + re.findall(r"[a-zA-Z]{4,}", (query or "").lower())
    for t in pool:
        t = re.sub(r"[^a-z]", "", t)
        if 3 <= len(t) <= 13 and t not in out and t not in STOP:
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
        r = requests.post(url, headers={"x-goog-api-key": gkey(), "Content-Type": "application/json"},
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


PERSON_RE = re.compile(r"\b(man|men|woman|women|boy|girl|child|children|kid|kids|people|person|portrait|face|faces|crowd|family|"
                       r"couple|wedding|model|selfie|praying|prayer|worship|baby|student|students|tourist|tourists|hijab|"
                       r"bride|groom|lady|guy|player|players)\b", re.I)
_stock = {"dead": set(), "warned": False}
GENERIC_QUERIES = ["islamic architecture", "mosque", "old manuscript", "arabic lantern", "desert sunset", "islamic pattern"]


def stock_queries(query, tags):
    qwords = [w for w in re.findall(r"[a-zA-Z]{4,}", (query or "").lower()) if w not in STOP]
    cands = [" ".join(tags[:2]), " ".join(qwords[:2]), " ".join(qwords[:1] + tags[:1]),
             (tags[0] if tags else ""), (qwords[0] if qwords else "")]
    out = []
    for c in cands:
        c = c.strip()
        if c and c not in out:
            out.append(c)
    return out[:3] + ["islamic architecture"]


def _save_image(content, path):
    im = Image.open(io.BytesIO(content)).convert("RGB")
    im.thumbnail((1400, 1400))
    im.save(path, quality=82)


def _download(url, headers=None):
    d = requests.get(url, timeout=90, headers=headers or {"User-Agent": "Mozilla/5.0"})
    d.raise_for_status()
    return d.content


def _stock_dead(name, r, label):
    if r.status_code in (401, 403, 429):
        why = "rate limit lag gaya" if r.status_code == 429 else "key galat/band"
        print(f"{label}: {why} ({r.status_code}), is run mein dobara nahi try karenge.")
        _stock["dead"].add(name)
        return True
    return False


def stock_pexels(queries, path, have):
    key = os.environ.get("PEXELS_API_KEY", "").strip()
    if not key or "pexels" in _stock["dead"]:
        return None
    for q in queries:
        r = requests.get("https://api.pexels.com/v1/search", headers={"Authorization": key}, timeout=60,
                         params={"query": q, "orientation": "landscape", "per_page": 30})
        if _stock_dead("pexels", r, "Pexels"):
            return None
        if r.status_code != 200:
            print("Pexels error:", r.status_code, r.text[:100])
            continue
        photos = [p for p in r.json().get("photos", [])
                  if f"pexels:{p['id']}" not in have and not PERSON_RE.search(p.get("alt") or "")]
        if not photos:
            print(f"Pexels: '{q}' par kaam ki image nahi")
            continue
        p = random.choice(photos[:8])
        src = p.get("src", {})
        _save_image(_download(src.get("large2x") or src.get("large") or src.get("original")), path)
        print(f"Pexels: '{q}' se image mili.")
        return path, f"pexels:{p['id']}"
    return None


def stock_unsplash(queries, path, have):
    key = os.environ.get("UNSPLASH_ACCESS_KEY", "").strip()
    if not key or "unsplash" in _stock["dead"]:
        return None
    H = {"Authorization": f"Client-ID {key}", "Accept-Version": "v1"}
    for q in queries:
        r = requests.get("https://api.unsplash.com/search/photos", headers=H, timeout=60,
                         params={"query": q, "orientation": "landscape", "per_page": 30, "content_filter": "high"})
        if _stock_dead("unsplash", r, "Unsplash"):
            return None
        if r.status_code != 200:
            print("Unsplash error:", r.status_code, r.text[:100])
            continue
        res = [x for x in r.json().get("results", [])
               if f"unsplash:{x['id']}" not in have
               and not PERSON_RE.search((x.get("alt_description") or "") + " " + (x.get("description") or ""))]
        if not res:
            print(f"Unsplash: '{q}' par kaam ki image nahi")
            continue
        x = random.choice(res[:8])
        _save_image(_download((x.get("urls") or {}).get("regular")), path)
        try:   # Unsplash ke niyam: download register karna
            requests.get((x.get("links") or {}).get("download_location"), headers=H, timeout=20)
        except Exception:
            pass
        print(f"Unsplash: '{q}' se image mili.")
        return path, f"unsplash:{x['id']}"
    return None


def stock_pixabay(queries, path, have):
    if not PIXABAY_KEY or "pixabay" in _stock["dead"]:
        return None
    for q in queries:
        r = requests.get("https://pixabay.com/api/", timeout=60, params={
            "key": PIXABAY_KEY, "q": q, "image_type": "all", "orientation": "horizontal", "safesearch": "true",
            "min_width": 900, "per_page": 30})
        if _stock_dead("pixabay", r, "Pixabay"):
            return None
        if r.status_code != 200:
            print("Pixabay error:", r.status_code, r.text[:100])
            continue
        hits = [h for h in r.json().get("hits", [])
                if f"pixabay:{h['id']}" not in have and not ({t.strip().lower() for t in h.get("tags", "").split(",")} & AVOID_TAGS)]
        if not hits:
            print(f"Pixabay: '{q}' par kaam ki image nahi")
            continue
        h = random.choice(hits[:6])
        _save_image(_download(h["largeImageURL"]), path)
        print(f"Pixabay: '{q}' se image mili.")
        return path, f"pixabay:{h['id']}"
    return None


def stock_wikimedia(queries, path, have):
    """Bina key ke: Wikimedia Commons, sirf Public Domain / CC0 tasveerein (attribution ki zaroorat nahi)."""
    if "wikimedia" in _stock["dead"]:
        return None
    H = {"User-Agent": "IslamicFactsReelBot/1.0 (educational project; GitHub Actions)"}
    for q in queries:
        r = requests.get("https://commons.wikimedia.org/w/api.php", headers=H, timeout=60, params={
            "action": "query", "format": "json", "generator": "search", "gsrsearch": f"{q} filetype:bitmap",
            "gsrnamespace": 6, "gsrlimit": 30, "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime", "iiurlwidth": 1400})
        if _stock_dead("wikimedia", r, "Wikimedia"):
            return None
        if r.status_code != 200:
            continue
        pages = list(((r.json().get("query") or {}).get("pages") or {}).values())
        good = []
        for p in pages:
            ii = (p.get("imageinfo") or [{}])[0]
            meta = ii.get("extmetadata") or {}
            lic = str((meta.get("LicenseShortName") or {}).get("value", "")).lower()
            desc = re.sub(r"<[^>]+>", " ", p.get("title", "") + " " + str((meta.get("ImageDescription") or {}).get("value", "")))
            free = lic.startswith("public domain") or lic.startswith("cc0") or lic in ("pd", "cc0 1.0") or "pdm" in lic
            if not free or ii.get("mime") not in ("image/jpeg", "image/png") or (ii.get("width") or 0) < 900:
                continue
            if PERSON_RE.search(desc) or f"commons:{p.get('pageid')}" in have:
                continue
            good.append((p, ii))
        if not good:
            continue
        p, ii = random.choice(good[:8])
        _save_image(_download(ii.get("thumburl") or ii.get("url"), H), path)
        print(f"Wikimedia (public domain): '{q}' se image mili.")
        return path, f"commons:{p.get('pageid')}"
    return None


def fetch_stock(query, tags, path, lib):
    """Pexels -> Unsplash -> Pixabay -> Wikimedia (bina key). Jo key ho wahi chalta hai. Return (path, provider, id)."""
    have = {it.get("stock_id") for it in lib["items"] if it.get("stock_id")}
    have |= {f"pixabay:{it.get('pixabay_id')}" for it in lib["items"] if it.get("pixabay_id")}
    if not _stock["warned"] and not (os.environ.get("PEXELS_API_KEY") or os.environ.get("UNSPLASH_ACCESS_KEY") or PIXABAY_KEY):
        _stock["warned"] = True
        print("Koi stock-photo key nahi mili (PEXELS_API_KEY / UNSPLASH_ACCESS_KEY / PIXABAY_API_KEY). "
              "Sirf Wikimedia (bina key) aur khud banai art chalegi.")
    qs = stock_queries(query, tags)
    for name, fn in (("pexels", stock_pexels), ("unsplash", stock_unsplash), ("pixabay", stock_pixabay),
                     ("wikimedia", stock_wikimedia)):
        try:
            res = fn(qs, path, have)
        except Exception as e:
            print(f"{name} fail:", str(e)[:100])
            res = None
        if res:
            return res[0], name, res[1]
    return None, None, None


MOTIFS = {
    "dunes": ("desert", "sand", "dune", "dunes", "caravan", "camel", "oasis", "travel", "journey", "trade"),
    "night": ("night", "star", "stars", "sky", "astronomy", "observatory", "moon", "telescope", "constellation", "planet"),
    "books": ("book", "books", "manuscript", "library", "paper", "scroll", "writing", "pen", "knowledge", "quran", "script"),
    "arch": ("arch", "gate", "door", "courtyard", "palace", "fort", "castle", "gateway", "wall", "bridge"),
    "mandala": ("tiles", "tile", "pattern", "geometric", "mosaic", "art", "design", "carpet", "ornament", "light", "noor"),
    "palms": ("garden", "palm", "tree", "fountain", "water", "dates", "fruit", "nature", "river"),
    "ship": ("ship", "sea", "ocean", "port", "voyage", "boat", "harbor", "navigation", "map"),
}


def make_procedural(path, seed, tags=()):
    """Internet/Pixabay na ho tab bhi: topic ke tags se mel khati, theme ke rang mein khud banai Islamic art."""
    rnd = random.Random(seed)
    w, h = 1280, 720
    P, G, S = THEME["panel"], THEME["glow"], THEME["spark"]
    words = [str(t).lower() for t in tags]
    motif = None
    for name, keys in MOTIFS.items():
        if any(k in wd or wd in k for wd in words for k in keys if len(wd) > 3):
            motif = name
            break
    if not motif:
        motif = rnd.choice(["skyline", "mandala", "night", "arch"])
    c1 = tuple(min(255, int(x * rnd.uniform(1.4, 2.2)) + 25) for x in G)
    c2 = tuple(int(x * 0.55) for x in P)
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line((0, y, w, y), fill=tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3)))
    img = img.convert("RGBA")
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    step = rnd.choice([100, 130, 160])
    for gy in range(0, h + step, step):
        for gx in range(0, w + step, step):
            star(od, gx + (step // 2 if (gy // step) % 2 else 0), gy, rnd.randint(22, 38), (255, 232, 180, 22))
    img = Image.alpha_composite(img, ov)
    dark = tuple(int(x * 0.30) for x in P) + (255,)
    mid = tuple(min(255, int(x * 0.7) + 25) for x in P) + (255,)
    lite = tuple(min(255, int(x * 1.5) + 50) for x in G) + (255,)

    def crescent(cx, cy, r):
        m = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(m)
        md.ellipse((cx - r, cy - r, cx + r, cy + r), fill=255)
        md.ellipse((cx - r + 24, cy - r - 8, cx + r + 24, cy + r - 8), fill=0)
        img.paste(Image.new("RGBA", (w, h), S + (240,)), (0, 0), m)

    def sky_stars(n, ymax):
        dd = ImageDraw.Draw(img)
        for _ in range(n):
            star(dd, rnd.randint(20, w - 20), rnd.randint(20, ymax), rnd.randint(3, 8), S + (215,))

    d = ImageDraw.Draw(img)
    if motif == "night":
        crescent(rnd.randint(250, w - 250), rnd.randint(130, 240), rnd.randint(60, 90))
        sky_stars(rnd.randint(50, 80), h - 160)
        d = ImageDraw.Draw(img)
        d.rectangle((0, h - 70, w, h), fill=dark)
        for k in range(rnd.randint(2, 4)):
            x = rnd.randint(60, w - 120)
            d.rectangle((x, h - 260, x + 28, h - 60), fill=dark)
            d.polygon([(x - 6, h - 260), (x + 34, h - 260), (x + 14, h - 330)], fill=dark)
    elif motif == "dunes":
        crescent(rnd.randint(200, w - 200), rnd.randint(120, 220), rnd.randint(50, 75))
        sky_stars(rnd.randint(14, 24), 300)
        d = ImageDraw.Draw(img)
        for k in range(4):
            y0 = h - 70 - k * 85
            ph = rnd.uniform(0, 6.28)
            amp = 40 + 14 * k
            pts = [(0, h)] + [(x, y0 - amp * math.sin(x / (170 + 55 * k) + ph)) for x in range(0, w + 20, 20)] + [(w, h)]
            d.polygon(pts, fill=tuple(int(c * (0.42 + 0.14 * (3 - k))) for c in P) + (255,))
        for k in range(rnd.randint(3, 6)):   # kafila: chhote ooont jaise silhouette
            x = 120 + k * rnd.randint(70, 110)
            y = h - 215
            d.rectangle((x, y, x + 34, y + 12), fill=dark)
            d.ellipse((x + 10, y - 9, x + 24, y + 3), fill=dark)
            d.line((x + 4, y + 12, x + 4, y + 30), fill=dark, width=3)
            d.line((x + 28, y + 12, x + 28, y + 30), fill=dark, width=3)
    elif motif == "books":
        d.rectangle((0, h - 90, w, h), fill=dark)
        by = h - 90
        for i in range(rnd.randint(4, 6)):
            bw, bh = rnd.randint(300, 520), rnd.randint(44, 66)
            bx = (w - bw) // 2 + rnd.randint(-40, 40)
            col = tuple(min(255, int(c * rnd.uniform(0.6, 1.3)) + 15) for c in S[:3]) + (255,)
            by -= bh
            d.rounded_rectangle((bx, by, bx + bw, by + bh - 4), radius=8, fill=col)
            d.line((bx + 24, by + 8, bx + 24, by + bh - 12), fill=dark, width=3)
            d.line((bx + bw - 24, by + 8, bx + bw - 24, by + bh - 12), fill=dark, width=3)
        cx = w // 2
        d.polygon([(cx - 200, by - 6), (cx, by - 40), (cx, by - 4), (cx - 200, by + 30)], fill=lite)
        d.polygon([(cx + 200, by - 6), (cx, by - 40), (cx, by - 4), (cx + 200, by + 30)], fill=lite)
        d.ellipse((cx - 160, by - 330, cx + 160, by - 10), fill=S + (40,))
        crescent(w - 220, 150, 55)
    elif motif == "arch":
        cx, base = w // 2, h
        for k, (rw, col) in enumerate(((330, dark), (270, mid), (215, lite))):
            top = 170 + k * 55
            d.rectangle((cx - rw, top + rw, cx + rw, base), fill=col)
            d.pieslice((cx - rw, top, cx + rw, top + 2 * rw), 180, 360, fill=col)
            d.polygon([(cx - rw, top + rw), (cx, top - 70), (cx + rw, top + rw)], fill=col)
        d.rectangle((cx - 150, 330, cx + 150, base), fill=tuple(int(c * 0.5) for c in P) + (255,))
        crescent(w - 200, 120, 50)
    elif motif == "palms":
        d.rectangle((0, h - 120, w, h), fill=tuple(int(c * 0.9) for c in G) + (255,))
        for _ in range(rnd.randint(3, 5)):
            x = rnd.randint(100, w - 100)
            top = rnd.randint(220, 360)
            d.line((x, h - 110, x + rnd.randint(-30, 30), top), fill=dark, width=14)
            for a in range(-70, 71, 28):
                ex = x + 150 * math.sin(math.radians(a)) * 1.2
                ey = top - 20 + 90 * (1 - math.cos(math.radians(a))) + 40
                d.line((x, top, ex, ey), fill=dark, width=8)
        crescent(rnd.randint(200, w - 200), rnd.randint(110, 200), 55)
    elif motif == "ship":
        sky_stars(rnd.randint(20, 40), 260)
        d = ImageDraw.Draw(img)
        for k in range(5):
            y0 = h - 190 + k * 42
            pts = [(0, h)] + [(x, y0 + 12 * math.sin(x / 55 + k * 2)) for x in range(0, w + 20, 20)] + [(w, h)]
            d.polygon(pts, fill=tuple(int(c * (0.45 + 0.09 * k)) for c in P) + (255,))
        sx = w // 2 + rnd.randint(-150, 150)
        d.polygon([(sx - 90, h - 190), (sx + 90, h - 190), (sx + 60, h - 150), (sx - 60, h - 150)], fill=dark)
        d.line((sx, h - 190, sx, h - 400), fill=dark, width=8)
        d.polygon([(sx + 6, h - 395), (sx + 130, h - 215), (sx + 6, h - 215)], fill=lite)
        d.polygon([(sx - 6, h - 360), (sx - 100, h - 215), (sx - 6, h - 215)], fill=lite)
        crescent(rnd.randint(150, w - 150), rnd.randint(110, 200), 55)
    elif motif == "mandala":
        cx, cy = w // 2, h // 2
        for k in range(9, 0, -1):
            r = 40 + k * 36
            lay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ld = ImageDraw.Draw(lay)
            col = (S[0], S[1], S[2], 20 + k * 12) if k % 2 else (int(P[0] * 1.2), int(P[1] * 1.2), int(P[2] * 1.2), 120)
            star(ld, cx, cy, r, col)
            lay = lay.rotate(k * 7, center=(cx, cy))
            img = Image.alpha_composite(img, lay)
        d = ImageDraw.Draw(img)
        d.ellipse((cx - 38, cy - 38, cx + 38, cy + 38), fill=S + (230,))
    else:  # skyline
        crescent(rnd.randint(160, w - 160), rnd.randint(110, 250), rnd.randint(48, 78))
        sky_stars(rnd.randint(14, 26), 380)
        d = ImageDraw.Draw(img)
        x = rnd.randint(-40, 10)
        while x < w:
            kind = rnd.choice(["dome", "minaret", "block", "dome"])
            bw = rnd.randint(90, 190)
            top = h - rnd.randint(130, 300)
            if kind == "dome":
                d.rectangle((x, top + 60, x + bw, h), fill=dark)
                d.pieslice((x, top - 10, x + bw, top + 130), 180, 360, fill=dark)
                d.polygon([(x + bw // 2 - 4, top - 10), (x + bw // 2 + 4, top - 10), (x + bw // 2, top - 46)], fill=dark)
            elif kind == "minaret":
                mw = rnd.randint(26, 40)
                d.rectangle((x, top - 80, x + mw, h), fill=dark)
                d.polygon([(x - 6, top - 80), (x + mw + 6, top - 80), (x + mw // 2, top - 150)], fill=dark)
            else:
                d.rectangle((x, top + 30, x + bw, h), fill=dark)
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
        p, prov, sid = fetch_stock(query, tags, path, lib)
        if p:
            source, extra = prov, {"stock_id": sid}
    if not source:
        make_procedural(path, seed, tags)
        source = "procedural"
    it = lib_add(lib, path, tags, query, source, extra)
    it["uses"] = 1
    it["last_day"] = day
    used.add(path)
    return path, source


CARD_W, CARD_H = 400, 225
CARD_POS = {"A": (340, 558), "B": (88, 868)}


def prep_scene_image(src, out):
    """Image ko card ke size (thoda bada, Ken Burns movement ke liye) mein crop karta hai."""
    im = Image.open(src).convert("RGB")
    tw, th = 480, 270
    sc = max(tw / im.width, th / im.height)
    im = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.LANCZOS)
    l, t = (im.width - tw) // 2, (im.height - th) // 2
    im = im.crop((l, t, l + tw, t + th))
    im = ImageEnhance.Contrast(im).enhance(1.06)
    im = Image.blend(im, Image.new("RGB", (tw, th), THEME["panel"]), 0.07)
    im.save(out)
    return out


def prep_full_bleed(src, out):
    """Scene ko 1080x1920 cover me crop — poore center container ke full-bleed background ke liye."""
    im = Image.open(src).convert("RGB")
    tw, th = 1080, 1920
    sc = max(tw / im.width, th / im.height)
    im = im.resize((int(im.width * sc) + 1, int(im.height * sc) + 1), Image.LANCZOS)
    l, t = (im.width - tw) // 2, (im.height - th) // 2
    im = im.crop((l, t, l + tw, t + th))
    im = ImageEnhance.Contrast(im).enhance(1.04)
    im.save(out)
    return out


def make_card_assets():
    m = Image.new("L", (CARD_W, CARD_H), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, CARD_W - 1, CARD_H - 1), radius=22, fill=255)
    m.save("card_mask.png")
    for key, (x, y) in CARD_POS.items():
        fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ImageDraw.Draw(sh).rounded_rectangle((x + 4, y + 8, x + CARD_W + 4, y + CARD_H + 10), radius=24, fill=(0, 0, 0, 120))
        fr = Image.alpha_composite(fr, sh.filter(ImageFilter.GaussianBlur(9)))
        ImageDraw.Draw(fr).rounded_rectangle((x - 2, y - 2, x + CARD_W + 1, y + CARD_H + 1), radius=24,
                                             outline=GOLD + (255,), width=3)
        fr.save(f"card_frame_{key}.png")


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

    # dark gradient overlay — text/caption readability ke liye, poore frame pe
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(H):
        t = y / max(1, H - 1)
        a = int(30 + 175 * (t ** 1.5))
        gd.line((0, y, W, y), fill=(0, 0, 0, a))
    grad.save("grad.png")

    # frame (sunehri patli line) alag layer, taaki image ke upar bhi dikhe
    fr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fr)
    fd.rounded_rectangle((x0 + 16, y0 + 16, x1 - 17, y1 - 17), radius=18, outline=GOLD + (190,), width=2)
    for cx, cy in ((x0 + 16, y0 + 16), (x1 - 17, y0 + 16), (x0 + 16, y1 - 17), (x1 - 17, y1 - 17)):
        star(fd, cx, cy, 11, GOLD + (255,))
    fr.save(frame_path)
    make_card_assets()
    return path


# =====================================================================
#  CAPTION TEXT: alag-alag jagah, alag-alag size, khaas shabd bade aur sunehre
# =====================================================================
FONT_SERIF = os.environ.get("CAPTION_FONT", "DejaVu Serif")
LIGHT = "&H00F2F2F2&"
UNSPOKEN = "&H78F2F2F2&"     # abhi na bole gaye shabd: halke/aadhe-saaf
CREAM = "&H00A0CDE1&"
GOLD_ASS = "&H0000D7FF&"

TEMPLATES = {
    None: {   # card nahi (opening / CTA): poora panel
        "center":   dict(an=5, x=540, y=700, size=88, ml=110, mr=110),
        "topleft":  dict(an=7, x=96, y=585, size=64, ml=96, mr=330),
        "botleft":  dict(an=1, x=96, y=1075, size=56, ml=96, mr=420),
        "topright": dict(an=9, x=984, y=585, size=60, ml=330, mr=96),
        "big":      dict(an=5, x=540, y=770, size=112, ml=100, mr=100),
    },
    "A": {    # card upar-beech, text neeche
        "center": dict(an=8, x=434, y=805, size=84, ml=88, mr=300),
        "left":   dict(an=7, x=88, y=805, size=60, ml=88, mr=300),
        "right":  dict(an=9, x=780, y=805, size=58, ml=88, mr=300),
        "big":    dict(an=8, x=434, y=820, size=104, ml=88, mr=300),
    },
    "B": {    # card neeche-baayen, text upar
        "center": dict(an=5, x=540, y=700, size=88, ml=100, mr=100),
        "left":   dict(an=7, x=96, y=585, size=64, ml=96, mr=120),
        "right":  dict(an=9, x=984, y=585, size=62, ml=120, mr=96),
        "big":    dict(an=5, x=540, y=715, size=112, ml=100, mr=100),
    },
}
_last_tpl = {}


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


def choose_template(nwords, layout=None):
    zone = TEMPLATES[layout]
    if nwords <= 3:
        name = "big"
    else:
        names = [k for k in zone if k != "big"]
        pool = [k for k in names + ["center"] if k != _last_tpl.get(layout)]
        name = random.choice(pool or names)
    _last_tpl[layout] = name
    return zone[name]


ASS_HEAD = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
            "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, "
            "Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n")
ASS_EVENTS = "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"


def make_scene_ass(speech, speech_dur, total_dur, path, layout=None, lead=0.1):
    words = parse_words(speech)
    pages = make_pages(words)
    total_chars = sum(len(w) + 1 for w, _ in words) or 1
    styles = (f"Style: T,{FONT_SERIF},70,{LIGHT},{UNSPOKEN},&H00000000,&H80000000,"
              "-1,0,0,0,100,100,2,0,1,3,1,5,110,110,0,1\n")
    t, lines = lead, []
    for k, pg in enumerate(pages):
        tpl = choose_template(len(pg), layout)
        size = tpl["size"]
        pchars = sum(len(w) + 1 for w, _ in pg)
        pdur = speech_dur * pchars / total_chars
        end = total_dur - 0.02 if k == len(pages) - 1 else t + pdur
        txt = ""
        for w, em in pg:
            cs = max(5, int(round(pdur * (len(w) + 1) / pchars * 100)))
            fs = int(size * 1.35) if em else size
            col = GOLD_ASS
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


def build_scene(i, sc, dur, speech_dur, lead):
    """Sirf video (bina awaaz). Awaaz poore reel ki ek lagataar track hai."""

    def loop_in(path):
        return ["-loop", "1", "-framerate", "30", "-t", f"{dur:.3f}", "-i", path]

    full_file, layout = None, None
    if sc.get("image") and os.path.exists(sc["image"]):
        try:
            full_file = prep_full_bleed(sc["image"], f"fbig{i}.png")
            layout = sc.get("layout")
        except Exception as e:
            print("Scene image prep fail:", str(e)[:100])
    make_scene_ass(sc["speech"], speech_dur, dur, f"s{i}.ass", layout, lead)
    if full_file:
        # poore frame me full-bleed slow zoom — koi chhota card/PiP nahi
        cmd = ["ffmpeg", "-y", "-loglevel", "error"] + loop_in(full_file)
        n, cur, fc = 1, "0:v", ""
        fc += (f"[0:v]scale=1200:2133:force_original_aspect_ratio=increase,crop=1080:1920,"
               f"zoompan=z='1+0.0006*on':x='(iw-iw/2)/2':y='(ih-ih/2)/2':s=1080x1920:fps=30[bg];")
        cur = "bg"
    else:
        # bina image ke bhi slow-zoom background
        cmd = ["ffmpeg", "-y", "-loglevel", "error"] + loop_in("bg.png")
        n, cur, fc = 1, "0:v", ""
        fc += ("[0:v]scale=1080:1920,zoompan=z='1+0.0005*on':"
               "x='(iw-iw/2)/2':y='(ih-ih/2)/2':s=1080x1920:fps=30[bg];")
        cur = "bg"
    i_grad = n
    cmd += loop_in("grad.png")
    n += 1
    fc += f"[{cur}][{i_grad}:v]overlay=0:0:format=auto[o1];"
    cur = "o1"
    i_fr = n
    cmd += loop_in("frame.png")
    n += 1
    fc += f"[{cur}][{i_fr}:v]overlay=0:0:format=auto[o2];"
    cur = "o2"
    sticker = find_asset(sc.get("sticker"))
    if sticker:
        anim = STICKER_ANIMS[i % len(STICKER_ANIMS)]
        bob = "8*sin(2*PI*t/2.8)"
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
    fc += f"[{cur}]subtitles=s{i}.ass,format=yuv420p[v]"
    cmd += ["-filter_complex", fc, "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-r", "30", "-t", f"{dur:.3f}", f"sc{i}.mp4"]
    run(cmd)
    return dur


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
    """Asli music file ho tabhi music. Banawati (sine) music default band hai, kyunki usse 'chiss' jaisi awaaz aati thi."""
    files = glob.glob("music/*.mp3") + glob.glob("music/*.wav") + glob.glob("music/*.m4a") + glob.glob("*.mp3")
    if files:
        m = random.choice(files)
        print("Music:", m)
        return m
    if CFG.get("ambient_fallback", False):
        print("Music file nahi mili, halka ambient music bana rahe hain.")
        return make_ambient(total)
    print("Music file nahi hai: sirf awaaz (saaf).")
    return None


def _loud_measure(cmd_head, graph_fn):
    """Loudness ek baar naap kar phir seedhi (linear) normalisation: khaamoshi mein shor nahi badhta."""
    cmd = cmd_head + ["-filter_complex", graph_fn("loudnorm=I=-16:TP=-1.5:LRA=11:print_format=json"), "-map", "[a]",
                      "-f", "null", "-"]
    p = subprocess.run(cmd, capture_output=True, text=True)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", p.stderr, re.S)
    if not m:
        return None
    j = json.loads(m.group(0))
    return (f"loudnorm=I=-16:TP=-1.5:LRA=11:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
            f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")


def final_pass(video, voice, out, particles_kind="both", seed=11):
    total = dur_of(video)
    make_progress_ass(total)
    music = pick_music(total)
    vol = float(CFG.get("music_volume", 0.09))
    parts = None
    if CFG.get("animation", True):
        try:
            parts = make_particles(kind=particles_kind, seed=seed)
        except Exception as e:
            print("Animation nahi ban paya, bina animation ke aage badh rahe hain:", str(e)[:150])
    ins = ["-i", video, "-i", voice]
    nxt, mi, pi = 2, None, None
    if music:
        ins += ["-stream_loop", "-1", "-i", music]
        mi, nxt = nxt, nxt + 1
    if parts:
        ins += ["-stream_loop", "-1", "-i", parts]
        pi = nxt

    def agraph(loud):
        g = (f"[1:a]aformat=sample_rates=44100:channel_layouts=stereo,apad=whole_dur={total:.3f},"
             f"atrim=0:{total:.3f}[v0];")
        src = "v0"
        if music:
            g += (f"[{mi}:a]volume={vol},atrim=0:{total:.3f},afade=t=in:d=1.5,"
                  f"afade=t=out:st={max(total - 2, 0):.2f}:d=2[m];[v0][m]amix=inputs=2:duration=first:normalize=0[mx];")
            src = "mx"
        return g + f"[{src}]{loud}[a]"

    loud = None
    try:
        loud = _loud_measure(["ffmpeg", "-hide_banner", "-nostats"] + ins, agraph)
    except Exception as e:
        print("Loudness naap nahi payi:", str(e)[:80])
    if not loud:
        loud = "loudnorm=I=-16:TP=-1.5:LRA=11"
    if parts:
        vgraph = (f"[0:v]subtitles=prog.ass,format=gbrp[b];[{pi}:v]scale=1080:1920:flags=bilinear,format=gbrp[p];"
                  "[b][p]blend=all_mode=screen:all_opacity=0.9:shortest=1,format=yuv420p[v]")
    else:
        vgraph = "[0:v]subtitles=prog.ass[v]"
    # Meta Reels rules: H.264 4:2:0, 30fps, closed GOP, AAC<=48kHz, moov shuru mein (faststart), edit list nahi
    cmd = ["ffmpeg", "-y", "-loglevel", "error"] + ins + [
        "-filter_complex", agraph(loud) + ";" + vgraph, "-map", "[v]", "-map", "[a]", "-c:v", "libx264",
        "-preset", "veryfast", "-crf", "20", "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
        "-r", "30", "-g", "60", "-x264-params", "open-gop=0", "-maxrate", "8M", "-bufsize", "16M",
        "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
        "-movflags", "+faststart", "-use_editlist", "0", "-t", f"{total:.3f}", out]
    run(cmd)


def fit_duration(video, voice, max_s, max_factor=1.2):
    """max_s se lambi ho toh video aur awaaz dono ko saath mein thoda tez karta hai."""
    total = dur_of(video)
    f = min(total / max_s, max_factor)
    if f <= 1.03:
        return video, voice
    print(f"Video {total:.0f}s ki hai, {max_s:.0f}s ke andar laane ke liye {f:.2f}x tez kar rahe hain.")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", video, "-vf", f"setpts=PTS/{f:.4f}", "-an", "-c:v", "libx264",
         "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30", "raw_fit.mp4"])
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", voice, "-af", f"atempo={f:.4f}", "voice_fit.wav"])
    return "raw_fit.mp4", "voice_fit.wav"


def build_reel(scenes, day, style, out="reel.mp4"):
    make_background(day, pattern=style["pattern"], glow_y=style["glow_y"])
    try:
        engine = synth_voice(scenes)
    except VoiceError as e:
        if CFG.get("voice_backup", "skip") == "gtts":
            print(str(e), "- poori reel gTTS (backup) awaaz se bana rahe hain.")
            engine = synth_voice(scenes, force_backup=True)
        else:
            raise SystemExit(f"{e}. Alag/robotic awaaz na aaye, isliye aaj ka video nahi bana. "
                             "Kal dobara chalega (ya 'voice_backup': 'gtts' set karo).")
    voice_postprocess("voice_raw.wav", "voice_full.wav", float(CFG.get("voice_speed", 1.05)))
    total = dur_of("voice_full.wav")
    sil = detect_silences("voice_full.wav")
    weights = [len(clean_for_tts(sc["speech"])) for sc in scenes]
    bounds = split_points(sil, total, weights)
    plan = plan_timing(bounds, total, sil)
    fps = 30
    cuts = [0.0] + [b["mid"] for b in bounds] + [total]
    cf = [round(c * fps) for c in cuts]
    for k in range(1, len(cf)):
        cf[k] = max(cf[k], cf[k - 1] + 15)          # har scene kam se kam 0.5s
    durs = [(cf[k + 1] - cf[k]) / fps for k in range(len(cf) - 1)]
    for i, sc in enumerate(scenes):
        p = plan[i]
        sd = max(0.8, p["speech_dur"] - (p["dur"] - durs[i]))
        build_scene(i, sc, durs[i], sd, p["lead"])
    with open("list.txt", "w") as f:
        for i in range(len(scenes)):
            f.write(f"file 'sc{i}.mp4'\n")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "raw.mp4"])
    vfit, afit = fit_duration("raw.mp4", "voice_full.wav", float(CFG.get("max_seconds", 48)))
    final_pass(vfit, afit, out, particles_kind=style["particles"], seed=style["seed"])
    real = sum(1 for b in bounds if b["real"])
    print(f"Voice engine: {engine} | {len(scenes)} scenes | kat-ne ki jagah: {real}/{len(bounds)} asli khaamoshi par")
    return out


# =====================================================================
# SCRIPT -> SCENE LIST (hook, story, cta) + images
# =====================================================================
def assemble_scenes(script, day):
    single = str(CFG.get("sticker_mode", "multi")).lower() == "single"
    char = CFG.get("character") or "st_explain.png"
    rs = CFG["role_stickers"]
    kw = str(CFG.get("gate_keyword", "NOTES")).upper()
    hook = script["hook"]
    scenes = [
        {"kind": "hook", "speech": hook["speech"], "emotion_en": hook.get("emotion_en", "mysterious and curious"),
         "pause_after": 0.35, "sticker": char if single else rs.get("hook"),
         "image_query": hook.get("image_query", ""), "image_tags": hook.get("image_tags", [])},
    ]
    last = scenes[0]["sticker"]
    for sc in script["scenes"]:
        if single:
            pick = char
        else:
            options = CFG["mood_stickers"].get(sc.get("mood", "neutral"), CFG["mood_stickers"]["neutral"])
            allm = [x for lst in CFG["mood_stickers"].values() for x in lst]
            options = [o for o in options if o != last] or [o for o in dict.fromkeys(allm) if o != last] or options
            pick = random.choice(options)
        last = pick
        scenes.append({"kind": "story", "speech": sc["speech"], "emotion_en": sc.get("emotion_en", "warm and clear"),
                       "pause_after": sc.get("pause_after", 0.2), "sticker": pick,
                       "image_query": sc.get("image_query", ""), "image_tags": sc.get("image_tags", [])})
    cta = CFG["cta_text"].replace("{kw}", kw)
    scenes.append({"kind": "cta", "speech": cta, "emotion_en": "warm, proud and inviting",
                   "pause_after": 0.3, "sticker": char if single else rs.get("cta")})
    return scenes


def attach_images(scenes, day, seed):
    """Har scene ke bol ke hisaab se image: library -> (Gemini) -> Pixabay -> khud banai art. Card mein dikhti hai."""
    for sc in scenes:
        sc["image"], sc["layout"] = None, None
    if not CFG.get("scene_images", True):
        return []
    lib = load_lib()
    used, names, flip = set(), [], 0
    for k, sc in enumerate(scenes):
        if sc["kind"] not in ("hook", "story") or not (sc.get("image_query") or sc.get("image_tags")):
            continue
        try:
            path, src = get_scene_image(lib, sc.get("image_query", ""), sc.get("image_tags", []), used, seed + k, day)
            sc["image"] = path
            sc["layout"] = "A" if flip % 2 == 0 else "B"
            flip += 1
            names.append(f"{os.path.basename(path)} ({src})")
        except Exception as e:
            print("Scene image fail, bina image ke:", str(e)[:150])
    lib_prune(lib)
    save_lib(lib)
    print("Images:", names)
    return names


# =====================================================================
#  AUTO-POST: Instagram (Reel + Story) aur YouTube (Shorts)
# =====================================================================
def mp4_report(path):
    """File Meta ke rules par khari utarti hai ya nahi: moov shuru mein, edit list nahi, codec details."""
    rep = {"size_mb": round(os.path.getsize(path) / 1e6, 2), "moov_first": None, "elst": None}
    try:
        with open(path, "rb") as f:
            data = f.read()
        pos, order, n = 0, [], len(data)
        while pos + 8 <= n:
            size = int.from_bytes(data[pos:pos + 4], "big")
            typ = data[pos + 4:pos + 8].decode("latin1")
            hdr = 8
            if size == 1:
                size, hdr = int.from_bytes(data[pos + 8:pos + 16], "big"), 16
            elif size == 0:
                size = n - pos
            if typ == "moov":
                rep["elst"] = b"elst" in data[pos:pos + size]
            order.append(typ)
            if size < hdr:
                break
            pos += size
        if "moov" in order and "mdat" in order:
            rep["moov_first"] = order.index("moov") < order.index("mdat")
        pj = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
                                      "stream=codec_name,profile,pix_fmt,width,height,r_frame_rate,sample_rate,channels",
                                      "-show_entries", "format=duration", "-of", "json", path])
        rep["probe"] = json.loads(pj)
    except Exception as e:
        rep["error"] = str(e)[:100]
    return rep


def ensure_ig_ready(path):
    rep = mp4_report(path)
    streams = [(x.get("codec_name"), x.get("pix_fmt") or x.get("sample_rate")) for x in rep.get("probe", {}).get("streams", [])]
    print(f"Video file check: {rep['size_mb']}MB | moov shuru mein: {rep['moov_first']} | edit list: {rep['elst']} | {streams}")
    if rep.get("moov_first") is False or rep.get("elst"):
        fixed = "reel_ig.mp4"
        try:
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-c", "copy", "-avoid_negative_ts", "make_zero",
                 "-movflags", "+faststart", "-use_editlist", "0", fixed])
            r2 = mp4_report(fixed)
            print(f"File theek ki gayi: moov shuru mein: {r2['moov_first']} | edit list: {r2['elst']}")
            return fixed
        except Exception as e:
            print("File theek nahi ho paayi, original use ho rahi hai:", str(e)[:100])
    return path


def make_safe_copy(src, dst="reel_safe.mp4"):
    """Dobara encode: Main profile, level 4.0, steady 5 Mbps, AAC 48kHz 128k (Meta ke Reels spec ke andar)."""
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-c:v", "libx264", "-profile:v", "main", "-level", "4.0",
         "-pix_fmt", "yuv420p", "-r", "30", "-g", "60", "-b:v", "4M", "-maxrate", "5M", "-bufsize", "10M",
         "-x264-params", "open-gop=0", "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2",
         "-movflags", "+faststart", "-use_editlist", "0", dst])
    return dst


def github_public_url(path):
    """Private repo mein bhi kaam karta hai: GitHub Release asset ka thodi der ke liye public (signed) link banata hai.
    Return: (url, cleanup_function)."""
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "").strip()
    if not (token and repo):
        raise RuntimeError("GITHUB_TOKEN / GITHUB_REPOSITORY nahi mile (workflow mein GITHUB_TOKEN env chahiye)")
    H = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    tag = f"tmp-reel-{int(time.time())}"
    r = requests.post(f"https://api.github.com/repos/{repo}/releases", headers=H, timeout=60,
                      json={"tag_name": tag, "name": tag, "prerelease": True, "draft": False})
    if r.status_code not in (200, 201):
        raise RuntimeError(f"Release nahi bani: {r.status_code} {r.text[:200]}")
    rel = r.json()

    def cleanup():
        try:
            requests.delete(f"https://api.github.com/repos/{repo}/releases/{rel['id']}", headers=H, timeout=30)
            requests.delete(f"https://api.github.com/repos/{repo}/git/refs/tags/{tag}", headers=H, timeout=30)
        except Exception:
            pass

    try:
        up = rel["upload_url"].split("{")[0] + "?name=reel.mp4"
        with open(path, "rb") as f:
            a = requests.post(up, headers={**H, "Content-Type": "video/mp4"}, data=f, timeout=600)
        if a.status_code not in (200, 201):
            raise RuntimeError(f"Asset upload fail: {a.status_code} {a.text[:200]}")
        asset = a.json()
        d = requests.get(asset["url"], headers={**H, "Accept": "application/octet-stream"}, allow_redirects=False, timeout=60)
        url = d.headers.get("Location") if d.status_code in (301, 302, 303, 307) else None
        if not url:
            url = asset.get("browser_download_url")
        if not url:
            raise RuntimeError(f"Public link nahi mila: {d.status_code}")
        return url, cleanup
    except Exception:
        cleanup()
        raise


def _ig_attempt(video_path, caption, media_type, uid, tok, video_url=None):
    payload = {"media_type": media_type, "access_token": tok}
    if video_url:
        payload["video_url"] = video_url
    else:
        payload["upload_type"] = "resumable"
    if media_type == "REELS":
        payload["caption"] = caption[:2150]
        if CFG.get("instagram_ai_label", True):
            payload["is_ai_generated"] = "true"
    if media_type == "REELS" and CFG.get("thumb_offset_ms"):
        payload["thumb_offset"] = str(int(CFG["thumb_offset_ms"]))     # cover/thumbnail ke liye frame
    r = requests.post(f"{META_BASE}/{uid}/media", data=payload, timeout=60)
    if r.status_code != 200 and "thumb_offset" in payload:
        print("thumb_offset ke saath container nahi bana, bina uske dobara...")
        payload.pop("thumb_offset")
        r = requests.post(f"{META_BASE}/{uid}/media", data=payload, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"Instagram {media_type} container nahi bana: {r.status_code} {r.text[:300]}")
    j = r.json()
    cid = j["id"]
    if not video_url:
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
    return cid


def post_instagram(video_path, caption, media_type="REELS"):
    uid = os.environ.get("IG_USER_ID", "").strip()
    tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not (uid and tok):
        print("Instagram: IG_USER_ID / IG_ACCESS_TOKEN secret nahi mile, auto-post skip.")
        return None
    video_path = ensure_ig_ready(video_path)
    try:
        dur = dur_of(video_path)
        if dur > 45:
            print(f"DHYAN: video {dur:.0f} second ki hai. Kuch accounts par Meta API 40-45 second se lambi Reels reject karta hai.")
    except Exception:
        pass
    cid, last = None, None
    modes = ["direct", "safe", "link"]
    for n, mode in enumerate(modes, 1):
        cleanup = None
        try:
            if mode == "direct":
                cid = _ig_attempt(video_path, caption, media_type, uid, tok)
            elif mode == "safe":
                cid = _ig_attempt(make_safe_copy(video_path), caption, media_type, uid, tok)
            else:
                url, cleanup = github_public_url(video_path)
                print("Public link se koshish (GitHub Release)...")
                cid = _ig_attempt(video_path, caption, media_type, uid, tok, video_url=url)
            print(f"Instagram {media_type}: '{mode}' tareeke se upload/processing ho gayi.")
            break
        except Exception as e:
            last = e
            print(f"Instagram {media_type} koshish {n}/3 ('{mode}') fail: {str(e)[:260]}")
            if n < len(modes):
                time.sleep(20)
        finally:
            if cleanup:
                cleanup()
    if not cid:
        raise last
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
def _speech_end_clean(s):
    t = str(s).replace("*", "").replace("\u2026", ".").strip()
    return t.strip('"“”\'‘’()[]{} ')


def valid(cand):
    try:
        hook_words = len(_speech_end_clean(cand["hook"]["speech"]).split())
        story_words = sum(len(_speech_end_clean(s["speech"]).split()) for s in cand["scenes"])
        n = len(cand["scenes"])
        ok = 5 <= hook_words <= 14 and 70 <= story_words <= 120 and 5 <= n <= 10 and bool(str(cand.get("source_note") or "").strip())
        last = _speech_end_clean(cand["scenes"][-1]["speech"])
        for sc in cand["scenes"]:
            sp = _speech_end_clean(sc["speech"])
            if not sp or sp[-1] not in ".!?۔।" or sp.endswith("..."):
                ok = False
        if len(last.split()) < 5:
            ok = False
        if not ok:
            print(f"Script theek nahi (hook {hook_words}, story {story_words} shabd, {n} scenes, ya vaakya adhura), dobara...")
        return ok
    except Exception as e:
        print("Script ka format galat:", e)
        return False


def reels_today(media):
    """Aaj (IST) post hue reels ki ginti."""
    if not media:
        return 0
    ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
    today = datetime.datetime.now(ist).date()
    n = 0
    for m in media:
        try:
            ts = str(m.get("timestamp") or "").replace("Z", "+00:00")
            dt = datetime.datetime.fromisoformat(ts)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=datetime.timezone.utc)
            dt = dt.astimezone(ist)
        except Exception:
            continue
        if dt.date() == today and (m.get("media_product_type") in ("REELS", None)):
            n += 1
    return n


def main():
    data = load_data()
    data["videos"] = [v for v in data["videos"] if isinstance(v, dict)]
    force = bool(os.environ.get("FORCE"))
    custom_topic = os.environ.get("CUSTOM_TOPIC", "").strip()
    try:
        media = list_recent_media(12)
    except Exception:
        media = None
    if media and not force:
        today_n = reels_today(media)
        if today_n >= 3:
            print("Aaj ke 3 reels already post ho chuke hain — naya reel nahi banaya.")
            return
        if today_n:
            print(f"Aaj {today_n} reels already post hain — 3 tak banega.")
    try:
        refresh_metrics(data)
        snapshot_followers(data)
        update_learning(data)
    except Exception as e:
        print("Metrics/learning step fail (video phir bhi banega):", str(e)[:150])

    day = int(CFG["start_day"]) + count_for_day(data)
    theme = pick_theme(data)
    set_theme(theme)
    style = {"pattern": random.choice(PATTERNS), "glow_y": random.choice([-120, 0, 140]),
             "particles": random.choice(["both", "flowers", "sparkles", "both"]), "seed": random.randint(1, 10 ** 6)}
    category = choose_category(data)
    region = "topic se relevant region; koi geographic restriction nahi"
    generated_rows = load_generated_topic_log()
    recent = [v.get("topic", "") for v in data["videos"][-80:]] + [str(x.get("topic") or x.get("title") or "") for x in generated_rows[-30:]]
    recent_lanes = [str(v.get("category", ""))[:30] for v in data["videos"][-3:]]
    hint = (performance_hint(data) + " " + playbook_hint(data) + " " + coach_hint()).strip()
    print(f"Day {day} | theme={theme} pattern={style['pattern']} | lane={category[:45]}")

    mode = str(CFG.get("fact_check", "warn")).lower()
    script, issues = None, []
    for _ in range(6):
        try:
            cand = make_script(category, recent, region, hint, recent_lanes, custom_topic)
            if not valid(cand):
                continue
            if topic_is_too_similar(cand.get("topic"), recent):
                print("Topic recent draft se milta-julta hai; naya topic maang rahe hain.")
                continue
            ok, complete, found = True, True, []
            if mode != "off":
                try:
                    check = fact_check(cand)
                    ok = bool(check.get("ok"))
                    complete = check.get("complete", True) is not False
                    found = check.get("issues", [])
                    print("Fact-check:", check)
                except Exception as e:
                    print("Fact-check call fail:", str(e)[:150])
                    if mode == "block":
                        continue
        except Exception as e:
            print("Is koshish mein script fail:", str(e)[:200])
            continue
        if not complete:
            print("Kahani poori/logical nahi lagi, dobara likhwa rahe hain:", found)
            continue
        if ok or mode != "block":
            script, issues = cand, ([] if ok else found)
            break
    if not script:
        raise SystemExit("6 koshish ke baad bhi poori, sahi script nahi bani. Aaj video nahi bana. Kal dobara chalega.")
    if issues:
        print("FACT-CHECK WARNING (video phir bhi ban raha hai, post ke baad khud check karna):", issues)

    record_generated_topic(script, category.split(":", 1)[0])
    print("Topic:", script["topic"])
    scenes = assemble_scenes(script, day)
    image_names = attach_images(scenes, day, style["seed"])
    build_reel(scenes, day, style)

    kw = str(CFG.get("gate_keyword", "NOTES")).upper()
    title = str(script.get("title") or script["topic"]).strip()
    tags, seen = [], set()
    for t in ["#IslamicFacts"] + list(script.get("hashtags", [])):
        t = "#" + str(t).strip().lstrip("#").replace(" ", "")
        if len(t) > 1 and t.lower() not in seen:
            seen.add(t.lower())
            tags.append(t)
    tags = tags[: int(CFG.get("hashtags_max", 12))]
    notes = str(script.get("notes") or "").strip()
    if not notes:
        notes = "\n".join("- " + sc["speech"].replace("*", "") for sc in script["scenes"])[:600] + f"\nSource: {script['source_note']}"
    caption = (f"{title}\n\n{script['caption']}\n\nSource: {script['source_note']}\n\n"
               f"Poore notes chahiye? Comment mein {kw} likho aur page follow karo, notes DM mein mil jayenge.\n\n"
               f"Follow: {CFG['handle']}\n\n" + " ".join(tags))
    with open("caption.txt", "w", encoding="utf-8") as f:
        f.write(caption)
    # Same title/caption pehle se post hai to dobara post mat karo (duplicate check).
    dup = find_recent_duplicate(title, caption, media) if media else None
    if dup and not force:
        if _record_skip(data, dup, "Ye reel pehle se Instagram par hai (duplicate)", "duplicate"):
            print("Ye reel pehle se Instagram par hai (duplicate) — aaj post nahi kiya.")
        else:
            print("Ye reel pehle se Instagram par hai (duplicate record pehle se hai) — aaj post nahi kiya.")
        return
    try:
        make_cover(title, day, scenes[0].get("sticker"))
    except Exception as e:
        print("Cover image fail (video par asar nahi):", str(e)[:100])
    with open("script_review.txt", "w", encoding="utf-8") as f:
        f.write(f"DAY {day}\nTITLE: {title}\nTOPIC: {script['topic']}\nLANE: {category}\nTHEME: {theme}\n"
                f"SOURCE: {script['source_note']}\nIMAGES: {image_names}\n"
                f"FACT-CHECK WARNINGS: {issues or 'koi nahi'}\n\nNOTES (DM mein jayenge):\n{notes}\n\n")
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
                yt_title = f"{title} | Day {day} #Shorts"
                posted["youtube"] = post_youtube("reel.mp4", yt_title, caption, [t.lstrip("#") for t in tags])
            except Exception as e:
                print("YOUTUBE POST FAIL (video artifact mein save hai, manual daal sakte ho):", e)

    ist = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)
    permalink, perm_ts = "", ""
    if posted.get("instagram"):
        permalink, perm_ts = fetch_permalink(posted["instagram"])
    entry = {"date": str(datetime.date.today()), "day": day, "topic": script["topic"], "title": title,
             "category": category, "region": region, "theme": theme, "pattern": style["pattern"],
             "hook": script["hook"]["speech"], "source_note": script["source_note"],
             "hashtags": tags, "posted_hour_ist": ist.hour,
             "notes": notes[:900], "check_issues": issues,
             "facts": " ".join(sc["speech"].replace("*", "") for sc in script["scenes"])[:900],
             "images": image_names, "posted": posted, "permalink": permalink}
    if perm_ts:
        entry["posted_at"] = perm_ts
    data["videos"].append(entry)
    save_data(data)


if __name__ == "__main__":
    main()

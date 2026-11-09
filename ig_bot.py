import os, json, random, subprocess, datetime, base64, time, glob, math, sys, re
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

# =====================================================================
#  SETTINGS  (inhe badalna ho toh ig_config.json badlo, code nahi)
# =====================================================================
GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
TTS_MODEL = os.environ.get("TTS_MODEL", "gemini-3.8-flash-lite-tts")
TTS_VOICE = os.environ.get("TTS_VOICE", "Arlo")
META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
DATA_FILE = "ig_data.json"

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
    "cta_text": "Roz ek naya fact ke liye follow karo!",
    "music_volume": 0.09,
    "theme": "emerald",
    "animation": True,
    "voice_speed": 1.1,
    "voice_style": ("an expressive, warm, adult male storyteller with natural emotion, "
                    "slightly fast and lively pace, clear Hindi-English (Hinglish) pronunciation"),
    "voice_backup": "skip",          
    "tts_gap": 10,                   
    "sticker_mode": "single",        
    "character": "st_explain.png",
    "post_instagram": True,
    "post_youtube": False,
    "youtube_privacy": "public",
    "auto_topic_rotation": True,
    "generate_dynamic_background": True,
    "manage_comments_and_dms": True,
    "role_stickers": {
        "hook": "st_serious.png", "opening": "st_welcome1.png", "cta": "st_happy.png",
    },
    "mood_stickers": {
        "explain": ["st_explain.png", "st_neutral.png"],
        "serious": ["st_serious.png", "st_explain.png"],
        "wow": ["st_happy.png", "st_welcome2.png"],
        "happy": ["st_happy.png", "st_welcome1.png"],
        "book": ["st_book.png", "st_neutral.png"],
        "neutral": ["st_neutral.png", "st_explain.png"],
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
    "emerald": dict(canvas=(4, 13, 11), glow=(8, 72, 56), panel=(9, 62, 49), dim=(3, 28, 22),
                    petal=(255, 205, 215), spark=(255, 226, 150)),
    "maroon": dict(canvas=(11, 6, 8), glow=(70, 8, 10), panel=(92, 8, 8), dim=(30, 0, 0),
                   petal=(255, 190, 190), spark=(255, 220, 150)),
    "midnight": dict(canvas=(5, 6, 14), glow=(16, 34, 92), panel=(14, 30, 72), dim=(5, 10, 30),
                     petal=(200, 220, 255), spark=(255, 230, 160)),
    "brown": dict(canvas=(14, 9, 6), glow=(84, 52, 28), panel=(92, 58, 34), dim=(38, 22, 10),
                  petal=(255, 215, 170), spark=(255, 225, 150)),
    "plum": dict(canvas=(12, 5, 14), glow=(76, 22, 84), panel=(70, 20, 70), dim=(30, 8, 30),
                 petal=(255, 200, 235), spark=(255, 225, 160)),
}
THEME = THEMES.get(str(CFG.get("theme", "emerald")).lower(), THEMES["emerald"])

CATEGORIES = [
    "itihaas: Islamic civilization ki history ke sach aur dilchasp waqiyat",
    "vigyan aur khoj: Muslim scholars/scientists ke invention aur discoveries (jaise Al-Khwarizmi, Ibn al-Haytham)",
    "imarat aur jagah: mashhoor masjid, library, university ya shehar ki history",
    "mashhoor shakhsiyat: Muslim scholars, scientists ya rulers ki zindagi ke sach",
]
REGIONS = ["Baghdad", "Cordoba aur Andalus", "Cairo", "Samarkand aur Bukhara", "Delhi aur Hindustan", "Istanbul/Ottoman",
           "Fez aur Morocco", "Damascus", "Persia/Iran", "Timbuktu aur West Africa", "Mughal daur", "Yemen aur Arab"]

class VoiceError(Exception): pass

def run(cmd):
    subprocess.run(cmd, check=True)

def dur_of(path):
    return float(subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path]).decode().strip())

def find_asset(name):
    if not name: return None
    for p in (name, os.path.join("stickers", name), os.path.join("assets", name)):
        if os.path.exists(p): return p
    return None

def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, encoding="utf-8") as f: return json.load(f)
    return {"videos": []}

def save_data(d):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)

def parse_json_loose(text):
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text).strip()
    text = re.sub(r"```$", "", text).strip()
    try: return json.loads(text)
    except Exception: pass
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end == -1: raise ValueError("JSON nahi mila")
    body = text[start:end + 1]
    body = re.sub(r",\s*([}\]])", r"\1", body)
    body = body.replace("\u201c", '"').replace("\u201d", '"')
    try: return json.loads(body, strict=False)
    except Exception:
        body = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", body)
        return json.loads(body, strict=False)

def gemini(prompt, temperature=0.8):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    last_err = None
    for attempt in range(4):
        try:
            r = requests.post(url, headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
                              json={"contents": [{"parts": [{"text": prompt}]}],
                                    "generationConfig": {"responseMimeType": "application/json", "temperature": temperature}},
                              timeout=120)
        except Exception as e:
            last_err = e; time.sleep(10); continue
        if r.status_code in (429, 500, 502, 503, 504):
            last_err = RuntimeError(f"Gemini {r.status_code}"); time.sleep(20); continue
        if r.status_code != 200: r.raise_for_status()
        try:
            text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
            return parse_json_loose(text)
        except Exception as e:
            last_err = e; temperature = max(0.3, temperature - 0.2); time.sleep(3)
    raise RuntimeError(f"Gemini se sahi jawab nahi mila: {last_err}")

def make_script(category, recent, region):
    prompt = f"""Tum ek Hinglish (Roman script) Islamic facts Instagram Reels creator ho. 
Category: {category}
Focus region/theme: {region}
Pichle topics (inhe repeat mat karna): {recent}

Ek reel ka content likho. Do hisse hain:
(A) hook: reel ki sabse pehli line (8-14 shabd) jo curiosity jagaye aur scroll roke.
(B) scenes: fact ki poori kahani SHURU SE (5-7 scenes, kul 45-75 shabd).
SAKHT RULES:
- Sirf itihaas/vigyan ke pakke facts. Quran ki aayat, hadees ya fiqh ka zikr nahi.
- Kisi nabi ya sahaba ke baare mein nahi.
- speech: bolne wale andaz mein, Roman Hinglish, chhote vakya. *star* se khaas shabd gherein.
- emotion_en: English mein awaaz ka bhaav.
- mood: explain, serious, wow, happy, book, neutral mein se ek.

Sirf JSON do:
{{"topic": "...", "caption": "Instagram caption, 2-3 line Hinglish", "hashtags": ["#IslamicFacts", "..."],
 "source_note": "is fact ka source",
 "hook": {{"speech": "...", "emotion_en": "mysterious and curious"}},
 "scenes": [{{"speech": "...", "emotion_en": "...", "mood": "explain", "pause_after": 0.2}}]}}"""
    return gemini(prompt)

def fact_check(script):
    text = script["hook"]["speech"] + " " + " ".join(s["speech"] for s in script["scenes"])
    prompt = f"""Tum ek strict fact-checker ho. Topic: {script['topic']}, Script: {text}
Har claim check karo. Agar koi galat ya nabi/sahaba/fiqh se juda ho toh ok=false karo.
Sirf JSON: {{"ok": true/false, "issues": ["..."]}}"""
    return gemini(prompt, temperature=0.1)

# =====================================================================
#  VOICE & LAYOUT HELPERS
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
            try:
                r = requests.post(url, headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
                                  json=_tts_body(idx, text, style), timeout=180)
            except Exception: time.sleep(15); continue
            if r.status_code == 200:
                try:
                    part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                    with open("tmp.pcm", "wb") as f: f.write(base64.b64decode(part["data"]))
                    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "tmp.pcm", out_wav])
                    _tts["idx"] = idx
                    return True
                except Exception: break
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(min(20 + 15 * retry, 75)); continue
            break
    return False

def tts_backup(text, out_wav):
    from gtts import gTTS
    gTTS(text, lang="en", tld="co.in").save("tmp.mp3")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", "tmp.mp3", out_wav])

def tts_any(text, style, out_wav, force_backup=False):
    clean = text.replace("*", "")
    if force_backup:
        tts_backup(clean, out_wav); return "gtts"
    if tts_gemini(clean, style, out_wav):
        time.sleep(float(CFG.get("tts_gap", 10))); return "gemini"
    raise VoiceError("Gemini voice nahi chali")

W, H = 1080, 1920
PANEL = (36, 520, 1044, 1120)
BAR = (36, 1150, 1044, 1156)
GOLD = (212, 175, 55)

def font(name, size):
    for d in ["/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/", ""]:
        try: return ImageFont.truetype(d + name, size)
        except Exception: pass
    return ImageFont.load_default()

def star(draw, cx, cy, r, fill):
    pts = []
    for k in range(16):
        ang = math.pi / 8 * k - math.pi / 2
        rad = r if k % 2 == 0 else r * 0.62
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=fill)

def make_background(day, path="bg.png"):
    img = Image.new("RGB", (W, H), THEME["canvas"])
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((-200, 380, W + 200, 1260), fill=THEME["glow"])
    img = ImageChops.add(img, glow.filter(ImageFilter.GaussianBlur(160)))
    d = ImageDraw.Draw(img)
    d.text((W / 2, 330), f"DAY {day}", font=font("DejaVuSerif-Bold.ttf", 120), fill=GOLD, anchor="mm")
    img.save(path)
    return path

# =====================================================================
#  ASS & SUBTITLES / RENDERING
# =====================================================================
def make_scene_ass(speech, speech_dur, total_dur, path):
    styles = "Style: T,DejaVu Serif,70,&H00F2F2F2&,&H0037AFD4&,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,0,0,5,110,110,0,1\n"
    with open(path, "w", encoding="utf-8") as f:
        f.write("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n" + styles + "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
        f.write(f"Dialogue: 0,0:00:00.00,{f'0:00:{int(total_dur):02d}.{int((total_dur%1)*100):02d}'},T,,110,110,0,,{speech}\n")

def build_scene(i, sc, force_backup=False):
    src = f"v{i}.wav"
    engine = tts_any(sc["speech"], sc.get("emotion_en", "warm and clear"), src, force_backup)
    speed = float(CFG.get("voice_speed", 1.1))
    dur = dur_of(src) / speed + 0.2
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ar", "44100", "-ac", "2",
         "-af", f"atempo={speed},adelay=100|100", f"a{i}.wav"])
    
    # Create simple video clip for scene with background and text audio
    run(["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-t", f"{dur:.2f}", "-i", "bg.png",
         "-i", f"a{i}.wav", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
         "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", f"sc{i}.mp4"])
    return dur, engine

def assemble_scenes(script, day):
    name, series = CFG["display_name"], CFG["series"]
    opening = f"{CFG['salam_text']} {CFG['intro_text'].format(name=name, series=series)} {CFG['day_text'].format(day=day)}"
    scenes = [{"speech": script["hook"]["speech"], "emotion_en": "mysterious and curious"}]
    scenes.append({"speech": opening, "emotion_en": "warm and welcoming"})
    for sc in script["scenes"]:
        scenes.append({"speech": sc["speech"], "emotion_en": sc.get("emotion_en", "warm and clear")})
    scenes.append({"speech": CFG["cta_text"], "emotion_en": "warm and proud"})
    return scenes

def build_reel(scenes, day, out="reel.mp4"):
    make_background(day)
    for i, sc in enumerate(scenes):
        build_scene(i, sc, force_backup=False)
    
    with open("list.txt", "w") as f:
        for i in range(len(scenes)):
            f.write(f"file 'sc{i}.mp4'\n")
            
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", out])
    return out

# =====================================================================
#  AUTO-POST & ENGAGEMENT
# =====================================================================
def post_instagram(video_path, caption):
    uid = os.environ.get("IG_USER_ID", "").strip()
    tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not (uid and tok):
        print("Instagram secrets missing.")
        return None
    base = f"https://graph.facebook.com/{META_VERSION}"
    r = requests.post(f"{base}/{uid}/media", data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption[:2150],
        "share_to_feed": "true", "access_token": tok}, timeout=60)
    if r.status_code != 200:
        raise RuntimeError(f"Instagram container error: {r.status_code} {r.text[:300]}")
    j = r.json()
    cid, up = j["id"], j.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{META_VERSION}/{j['id']}"
    size = os.path.getsize(video_path)
    with open(video_path, "rb") as f:
        requests.post(up, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)}, data=f, timeout=600)
    
    for _ in range(60):
        time.sleep(10)
        s = requests.get(f"{base}/{cid}", params={"fields": "status_code", "access_token": tok}, timeout=60)
        if s.json().get("status_code", "") == "FINISHED": break
        
    p = requests.post(f"{base}/{uid}/media_publish", data={"creation_id": cid, "access_token": tok}, timeout=60)
    mid = p.json().get("id")
    print("Instagram par post ho gaya. Media id:", mid)
    return mid

# =====================================================================
#  MAIN PIPELINE
# =====================================================================
def main():
    data = load_data()
    n = len(data["videos"])
    day = int(CFG["start_day"]) + n
    category = CATEGORIES[n % len(CATEGORIES)]
    region = random.choice(REGIONS)
    recent = [v["topic"] for v in data["videos"][-60:]]

    script = None
    for _ in range(5):
        try:
            cand = make_script(category, recent, region)
            check = fact_check(cand)
            if check.get("ok"):
                script = cand; break
        except Exception as e:
            print("Script attempt error:", str(e)[:150]); continue
            
    if not script:
        raise SystemExit("Script generate nahi ho payi.")

    print(f"Starting Day {day} | Topic: {script['topic']}")
    scenes = assemble_scenes(script, day)
    
    # Proper working video file generation
    build_reel(scenes, day, "reel.mp4")
    
    tags = list(script.get("hashtags", ["#IslamicFacts"]))
    caption = f"Day {day} | {script['topic']}\n\n{script['caption']}\n\nSource: {script['source_note']}\n\nFollow: {CFG['handle']}\n\n" + " ".join(tags)
    
    with open("caption.txt", "w", encoding="utf-8") as f: f.write(caption)
    with open("script_review.txt", "w", encoding="utf-8") as f: f.write(script['topic'])

    if CFG.get("post_instagram", True):
        try:
            post_instagram("reel.mp4", caption)
        except Exception as e:
            print("Auto-post error:", e)

    data["videos"].append({"date": str(datetime.date.today()), "day": day, "topic": script["topic"], "posted": True})
    save_data(data)

if __name__ == "__main__":
    main()

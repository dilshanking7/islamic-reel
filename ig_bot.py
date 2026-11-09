import os, json, random, subprocess, datetime, base64, time, glob, math, sys, re
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

# =====================================================================
#  SETTINGS & MULTI-KEY GEMINI FALLBACK
# =====================================================================
# Tum ek se zyada Gemini keys commas (,) se alag karke de sakte ho (jaise: key1,key2)
GEMINI_KEYS_RAW = os.environ.get("GEMINI_API_KEY", "").strip()
GEMINI_KEYS = [k.strip() for k in GEMINI_KEYS_RAW.split(",") if k.strip()]
if not GEMINI_KEYS:
    raise SystemExit("Error: GEMINI_API_KEY secret missing hai!")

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
    "Quran aur Hadith ke khoobsurat aur chokane wale facts, aayat ke pehlu",
    "itihaas aur taqatwar waqiyat: Islamic civilization ki history ke sach",
    "vigyan aur khoj: Muslim scholars aur scientists ki discoveries",
    "imarat, azeem masjidon aur purane shehron ki kahaniyan",
    "mashhoor shakhsiyat aur unke zindagi ke hairangez pehlu"
]
REGIONS = ["Madinah", "Makkah", "Baghdad", "Cordoba aur Andalus", "Cairo", "Samarkand aur Bukhara", "Delhi aur Hindustan", "Istanbul/Ottoman", "Damascus"]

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

# =====================================================================
#  GEMINI WITH AUTOMATIC KEY FALLBACK
# =====================================================================
def gemini(prompt, temperature=0.8):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    last_err = None
    
    # Try each available Gemini key in rotation if one fails or hits rate limit
    for key_idx, current_key in enumerate(GEMINI_KEYS):
        for attempt in range(2):
            try:
                r = requests.post(url, headers={"x-goog-api-key": current_key, "Content-Type": "application/json"},
                                  json={"contents": [{"parts": [{"text": prompt}]}],
                                        "generationConfig": {"responseMimeType": "application/json", "temperature": temperature}},
                                  timeout=120)
            except Exception as e:
                last_err = e; time.sleep(5); continue
            
            if r.status_code in (429, 500, 502, 503, 504):
                print(f"Gemini Key #{key_idx+1} busy ({r.status_code}), switching / retrying...")
                last_err = RuntimeError(f"Gemini {r.status_code}")
                time.sleep(10)
                break # Switch to next key
            
            if r.status_code != 200:
                print(f"Gemini Key #{key_idx+1} error:", r.status_code, r.text[:200])
                break
                
            try:
                text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                return parse_json_loose(text)
            except Exception as e:
                last_err = e
                print(f"Gemini response parse error on Key #{key_idx+1}:", str(e)[:100])
                break
                
    raise RuntimeError(f"Sabhi Gemini keys fail ho gayi. Last error: {last_err}")

def make_script(category, recent, region):
    prompt = f"""Tum ek Hinglish (Roman script) Islamic facts Instagram Reels creator ho. 
Category: {category}
Focus: {region}
Pichle topics (inhe repeat mat karna): {recent}

Ek reel ka content likho jisme Quran/Hadith ke pehlu, koi hairangez / shocking fact ya dilchasp masla shamil ho. Do hisse hain:
(A) hook: reel ki sabse pehli line (8-14 shabd) jo zabardast curiosity jagaye aur scroll roke.
(B) scenes: fact ki poori kahani (5-7 scenes, kul 45-75 shabd).
SAKHT RULES:
- Bilkul pakke aur sahi facts likho.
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
Har claim check karo. Agar koi galat ya fitna paida karne wali baat ho toh ok=false karo.
Sirf JSON: {{"ok": true/false, "issues": ["..."]}}"""
    return gemini(prompt, temperature=0.1)

# =====================================================================
#  VOICE & TTS WITH KEY FALLBACK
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
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{TTS_MODEL}:generateContent"
    for current_key in GEMINI_KEYS:
        for retry in range(3):
            try:
                r = requests.post(url, headers={"x-goog-api-key": current_key, "Content-Type": "application/json"},
                                  json=_tts_body(0, text, style), timeout=180)
            except Exception:
                time.sleep(5); continue
            if r.status_code == 200:
                try:
                    part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                    with open("tmp.pcm", "wb") as f: f.write(base64.b64decode(part["data"]))
                    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1", "-i", "tmp.pcm", out_wav])
                    return True
                except Exception: break
            if r.status_code in (429, 500, 502, 503, 504):
                time.sleep(10); continue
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
        time.sleep(float(CFG.get("tts_gap", 5))); return "gemini"
    # Fallback to gTTS if Gemini voice fails
    tts_backup(clean, out_wav)
    return "gtts"

W, H = 1080, 1920
PANEL = (36, 520, 1044, 1120)
BAR = (36, 1150, 1044, 1156)
GOLD = (212, 175, 55)

def font(name, size):
    for d in ["/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/", ""]:
        try: return ImageFont.truetype(d + name, size)
        except Exception: pass
    return ImageFont.load_default()

def spaced(draw, cx, y, text, fnt, fill, spacing=6):
    widths = [draw.textlength(ch, font=fnt) for ch in text]
    total = sum(widths) + spacing * (len(text) - 1)
    x = cx - total / 2
    for ch, w in zip(text, widths):
        draw.text((x, y), ch, font=fnt, fill=fill)
        x += w + spacing

def star(draw, cx, cy, r, fill):
    pts = []
    for k in range(16):
        ang = math.pi / 8 * k - math.pi / 2
        rad = r if k % 2 == 0 else r * 0.62
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    draw.polygon(pts, fill=fill)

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
        except Exception: pass
    d = ImageDraw.Draw(out)
    d.ellipse((0, 0, size - 1, size - 1), fill=GOLD + (255,))
    ch = (name.strip("@ ") or "?")[0].upper()
    d.text((size / 2, size / 2), ch, font=font("DejaVuSerif-Bold.ttf", int(size * 0.55)), fill=(60, 8, 8), anchor="mm")
    return out

def make_background(day, path="bg.png"):
    series, handle = CFG["series"], CFG["handle"]
    img = Image.new("RGB", (W, H), THEME["canvas"])
    glow = Image.new("RGB", (W, H), (0, 0, 0))
    ImageDraw.Draw(glow).ellipse((-200, 380, W + 200, 1260), fill=THEME["glow"])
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
    pdr = ImageDraw.Draw(pat)
    step = 96
    for gy in range(0, ph + step, step):
        for gx in range(0, pw + step, step):
            star(pdr, gx, gy, 30, (255, 220, 160, 16))
            star(pdr, gx + step // 2, gy + step // 2, 14, (255, 220, 160, 12))
    panel = Image.alpha_composite(panel, pat)
    fd = ImageDraw.Draw(panel)
    fd.rounded_rectangle((16, 16, pw - 17, ph - 17), radius=18, outline=GOLD + (170,), width=2)
    for cx, cy in ((16, 16), (pw - 17, 16), (16, ph - 17), (pw - 17, ph - 17)):
        star(fd, cx, cy, 11, GOLD + (255,))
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
    return path

def make_particles(path="particles.mp4", seconds=8, fps=24):
    rnd = random.Random(11)
    pw, ph = 540, 960
    panel = (18, 260, 522, 560)
    petal_c, spark_c = THEME["petal"], THEME["spark"]

    def flower(size):
        S = size * 8; c = S / 2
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
        n = size * 4; S = n * 4; c = S / 2
        big = Image.new("L", (S, S), 0)
        ImageDraw.Draw(big).polygon([(c, c - size * 7.2), (c + size * 1.4, c - size * 1.4), (c + size * 7.2, c), (c + size * 1.4, c + size * 1.4), (c, c + size * 7.2), (c - size * 1.4, c + size * 1.4), (c - size * 7.2, c), (c - size * 1.4, c - size * 1.4)], fill=255)
        mask = big.resize((n, n), Image.LANCZOS).filter(ImageFilter.GaussianBlur(0.5))
        return Image.new("RGB", (n, n), spark_c), mask

    items = []
    for _ in range(16):
        items.append(dict(kind="petal", spr=flower(rnd.randint(7, 13)), x0=rnd.uniform(0, pw), y0=rnd.uniform(0, ph), k=rnd.choice([1, 1, 2]), amp=rnd.uniform(18, 46), sw=rnd.choice([1, 2]), ph=rnd.uniform(0, 6.28), rot0=rnd.uniform(0, 360), rot=rnd.choice([-1, 1, 1]), alpha=rnd.uniform(0.7, 1.0)))
    for _ in range(26):
        items.append(dict(kind="spark", spr=sparkle(rnd.randint(1, 3)), x0=rnd.uniform(0, pw), y0=rnd.uniform(0, ph), n=rnd.choice([2, 3, 4]), ph=rnd.uniform(0, 6.28), drift=rnd.choice([0, 1])))
    
    margin = 60
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{pw}x{ph}", "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", path]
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
            if panel[0] < x < panel[2] and panel[1] < y < panel[3]: fac *= 0.35
            m = mask.point(lambda v, fac=fac: int(v * fac))
            img.paste(rgb, (int(x - rgb.width / 2), int(y - rgb.height / 2)), m)
        proc.stdin.write(img.tobytes())
    proc.stdin.close()
    proc.wait()
    return path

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
    
    make_scene_ass(sc["speech"], dur, dur, f"s{i}.ass")
    
    sticker = find_asset(sc.get("sticker"))
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-t", f"{dur:.2f}", "-i", "bg.png"]
    if sticker:
        cmd += ["-loop", "1", "-framerate", "30", "-t", f"{dur:.2f}", "-i", sticker]
        fc = "[0:v][1:v]overlay=x='1016-w':y='826':format=auto,subtitles=s%d.ass[v]" % i
    else:
        fc = "[0:v]subtitles=s%d.ass[v]" % i

    cmd += ["-i", f"a{i}.wav", "-filter_complex", fc, "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30", "-c:a", "aac", "-b:a", "192k", f"sc{i}.mp4"]
    run(cmd)
    return dur, engine

def assemble_scenes(script, day):
    name, series = CFG["display_name"], CFG["series"]
    opening = f"{CFG['salam_text']} {CFG['intro_text'].format(name=name, series=series)} {CFG['day_text'].format(day=day)}"
    char = CFG.get("character")
    
    scenes = [{"speech": script["hook"]["speech"], "emotion_en": "mysterious and curious", "sticker": char}]
    scenes.append({"speech": opening, "emotion_en": "warm and welcoming", "sticker": char})
    for sc in script["scenes"]:
        scenes.append({"speech": sc["speech"], "emotion_en": sc.get("emotion_en", "warm and clear"), "sticker": char})
    scenes.append({"speech": CFG["cta_text"], "emotion_en": "warm and proud", "sticker": char})
    return scenes

def final_pass(inp, out):
    total = dur_of(inp)
    parts = make_particles() if CFG.get("animation", True) else None
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", inp]
    if parts:
        cmd += ["-stream_loop", "-1", "-i", parts]
        fc = "[0:v][1:v]scale2ref=w=oh*9/16:h=ih[v0][p];[v0][p]overlay=x=(W-w)/2:y=(H-h)/2:shortest=1,format=yuv420p[v]"
    else:
        fc = "[0:v]format=yuv420p[v]"
    cmd += ["-filter_complex", fc, "-map", "[v]", "-map", "0:a", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "copy", out]
    run(cmd)

def build_reel(scenes, day, out="reel.mp4"):
    make_background(day)
    for i, sc in enumerate(scenes):
        build_scene(i, sc, force_backup=False)
    
    with open("list.txt", "w") as f:
        for i in range(len(scenes)): f.write(f"file 'sc{i}.mp4'\n")
            
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "raw.mp4"])
    final_pass("raw.mp4", out)
    return out

# =====================================================================
#  AUTO-POST & INSTAGRAM COMMENTS / DMs AUTOMATION
# =====================================================================
def manage_instagram_engagement(ig_user_id, access_token):
    if not CFG.get("manage_comments_and_dms", True):
        return
    base = f"https://graph.facebook.com/{META_VERSION}"
    print("Checking and managing Instagram comments and DMs...")
    try:
        # 1. Fetch recent media to reply to comments
        r = requests.get(f"{base}/{ig_user_id}/media", params={"access_token": access_token}, timeout=30)
        if r.status_code == 200:
            media_list = r.json().get("data", [])
            for media in media_list[:3]: # Check last 3 posts
                media_id = media["id"]
                c_res = requests.get(f"{base}/{media_id}/comments", params={"access_token": access_token}, timeout=30)
                if c_res.status_code == 200:
                    comments = c_res.json().get("data", [])
                    for comm in comments:
                        comm_id = comm["id"]
                        # Auto reply to user comments
                        reply_msg = "Jazakallah khair for your lovely comment! Stay tuned for daily Islamic facts."
                        requests.post(f"{base}/{comm_id}/replies", data={"message": reply_msg, "access_token": access_token}, timeout=30)
        
        # 2. Check Conversations / DMs
        conv_res = requests.get(f"{base}/{ig_user_id}/conversations", params={"access_token": access_token}, timeout=30)
        if conv_res.status_code == 200:
            conversations = conv_res.json().get("data", [])
            for conv in conversations[:5]:
                conv_id = conv["id"]
                # Send polite automated acknowledgment to incoming DMs
                dm_reply = "Assalamu alaikum! Thank you for messaging. Our automated bot will share more insights soon."
                requests.post(f"{base}/{conv_id}/messages", data={"message": dm_reply, "access_token": access_token}, timeout=30)
                
        print("Instagram comments and DMs successfully managed.")
    except Exception as e:
        print("Instagram engagement management warning:", e)

def post_instagram(video_path, caption):
    uid = os.environ.get("IG_USER_ID", "").strip()
    tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
    if not (uid and tok): return None
    base = f"https://graph.facebook.com/{META_VERSION}"
    r = requests.post(f"{base}/{uid}/media", data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption[:2150],
        "share_to_feed": "true", "access_token": tok}, timeout=60)
    if r.status_code != 200: raise RuntimeError(f"Instagram container error: {r.status_code} {r.text[:300]}")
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
    
    # Trigger comments and DMs management after posting
    manage_instagram_engagement(uid, tok)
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
            
    if not script: raise SystemExit("Script generate nahi ho payi.")

    print(f"Starting Day {day} | Topic: {script['topic']}")
    scenes = assemble_scenes(script, day)
    
    build_reel(scenes, day, "reel.mp4")
    
    tags = list(script.get("hashtags", ["#IslamicFacts"]))
    caption = f"Day {day} | {script['topic']}\n\n{script['caption']}\n\nSource: {script['source_note']}\n\nFollow: {CFG['handle']}\n\n" + " ".join(tags)
    
    with open("caption.txt", "w", encoding="utf-8") as f: f.write(caption)
    with open("script_review.txt", "w", encoding="utf-8") as f: f.write(script['topic'])

    if CFG.get("post_instagram", True):
        try: post_instagram("reel.mp4", caption)
        except Exception as e: print("Auto-post error:", e)

    data["videos"].append({"date": str(datetime.date.today()), "day": day, "topic": script["topic"], "posted": True})
    save_data(data)

if __name__ == "__main__":
    main()

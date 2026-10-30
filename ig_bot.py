import os, json, random, subprocess, datetime, base64, time, glob, math
import requests
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

# =====================================================================
#  SETTINGS  (inhe badalna ho toh ig_config.json badlo, code nahi)
# =====================================================================
GEMINI_KEY = os.environ["GEMINI_API_KEY"].strip()
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
TTS_MODEL = os.environ.get("TTS_MODEL", "gemini-3.8-flash-lite-tts")
TTS_VOICE = os.environ.get("TTS_VOICE", "Arlo")
DATA_FILE = "ig_data.json"

DEFAULT_CFG = {
    "handle": "@dilshan.islamicfacts",
    "display_name": "Dilshan",
    "series": "Islamic Facts",
    "tagline": "Roz ek naya Islamic fact",
    "start_day": 1,
    "salam_text": "Assalamualaikum dosto!",
    "intro_text": "Main hoon {name}, aur aap dekh rahe hain {series}.",
    "day_text": "Aaj ka fact, Day {day}.",
    "lead_text": "Chaliye, shuru se shuru karte hain.",
    "cta_text": "Roz ek naya fact ke liye follow karo, aur apne doston ko bhi bhejo.",
    "music_volume": 0.09,
    "theme": "emerald",
    "animation": True,
    "role_stickers": {
        "hook": "st_serious.png", "salam": "st_welcome1.png", "intro": "st_welcome2.png",
        "day": "st_book.png", "lead": "st_neutral.png", "cta": "st_happy.png",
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
    "mashhoor shakhsiyat: Muslim scholars, scientists ya rulers ki zindagi ke sach (Nabi ya sahaba ke baare mein nahi)",
]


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
            return json.load(f)
    return {"videos": []}


def save_data(d):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=2)


# =====================================================================
#  GEMINI TEXT
# =====================================================================
def gemini(prompt, temperature=0.8):
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent"
    r = requests.post(url, headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
                      json={"contents": [{"parts": [{"text": prompt}]}],
                            "generationConfig": {"responseMimeType": "application/json", "temperature": temperature}},
                      timeout=120)
    if r.status_code != 200:
        print("Gemini error:", r.status_code, r.text[:400])
        r.raise_for_status()
    text = r.json()["candidates"][0]["content"]["parts"][0]["text"]
    text = text.strip().removeprefix("```json").removesuffix("```").strip()
    return json.loads(text)


def make_script(category, recent):
    prompt = f"""Tum ek Hinglish (Roman script) Islamic facts Instagram Reels creator ho. Audience: Hindi bolne wale log.
Category: {category}
Pichle topics (repeat mat karna): {recent}

Ek reel ka content likho. Do hisse hain:
(A) hook: reel ki sabse pehli line (10-16 shabd). Ye curiosity jagaye aur scroll rokne layak ho, lekin jawab poora na khole.
    Jaise: "Duniya ki sabse purani university ek aurat ne banwayi thi... kya aap jaante hain kaun si?"
(B) scenes: fact ki poori kahani SHURU SE (5-7 scenes, kul 50-85 shabd). Hook ki line dohrao mat, kahani shuru se batao.
SAKHT RULES (galti ki gunjayish nahi):
- Sirf wahi facts jo itihaas/vigyan ki mashhoor kitaabon mein pakke hon. Agar sure nahi ho toh wo fact mat likho.
- Quran ki aayat ya hadees quote MAT karo. Fatwa, masla, halal/haram, fiqh ka koi zikr nahi.
- Kisi nabi, sahaba ya ahl-e-bait ke baare mein kuch nahi. Kisi firqe ya doosre mazhab ki burai nahi.
- Saal, naam aur jagah sahi ho. Exact figure pata na ho toh "lagbhag" likho.
- speech: bolne wale andaz mein, Roman Hinglish, chhote vakya. Har scene mein 1-2 vakya (8-16 shabd).
- Aakhir mein CTA mat likhna, wo alag se judta hai. Salam/intro bhi mat likhna.
- emotion_en: English mein awaaz ka andaz (jaise "slow, soft, awe-struck", "serious and deep", "warm and hopeful").
- mood: scene ke hisaab se EK chuno: explain, serious, wow, happy, book, neutral.
  (explain = samjhana, serious = gambhir baat, wow = hairani/khushi, happy = achhi khabar, book = kitaab/ilm ki baat, neutral = seedhi baat)
- pause_after: 0.1 se 0.4 second.

Sirf JSON do:
{{"topic": "...", "caption": "Instagram caption, 2-3 line Hinglish", "hashtags": ["#IslamicFacts", "..."],
 "source_note": "is fact ka source (kitaab/itihaaskaar/museum ka naam)",
 "hook": {{"speech": "...", "emotion_en": "intriguing, slow, hushed"}},
 "scenes": [{{"speech": "...", "emotion_en": "...", "mood": "explain", "pause_after": 0.2}}]}}"""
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
#  VOICE
# =====================================================================
_tts = {"idx": 0, "dead": False}


def tts_gemini(text, style, out_wav):
    if _tts["dead"]:
        return False
    gc = {"responseModalities": ["AUDIO"]}
    attempts = [
        (TTS_MODEL, {"contents": [{"parts": [{"text": text, "speech_metadata": {"style": style}}]}],
                     "generationConfig": {**gc, "speechConfig": {"voiceConfig": {"voice": TTS_VOICE}}}}),
        (TTS_MODEL, {"contents": [{"parts": [{"text": f"Say this in a {style} way: {text}"}]}],
                     "generationConfig": {**gc, "speechConfig": {"voiceConfig": {
                         "prebuiltVoiceConfig": {"voiceName": TTS_VOICE}}}}}),
        ("gemini-2.5-flash-preview-tts", {"contents": [{"parts": [{"text": f"Say this in a {style} way: {text}"}]}],
                                          "generationConfig": {**gc, "speechConfig": {"voiceConfig": {
                                              "prebuiltVoiceConfig": {"voiceName": "Kore"}}}}}),
    ]
    for idx in range(_tts["idx"], len(attempts)):
        model, body = attempts[idx]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        r = None
        for _ in range(3):
            try:
                r = requests.post(url, headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
                                  json=body, timeout=180)
            except Exception as e:
                print("TTS network error:", str(e)[:120])
                time.sleep(10)
                continue
            if r.status_code == 429:
                print("TTS rate limit, 25s ruk rahe hain...")
                time.sleep(25)
                continue
            break
        if r is not None and r.status_code == 200:
            try:
                part = r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]
                with open("tmp.pcm", "wb") as f:
                    f.write(base64.b64decode(part["data"]))
                run(["ffmpeg", "-y", "-loglevel", "error", "-f", "s16le", "-ar", "24000", "-ac", "1",
                     "-i", "tmp.pcm", out_wav])
                _tts["idx"] = idx
                return True
            except Exception as e:
                print("TTS response parse fail:", e)
        elif r is not None:
            print(f"TTS attempt {idx} fail ({model}):", r.status_code, r.text[:250])
    _tts["dead"] = True
    print("Gemini TTS chal nahi paya, backup voice (gTTS) use hogi.")
    return False


def tts_backup(text, out_wav):
    from gtts import gTTS
    gTTS(text, lang="en", tld="co.in").save("tmp.mp3")
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", "tmp.mp3", "-af", "atempo=1.1", out_wav])


def tts_any(text, style, out_wav, force_backup=False):
    if not force_backup and tts_gemini(text, style, out_wav):
        time.sleep(6)  # free limit se bachne ke liye
        return "gemini"
    tts_backup(text, out_wav)
    return "gtts"


# =====================================================================
#  LAYOUT (Pillow se background image)
# =====================================================================
W, H = 1080, 1920
PANEL = (36, 520, 1044, 1120)
BAR = (36, 1150, 1044, 1156)
GOLD = (212, 175, 55)
FONT_DIRS = ["/usr/share/fonts/truetype/dejavu/", "/usr/share/fonts/dejavu/", "/usr/share/fonts/TTF/", ""]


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
        except Exception as e:
            print("Logo padh nahi paya:", e)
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

    # top: DAY + series
    d.text((W / 2, 330), f"DAY {day}", font=font("DejaVuSerif-Bold.ttf", 120), fill=GOLD, anchor="mm")
    spaced(d, W / 2, 410, series.upper(), font("DejaVuSans-Bold.ttf", 28), (225, 205, 160), 9)
    star(d, W / 2, 470, 12, GOLD)
    d.line((W / 2 - 150, 470, W / 2 - 30, 470), fill=GOLD, width=2)
    d.line((W / 2 + 30, 470, W / 2 + 150, 470), fill=GOLD, width=2)

    # panel
    x0, y0, x1, y1 = PANEL
    pw, ph = x1 - x0, y1 - y0
    P = THEME["panel"]
    panel = Image.new("RGBA", (pw, ph), P + (255,))
    pd = ImageDraw.Draw(panel)
    for yy in range(ph):
        t = 1 - abs(yy - ph / 2) / (ph / 2)
        pd.line((0, yy, pw, yy), fill=(min(255, int(P[0] + 12 * t)), min(255, int(P[1] + 12 * t)), min(255, int(P[2] + 12 * t)), 255))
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

    # progress track
    d.rounded_rectangle(BAR, radius=3, fill=(60, 40, 40))

    # profile pill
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

    # bottom line
    spaced(d, W / 2, 1480, "ROZ EK NAYA FACT", font("DejaVuSans-Bold.ttf", 26), (150, 125, 90), 8)
    star(d, W / 2, 1545, 10, GOLD)
    img.save(path)
    return path


# =====================================================================
#  KARAOKE TEXT + PROGRESS (ASS subtitles)
# =====================================================================
FONT_SERIF = os.environ.get("CAPTION_FONT", "DejaVu Serif")
DIM = "&H00%02X%02X%02X&" % (THEME["dim"][2], THEME["dim"][1], THEME["dim"][0])
LIGHT = "&H00F2F2F2&"
CREAM = "&H00A0CDE1&"
GOLD_ASS = "&H0037AFD4&"


def ass_time(t):
    cs = int(round(t * 100))
    return f"{cs // 360000}:{(cs // 6000) % 60:02d}:{(cs // 100) % 60:02d}.{cs % 100:02d}"


def make_pages(words, max_words=5):
    pages, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or (w.endswith((".", "?", "!")) and len(cur) >= 3):
            pages.append(cur)
            cur = []
    if cur:
        if pages and len(cur) == 1:
            pages[-1] += cur
        else:
            pages.append(cur)
    return pages


ASS_HEAD = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n"
            "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, "
            "BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, "
            "Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n")
ASS_EVENTS = "\n[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"


def make_scene_ass(speech, speech_dur, total_dur, path):
    words = speech.replace("{", "").replace("}", "").replace("\\", "").replace("*", "").split()
    pages = make_pages(words)
    total_chars = sum(len(w) + 1 for w in words) or 1
    styles = (f"Style: T,{FONT_SERIF},70,{LIGHT},{DIM},&H00000000,&H00000000,"
              "-1,0,0,0,100,100,2,0,1,0,0,5,110,110,0,1\n")
    t, lines = 0.1, []
    for k, pg in enumerate(pages):
        pchars = sum(len(w) + 1 for w in pg)
        pdur = speech_dur * pchars / total_chars
        end = total_dur - 0.02 if k == len(pages) - 1 else t + pdur
        txt = ""
        for w in pg:
            cs = max(5, int(round(pdur * (len(w) + 1) / pchars * 100)))
            txt += "{\\k%d}%s " % (cs, w.upper())
        eff = r"{\an5\pos(540,680)\fad(100,0)}"
        lines.append(f"Dialogue: 0,{ass_time(t)},{ass_time(end)},T,,0,0,0,,{eff}{txt.strip()}")
        t += pdur
    with open(path, "w", encoding="utf-8") as f:
        f.write(ASS_HEAD + styles + ASS_EVENTS + "\n".join(lines) + "\n")


def fmt_ms(sec):
    sec = max(0, int(sec))
    return f"{sec // 60}:{sec % 60:02d}"


def make_progress_ass(total, path="prog.ass"):
    """Sunehri progress bar (bharti hui) + beete hue aur bache hue time ka counter."""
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
#  ANIMATION: girti pankhudiyan + chamakte sitare (seamless loop)
# =====================================================================
def make_particles(path="particles.mp4", seconds=8, fps=24):
    import random as _r
    rnd = _r.Random(11)
    pw, ph = 540, 960
    panel = (18, 260, 522, 560)  # half-res panel (text wala hissa halka rakhte hain)
    petal_c, spark_c = THEME["petal"], THEME["spark"]

    def flower(size):
        """5 pankhudi ka phool: (rgb, mask) dono alag, taaki rang saaf rahe."""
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
    for _ in range(16):
        items.append(dict(kind="petal", spr=flower(rnd.randint(7, 13)), x0=rnd.uniform(0, pw), y0=rnd.uniform(0, ph),
                          k=rnd.choice([1, 1, 2]), amp=rnd.uniform(18, 46), sw=rnd.choice([1, 2]),
                          ph=rnd.uniform(0, 6.28), rot0=rnd.uniform(0, 360), rot=rnd.choice([-1, 1, 1]),
                          alpha=rnd.uniform(0.7, 1.0)))
    for _ in range(26):
        items.append(dict(kind="spark", spr=sparkle(rnd.randint(1, 3)), x0=rnd.uniform(0, pw), y0=rnd.uniform(0, ph),
                          n=rnd.choice([2, 3, 4]), ph=rnd.uniform(0, 6.28), drift=rnd.choice([0, 1])))
    margin = 60
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{pw}x{ph}",
           "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
           "-pix_fmt", "yuv420p", path]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(seconds * fps):
        u = f / (seconds * fps)  # 0..1 (loop)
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
def build_scene(i, sc, force_backup=False):
    src = f"v{i}.wav"
    engine = tts_any(sc["speech"], sc.get("emotion_en", "calm and warm"), src, force_backup)
    pause = max(0.1, min(float(sc.get("pause_after", 0.2)), 0.9))
    speech_dur = dur_of(src) + 0.1
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-ar", "44100", "-ac", "2",
         "-af", f"adelay=100|100,apad=pad_dur={pause}", f"a{i}.wav"])
    dur = dur_of(f"a{i}.wav")
    make_scene_ass(sc["speech"], speech_dur, dur, f"s{i}.ass")

    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-loop", "1", "-framerate", "30", "-t", f"{dur:.2f}", "-i", "bg.png"]
    a_idx, last, fc = 1, "0:v", ""
    sticker = find_asset(sc.get("sticker"))
    if sticker:
        cmd += ["-loop", "1", "-framerate", "30", "-t", f"{dur:.2f}", "-i", sticker]
        fc += ("[1:v]scale=-1:280:flags=lanczos,format=rgba,fade=t=in:st=0.1:d=0.35:alpha=1[st];"
               "[0:v][st]overlay=x=1016-w:y='826+5*sin(2*PI*t/2.4)':format=auto[v1];")
        last, a_idx = "v1", 2
    cmd += ["-i", f"a{i}.wav"]
    fc += f"[{last}]subtitles=s{i}.ass,format=yuv420p[v]"
    cmd += ["-filter_complex", fc, "-map", "[v]", "-map", f"{a_idx}:a", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "20", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-t", f"{dur:.2f}", f"sc{i}.mp4"]
    run(cmd)
    return dur, engine


def make_ambient(total, out="ambient.wav"):
    """Music file na ho toh halka, copyright-free ambient pad khud banata hai."""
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


def final_pass(inp, out):
    total = dur_of(inp)
    make_progress_ass(total)
    music = pick_music(total)
    vol = float(CFG.get("music_volume", 0.09))
    parts = None
    if CFG.get("animation", True):
        try:
            parts = make_particles()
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


def build_reel(scenes, day, out="reel.mp4"):
    make_background(day)
    engines = []
    for attempt in (0, 1):
        engines = []
        for i, sc in enumerate(scenes):
            _, eng = build_scene(i, sc, force_backup=(attempt == 1))
            engines.append(eng)
        if attempt == 0 and len(set(engines)) > 1:
            print("Awaaz mix ho gayi (gemini + gtts), ek jaisi awaaz ke liye sab gTTS se dobara...")
            continue
        break
    with open("list.txt", "w") as f:
        for i in range(len(scenes)):
            f.write(f"file 'sc{i}.mp4'\n")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "list.txt", "-c", "copy", "raw.mp4"])
    final_pass("raw.mp4", out)
    print("Voice engines:", engines)
    return out


# =====================================================================
#  SCRIPT -> SCENE LIST (hook, salam, intro, day, lead, story, cta)
# =====================================================================
def assemble_scenes(script, day):
    rs = CFG["role_stickers"]
    name, series = CFG["display_name"], CFG["series"]
    scenes = [
        {"speech": script["hook"]["speech"], "emotion_en": script["hook"].get("emotion_en", "intriguing, slow, hushed"),
         "pause_after": 0.5, "sticker": rs.get("hook")},
        {"speech": CFG["salam_text"], "emotion_en": "warm, gentle and respectful", "pause_after": 0.2,
         "sticker": rs.get("salam")},
        {"speech": CFG["intro_text"].format(name=name, series=series), "emotion_en": "friendly and warm",
         "pause_after": 0.2, "sticker": rs.get("intro")},
        {"speech": CFG["day_text"].format(day=day), "emotion_en": "calm and inviting", "pause_after": 0.2,
         "sticker": rs.get("day")},
        {"speech": CFG["lead_text"], "emotion_en": "calm and inviting", "pause_after": 0.3, "sticker": rs.get("lead")},
    ]
    last = None
    for sc in script["scenes"]:
        options = CFG["mood_stickers"].get(sc.get("mood", "neutral"), CFG["mood_stickers"]["neutral"])
        options = [o for o in options if o != last] or options
        pick = random.choice(options)
        last = pick
        scenes.append({"speech": sc["speech"], "emotion_en": sc.get("emotion_en", "warm and clear"),
                       "pause_after": sc.get("pause_after", 0.2), "sticker": pick})
    scenes.append({"speech": CFG["cta_text"], "emotion_en": "warm and hopeful", "pause_after": 0.3,
                   "sticker": rs.get("cta")})
    return scenes


# =====================================================================
#  MAIN
# =====================================================================
def valid(cand):
    try:
        hook_words = len(cand["hook"]["speech"].split())
        story_words = sum(len(s["speech"].split()) for s in cand["scenes"])
        n = len(cand["scenes"])
        ok = 8 <= hook_words <= 20 and 45 <= story_words <= 100 and 4 <= n <= 8
        if not ok:
            print(f"Script ki lambai theek nahi (hook {hook_words}, story {story_words} shabd, {n} scenes), dobara...")
        return ok
    except Exception as e:
        print("Script ka format galat:", e)
        return False


def main():
    data = load_data()
    n = len(data["videos"])
    day = int(CFG["start_day"]) + n
    category = CATEGORIES[n % len(CATEGORIES)]
    recent = [v["topic"] for v in data["videos"][-40:]]

    script = None
    for _ in range(4):
        cand = make_script(category, recent)
        if not valid(cand):
            continue
        check = fact_check(cand)
        print("Fact-check:", check)
        if check.get("ok"):
            script = cand
            break
    if not script:
        raise SystemExit("4 koshish ke baad bhi script lambai/fact-check pass nahi hui. Aaj video nahi bana. "
                         "Kal dobara chalega.")

    print("Day:", day, "| Topic:", script["topic"])
    scenes = assemble_scenes(script, day)
    build_reel(scenes, day)

    tags = list(script.get("hashtags", []))
    if "#IslamicFacts" not in tags:
        tags.insert(0, "#IslamicFacts")
    caption = (f"Day {day} | {script['topic']}\n\n{script['caption']}\n\nSource: {script['source_note']}\n\n"
               f"Follow: {CFG['handle']}\n\n" + " ".join(tags))
    with open("caption.txt", "w", encoding="utf-8") as f:
        f.write(caption)
    with open("script_review.txt", "w", encoding="utf-8") as f:
        f.write(f"DAY {day}\nTOPIC: {script['topic']}\nSOURCE: {script['source_note']}\n\n")
        f.write("\n".join(f"{k + 1}. {s['speech']}" for k, s in enumerate(scenes)))
    data["videos"].append({"date": str(datetime.date.today()), "day": day, "topic": script["topic"],
                           "category": category, "source_note": script["source_note"]})
    save_data(data)


if __name__ == "__main__":
    main()

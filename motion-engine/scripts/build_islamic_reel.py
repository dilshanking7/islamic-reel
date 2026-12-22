#!/usr/bin/env python3
"""Islamic reel builder: content chunna -> template chunna -> ek hi Hinglish voiceover (Gemini TTS) -> word timing -> timeline.

Output:
  motion-engine/src/data/timeline.islamic.generated.json   (Remotion isse render karta hai)
  motion-engine/public/audio/islamic_voice.wav             (poori voiceover, ek lagataar track)
  motion-engine/out/islamic_meta.json                      (caption, hashtags, item id, template; upload ke liye)

Chalane ka tareeka (repo root se):
  python motion-engine/scripts/build_islamic_reel.py                 # aaj ka reel (Gemini voice)
  python motion-engine/scripts/build_islamic_reel.py --fake-tts      # sirf test: nakli beep voice, API key nahi chahiye
  python motion-engine/scripts/build_islamic_reel.py --item d-zidni --template maroon-gold
Env: ITEM_ID, TEMPLATE, REQUIRE_REVIEWED=1, MUSIC=none|ambient, FAKE_TTS=1
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "motion-engine"
sys.path.insert(0, str(ROOT))

BANK = ENGINE / "content" / "bank.json"
HISTORY = ROOT / "data" / "islamic_history.json"
AUDIO = ENGINE / "public" / "audio"
TIMELINE = ENGINE / "src" / "data" / "timeline.islamic.generated.json"
META = ENGINE / "out" / "islamic_meta.json"
CFG_FILE = ENGINE / "islamic_config.json"

FPS = 50
W, H = 1080, 1920
ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
UI_TYPES = {"hook", "monogram", "number", "list", "steps", "timeline", "quote", "arabic", "question", "cta"}
HOOK_TITLE = {"dua": "Aaj Ki Dua", "personality": "Mashoor Shakhsiyat", "fact": "Kya Aap Jaante Ho?"}


def load_cfg():
    cfg = {
        "handle": "@dilshan.islamicfacts",
        "voice_speed": 1.12,
        "target_min": 40.0,
        "target_max": 45.0,
        "head": 0.12,
        "gap": 0.14,
        "tail": 0.35,
        "dedupe_days": 60,
        "template_no_repeat": 5,
        "music": "none",
        "music_volume": 0.07,
        "mix": {"personality": 0.4, "dua": 0.4, "fact": 0.2},
        "cta_say": "Agar pasand aaya, to save karo, share karo, aur follow karo.",
        "cta_title": "Aisi aur baatein?",
    }
    if CFG_FILE.exists():
        cfg.update(json.loads(CFG_FILE.read_text(encoding="utf-8")))
    return cfg


def run(cmd):
    subprocess.run(cmd, check=True)


def dur_of(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-f", "null", "-"], capture_output=True, text=True)
    times = re.findall(r"time=(\d+):(\d+):([\d.]+)", r.stderr)
    if not times:
        raise RuntimeError(f"duration nahi mila: {path}")
    h, m, s = times[-1]
    return int(h) * 3600 + int(m) * 60 + float(s)


def validate_item(it):
    errs = []
    if len(it.get("beats", [])) != 5:
        errs.append("beats exactly 5 hone chahiye")
    if ARABIC_RE.search(it.get("hook", "")) or ARABIC_RE.search(it.get("question", "")):
        errs.append("hook/question mein Arabic script nahi")
    for i, b in enumerate(it.get("beats", [])):
        if ARABIC_RE.search(b.get("say", "")):
            errs.append(f"beat {i+1}: 'say' mein Arabic nahi (TTS se Arabic/ayat mat padhwao)")
        if len(b.get("say", "").split()) > 34:
            errs.append(f"beat {i+1}: say bahut lamba (34 shabd tak)")
        ui = b.get("ui", {})
        if ui.get("type") not in UI_TYPES:
            errs.append(f"beat {i+1}: ui.type galat")
        if ui.get("type") == "arabic":
            for k in ("arabic", "translit", "meaning", "source"):
                if not ui.get(k):
                    errs.append(f"beat {i+1}: arabic ui mein '{k}' chahiye")
    if it.get("kind") == "dua" and not any(b.get("ui", {}).get("type") == "arabic" and b["ui"].get("source") for b in it.get("beats", [])):
        errs.append("dua item mein source wala arabic beat zaroori hai")
    return errs


def load_bank(require_reviewed):
    items = json.loads(BANK.read_text(encoding="utf-8"))["items"]
    good = []
    for it in items:
        e = validate_item(it)
        if e:
            print(f"SKIP {it.get('id')}: " + "; ".join(e))
            continue
        if require_reviewed and not it.get("reviewed"):
            continue
        good.append(it)
    if not good:
        raise SystemExit("Koi valid item nahi mila (REQUIRE_REVIEWED=1 ho to bank.json mein 'reviewed': true karo).")
    return good


def load_history():
    if HISTORY.exists():
        try:
            return json.loads(HISTORY.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"posts": []}


def pick_item(items, hist, cfg, day, forced):
    if forced:
        for it in items:
            if it["id"] == forced:
                return it
        raise SystemExit(f"Item nahi mila: {forced}")
    cutoff = (day - datetime.timedelta(days=int(cfg["dedupe_days"]))).isoformat()
    recent = {p["item"] for p in hist["posts"] if p.get("date", "") >= cutoff}
    pool = [i for i in items if i["id"] not in recent] or items
    rnd = random.Random(day.toordinal())
    kinds = [k for k in cfg["mix"] if any(i["kind"] == k for i in pool)]
    last_kind = hist["posts"][-1].get("kind") if hist["posts"] else None
    weights = [cfg["mix"][k] * (0.3 if k == last_kind else 1.0) for k in kinds]
    kind = rnd.choices(kinds, weights=weights)[0]
    return rnd.choice([i for i in pool if i["kind"] == kind])


def pick_template(hist, cfg, day, forced, all_ids):
    if forced:
        if forced not in all_ids:
            raise SystemExit(f"Template nahi mila: {forced}. Options: {', '.join(all_ids)}")
        return forced
    n = int(cfg["template_no_repeat"])
    recent = [p.get("template") for p in hist["posts"][-n:]]
    pool = [t for t in all_ids if t not in recent] or all_ids
    return random.Random(day.toordinal() * 7 + 3).choice(pool)


def theme_ids():
    src = (ENGINE / "src" / "islamic" / "themes.ts").read_text(encoding="utf-8")
    return re.findall(r"id: '([a-z0-9\-]+)', name:", src)


def build_scenes(it, cfg):
    sc = [{"title": HOOK_TITLE.get(it["kind"], "Aaj Ka Sawaal"), "say": it["hook"], "ui": {"type": "hook", "text": it["hook"]}}]
    for b in it["beats"]:
        ui = dict(b["ui"])
        if ui["type"] == "monogram":
            ui["monogram"] = it.get("monogram", "".join(w[0] for w in ui["name"].split()[:2]).upper())
        sc.append({"title": b["title"], "say": b["say"], "ui": ui})
    sc.append({"title": "Aapka Jawab", "say": it["question"], "ui": {"type": "question", "text": it["question"]}})
    sc.append({"title": "Follow Karo", "say": cfg["cta_say"], "ui": {"type": "cta", "title": cfg["cta_title"], "handle": cfg["handle"]}})
    return sc


# ---------------------------------------------------------------- voice
# Ek hi TTS call poore transcript ke liye: scene-to-scene "chiss/chiss" ya breath
# artifacts nahi aate, aur awaaz ek hi style/lagataar rehti hai.
def tts_real(transcript, out_wav):
    import ig_bot as bot
    clean = "\n".join(bot.clean_for_tts(x) for x in transcript.splitlines() if x.strip())
    if not bot.tts_gemini(clean, str(out_wav)):
        raise SystemExit("TTS fail")


def tts_fake(transcript, out_wav):
    words = len(transcript.split())
    d = max(2.0, 0.32 * words)
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"sine=frequency=220:duration={d}", "-af", "volume=0.12,tremolo=f=3:d=0.8", "-ar", "24000", "-ac", "1", str(out_wav)])


def process(raw, out, speed):
    base = ("highpass=f=80,lowpass=f=10500,afftdn=nr=18,"
            "agate=threshold=0.015:ratio=5:attack=3:release=35,"
            f"atempo={speed:.4f}")
    for af in (base, f"atempo={speed:.4f}"):
        try:
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-af", af,
                 "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(out)])
            return dur_of(out)
        except subprocess.CalledProcessError:
            if af.startswith("atempo="):
                raise


def silence(path, d):
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", f"{d:.3f}", "-c:a", "pcm_s16le", str(path)])


def word_times(text, start, dur):
    words = text.split()
    wts = [len(re.sub(r"\W", "", w)) + 2 + (4 if re.search(r"[,.?!:;]$", w) else 0) for w in words]
    tot = float(sum(wts)) or 1.0
    out, t = [], start
    for w, wt in zip(words, wts):
        d = dur * wt / tot
        out.append({"w": w, "start": round(t, 3), "end": round(t + d, 3)})
        t += d
    return out


def make_chunks(words):
    chunks, cur = [], []
    for wd in words:
        cur.append(wd)
        txt = " ".join(x["w"] for x in cur)
        if len(cur) >= 4 or (len(cur) >= 2 and re.search(r"[,.?!:;]$", wd["w"])) or (len(cur) >= 3 and len(txt) > 17):
            chunks.append(cur)
            cur = []
    if cur:
        if chunks and len(cur) == 1:
            chunks[-1].extend(cur)
        else:
            chunks.append(cur)
    return [{"text": " ".join(x["w"] for x in c), "start": c[0]["start"], "end": c[-1]["end"], "words": c} for c in chunks]


def detect_silences(wav, noise="-36dB", d=0.12):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(wav), "-af", f"silencedetect=noise={noise}:d={d}",
                        "-f", "null", "-"], capture_output=True, text=True)
    out, start = [], None
    for line in r.stderr.splitlines():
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
    n = len(weights)
    if n <= 1:
        return []
    wts = [w + 5 for w in weights]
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
    options = [sorted(list(cands) + [{"start": exp[k], "end": exp[k], "mid": exp[k], "real": False}], key=lambda c: c["mid"]) for k in range(kn)]

    def cost(c, k):
        if not c["real"]:
            return 1.2
        return (abs(c["mid"] - exp[k]) / (0.06 * total)) ** 2 - min(c["end"] - c["start"], 0.6) / 0.3

    dp = [[INF] * len(options[k]) for k in range(kn)]
    back = [[-1] * len(options[k]) for k in range(kn)]
    for j, c in enumerate(options[0]):
        dp[0][j] = cost(c, 0)
    for k in range(1, kn):
        for j, c in enumerate(options[k]):
            best, bi = INF, -1
            for i, p in enumerate(options[k - 1]):
                if p["mid"] + 0.6 <= c["mid"] and dp[k - 1][i] < best:
                    best, bi = dp[k - 1][i], i
            if bi >= 0:
                dp[k][j] = best + cost(c, k)
                back[k][j] = bi
    j = min(range(len(options[-1])), key=lambda x: dp[-1][x])
    if dp[-1][j] >= INF:
        return [{"start": e, "end": e, "mid": e, "real": False} for e in exp]
    path = [None] * kn
    for k in range(kn - 1, -1, -1):
        path[k] = options[k][j]
        j = back[k][j] if k > 0 else -1
    return path


def split_scene_bounds(p_wav, total, scenes):
    weights = [max(3, len(s["say"].split())) for s in scenes]
    sil = detect_silences(p_wav)
    bounds = split_points(sil, total, weights)
    cuts = [0.0] + [b["mid"] for b in bounds] + [total]
    return [round(cuts[i], 3) for i in range(len(cuts))]


def main():
    os.chdir(ROOT)
    ap = argparse.ArgumentParser()
    ap.add_argument("--item", default=os.environ.get("ITEM_ID", ""))
    ap.add_argument("--template", default=os.environ.get("TEMPLATE", ""))
    ap.add_argument("--date", default="")
    ap.add_argument("--fake-tts", action="store_true", default=os.environ.get("FAKE_TTS") == "1")
    ap.add_argument("--list", action="store_true")
    a = ap.parse_args()

    cfg = load_cfg()
    ids = theme_ids()
    if a.list:
        print("Templates:", ", ".join(ids))
        print("Items:", ", ".join(i["id"] for i in load_bank(False)))
        return
    day = datetime.date.fromisoformat(a.date) if a.date else datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30))).date()
    hist = load_history()
    items = load_bank(os.environ.get("REQUIRE_REVIEWED") == "1")
    it = pick_item(items, hist, cfg, day, a.item)
    tpl = pick_template(hist, cfg, day, a.template, ids)
    print(f"Item: {it['id']} ({it['kind']}) | Template: {tpl} | Date: {day}")

    scenes = build_scenes(it, cfg)
    AUDIO.mkdir(parents=True, exist_ok=True)
    (ENGINE / "out").mkdir(parents=True, exist_ok=True)
    TIMELINE.parent.mkdir(parents=True, exist_ok=True)
    work = AUDIO / "_work"
    work.mkdir(exist_ok=True)

    transcript = "\n".join(s["say"] for s in scenes)
    raw = work / "raw_full.wav"
    (tts_fake if a.fake_tts else tts_real)(transcript, raw)
    print("  voice ok (ek hi lagataar track)")

    speed = float(cfg["voice_speed"])
    head, tail = float(cfg["head"]), float(cfg["tail"])
    p_full = work / "p_full.wav"
    speech = process(raw, p_full, speed)
    if speech > cfg["target_max"] - head - tail:
        extra = min(1.35, speech / (cfg["target_max"] - head - tail))
        print(f"  lamba ({speech:.1f}s) -> voice {extra:.2f}x tez")
        speech = process(raw, p_full, speed * extra)
    elif speech < cfg["target_min"] - head - tail:
        slow = max(0.85, speech / (cfg["target_min"] - head - tail))
        print(f"  chhota ({speech:.1f}s) -> voice {slow:.2f}x")
        speech = process(raw, p_full, speed * slow)

    parts = []
    s_head = work / "sil_head.wav"; silence(s_head, head); parts.append(s_head)
    s_tail = work / "sil_tail.wav"; silence(s_tail, tail)
    joined = work / "joined.wav"
    lst = work / "list.txt"
    lst.write_text("".join(f"file '{p.resolve()}'\n" for p in [s_head, p_full, s_tail]), encoding="utf-8")
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined)])
    total = head + speech + tail
    print(f"Total duration: {total:.1f}s")

    cuts = split_scene_bounds(p_full, speech, scenes)
    out_scenes = []
    for i, s in enumerate(scenes):
        st = head + cuts[i]
        en = head + cuts[i + 1]
        d = max(0.8, en - st)
        words = word_times(s["say"], st, d)
        out_scenes.append({
            "id": f"s{i+1}", "chapter": i + 1, "title": s["title"], "alt": bool(i % 2),
            "start": round(0.0 if i == 0 else st - float(cfg["gap"]) / 2, 3),
            "end": round(total if i == len(scenes) - 1 else en + float(cfg["gap"]) / 2, 3),
            "ui": s["ui"], "say": s["say"], "chunks": make_chunks(words),
        })

    voice = AUDIO / "islamic_voice.wav"
    for af in ("afftdn=nr=10,agate=threshold=0.008:ratio=3:attack=3:release=35,loudnorm=I=-16:TP=-1.5:LRA=11",
               "loudnorm=I=-16:TP=-1.5:LRA=11"):
        try:
            run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(joined), "-af", af, "-ar", "44100", "-ac", "2", str(voice)])
            break
        except subprocess.CalledProcessError:
            if af.startswith("loudnorm"):
                raise

    music = None
    mode = os.environ.get("MUSIC", cfg["music"])
    if mode == "ambient":
        import ig_bot as bot
        bot.make_ambient(total, str(AUDIO / "islamic_music.wav"))
        music = "audio/islamic_music.wav"

    timeline = {
        "fps": FPS, "width": W, "height": H, "duration": round(total, 3), "durationFrames": int(math.ceil(total * FPS)),
        "theme": tpl, "seed": int(hashlib.md5(f"{it['id']}{day}".encode()).hexdigest()[:6], 16) % 100,
        "voice": "audio/islamic_voice.wav", "music": music, "musicVolume": cfg["music_volume"],
        "ticker": [h.upper() for h in it["hashtags"][:4]] or ["DUA", "ILM"],
        "scenes": out_scenes,
    }
    TIMELINE.write_text(json.dumps(timeline, ensure_ascii=False, indent=1), encoding="utf-8")

    srcs = [b["ui"]["source"] for b in it["beats"] if b["ui"].get("source")]
    summary = it["beats"][1]["say"]
    tags = " ".join("#" + h for h in it["hashtags"] + ["DilshanIslamicFacts"])
    caption = "\n\n".join(x for x in [it["hook"], summary, it["question"], ("Source: " + ", ".join(srcs)) if srcs else "", tags] if x)
    meta = {"item": it["id"], "kind": it["kind"], "template": tpl, "date": day.isoformat(), "duration": round(total, 2),
            "caption": caption, "tts": "fake" if a.fake_tts else "gemini", "reviewed": bool(it.get("reviewed"))}
    META.write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Timeline + voice + meta ready.")


if __name__ == "__main__":
    main()

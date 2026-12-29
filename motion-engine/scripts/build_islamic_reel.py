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
import difflib
import hashlib
import json
import math
import os
import random
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ENGINE = ROOT / "motion-engine"
sys.path.insert(0, str(ROOT))

BANK = ENGINE / "content" / "bank.json"
HISTORY = ROOT / "data" / "islamic_history.json"
COACH = ROOT / "data" / "coach.json"
GENERATED_LOG = ROOT / "data" / "generated_topics_log.json"
VERIFIED_BANK = ROOT / "data" / "generated_item_bank.json"
AUDIO = ENGINE / "public" / "audio"
TIMELINE = ENGINE / "src" / "data" / "timeline.islamic.generated.json"
META = ENGINE / "out" / "islamic_meta.json"
CFG_FILE = ENGINE / "islamic_config.json"

FPS = 50
W, H = 1080, 1920
ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F]")
UI_TYPES = {"hook", "monogram", "number", "list", "steps", "timeline", "quote", "arabic", "question", "cta"}
HOOK_TITLE = {"dua": "Aaj Ki Dua", "personality": "Mashoor Shakhsiyat", "fact": "Kya Aap Jaante Ho?", "sunnah": "Sunnat Ki Baat"}
OCCASION_TITLE = {
    "jumma": "Jumma Mubarak", "ramadan": "Ramadan Kareem", "eid-ul-fitr": "Eid Mubarak", "eid-ul-adha": "Eid Mubarak",
    "muharram": "Muharram", "shab-e-barat": "Shab-e-Barat", "rabi-ul-awwal": "Rabi-ul-Awwal",
}
OCCASION_KIND = {"jumma": "dua", "ramadan": "dua", "eid-ul-fitr": "dua", "eid-ul-adha": "dua",
                 "muharram": "fact", "shab-e-barat": "dua", "rabi-ul-awwal": "personality"}
# Hijri approx: 10th of Muharram, 12th of Rabi-ul-Awwal etc. (hijri day thresholds)
OCCASIONS = [
    {"name": "eid-ul-adha", "kind": "dua", "weight": 3, "check": lambda hm, hd: hm == 12 and hd == 10},
    {"name": "eid-ul-fitr", "kind": "dua", "weight": 3, "check": lambda hm, hd: hm == 10 and hd <= 3},
    {"name": "muharram", "kind": "fact", "weight": 2, "check": lambda hm, hd: hm == 1 and hd <= 10},
    {"name": "rabi-ul-awwal", "kind": "personality", "weight": 2, "check": lambda hm, hd: hm == 3 and hd <= 12},
    {"name": "shab-e-barat", "kind": "dua", "weight": 2, "check": lambda hm, hd: hm == 8 and hd in (14, 15)},
    {"name": "ramadan", "kind": "dua", "weight": 3, "check": lambda hm, hd: hm == 9},
]
SCENE_TYPES = ["HeroStampHook", "BentoUnlockGrid", "SpotlightRevealCard", "AnimatedCounterMetric", "SplitComparisonTimeline", "InteractiveCtaPrompt"]


def load_cfg():
    cfg = {
        "handle": "@dilshan.islamicfacts",
        "voice_speed": 1.03,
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
    spoken_parts = [str(it.get("hook", "")), str(it.get("question", "")), str(it.get("cta", ""))]
    for i, b in enumerate(it.get("beats", [])):
        if ARABIC_RE.search(b.get("say", "")):
            errs.append(f"beat {i+1}: 'say' mein Arabic nahi (TTS se Arabic/ayat mat padhwao)")
        beat_words = len(str(b.get("say", "")).split())
        if beat_words > 18:
            errs.append(f"beat {i+1}: say bahut lamba ({beat_words} words; max 18)")
        spoken_parts.append(str(b.get("say", "")))
    total_spoken_words = sum(len(part.split()) for part in spoken_parts)
    if total_spoken_words > 100:
        errs.append(f"complete narration too long ({total_spoken_words} words; max 100)")
    if len(str(it.get("hook", "")).split()) > 10:
        errs.append("hook 1-2 sec ka hona chahiye (max 10 words)")
    if len(str(it.get("question", "")).split()) > 10:
        errs.append("closing question bahut lamba (max 10 words)")
    if len(str(it.get("cta", "")).split()) > 9:
        errs.append("CTA bahut lamba (max 9 words)")
        ui = b.get("ui", {})
        if ui.get("type") not in UI_TYPES:
            errs.append(f"beat {i+1}: ui.type galat")
        if ui.get("type") == "arabic":
            for k in ("arabic", "translit", "meaning", "source"):
                if not ui.get(k):
                    errs.append(f"beat {i+1}: arabic ui mein '{k}' chahiye")
    all_text = " ".join([str(it.get("topic_title", "")), str(it.get("hook", "")), str(it.get("question", ""))] + [str(b.get("say", "")) + " " + json.dumps(b.get("ui", {}), ensure_ascii=False) for b in it.get("beats", [])]).lower()
    if re.search(r"\b(qutb|minar|mehrauli)\b", all_text) and re.search(r"\bashokan pillar\b", all_text):
        errs.append("Qutb complex landmark mismatch: Delhi site has the Iron Pillar, not an Ashokan Pillar")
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
        posted_ids = {str(p.get("item", "")) for p in hist.get("posts", [])}
        for it in items:
            if it["id"] == forced:
                if str(it["id"]) in posted_ids:
                    raise SystemExit(f"Refusing to repeat already-published topic: {forced}")
                if it.get("lane") in {"india-places", "india-sufi"}:
                    raise SystemExit(f"Refusing blocked/repeated topic lane: {it.get('lane')}")
                return it
        raise SystemExit(f"Item nahi mila: {forced}")
    cutoff = (day - datetime.timedelta(days=int(cfg["dedupe_days"]))).isoformat()
    recent = {p["item"] for p in hist["posts"] if p.get("date", "") >= cutoff}
    pool = [i for i in items if i["id"] not in recent] or list(items)
    random.shuffle(pool)
    return pool[0]


def pick_template(hist, cfg, day, forced, all_ids):
    if forced:
        if forced not in all_ids:
            raise SystemExit(f"Template nahi mila: {forced}. Options: {', '.join(all_ids)}")
        return forced
    n = int(cfg["template_no_repeat"])
    generated = load_generated_topics()
    recent_drafts = [p.get("template") for p in generated[-n:] if p.get("template")]
    recent_posts = [p.get("template") for p in hist["posts"][-n:] if p.get("template")]
    recent = set(recent_drafts + recent_posts)
    pool = [t for t in all_ids if t not in recent] or [t for t in all_ids if t not in recent_drafts] or all_ids
    return random.SystemRandom().choice(pool)


def hijri_today(day):
    try:
        from hijridata import GregorianHijri
        h = GregorianHijri(day.year, day.month, day.day)
        return int(h.month), int(h.day)
    except Exception:
        return None


def upcoming_occasion(day, days_ahead=2):
    """Aaj ya agle kuch dinon mein koi Islamic occasion ho to uska naam, warna None."""
    for off in range(0, days_ahead + 1):
        d = day + datetime.timedelta(days=off)
        hm = hijri_today(d)
        if hm:
            for occ in OCCASIONS:
                try:
                    if occ["check"](hm[0], hm[1]):
                        return occ["name"]
                except Exception:
                    continue
    if day.weekday() == 4:    # Friday
        return "jumma"
    return None


def recent_from_coach(days=30):
    """coach.json se pichhle dinon ka rukh (recommendations) nikaalo, repeat avoidance ke liye."""
    try:
        d = json.loads(COACH.read_text(encoding="utf-8"))
        txt = " ".join(str(r.get("text", "")) for r in d.get("recommendations", [])).lower()
        kinds = []
        for k, kws in {"sunnah": ("sunnat", "sunnah"), "dua": ("dua",), "fact": ("tareekh", "fact", "history")}.items():
            if any(w in txt for w in kws):
                kinds.append(k)
        return kinds
    except Exception:
        return []


def load_generated_topics():
    try:
        if not GENERATED_LOG.exists(): return []
        data = json.loads(GENERATED_LOG.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else data.get("topics", [])
    except (OSError, ValueError, TypeError): return []

def log_generated_topic(item, day, lane, template=None):
    GENERATED_LOG.parent.mkdir(parents=True, exist_ok=True)
    rows = load_generated_topics()
    title = str(item.get("topic_title") or item.get("title") or item.get("hook") or "").strip()
    slug = str(item.get("slug") or re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-"))
    row = {"title": title, "slug": slug, "id": str(item.get("id", "")), "lane": lane, "kind": item.get("kind", "fact"), "template": template, "date": day.isoformat(), "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    existing = next((x for x in rows if x.get("slug") == slug and x.get("id") == row["id"]), None)
    if existing:
        if template: existing["template"] = template
    else:
        rows.append(row)
    GENERATED_LOG.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")

def load_verified_items():
    """Load previously validated Gemini items as reusable, non-published fallback."""
    try:
        data = json.loads(VERIFIED_BANK.read_text(encoding="utf-8"))
        rows = data if isinstance(data, list) else data.get("items", [])
    except (OSError, ValueError, TypeError):
        return []
    good, seen = [], set()
    for item in rows:
        if not isinstance(item, dict):
            continue
        item_id = str(item.get("id", "")).strip()
        if not item_id or item_id in seen or validate_item(item):
            continue
        seen.add(item_id)
        good.append(item)
    return good


def save_verified_item(item):
    """Persist complete validated content for future Gemini-outage fallback."""
    VERIFIED_BANK.parent.mkdir(parents=True, exist_ok=True)
    rows = load_verified_items()
    item_id = str(item.get("id", "")).strip()
    if not item_id:
        return
    for index, row in enumerate(rows):
        if str(row.get("id", "")) == item_id:
            rows[index] = item
            break
    else:
        rows.append(item)
    VERIFIED_BANK.write_text(
        json.dumps({"items": rows[-250:]}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )


def repair_generated_ui(item):
    """Repair only unsupported UI envelopes; never rewrite the spoken fact."""
    repairs = []
    for index, beat in enumerate(item.get("beats", [])):
        if not isinstance(beat, dict):
            raise ValueError(f"beat {index + 1} is not an object")
        ui = beat.get("ui")
        if not isinstance(ui, dict):
            ui = {}
            beat["ui"] = ui
        kind = str(ui.get("type", "")).strip().lower()
        if kind in UI_TYPES:
            continue
        if all(str(ui.get(k, "")).strip() for k in ("arabic", "translit", "meaning", "source")):
            kind = "arabic"
        elif ui.get("name"):
            kind = "monogram"
        elif ui.get("value") is not None:
            kind = "number"
        elif isinstance(ui.get("steps"), list) and ui["steps"]:
            kind = "steps"
        elif isinstance(ui.get("events"), list) and ui["events"]:
            kind = "timeline"
        elif isinstance(ui.get("items"), list) and ui["items"]:
            kind = "list"
        elif ui.get("text") or ui.get("quote"):
            kind = "quote"
            ui.setdefault("text", str(ui.get("quote", beat.get("say", ""))))
        else:
            kind = "quote"
            ui = {"type": kind, "text": str(beat.get("say", ""))}
            beat["ui"] = ui
        ui["type"] = kind
        repairs.append(f"beat {index + 1}: mapped invalid UI type to {kind}")
    return repairs


def gemini_make_item(day, occasion, hist, cfg):
    """Generate a fresh, source-backed topic on every normal run."""
    import ig_bot as bot
    lanes = ["science_nature", "muslim_inventions_world", "women_in_knowledge", "world_history", "language_culture", "quran_reflection", "daily_ethics", "prophetic_sunnah", "islamic_historical_fact", "dua_fazilat", "islamic_calendar_occasion"]
    lane_rows = load_generated_topics()[-18:]
    lane_counts = {name: sum(1 for row in lane_rows if row.get("lane") == name) for name in lanes}
    least_used = min(lane_counts.values())
    lane = random.choice([name for name in lanes if lane_counts[name] == least_used])
    hijri = hijri_today(day)
    hijri_label = (str(hijri[1]) + " / " + str(hijri[0]) + " Hijri month (approximate library date)") if hijri else "Hijri date unavailable; use Gregorian date and avoid asserting a Hijri date"
    recent = load_generated_topics()
    recent_titles = [str(x.get("title") or x.get("slug") or "") for x in recent]
    posted_ids = sorted({str(p.get("item", "")) for p in hist.get("posts", []) if p.get("item")})
    previous = "\n".join("- " + x for x in recent_titles if x) or "- None yet"
    try:
        bank_items = json.loads(BANK.read_text(encoding="utf-8")).get("items", [])
    except Exception:
        bank_items = []
    bank_titles = {str(x.get("id", "")): str(x.get("topic_title") or x.get("hook") or x.get("title") or "") for x in bank_items}
    posted_list = ", ".join((pid + ": " + bank_titles.get(pid, "previously published")) for pid in posted_ids) or "None"
    recent_titles.extend(title for pid, title in bank_titles.items() if pid in posted_ids and title)
    briefs = {
        "science_nature": "A surprising, verifiable science or nature fact explained simply, with a reputable scientific source; not a religious claim.",
        "muslim_inventions_world": "One documented contribution by a Muslim scholar/inventor to mathematics, medicine, astronomy, optics or engineering; not an Indian monument or shrine.",
        "women_in_knowledge": "A documented woman scholar, scientist, educator or historical figure; prioritize lesser-known people and cite reliable sources.",
        "world_history": "A specific, documented world-history event, discovery, manuscript, library or exchange; not a shrine, saint or Indian monument.",
        "language_culture": "A surprising fact about language, words, calendars, food history, calligraphy or cultural exchange, backed by a reliable reference.",
        "quran_reflection": "One short Quranic concept/word/theme with exact surah:ayah and careful meaning; do not repeat a published dua.",
        "daily_ethics": "A practical, non-controversial Islamic manners/ethics lesson backed by an exact Quran verse or authentic hadith.",
        "prophetic_sunnah": "A practical Sunnah established by an authentic hadith with exact collection and number; choose a subject not previously covered.",
        "islamic_historical_fact": "A documented fact about global Islamic scholarship/science/manuscripts; avoid Indian monuments, dargahs and Sufi biographies.",
        "dua_fazilat": "A verified Quranic/authentic dua not previously published, with exact Arabic, meaning and source.",
        "islamic_calendar_occasion": "A date-relevant Hijri calendar fact only when genuinely relevant; no invented special day."
    }
    prompt = (
        "You are a careful Islamic researcher and Hinglish reel writer. Gregorian date: " + day.isoformat() + ". Hijri date: " + hijri_label + ". Occasion: " + str(occasion or "none") + ".\n"
        + "MANDATORY LANE: " + lane + ". " + briefs[lane] + "\n"
        + "ALL previously generated topics (including test drafts):\n" + previous + "\n"
        + "Previously published item IDs that must NEVER be reused: " + posted_list + "\n"
        + "STRICT CONTENT BLACKLIST: never make Qutb/Qutub Minar, Taj Mahal, Fatehpur Sikri, Indian Muslim-built monuments, Ajmer Sharif, Nizamuddin Dargah, Kichhauchha Sharif, any dargah/shrine/urs, or biographies of Khwaja Moinuddin Chishti, Nizamuddin Auliya, Makhdum Ashraf, Amir Khusrau or Maulana Azad the main topic. These have already been covered repeatedly. Do not rename or re-angle them.\n"
        + "NEVER repeat a published or drafted subject, central person, place, event, dua, invention or fact. A new title about the same entity is still a duplicate. Choose a different lane and different central entity.\n"
        + "Only reliable primary Islamic sources or reputable historical references. Include a non-empty sources array with precise Quran:ayah, hadith collection:number, or reputable book/reference. Never invent references, dates, quotes or virtues. If uncertain choose another topic.\n"
        + "Roman Hinglish only in spoken say. Exactly 5 beats. STRICT VIDEO LENGTH: keep the complete spoken narration (hook + all 5 beats + question + CTA) to 90-100 words TOTAL, not per section. Each beat must be 12-16 spoken words (18 absolute maximum); remove repetition, long explanations and filler. Hook is curious but not misleading, 6-9 spoken words (about 1-2 seconds), tied to the exact topic and first visual. Question 6-9 words. CTA 5-8 words, topic-specific and matching this reel tone. Return CTA as top-level cta. Never exceed the total word budget. For dua include one Arabic UI beat with exact Arabic, transliteration, meaning and source; spoken say stays Roman.\n"
        + "VISUAL MATCH IS MANDATORY: every beat UI must depict the exact same person, place, event, date or fact being spoken in that beat. Put real named entities and dates into UI text/items; never use unrelated generic filler. Cross-check historical claims and monument names against cited sources; do not confuse Delhi's Iron Pillar with an Ashokan Pillar.\n"
        + "UI SCHEMA: ui.type MUST be exactly one of hook, monogram, number, list, steps, timeline, quote, arabic, question, cta. Use list with items[], quote with text, number with value+label, monogram with name, timeline with events[], steps with steps[], or arabic with arabic+translit+meaning+source. Do not invent other UI type names.\n"
        + "Return JSON only: {\"id\":\"g-unique\",\"slug\":\"unique-slug\",\"topic_title\":\"title\",\"lane\":\"" + lane + "\",\"kind\":\"dua|fact|sunnah|personality\",\"hashtags\":[\"ISLAMICFACTS\"],\"sources\":[\"precise reference\"],\"hook\":\"...\",\"question\":\"...\",\"cta\":\"topic-specific CTA...\",\"beats\":[{\"title\":\"...\",\"say\":\"...\",\"ui\":{\"type\":\"list\",\"items\":[\"...\"]}}]}"
    )
    for attempt in range(3):
        try:
            out = bot.gemini(prompt, temperature=0.95)
            it = out.get("item", out) if isinstance(out, dict) else None
            if not isinstance(it, dict) or len(it.get("beats", [])) != 5: raise ValueError("exactly five beats required")
            it.setdefault("id", "g-" + day.strftime("%Y%m%d") + "-" + str(random.randrange(100000, 999999)))
            it.setdefault("topic_title", it.get("title") or it.get("hook", ""))
            it.setdefault("slug", re.sub(r"[^a-z0-9]+", "-", str(it["topic_title"]).lower()).strip("-"))
            it["lane"] = lane
            expected_kind = {
                "dua_fazilat": "dua", "islamic_historical_fact": "fact",
                "prophetic_sunnah": "sunnah", "islamic_calendar_occasion": "fact",
                "science_nature": "fact", "muslim_inventions_world": "fact",
                "women_in_knowledge": "personality", "world_history": "fact",
                "language_culture": "fact", "quran_reflection": "fact",
                "daily_ethics": "sunnah",
            }[lane]
            it["kind"] = expected_kind
            it.setdefault("hashtags", ["ISLAMICFACTS", "DILSHAN"])
            it.setdefault("hook", it.get("question", ""))
            it.setdefault("question", "Aapko ye fact kaisa laga? Comment karein.")
            if not isinstance(it.get("sources"), list) or not any(str(x).strip() for x in it["sources"]): raise ValueError("source references missing")
            full_topic = " ".join([str(it.get("topic_title", "")), str(it.get("hook", "")), str(it.get("question", ""))] + [str(b.get("say", "")) + " " + json.dumps(b.get("ui", {}), ensure_ascii=False) for b in it.get("beats", [])]).lower()
            blocked_terms = ("qutb", "qutub", "taj mahal", "fatehpur sikri", "ajmer sharif", "nizamuddin auliya", "nizamuddin dargah", "khwaja moinuddin", "garib nawaz", "makhdum ashraf", "khichaucha", "kichhauchha", "amir khusrau", "maulana azad", "dargah", "urs", "sufi shrine")
            if any(term in full_topic for term in blocked_terms): raise ValueError("already-covered Indian monument/Sufi shrine/person blacklist")
            published_ids = {str(p.get("item", "")) for p in hist.get("posts", [])}
            if str(it.get("id", "")) in published_ids: raise ValueError("this item ID was already published")
            title_norm = re.sub(r"[^a-z0-9 ]", " ", str(it["topic_title"]).lower()).strip()
            title_words = set(title_norm.split())
            for previous_title in recent_titles:
                prev_norm = re.sub(r"[^a-z0-9 ]", " ", previous_title.lower()).strip()
                prev_words = set(prev_norm.split())
                overlap = len(title_words & prev_words) / max(1, len(title_words | prev_words))
                similarity = difflib.SequenceMatcher(None, title_norm, prev_norm).ratio()
                if title_norm == prev_norm or similarity >= 0.76 or overlap >= 0.55:
                    raise ValueError("topic title duplicates or closely resembles a recent draft")
            ui_repairs = repair_generated_ui(it)
            for repair in ui_repairs:
                print("UI schema repair:", repair)
            errs = validate_item(it)
            if errs: raise ValueError("; ".join(errs))
            save_verified_item(it)
            log_generated_topic(it, day, lane)
            print("Gemini fresh topic ready and saved to verified bank: " + it["topic_title"] + " [" + lane + "]")
            return it
        except Exception as e:
            print("Gemini generation/verification failed (attempt " + str(attempt + 1) + "): " + str(e)[:180])
            time.sleep(3)
    return None

def theme_ids():
    src = (ENGINE / "src" / "islamic" / "themes.ts").read_text(encoding="utf-8")
    return re.findall(r"id: '([a-z0-9\-]+)', name:", src)


def pick_item(items, hist, cfg, day, forced):
    if forced:
        for it in items:
            if it["id"] == forced:
                return it
        raise SystemExit(f"Item nahi mila: {forced}")
    cutoff = (day - datetime.timedelta(days=int(cfg["dedupe_days"]))).isoformat()
    recent = {p["item"] for p in hist["posts"] if p.get("date", "") >= cutoff}
    pool = [i for i in items if i["id"] not in recent] or list(items)
    random.shuffle(pool)
    return pool[0]


def build_scenes(it, cfg):
    sc = [{"title": HOOK_TITLE.get(it["kind"], "Aaj Ka Sawaal"), "say": it["hook"], "ui": {"type": "hook", "text": it["hook"]}}]
    for b in it["beats"]:
        ui = dict(b["ui"])
        if ui["type"] == "monogram":
            ui["monogram"] = it.get("monogram", "".join(w[0] for w in ui["name"].split()[:2]).upper())
        sc.append({"title": b["title"], "say": b["say"], "ui": ui})
    sc.append({"title": "Aapka Jawab", "say": it["question"], "ui": {"type": "question", "text": it["question"]}})
    cta = str(it.get("cta") or "Is baat ko yaad rakhein aur share karein.").strip()
    sc.append({"title": "Aage Badhayein", "say": cta, "ui": {"type": "cta", "title": cta, "handle": cfg["handle"]}})
    return sc


def assign_scene_types(scenes, seed):
    """UI data shape ke compatible Remotion layout assign karo.
    Blank/empty layouts se bachne ke liye consecutive-repeat se zyada compatibility zaroori hai."""
    preferred = {
        "hook": 0, "monogram": 0,
        "list": 1, "steps": 1,
        "quote": 2, "arabic": 2,
        "number": 3, "timeline": 4,
        "question": 5, "cta": 5,
    }
    return [preferred.get(scene.get("ui", {}).get("type"), 0) for scene in scenes]


# ---------------------------------------------------------------- voice
# Ek hi TTS call poore transcript ke liye: scene-to-scene "chiss/chiss" ya breath
# artifacts nahi aate, aur awaaz ek hi style/lagataar rehti hai.
def tts_real(transcript, out_wav):
    import ig_bot as bot
    # Har daily run mein ek hi Indian narrator/accent ka explicit style lock.
    if isinstance(getattr(bot, "CFG", None), dict):
        bot.CFG["tts_style_prefix"] = (
            "Speak as one consistent Indian male narrator in natural Indian Hindi/Hinglish. "
            "Use native Indian pronunciation for Hindi and English words, a calm conversational "
            "delivery and a slightly relaxed pace. Do not switch accent or voice style."
        )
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

def make_ui_sfx():
    """Short, soft UI click + swipe sounds generated locally; no external assets/API."""
    click = AUDIO / "ui_click.wav"
    swipe = AUDIO / "ui_swipe.wav"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
         "sine=frequency=1450:duration=0.055:sample_rate=44100",
         "-af", "afade=t=out:st=0.008:d=0.047,volume=0.22",
         "-ac", "2", str(click)])
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
         "anoisesrc=color=white:duration=0.18:sample_rate=44100",
         "-af", "highpass=f=1200,lowpass=f=7000,afade=t=in:st=0:d=0.025,afade=t=out:st=0.07:d=0.11,volume=0.08",
         "-ac", "2", str(swipe)])
    return {"click": "audio/ui_click.wav", "swipe": "audio/ui_swipe.wav"}



def snap_words(words, sils, st, en):
    """Har word ko uske aas-paas ki asli TTS silence par snap karo (50fps par sync ke liye)."""
    mids = sorted(((s + e) / 2 for s, e in sils if e is not None and st - 0.4 <= (s + e) / 2 <= en + 0.4))
    out = []
    for w in words:
        s, e = w["start"], w["end"]
        if mids:
            near = min(mids, key=lambda m: min(abs(m - s), abs(m - e)))
            if abs(near - s) <= 0.12:
                s = near
            if abs(near - e) <= 0.12:
                e = near
        if e <= s:
            e = s + 0.05
        out.append({"w": w["w"], "start": round(s, 3), "end": round(e, 3)})
    for a, b in zip(out, out[1:]):
        if b["start"] < a["end"]:
            b["start"] = a["end"]
    return out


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
    try:
        items = load_bank(os.environ.get("REQUIRE_REVIEWED") == "1")
    except (Exception, SystemExit) as e:
        print("Static bank fallback unavailable:", str(e)[:160])
        items = []
    verified_items = load_verified_items()
    if verified_items:
        known = {str(x.get("id", "")) for x in items}
        items.extend(x for x in verified_items if str(x.get("id", "")) not in known)
        print(f"Verified generated fallback bank: {len(verified_items)} item(s) loaded.")
    occasion = upcoming_occasion(day)
    it = None
    if not a.item and os.environ.get("NO_GEMINI", "") != "1":
        try:
            it = gemini_make_item(day, occasion, hist, cfg)
        except SystemExit:
            print("Gemini key nahi mili, bank.json se item uthaya jayega.")
            it = None
    if it is None:
        if a.item:
            if not items: raise SystemExit("--item requested but bank.json has no valid items")
            it = pick_item(items, hist, cfg, day, a.item)
        else:
            if not items: raise SystemExit("Gemini generation failed and bank.json fallback is unavailable.")
            posted_ids = {str(p.get("item", "")) for p in hist.get("posts", [])}
            blocked_lanes = {"india-places", "india-sufi"}
            blocked_terms = ("qutb", "qutub", "taj mahal", "fatehpur sikri", "ajmer sharif", "nizamuddin", "khwaja", "garib nawaz", "makhdum", "amir khusrau", "dargah", "urs", "sufi shrine", "maulana azad")
            pool = [
                x for x in items
                if str(x.get("id", "")) not in posted_ids
                and x.get("lane") not in blocked_lanes
                and not any(term in json.dumps(x, ensure_ascii=False).lower() for term in blocked_terms)
            ]
            if not pool: raise SystemExit("No fresh, eligible bank topic remains. Refusing to repost old topics; a new verified Gemini topic is required.")
            it = pick_item(pool, hist, cfg, day, "")
    tpl = pick_template(hist, cfg, day, a.template, ids)
    log_generated_topic(it, day, it.get("lane", it.get("kind", "fact")), tpl)
    occasion = occasion or ("jumma" if day.weekday() == 4 else None)
    print(f"Item: {it['id']} ({it['kind']}) | Template: {tpl} | Occasion: {occasion or '-'} | Date: {day}")

    scenes = build_scenes(it, cfg)
    AUDIO.mkdir(parents=True, exist_ok=True)
    (ENGINE / "out").mkdir(parents=True, exist_ok=True)
    TIMELINE.parent.mkdir(parents=True, exist_ok=True)
    work = AUDIO / "_work"
    work.mkdir(exist_ok=True)
    sfx = make_ui_sfx()

    transcript = "\n".join(s["say"] for s in scenes)
    raw = work / "raw_full.wav"
    (tts_fake if a.fake_tts else tts_real)(transcript, raw)
    print("  voice ok (ek hi lagataar track)")

    speed = float(cfg["voice_speed"])
    head, tail = float(cfg["head"]), float(cfg["tail"])
    p_full = work / "p_full.wav"
    speech = process(raw, p_full, speed)
    if speech > cfg["target_max"] - head - tail:
        extra = min(1.08, speech / (cfg["target_max"] - head - tail))
        print(f"  lamba ({speech:.1f}s) -> sirf halka timing adjustment {extra:.2f}x")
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
    visual_seed = random.SystemRandom().randrange(1, 2**31 - 1)
    # Layout ko random mat karo: har UI type ka matching component hota hai.
    # Random mismatch (hook -> BentoUnlockGrid) blank opening frames create karta tha.
    scene_kinds = assign_scene_types(scenes, visual_seed)
    out_scenes = []
    for i, s in enumerate(scenes):
        st = head + cuts[i]
        en = head + cuts[i + 1]
        d = max(0.8, en - st)
        words = snap_words(word_times(s["say"], st, d), detect_silences(p_full, noise="-42dB", d=0.06), st, en)
        out_scenes.append({
            "id": f"s{i+1}", "chapter": i + 1, "title": s["title"], "alt": bool(i % 2),
            "start": round(0.0 if i == 0 else st - float(cfg["gap"]) / 2, 3),
            "end": round(total if i == len(scenes) - 1 else en + float(cfg["gap"]) / 2, 3),
            "scene_type": SCENE_TYPES[scene_kinds[i]],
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
        "theme": tpl, "seed": visual_seed,
        "canvasMode": "aesthetic",
        "accentPalette": random.choice(["emerald-gold", "teal-sand", "sunrise-coral", "violet-sand", "rose-gold"]),
        "sceneOrder": [SCENE_TYPES[k] for k in scene_kinds],
        "voice": "audio/islamic_voice.wav", "music": music, "musicVolume": cfg["music_volume"],
        "sfx": sfx,
        "ticker": [h.upper() for h in it["hashtags"][:4]] or ["DUA", "ILM"],
        "occasion": occasion or "",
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

"""
AI BRAIN ADD-ON for the existing Islamic Reels generator.

What this module adds:
- AI chooses a topic itself, guided by previous performance data.
- It plans a visual for every scene.
- It reuses matching images from a persistent image library.
- It can generate new images through a Gemini image-generation model.
- It stores image names, tags, descriptions and character profiles.

Important:
- Image generation requires an image-capable Gemini model enabled for your API key.
- Instagram analytics access requires an eligible professional account and the right Meta permissions.
- This module does NOT guarantee views or factual accuracy. Keep human review enabled.
- Never generate depictions of Prophets or other sacred figures. Use symbolic/location visuals instead.
"""

import os
import re
import json
import time
import base64
import hashlib
from pathlib import Path

import requests

ROOT = Path(".")
DATA_FILE = ROOT / "ig_data.json"
LIBRARY_DIR = ROOT / "image_library"
META_FILE = LIBRARY_DIR / "library.json"

GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
TEXT_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
# Set this to an image-generation model actually available to your Gemini API project.
IMAGE_MODEL = os.environ.get("GEMINI_IMAGE_MODEL", "").strip()
META_VERSION = os.environ.get("META_API_VERSION", "v25.0")

# Keep the image library on persistent storage (e.g. a mounted volume or committed artifact).
LIBRARY_DIR.mkdir(parents=True, exist_ok=True)


def _read_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def _write_json(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    os.replace(tmp, path)


def _gemini_json(prompt, temperature=0.7):
    if not GEMINI_KEY:
        raise RuntimeError("GEMINI_API_KEY missing hai.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{TEXT_MODEL}:generateContent"
    r = requests.post(
        url,
        headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "temperature": temperature
            }
        },
        timeout=120
    )
    r.raise_for_status()
    raw = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    raw = re.sub(r"^```(?:json)?\s*", "", raw)
    raw = re.sub(r"\s*```$", "", raw)
    return json.loads(raw)


def load_library():
    data = _read_json(META_FILE, {"assets": [], "characters": {}})
    data.setdefault("assets", [])
    data.setdefault("characters", {})
    return data


def save_library(data):
    _write_json(META_FILE, data)


def get_performance_history():
    """
    Uses metrics saved in ig_data.json:
    {
      "videos": [
        {"topic":"...", "category":"...", "posted":{"instagram":"..."},
         "performance":{"views":1200,"reach":900,"shares":40,"saves":25,
                        "avg_watch_time":12.4,"video_length":30}}
      ]
    }
    If performance is not present, topic selection starts with a neutral score.
    """
    data = _read_json(DATA_FILE, {"videos": []})
    return data.get("videos", [])


def topic_performance_scores(videos):
    scores = {}
    for v in videos:
        topic = v.get("topic", "Unknown")
        p = v.get("performance") or {}
        views = float(p.get("views", 0) or 0)
        reach = float(p.get("reach", 0) or 0)
        shares = float(p.get("shares", 0) or 0)
        saves = float(p.get("saves", 0) or 0)
        comments = float(p.get("comments", 0) or 0)
        watch = float(p.get("avg_watch_time", 0) or 0)
        length = float(p.get("video_length", 0) or 0)
        retention = min(1.5, watch / length) if length > 0 else 0
        # Engagement and retention matter too; raw views alone can mislead.
        score = (views * 0.001) + (reach * 0.0005) + (shares * 2.5) + \
                (saves * 2.0) + (comments * 0.5) + (retention * 25)
        if topic not in scores:
            scores[topic] = {"total": 0.0, "count": 0, "category": v.get("category", "")}
        scores[topic]["total"] += score
        scores[topic]["count"] += 1
    result = {}
    for topic, item in scores.items():
        result[topic] = round(item["total"] / max(1, item["count"]), 3)
    return result


def choose_topic_with_ai(existing_videos):
    recent = [v.get("topic", "") for v in existing_videos[-80:]]
    scores = topic_performance_scores(existing_videos)
    categories = [
        "Islamic civilization and history",
        "Muslim scholars, mathematics, astronomy, medicine and optics",
        "historic mosques, libraries, cities and universities",
        "verified biographies of historical Muslim scholars and leaders",
        "Islamic art, architecture, manuscripts and cultural heritage",
        "lesser-known historical events and discoveries"
    ]
    prompt = f"""
You are a careful topic editor for a Hindi/Hinglish Islamic-history educational Reels page.
Choose ONE fresh, specific, researchable topic for the next short video.
Use these historical performance scores as a weak signal, not as proof:
{json.dumps(scores, ensure_ascii=False)}
Allowed topic areas: {json.dumps(categories, ensure_ascii=False)}
Recent topics to avoid repeating or lightly rewording:
{json.dumps(recent, ensure_ascii=False)}
Rules:
- Do not choose Quran/Hadith rulings, fatwas, sectarian disputes, or claims about Prophets/Companions.
- Do not invent a "viral" claim. Prefer verifiable history, architecture, science and biographies.
- Avoid sensational false hooks.
- Choose a topic with a clear story and reliable sources to investigate.
Return JSON only:
{{"topic":"...","category":"...","why_this_topic":"...","research_questions":["..."],"visual_style":"..."}}
"""
    return _gemini_json(prompt, 0.65)


def plan_scene_visuals(script):
    """
    Adds visual_plan to each story scene. The existing script's speech remains unchanged.
    Every scene can request a different setting, character role, camera framing and mood.
    """
    scenes = script.get("scenes", [])
    prompt = f"""
Plan visuals for this short educational Islamic-history video.
Topic: {script.get('topic','')}
Scenes:
{json.dumps([s.get('speech','') for s in scenes], ensure_ascii=False)}
Return exactly one visual entry per scene, in the same order.
Rules:
- Pick a different visual when the narration changes place, time, person or idea.
- Characters are fictional illustrative background characters only, not named sacred figures.
- Never depict Prophets, Companions, or revered sacred figures. If the scene mentions them, use architecture,
  landscapes, manuscripts, calligraphy-free geometric patterns, or other symbolic non-human visuals.
- Avoid presenting a fictional character as a real historical person. Label generic people as illustrative.
- Do not put text, Arabic writing, logos, watermarks or subtitles inside generated images.
- Use vertical 9:16 composition with clear space for captions.
- A scene can have no character, one character, or a small group as needed.
Return JSON:
{{"visuals":[
 {{"asset_name":"short_snake_case_name","description":"...","tags":["..."],
   "setting":"...","character_role":"none or generic role","camera":"...","mood":"..."}}
]}}
"""
    result = _gemini_json(prompt, 0.55)
    visuals = result.get("visuals", [])
    if len(visuals) != len(scenes):
        raise ValueError("Visual planner ne har scene ke liye visual nahi diya.")
    for scene, visual in zip(scenes, visuals):
        scene["visual_plan"] = visual
    return script


def _asset_match(asset, tags, description):
    aset = set(x.lower() for x in asset.get("tags", []))
    wanted = set(x.lower() for x in tags)
    overlap = len(aset & wanted)
    # Small semantic hint: exact keywords in saved description.
    desc = (asset.get("description", "") + " " + asset.get("name", "")).lower()
    text_hits = sum(1 for w in wanted if len(w) > 3 and w in desc)
    return overlap * 3 + text_hits


def find_reusable_image(visual, library):
    tags = visual.get("tags", [])
    desc = visual.get("description", "")
    candidates = []
    for asset in library.get("assets", []):
        path = ROOT / asset.get("file", "")
        if path.exists():
            candidates.append((_asset_match(asset, tags, desc), asset))
    if not candidates:
        return None
    candidates.sort(key=lambda x: x[0], reverse=True)
    score, asset = candidates[0]
    return asset if score >= 3 else None


def generate_image(visual):
    """
    Gemini image API format can vary by model/account. Configure GEMINI_IMAGE_MODEL
    only after confirming that model supports image output for your API key.
    """
    if not GEMINI_KEY:
        raise RuntimeError("GEMINI_API_KEY missing hai.")
    if not IMAGE_MODEL:
        raise RuntimeError(
            "GEMINI_IMAGE_MODEL set nahi hai. Apne Gemini API account mein available "
            "image-generation model ka exact model ID set karo."
        )

    prompt = (
        "Create a high-quality vertical 9:16 cinematic educational illustration. "
        "No text, no letters, no watermark, no logo. Leave some uncluttered negative "
        "space for subtitles. Do not depict any Prophet, Companion, or revered sacred figure. "
        "Any human character must be a generic fictional illustrative person, not a claimed "
        "portrait of a real historical person.\n"
        f"Scene description: {visual.get('description','')}\n"
        f"Setting: {visual.get('setting','')}\n"
        f"Character role: {visual.get('character_role','none')}\n"
        f"Camera: {visual.get('camera','')}\nMood: {visual.get('mood','')}"
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{IMAGE_MODEL}:generateContent"
    r = requests.post(
        url,
        headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
        json={
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]}
        },
        timeout=180
    )
    r.raise_for_status()
    parts = r.json()["candidates"][0]["content"]["parts"]
    for part in parts:
        inline = part.get("inlineData") or part.get("inline_data")
        if inline and inline.get("data"):
            mime = inline.get("mimeType", "image/png")
            ext = ".jpg" if "jpeg" in mime else ".png"
            raw = base64.b64decode(inline["data"])
            digest = hashlib.sha1(raw).hexdigest()[:10]
            name = re.sub(r"[^a-z0-9_]+", "_", visual.get("asset_name", "scene").lower()).strip("_")
            filename = f"{name}_{digest}{ext}"
            path = LIBRARY_DIR / filename
            path.write_bytes(raw)
            return path, filename
    raise RuntimeError("Image model ne image data return nahi ki. Model/API support check karo.")


def attach_visual_images(script):
    """
    For every scene: reuse a matching saved image, otherwise try to generate one.
    If image generation is unavailable, visual_image stays empty and old background remains.
    """
    library = load_library()
    for index, scene in enumerate(script.get("scenes", []), start=1):
        visual = scene.get("visual_plan") or {}
        reused = find_reusable_image(visual, library)
        if reused:
            scene["visual_image"] = reused["file"]
            scene["visual_asset_name"] = reused.get("name", "reused_asset")
            print(f"Scene {index}: saved image reuse -> {scene['visual_image']}")
            continue
        try:
            path, filename = generate_image(visual)
            scene["visual_image"] = str(path)
            scene["visual_asset_name"] = visual.get("asset_name", path.stem)
            library.setdefault("assets", []).append({
                "name": visual.get("asset_name", path.stem),
                "file": str(path),
                "description": visual.get("description", ""),
                "tags": visual.get("tags", []),
                "setting": visual.get("setting", ""),
                "character_role": visual.get("character_role", "none"),
                "created_at": time.strftime("%Y-%m-%d")
            })
            print(f"Scene {index}: nayi image save -> {path}")
        except Exception as e:
            scene["visual_image"] = ""
            print(f"Scene {index}: image generate nahi hui; old background use hoga. Reason: {e}")
    save_library(library)
    return script


def import_manual_metrics(csv_path="performance.csv"):
    """
    Optional helper. CSV columns:
    topic,category,views,reach,shares,saves,comments,avg_watch_time,video_length
    It updates matching topics in ig_data.json. This avoids pretending analytics are available
    when Meta permissions or API metrics are not configured.
    """
    import csv
    path = Path(csv_path)
    if not path.exists():
        print("performance.csv nahi mili; analytics update skip.")
        return
    data = _read_json(DATA_FILE, {"videos": []})
    rows = {}
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            rows[row.get("topic", "").strip()] = row
    for video in data.get("videos", []):
        row = rows.get(video.get("topic", ""))
        if row:
            perf = {}
            for key in ("views", "reach", "shares", "saves", "comments", "avg_watch_time", "video_length"):
                try:
                    perf[key] = float(row.get(key, 0) or 0)
                except ValueError:
                    perf[key] = 0
            video["performance"] = perf
    _write_json(DATA_FILE, data)
    print("Performance metrics ig_data.json mein update ho gaye.")


def prepare_next_video():
    """
    Main integration function.
    Returns: topic_choice, script, enriched_script
    """
    videos = get_performance_history()
    topic_choice = choose_topic_with_ai(videos)
    recent = [v.get("topic", "") for v in videos[-80:]]
    prompt = f"""
Write a short, accurate Hinglish (Roman Hindi) educational Islamic-history Reel script.
Chosen topic: {topic_choice.get('topic')}
Category: {topic_choice.get('category')}
Research questions: {json.dumps(topic_choice.get('research_questions', []), ensure_ascii=False)}
Recent topics to avoid: {json.dumps(recent, ensure_ascii=False)}
Requirements:
- 5 to 7 scenes; total 50 to 85 spoken words.
- Hook 7 to 16 words; no false mystery or misleading claim.
- Each scene 1 or 2 short spoken sentences.
- Do not invent dates, quotations, sources, or statistics.
- Avoid religious rulings, sectarian arguments, and claims about Prophets/Companions.
- For every historical claim, include a source_note naming a credible book, museum, archive, or institution.
- If uncertain, make the script narrower or say the uncertainty clearly.
- Add a mood from: explain, serious, wow, happy, book, neutral.
- Add emotion_en and pause_after between 0.1 and 0.35.
Return JSON only:
{{"topic":"...","caption":"2-3 line Hinglish caption",
"hashtags":["#IslamicFacts"],"source_note":"...",
"hook":{{"speech":"...","emotion_en":"mysterious and curious"}},
"scenes":[{{"speech":"...","emotion_en":"...","mood":"explain","pause_after":0.2}}]}}
"""
    script = _gemini_json(prompt, 0.45)
    script["topic"] = topic_choice.get("topic") or script.get("topic", "")
    plan_scene_visuals(script)
    attach_visual_images(script)
    return topic_choice, script, script


def write_performance_template():
    path = ROOT / "performance_template.csv"
    if path.exists():
        return
    path.write_text(
        "topic,category,views,reach,shares,saves,comments,avg_watch_time,video_length\n",
        encoding="utf-8"
    )

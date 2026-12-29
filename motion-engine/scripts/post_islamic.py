#!/usr/bin/env python3
"""Publish the QA-approved video as an Instagram Reel and Story.

NO_POST=1       -> render/QA only; never upload
APPROVAL=manual -> keep the artifact for manual review
APPROVAL=auto   -> publish both formats after the QA gate
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
META = ROOT / "motion-engine" / "out" / "islamic_meta.json"
HISTORY = ROOT / "data" / "islamic_history.json"


def video_duration(path):
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(result.stdout.strip())


def load_history():
    if HISTORY.exists():
        try:
            data = json.loads(HISTORY.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                data.setdefault("posts", [])
                return data
        except (OSError, ValueError):
            pass
    return {"posts": []}


def record_post(meta, media_id, media_type):
    """Persist each successful publication immediately; safe on workflow retries."""
    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    hist = load_history()
    if any(str(p.get("media_id")) == str(media_id) for p in hist["posts"]):
        print(f"History already contains {media_type} media id {media_id}; skip duplicate record.")
        return
    hist["posts"].append({
        "date": meta["date"],
        "item": meta["item"],
        "kind": meta["kind"],
        "template": meta["template"],
        "media_id": media_id,
        "media_type": media_type,
    })
    hist["posts"] = hist["posts"][-400:]
    HISTORY.write_text(json.dumps(hist, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Video path missing")
    video = Path(sys.argv[1]).resolve()
    if not video.is_file():
        raise SystemExit(f"Video file nahi mili: {video}")
    meta = json.loads(META.read_text(encoding="utf-8"))

    if os.environ.get("NO_POST") == "1":
        print("DRY RUN: Instagram Reel + Story upload skipped; metadata ready.")
        return
    if os.environ.get("APPROVAL", "auto").lower() == "manual":
        print("APPROVAL=manual: Reel + Story upload skipped; artifact review ke liye ready.")
        return
    if meta.get("tts") != "gemini":
        raise SystemExit("Fake/test voice wali video Instagram par publish nahi hogi.")

    duration = video_duration(video)
    if not 3 <= duration <= 60:
        raise SystemExit(f"Instagram video 3-60 seconds ki honi chahiye; current {duration:.1f}s.")

    # ig_bot import par Gemini key required hoti hai, lekin upload ke liye TTS call nahi hoti.
    os.environ.setdefault("GEMINI_API_KEY", "unused-for-upload")
    os.chdir(ROOT)
    import ig_bot as bot

    caption = str(meta.get("caption") or "").strip()
    results, failures = {}, []

    # Publish the Reel first with its caption, then the same approved video as Story.
    for media_type, media_caption in (("REELS", caption), ("STORIES", "")):
        try:
            media_id = bot.post_instagram(str(video), media_caption, media_type=media_type)
            if not media_id:
                raise RuntimeError("Instagram API ne media ID return nahi ki.")
            results[media_type] = str(media_id)
            record_post(meta, media_id, media_type)
            print(f"INSTAGRAM {media_type} PUBLISHED: item={meta['item']} media_id={media_id}")
        except Exception as exc:
            failures.append((media_type, str(exc)))
            print(f"INSTAGRAM {media_type} FAILED: {str(exc)[:500]}")

    if not results:
        raise SystemExit("Reel aur Story dono publish nahi hue. Secrets, permissions aur account status check karo.")
    if failures:
        failed_types = ", ".join(kind for kind, _ in failures)
        raise SystemExit(
            f"Partial publish: successful={', '.join(results)}; failed={failed_types}. "
            "Successful post history mein save hai; duplicate Reel/Story dobara publish nahi ki jayegi."
        )
    print("Instagram Reel + Story dono successfully publish ho gaye:", meta["item"], results)


if __name__ == "__main__":
    main()

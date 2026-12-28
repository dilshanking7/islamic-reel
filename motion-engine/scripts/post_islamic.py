#!/usr/bin/env python3
"""QA pass hone ke baad Instagram Story publish + history update.

Scheduled workflow har 24 ghante mein 3 baar is script ko chalata hai.
NO_POST=1      -> upload nahi, sirf dry-run
APPROVAL=manual -> upload nahi; artifact review ke liye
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


def main():
    if len(sys.argv) < 2:
        raise SystemExit("Video path missing")
    video = Path(sys.argv[1]).resolve()
    meta = json.loads(META.read_text(encoding="utf-8"))

    if os.environ.get("NO_POST") == "1":
        print("DRY RUN: Instagram Story upload skipped. Caption metadata ready.")
        return
    if os.environ.get("APPROVAL", "auto").lower() == "manual":
        print("APPROVAL=manual: Story upload skipped; video artifact is ready for review.")
        return
    if meta.get("tts") != "gemini":
        raise SystemExit("Fake/test voice wali video Story par publish nahi hogi.")

    duration = video_duration(video)
    if not 3 <= duration <= 60:
        raise SystemExit(f"Instagram Story video 3-60 seconds ki honi chahiye; current {duration:.1f}s.")

    # ig_bot import par Gemini key maangta hai; upload ke liye zaroori nahi.
    os.environ.setdefault("GEMINI_API_KEY", "unused-for-upload")
    os.chdir(ROOT)
    import ig_bot as bot

    # Story API mein caption/hashtags publish nahi hote; on-screen text video mein baked hai.
    media_id = bot.post_instagram(str(video), "", media_type="STORIES")
    if not media_id:
        raise SystemExit("Instagram Story publish nahi hui (secrets/permissions/account type check karo).")

    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    hist = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else {"posts": []}
    hist.setdefault("posts", []).append({
        "date": meta["date"],
        "item": meta["item"],
        "kind": meta["kind"],
        "template": meta["template"],
        "media_id": media_id,
        "media_type": "STORIES",
    })
    hist["posts"] = hist["posts"][-400:]
    HISTORY.write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")
    print("Instagram Story published. History updated:", meta["item"], meta["template"], media_id)


if __name__ == "__main__":
    main()

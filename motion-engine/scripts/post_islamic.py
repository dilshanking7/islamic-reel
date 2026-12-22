#!/usr/bin/env python3
"""QA pass hone ke baad: Instagram Reel upload (ig_bot.post_instagram) + history update.

Env:
  NO_POST=1      -> upload nahi, sirf history ki jagah kuch nahi (dry-run)
  APPROVAL=manual-> upload nahi; video artifact mein review ke liye rehti hai (history update nahi)
Usage: python motion-engine/scripts/post_islamic.py motion-engine/out/islamic_reel.mp4
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
META = ROOT / "motion-engine" / "out" / "islamic_meta.json"
HISTORY = ROOT / "data" / "islamic_history.json"


def main():
    video = sys.argv[1]
    meta = json.loads(META.read_text(encoding="utf-8"))
    if os.environ.get("NO_POST") == "1":
        print("DRY RUN: upload skip. Caption:\n" + meta["caption"])
        return
    if os.environ.get("APPROVAL", "auto") == "manual":
        print("APPROVAL=manual: upload skip. Video artifact download karke review karo, phir workflow ko APPROVAL=auto se chalao.")
        return
    if meta.get("tts") != "gemini":
        raise SystemExit("Nakli (fake) voice wali video upload nahi hogi.")

    # ig_bot import par Gemini key maangta hai; upload ke liye zaroori nahi, isliye placeholder.
    os.environ.setdefault("GEMINI_API_KEY", "unused-for-upload")
    os.chdir(ROOT)
    import ig_bot as bot
    media_id = bot.post_instagram(video, meta["caption"])
    if not media_id:
        raise SystemExit("Instagram upload nahi hua (secrets missing ya error). History update nahi hui.")

    HISTORY.parent.mkdir(parents=True, exist_ok=True)
    hist = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else {"posts": []}
    hist["posts"].append({"date": meta["date"], "item": meta["item"], "kind": meta["kind"], "template": meta["template"], "media_id": media_id})
    hist["posts"] = hist["posts"][-400:]
    HISTORY.write_text(json.dumps(hist, ensure_ascii=False, indent=1), encoding="utf-8")
    print("History updated:", meta["item"], meta["template"])


if __name__ == "__main__":
    main()

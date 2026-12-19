import json
import subprocess
import sys
import argparse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
import ig_bot as bot

ENGINE = Path(__file__).resolve().parents[1]
AUDIO = ENGINE / "public" / "audio"
DATA = ENGINE / "src" / "data"
FPS = 60
SPEED = 1.1


def run(cmd):
    subprocess.run(cmd, check=True)


def duration(path):
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "csv=p=0", str(path)
    ], text=True)
    return float(out.strip())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="reel.json")
    parser.add_argument("--timeline", default="src/data/timeline.generated.json")
    parser.add_argument("--prefix", default="phrase")
    args = parser.parse_args()

    AUDIO.mkdir(parents=True, exist_ok=True)
    (ENGINE / args.timeline).parent.mkdir(parents=True, exist_ok=True)
    data = json.loads((ENGINE / args.config).read_text(encoding="utf-8"))
    scenes = []
    t = 0.0
    for si, sc in enumerate(data["scenes"]):
        scene_start = t
        phrases = []
        for pi, ph in enumerate(sc["phrases"]):
            raw = AUDIO / f"{args.prefix}_{si:02d}_{pi:02d}_raw.wav"
            out = AUDIO / f"{args.prefix}_{si:02d}_{pi:02d}.wav"
            if not bot.tts_gemini(ph["text"], str(raw)):
                raise SystemExit(f"TTS fail: {ph['text'][:80]}")
            run([
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(raw),
                "-filter:a", f"atempo={SPEED}", str(out)
            ])
            d = duration(out)
            phrases.append({
                "index": pi,
                "text": ph["text"],
                "keywords": ph.get("keywords", []),
                "file": f"audio/{args.prefix}_{si:02d}_{pi:02d}.wav",
                "start": round(t, 4),
                "end": round(t + d, 4),
                "startFrame": round(t * FPS),
                "endFrame": round((t + d) * FPS),
            })
            t += d
        scenes.append({
            "id": sc["id"],
            "chapter": sc["chapter"],
            "title": sc["title"],
            "theme": sc["theme"],
            "ui": sc["ui"],
            "start": round(scene_start, 4),
            "end": round(t, 4),
            "startFrame": round(scene_start * FPS),
            "endFrame": round(t * FPS),
            "phrases": phrases,
        })
    timeline = {
        "fps": FPS,
        "width": data["width"],
        "height": data["height"],
        "durationFrames": round(t * FPS),
        "duration": round(t, 4),
        "scenes": scenes,
    }
    (ENGINE / args.timeline).write_text(
        json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Voiceover ready: {len(scenes)} scenes, {sum(len(s['phrases']) for s in scenes)} phrases, {t:.1f}s")


if __name__ == "__main__":
    main()
#!/usr/bin/env python3
"""QA gate: render ke turant baad, upload se pehle. Fail hua to exit code 1 (workflow upload nahi karega).

Checks:
  1. ffprobe: 1080x1920, 50fps, H.264, AAC audio, duration 40-45s (38-46 allowed)
  2. Har 1 second par frame: khaali/ek-rang wali frame nahi, content area mein detail ho
  3. Audio: silent nahi, beech mein 2s se lamba silence nahi
  4. Contact sheet save (preview)
Usage: python motion-engine/scripts/qa_video.py motion-engine/out/islamic_reel.mp4
"""
import json
import re
import subprocess
import sys
import tempfile
from fractions import Fraction
from pathlib import Path

from PIL import Image, ImageStat

MIN_DUR, MAX_DUR = 38.0, 46.0


def sh(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = sh(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)])
    return json.loads(r.stdout)


def main():
    video = Path(sys.argv[1])
    problems = []
    info = probe(video)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), None)
    dur = float(info["format"]["duration"])
    if not v:
        problems.append("video stream nahi")
    else:
        if (v["width"], v["height"]) != (1080, 1920):
            problems.append(f"resolution {v['width']}x{v['height']} (1080x1920 chahiye)")
        if v["codec_name"] != "h264":
            problems.append(f"codec {v['codec_name']} (h264 chahiye)")
        fps = float(Fraction(v.get("r_frame_rate", "0/1")))
        if abs(fps - 50.0) > 0.5:
            problems.append(f"fps {fps:.1f} (50fps chahiye)")
    if not a:
        problems.append("audio stream nahi")
    if not (MIN_DUR <= dur <= MAX_DUR):
        problems.append(f"duration {dur:.1f}s ({MIN_DUR:.0f}-{MAX_DUR:.0f}s chahiye)")

    # frames
    tmp = Path(tempfile.mkdtemp())
    sh(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-vf", "fps=1:start_time=0.25,scale=270:-1", str(tmp / "f_%03d.png")])
    frames = sorted(tmp.glob("f_*.png"))
    if len(frames) < 38:
        problems.append(f"sirf {len(frames)} frames nikle")
    blank = []
    for i, f in enumerate(frames):
        im = Image.open(f).convert("RGB")
        w, h = im.size
        content = im.crop((0, int(h * 0.10), w, int(h * 0.95)))          # card + captions dono; vertical layouts mein content neeche bhi hota hai
        std = sum(ImageStat.Stat(content).stddev) / 3
        q = content.quantize(colors=16).getcolors(100000)
        top = max(c for c, _ in q) / (content.size[0] * content.size[1])
        if std < 9 or top > 0.93:
            blank.append((i, round(std, 1), round(top, 2)))
    if blank:
        problems.append(f"khaali/ek-rang frames (second, std, dominant): {blank[:6]}")

    # audio
    if a:
        vol = sh(["ffmpeg", "-hide_banner", "-i", str(video), "-af", "volumedetect", "-vn", "-f", "null", "-"]).stderr
        m = re.search(r"mean_volume: (-?[\d.]+) dB", vol)
        if not m or float(m.group(1)) < -45:
            problems.append(f"audio lagbhag silent (mean {m.group(1) if m else '?'} dB)")
        sil = sh(["ffmpeg", "-hide_banner", "-i", str(video), "-af", "silencedetect=n=-42dB:d=1.6", "-vn", "-f", "null", "-"]).stderr
        spans = re.findall(r"silence_start: ([\d.]+)[\s\S]*?silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", sil)
        long_sil = [(float(st), float(du)) for st, en, du in spans if float(en) < dur - 0.2]    # end ka silent tail ignore
        if long_sil:
            problems.append(f"beech mein lamba silence (start sec, lambai): {long_sil[:3]}")
        tail = re.findall(r"silence_start: ([\d.]+)(?![\s\S]*silence_end)", sil)
        if tail and dur - float(tail[-1]) > 2.2:
            problems.append(f"end mein {dur - float(tail[-1]):.1f}s ka silent tail (2.2s se zyada)")

    # contact sheet
    try:
        pick = frames[:: max(1, len(frames) // 12)][:12]
        if pick:
            w, h = Image.open(pick[0]).size
            sheet = Image.new("RGB", (w * 6, h * 2))
            for i, f in enumerate(pick):
                sheet.paste(Image.open(f).convert("RGB"), ((i % 6) * w, (i // 6) * h))
            sheet.save(video.with_suffix(".sheet.jpg"), quality=85)
    except Exception as e:
        print("contact sheet nahi bani:", e)

    print(f"QA: {video.name} | {dur:.1f}s | frames checked: {len(frames)}")
    if problems:
        print("QA FAIL:")
        for p in problems:
            print("  -", p)
        sys.exit(1)
    print("QA PASS")


if __name__ == "__main__":
    main()

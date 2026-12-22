#!/usr/bin/env python3
"""Local preview: nakli voice se timeline banao aur har scene ka ek still render karke contact sheet banao.
Usage (repo root se): python motion-engine/scripts/preview_sheet.py <item_id> <template_id> [chrome_path]
Real render se pehle layout/Arabic/overlap check karne ke liye."""
import json, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
E = ROOT / "motion-engine"
item, tpl = sys.argv[1], sys.argv[2]
chrome = sys.argv[3] if len(sys.argv) > 3 else None
subprocess.run([sys.executable, str(E / "scripts" / "build_islamic_reel.py"), "--fake-tts", "--item", item, "--template", tpl, "--date", "2026-12-22"], check=True)
tl = json.loads((E / "src/data/timeline.islamic.generated.json").read_text())
out = E / "out" / "preview"; out.mkdir(parents=True, exist_ok=True)
frames = []
for s in tl["scenes"]:
    f = int((s["start"] + min(2.6, (s["end"] - s["start"]) * 0.7)) * tl["fps"])
    p = out / f"{item}_{tpl}_{s['id']}.png"
    cmd = ["npx", "remotion", "still", "IslamicReel", str(p), f"--frame={f}", "--scale=0.4"]
    if chrome: cmd.append(f"--browser-executable={chrome}")
    subprocess.run(cmd, cwd=E, check=True, stdout=subprocess.DEVNULL)
    frames.append(p)
from PIL import Image
ims = [Image.open(p).convert("RGB") for p in frames]
w, h = ims[0].size
sheet = Image.new("RGB", (w * 4, h * 2))
for i, im in enumerate(ims): sheet.paste(im, ((i % 4) * w, (i // 4) * h))
sheet.save(out / f"sheet_{item}_{tpl}.jpg", quality=88)
print("saved", out / f"sheet_{item}_{tpl}.jpg")

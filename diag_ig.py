"""Anomalous cases dobara test — fluke the ya nahi."""
import os, subprocess, requests

META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
uid = os.environ.get("IG_USER_ID", "").strip()
tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
print("IG_USER_ID set:", bool(uid), "| token set:", bool(tok))

BASE = ["-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-level", "4.1",
        "-pix_fmt", "yuv420p", "-r", "30", "-g", "60",
        "-c:a", "aac", "-ar", "44100", "-ac", "2", "-movflags", "+faststart"]


def variant(dst, extra):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "reel_new.mp4"] + extra + [dst], check=True)
    print(f"  [{dst}] {os.path.getsize(dst)} bytes")


def rupload(path, label):
    payload = {"media_type": "REELS", "upload_type": "resumable", "access_token": tok,
               "caption": "diag", "is_ai_generated": "true"}
    r = requests.post(f"{META_BASE}/{uid}/media", data=payload, timeout=60)
    if r.status_code != 200:
        print(f"  {label}: container FAIL {r.status_code}")
        return "container_fail"
    j = r.json()
    cid, up = j["id"], j.get("uri") or ""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        r = requests.post(up, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)},
                          data=f, timeout=600)
    ok = r.status_code == 200
    print(f"  {label}: rupload {r.status_code} {'OK' if ok else r.text[:130]}")
    return "ok" if ok else "fail"


variant("b30low.mp4", BASE + ["-crf", "45", "-b:a", "64k", "-t", "30"])
variant("b22.mp4", BASE + ["-crf", "23", "-t", "22"])
variant("b720.mp4", BASE + ["-crf", "23", "-vf", "scale=720:1280"])

print("\n=== 30s low bitrate x2 (pehle FAIL tha) ===")
print("RESULT:", [rupload("b30low.mp4", f"30s_low try{i+1}") for i in range(2)])

print("\n=== 22s x2 (pehle FAIL tha) ===")
print("RESULT:", [rupload("b22.mp4", f"22s try{i+1}") for i in range(2)])

print("\n=== 46s @720x1280 x2 (pehle FAIL tha) ===")
print("RESULT:", [rupload("b720.mp4", f"720 try{i+1}") for i in range(2)])

print("\nDONE")

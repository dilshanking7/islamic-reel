"""Reproducibility + resolution threshold. Kuch publish NAHI karta."""
import os, time, subprocess, requests

META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
uid = os.environ.get("IG_USER_ID", "").strip()
tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
print("IG_USER_ID set:", bool(uid), "| token set:", bool(tok))


def variant(src, dst, secs=None, vf=None):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", src,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-profile:v", "high", "-level", "4.1",
           "-pix_fmt", "yuv420p", "-r", "30", "-g", "60",
           "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart"]
    if vf:
        cmd += ["-vf", vf]
    if secs:
        cmd += ["-t", str(secs)]
    cmd += [dst]
    subprocess.run(cmd, check=True)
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
    print(f"  {label}: rupload {r.status_code} {'OK' if ok else r.text[:140]}")
    return "ok" if ok else "fail"


variant("reel_new.mp4", "a20.mp4", secs=20)
variant("reel_new.mp4", "a25.mp4", secs=25)
variant("reel_new.mp4", "a600.mp4", vf="scale=600:1067")

print("\n=== 20s x2 ===")
r20 = [rupload("a20.mp4", f"20s try{i+1}") for i in range(2)]
print("RESULT 20s:", r20)

print("\n=== 25s x3 ===")
r25 = [rupload("a25.mp4", f"25s try{i+1}") for i in range(3)]
print("RESULT 25s:", r25)

print("\n=== 46s @ 600x1067 ===")
r600 = [rupload("a600.mp4", "46s 600x1067")]
print("RESULT 600x1067:", r600)

print("\nDONE")

"""video_url container status + resolution test. Kuch publish NAHI karta."""
import os, time, subprocess, requests

META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
uid = os.environ.get("IG_USER_ID", "").strip()
tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
print("IG_USER_ID set:", bool(uid), "| token set:", bool(tok))


def show(cid, label):
    r = requests.get(f"{META_BASE}/{cid}",
                     params={"fields": "id,status_code,status,video_status", "access_token": tok}, timeout=60)
    print(f"\n--- {label} ({cid}) ---")
    print(r.status_code, r.text[:900])


def variant(src, dst, vf):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", src,
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-profile:v", "high", "-level", "4.1",
           "-pix_fmt", "yuv420p", "-r", "30", "-g", "60", "-vf", vf,
           "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", dst]
    subprocess.run(cmd, check=True)
    print(f"  [{vf}] {os.path.getsize(dst)} bytes")


def rupload(path, label):
    payload = {"media_type": "REELS", "upload_type": "resumable", "access_token": tok,
               "caption": "diag", "is_ai_generated": "true"}
    r = requests.post(f"{META_BASE}/{uid}/media", data=payload, timeout=60)
    if r.status_code != 200:
        print(f"  {label}: container FAIL {r.status_code} {r.text[:120]}")
        return
    j = r.json()
    cid, up = j["id"], j.get("uri") or ""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        r = requests.post(up, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)},
                          data=f, timeout=600)
    print(f"  {label}: rupload {r.status_code} {'OK' if r.status_code == 200 else r.text[:160]}")


# 1) video_url containers ka status
show("17900785377615160", "video_url 60s public video")
show("17900785461615160", "video_url 596s public video")

# 2) full 46s reel — control
rupload("reel_new.mp4", "46s 1080x1920 (control)")

# 3) 46s at 720x1280
variant("reel_new.mp4", "r720.mp4", "scale=720:1280")
rupload("r720.mp4", "46s 720x1280")

# 4) 46s at 540x960
variant("reel_new.mp4", "r540.mp4", "scale=540:960")
rupload("r540.mp4", "46s 540x960")

print("\nDONE")

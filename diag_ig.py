"""Threshold bisection — sirf test, kuch publish NAHI karta."""
import os, time, subprocess, requests

META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
uid = os.environ.get("IG_USER_ID", "").strip()
tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
print("IG_USER_ID set:", bool(uid), "| token set:", bool(tok))


def variant(src, dst, extra, label):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", src] + extra + [dst]
    subprocess.run(cmd, check=True)
    print(f"  [{label}] {os.path.getsize(dst)} bytes")
    return dst


def try_upload(path, label, media_type="REELS"):
    print(f"\n===== {label} | {media_type} | {os.path.getsize(path)} bytes =====")
    payload = {"media_type": media_type, "upload_type": "resumable", "access_token": tok}
    if media_type == "REELS":
        payload["caption"] = "diag"
        payload["is_ai_generated"] = "true"
    r = requests.post(f"{META_BASE}/{uid}/media", data=payload, timeout=60)
    print("  container:", r.status_code, r.text[:120])
    if r.status_code != 200:
        return
    j = r.json()
    cid, up = j["id"], j.get("uri") or ""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        r = requests.post(up, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)},
                          data=f, timeout=600)
    print("  rupload:", r.status_code, r.text[:220])
    for _ in range(6):
        time.sleep(5)
        s = requests.get(f"{META_BASE}/{cid}", params={"fields": "status_code,status", "access_token": tok}, timeout=60)
        sc = s.json().get("status_code", "")
        if sc in ("FINISHED", "ERROR", "EXPIRED"):
            print("  status:", sc)
            break
    else:
        print("  status: (timeout)")


ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-profile:v", "high", "-level", "4.1",
       "-pix_fmt", "yuv420p", "-r", "30", "-g", "60", "-c:a", "aac", "-b:a", "128k", "-ar", "44100",
       "-ac", "2", "-movflags", "+faststart"]

# threshold
for secs in (22, 25, 28):
    p = variant("reel_new.mp4", f"t_{secs}s.mp4", ENC + ["-t", str(secs)], f"{secs}s")
    try_upload(p, f"reel - {secs}s")

# size test: 30s but very low bitrate
p = variant("reel_new.mp4", "t_30s_low.mp4",
            ["-c:v", "libx264", "-preset", "veryfast", "-crf", "45", "-profile:v", "high", "-level", "4.1",
             "-pix_fmt", "yuv420p", "-r", "30", "-g", "60", "-c:a", "aac", "-b:a", "64k", "-ar", "44100",
             "-ac", "2", "-movflags", "+faststart", "-t", "30"], "30s low bitrate")
try_upload(p, "reel - 30s LOW bitrate (size test)")

# data-volume test: 30s at small resolution
p = variant("reel_new.mp4", "t_30s_small.mp4",
            ENC + ["-vf", "scale=540:960", "-t", "30"], "30s 540x960")
try_upload(p, "reel - 30s 540x960 (data volume test)")

print("\nDONE")

"""Instagram upload bisection — sirf test, kuch publish NAHI karta."""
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
    print("  container:", r.status_code, r.text[:200])
    if r.status_code != 200:
        return
    j = r.json()
    cid, up = j["id"], j.get("uri") or ""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        r = requests.post(up, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)},
                          data=f, timeout=600)
    print("  rupload:", r.status_code, r.text[:300])
    for _ in range(6):
        time.sleep(5)
        s = requests.get(f"{META_BASE}/{cid}", params={"fields": "status_code,status", "access_token": tok}, timeout=60)
        sc = s.json().get("status_code", "")
        if sc in ("FINISHED", "ERROR", "EXPIRED"):
            print("  status:", sc)
            break
    else:
        print("  status: (timeout)")


# 1) Nov 11 ka video jisne tab kaam kiya (control)
try_upload("reel_old.mp4", "1. PURANA reel (Nov 11, tab upload HO GAYA)")

# 2) abhi ka failing reel
try_upload("reel_new.mp4", "2. NAYA reel (abhi fail ho raha)")

# 3) naya reel, audio hata ke (sirf video)
variant("reel_new.mp4", "v_noaudio.mp4", ["-c", "copy", "-an"], "video only")
try_upload("v_noaudio.mp4", "3. NAYA reel - BINA audio")

# 4) naya reel, sirf 5 second
variant("reel_new.mp4", "v_5s.mp4",
        ["-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-profile:v", "high", "-level", "4.1",
         "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
         "-movflags", "+faststart", "-t", "5"], "5 sec")
try_upload("v_5s.mp4", "4. NAYA reel - sirf 5 second")

# 5) purana (Nov 11) reel dobara — kya ab bhi chalta hai?
try_upload("reel_old.mp4", "5. PURANA reel dobara (control 2)")

print("\nDONE")

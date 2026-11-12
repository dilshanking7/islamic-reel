"""Instagram upload ka diagnostic — sirf test ke liye. Kuch publish NAHI karta."""
import os, time, subprocess, requests

META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
uid = os.environ.get("IG_USER_ID", "").strip()
tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
print("IG_USER_ID set:", bool(uid), "| token set:", bool(tok))
print("API version:", META_VERSION)


def make_test_video(path, seconds=5):
    cmd = ["ffmpeg", "-y", "-loglevel", "error",
           "-f", "lavfi", "-i", f"testsrc2=size=1080x1920:rate=30:duration={seconds}",
           "-f", "lavfi", "-i", f"sine=frequency=440:duration={seconds}",
           "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
           "-profile:v", "high", "-level", "4.1", "-pix_fmt", "yuv420p",
           "-r", "30", "-g", "60", "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2",
           "-movflags", "+faststart", "-t", str(seconds), path]
    subprocess.run(cmd, check=True)
    print(f"test video ban gaya: {path} ({os.path.getsize(path)} bytes)")


def container_status(cid):
    r = requests.get(f"{META_BASE}/{cid}",
                     params={"fields": "id,status_code,status,video_status,media_type", "access_token": tok},
                     timeout=60)
    print("  container status:", r.status_code, r.text[:1500])
    try:
        return r.json().get("status_code", "")
    except Exception:
        return ""


def try_upload(path, media_type="REELS", label=""):
    print(f"\n===== TEST: {label} | media_type={media_type} | {os.path.getsize(path)} bytes =====")
    payload = {"media_type": media_type, "upload_type": "resumable", "access_token": tok}
    if media_type == "REELS":
        payload["caption"] = "diagnostic test"
        payload["is_ai_generated"] = "true"
    r = requests.post(f"{META_BASE}/{uid}/media", data=payload, timeout=60)
    print("  1) container create:", r.status_code, r.text[:400])
    if r.status_code != 200:
        return
    j = r.json()
    cid, up = j["id"], j.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{META_VERSION}/{j['id']}"
    print("  cid:", cid)
    print("  upload uri:", up)
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        r = requests.post(up, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)},
                          data=f, timeout=600)
    print("  2) rupload:", r.status_code, r.text[:600])
    for i in range(8):
        time.sleep(5)
        st = container_status(cid)
        if st in ("FINISHED", "ERROR", "EXPIRED"):
            break
    print("  final status:", st)


# --- Test 1: minimal 5s test video (REELS) ---
tv = "diag_test.mp4"
make_test_video(tv, 5)
try_upload(tv, "REELS", "minimal 5s test video")

# --- Test 2: same file as STORIES ---
try_upload(tv, "STORIES", "minimal 5s test video")

# --- Test 3: agar reel.mp4 mojood hai toh woh bhi ---
if os.path.exists("reel.mp4"):
    try_upload("reel.mp4", "REELS", "asli reel.mp4")
else:
    print("\n(reel.mp4 is branch par nahi hai — skip)")

print("\nDONE")

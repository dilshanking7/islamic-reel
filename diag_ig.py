"""video_url (standard upload) raasta test — rupload bypass. Kuch publish NAHI karta."""
import os, time, requests

META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
uid = os.environ.get("IG_USER_ID", "").strip()
tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
print("IG_USER_ID set:", bool(uid), "| token set:", bool(tok))


def container_with_url(url, label, media_type="REELS"):
    print(f"\n===== {label} | {media_type} =====")
    payload = {"media_type": media_type, "video_url": url, "caption": "diag",
               "is_ai_generated": "true", "access_token": tok}
    r = requests.post(f"{META_BASE}/{uid}/media", data=payload, timeout=120)
    print("  create:", r.status_code, r.text[:300])
    if r.status_code != 200:
        return None
    cid = r.json()["id"]
    print("  cid:", cid)
    for i in range(12):
        time.sleep(5)
        s = requests.get(f"{META_BASE}/{cid}",
                         params={"fields": "status_code,status,video_status", "access_token": tok}, timeout=60)
        try:
            j = s.json()
        except Exception:
            print("  status: parse fail", s.text[:150])
            continue
        sc = j.get("status_code", "")
        print(f"  status[{i}]:", sc, str(j.get("status", ""))[:80])
        if sc in ("FINISHED", "ERROR", "EXPIRED"):
            print("  FULL:", str(j)[:800])
            return sc
    return "timeout"


container_with_url("https://storage.googleapis.com/gtv-videos-bucket/sample/ForBiggerFun.mp4",
                   "60s public video via video_url")

container_with_url("https://storage.googleapis.com/gtv-videos-bucket/sample/BigBuckBunny.mp4",
                   "596s public video via video_url")

print("\nDONE")

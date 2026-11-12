"""Repeatability test — same file ko baar baar upload karke success rate dekhta hai."""
import os, time, requests

META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
uid = os.environ.get("IG_USER_ID", "").strip()
tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()


def once(path, tag):
    payload = {"media_type": "REELS", "upload_type": "resumable", "access_token": tok,
               "caption": "diag", "is_ai_generated": "true"}
    r = requests.post(f"{META_BASE}/{uid}/media", data=payload, timeout=60)
    if r.status_code != 200:
        print(f"  {tag}: container FAIL {r.status_code} {r.text[:120]}")
        return "container_fail"
    j = r.json()
    cid, up = j["id"], j.get("uri") or ""
    size = os.path.getsize(path)
    with open(path, "rb") as f:
        r = requests.post(up, headers={"Authorization": f"OAuth {tok}", "offset": "0", "file_size": str(size)},
                          data=f, timeout=600)
    ok = (r.status_code == 200)
    print(f"  {tag}: rupload {r.status_code} {'OK' if ok else r.text[:160]}")
    return "ok" if ok else "fail"


print("=== 46s reel (reel_new.mp4) ko 6 baar upload ===")
res = []
for i in range(1, 7):
    res.append(once("reel_new.mp4", f"try{i}"))
    time.sleep(3)
print("RESULT 46s:", res, "-> success", res.count("ok"), "/ 6")

print("\n=== 25s reel ko 4 baar upload ===")
res = []
for i in range(1, 5):
    res.append(once("t_25s.mp4", f"try{i}"))
    time.sleep(3)
print("RESULT 25s:", res, "-> success", res.count("ok"), "/ 4")

print("\nDONE")

"""video_url containers ka default status."""
import os, requests

META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()

for cid, label in (("17900785377615160", "video_url 60s"),
                   ("17900785461615160", "video_url 596s")):
    r = requests.get(f"{META_BASE}/{cid}", params={"access_token": tok}, timeout=60)
    print(f"\n--- {label} ({cid}) default fields ---")
    print(r.status_code, r.text[:900])
    r2 = requests.get(f"{META_BASE}/{cid}", params={"fields": "id,status_code,status", "access_token": tok}, timeout=60)
    print(f"--- {label} status_code,status ---")
    print(r2.status_code, r2.text[:900])

print("\nDONE")

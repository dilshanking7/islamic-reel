"""video_url containers ka sahi status."""
import os, requests

META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()

for cid, label in (("17900785377615160", "video_url 60s"),
                   ("17900785461615160", "video_url 596s")):
    r = requests.get(f"{META_BASE}/{cid}",
                     params={"fields": "id,status_code,status,media_type,media_product_type", "access_token": tok},
                     timeout=60)
    print(f"\n--- {label} ({cid}) ---")
    print(r.status_code, r.text[:900])

print("\nDONE")

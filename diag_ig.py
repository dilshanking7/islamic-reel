"""Apni 9:16 reel ko public host karke video_url se upload test. Kuch publish NAHI karta."""
import os, time, subprocess, requests

META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
uid = os.environ.get("IG_USER_ID", "").strip()
tok = os.environ.get("IG_ACCESS_TOKEN", "").strip()
print("IG_USER_ID set:", bool(uid), "| token set:", bool(tok))

src = "reel_new.mp4"
print("local file:", os.path.getsize(src), "bytes")


def try_host(name, cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
        url = out.stdout.strip().splitlines()[-1] if out.stdout.strip() else ""
        print(f"  [{name}] rc={out.returncode} url={url[:120]} err={out.stderr[:150]}")
        return url if url.startswith("http") else None
    except Exception as e:
        print(f"  [{name}] exception {e}")
        return None


url = None
for name, cmd in (
    ("0x0.st", ["curl", "-sS", "-F", f"file=@{src}", "https://0x0.st"]),
    ("transfer.sh", ["curl", "-sS", "-T", src, f"https://transfer.sh/{src}"]),
    ("file.io", ["curl", "-sS", "-F", f"file=@{src}", "https://file.io"]),
):
    url = try_host(name, cmd)
    if url:
        print("HOSTED:", url)
        break

if not url:
    print("\nKOI HOST NAHI CHALA — video_url test skip")
    raise SystemExit(0)

payload = {"media_type": "REELS", "video_url": url, "caption": "diag",
           "is_ai_generated": "true", "access_token": tok}
r = requests.post(f"{META_BASE}/{uid}/media", data=payload, timeout=120)
print("\ncontainer:", r.status_code, r.text[:300])
if r.status_code != 200:
    raise SystemExit(0)
cid = r.json()["id"]
print("cid:", cid)
for i in range(20):
    time.sleep(6)
    s = requests.get(f"{META_BASE}/{cid}", params={"fields": "id,status_code,status", "access_token": tok}, timeout=60)
    try:
        j = s.json()
    except Exception:
        print("  parse fail", s.text[:150])
        continue
    print(f"  status[{i}]:", j.get("status_code"), str(j.get("status", ""))[:120])
    if j.get("status_code") in ("FINISHED", "ERROR", "EXPIRED"):
        break

print("\nDONE")

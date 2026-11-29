"""
Saare naye modules (analytics, coach, report, studio, engage) ke saajha helpers.
Ye ig_bot.py aur Gemini key par nirbhar NAHI hai, taaki analytics/report ka koi bhi gadbad daily reel ko na roke.
"""
import os, re, json, time, datetime, hashlib
import requests

META_VERSION = os.environ.get("META_API_VERSION", "v25.0")
META_BASE = f"https://graph.facebook.com/{META_VERSION}"
DATA_DIR = "data"
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))

REQUIRED_SCOPES = ["instagram_basic", "instagram_content_publish", "instagram_manage_comments",
                   "instagram_manage_messages", "instagram_manage_insights", "pages_show_list",
                   "pages_read_engagement", "pages_messaging"]


def now_ist():
    return datetime.datetime.now(IST)


def today_ist():
    return str(now_ist().date())


def load_json(path, default):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, obj):
    """Aadhi file kabhi nahi likhta: pehle tmp mein likhta hai, phir badalta hai."""
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def load_cfg():
    cfg = load_json("ig_config.json", {})
    return cfg if isinstance(cfg, dict) else {}


def redact(text, extra=()):
    """Token/password logs ya report mein na dikhein."""
    t = str(text)
    for secret in list(extra) + [os.environ.get(k, "") for k in
                                  ("IG_ACCESS_TOKEN", "GEMINI_API_KEY", "GEMINI_API_KEY2", "GITHUB_TOKEN",
                                   "REPORT_SMTP_PASSWORD", "APP_SECRET", "UNSPLASH_ACCESS_KEY", "PEXELS_API_KEY",
                                   "PIXABAY_API_KEY", "YT_TOKEN")]:
        if secret and len(secret) > 6:
            t = t.replace(secret, "***")
    t = re.sub(r"(access_token=)[^&\s\"']+", r"\1***", t)
    t = re.sub(r"EAA[A-Za-z0-9]{20,}", "EAA***", t)
    return t


def hash_id(x, n=14):
    return hashlib.sha256(str(x).encode("utf-8")).hexdigest()[:n]


def log_run(name, status, message=""):
    """data/runs.json mein har workflow ka natija (dashboard ke System Health ke liye). status: ok | fail | skip."""
    runs = load_json(os.path.join(DATA_DIR, "runs.json"), [])
    if not isinstance(runs, list):
        runs = []
    runs.append({"ts": now_ist().isoformat(timespec="seconds"), "workflow": name, "status": status,
                 "message": redact(message)[:300], "run_id": os.environ.get("GITHUB_RUN_ID", "")})
    save_json(os.path.join(DATA_DIR, "runs.json"), runs[-300:])


def graph_get(path, params=None, tok=None, timeout=60):
    """Return (status_code, json_dict). Kabhi exception nahi uthata."""
    tok = tok or os.environ.get("IG_ACCESS_TOKEN", "").strip()
    p = dict(params or {})
    p["access_token"] = tok
    try:
        r = requests.get(f"{META_BASE}/{path}", params=p, timeout=timeout)
    except Exception as e:
        return 0, {"error": {"message": f"network: {type(e).__name__}", "code": -1}}
    try:
        j = r.json()
    except Exception:
        j = {"error": {"message": r.text[:120], "code": -2}}
    return r.status_code, j if isinstance(j, dict) else {"data": j}


def graph_error(j):
    """(code, message) ya (None, None)."""
    e = j.get("error") if isinstance(j, dict) else None
    if isinstance(e, dict):
        return e.get("code"), str(e.get("message", ""))[:200]
    return None, None


def describe_error(code, msg):
    """Insights/API error ko saaf Hinglish karan mein badalta hai (dashboard mein 'N/A: karan' ke liye)."""
    msg = msg or ""
    if code in (10, 200, 3) or "permission" in msg.lower():
        return "permission nahi (token mein instagram_manage_insights chahiye)"
    if code == 190:
        return "token invalid/expire"
    if code == 4 or code == 17 or code == 32 or "rate" in msg.lower():
        return "API rate limit"
    if code == 100:
        return "ye metric is account/media ke liye available nahi"
    if code == 80004:
        return "API throttle (thodi der baad)"
    if code in (-1, -2):
        return "network/response error"
    return (msg or "unknown error")[:100]


def posted_ids(v):
    p = v.get("posted") if isinstance(v, dict) else None
    return p if isinstance(p, dict) else {}


def parse_ts(s):
    try:
        return datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00").replace("+0000", "+00:00"))
    except Exception:
        return None


def score_of(m, duration=None):
    """Ek reel ka score: views ke saath comments/shares/saves aur (agar mile) watch-time ko bhi ahmiyat."""
    if not m:
        return 0.0
    views = m.get("views") or m.get("reach") or 0
    score = views + 10 * (m.get("likes") or 0) + 30 * (m.get("comments") or 0) + 40 * (m.get("shares") or 0) \
        + 40 * (m.get("saved") or m.get("saves") or 0)
    avg = m.get("ig_reels_avg_watch_time")
    if avg and duration:
        score += 100 * min(1.5, (float(avg) / 1000.0) / float(duration))      # avg watch time ms mein aata hai
    return float(score)


def save_draft(draft_id, meta, files):
    """drafts/<id>/ mein reel + cover + meta.json rakhta hai (dashboard se preview aur approve ke liye)."""
    import shutil
    d = os.path.join("drafts", draft_id)
    os.makedirs(d, exist_ok=True)
    for name, src in (files or {}).items():
        if src and os.path.exists(src):
            shutil.copyfile(src, os.path.join(d, name))
    meta = dict(meta)
    meta.setdefault("id", draft_id)
    meta.setdefault("created", now_ist().isoformat(timespec="seconds"))
    save_json(os.path.join(d, "meta.json"), meta)
    update_draft_index(draft_id, title=meta.get("title", ""), status=meta.get("status", ""), style=meta.get("style", "standard"),
                       created=meta["created"], needs_review=bool(meta.get("issues") or meta.get("uncertain_claims")))
    return d


def add_review(item):
    """Manual review queue (data/review_queue.json). item: id, type, reason, ref, ... DM ka text yahan kabhi nahi aata."""
    path = os.path.join(DATA_DIR, "review_queue.json")
    q = load_json(path, [])
    q = q if isinstance(q, list) else []
    if any(x.get("id") == item["id"] for x in q if isinstance(x, dict)):
        return False
    it = dict(item)
    it.setdefault("created", now_ist().isoformat(timespec="seconds"))
    it.setdefault("status", "open")
    q.append(it)
    save_json(path, q[-500:])
    return True


def update_draft_index(draft_id, **fields):
    """data/drafts.json: dashboard ki list ke liye (har draft ka chhota record)."""
    path = os.path.join(DATA_DIR, "drafts.json")
    idx = load_json(path, [])
    idx = idx if isinstance(idx, list) else []
    for it in idx:
        if isinstance(it, dict) and it.get("id") == draft_id:
            it.update(fields)
            break
    else:
        idx.append(dict(fields, id=draft_id))
    save_json(path, idx[-200:])

#!/usr/bin/env python3
"""Read-only Instagram Reel analytics. Never creates, edits, or publishes Reels."""
import json, os, re, smtplib, ssl, datetime, pathlib, statistics
from email.message import EmailMessage
import requests

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA_FILE = ROOT / "ig_data.json"
OUT_DIR = ROOT / "analytics"
HISTORY_FILE = OUT_DIR / "history.json"
REPORT_FILE = OUT_DIR / "report.json"
GRAPH = os.getenv("META_GRAPH_VERSION", "v24.0")
BASE = f"https://graph.facebook.com/{GRAPH}"
TOKEN = os.getenv("IG_ACCESS_TOKEN", "").strip()
GEMINI_KEY = os.getenv("GEMINI_API_KEY", "").strip()
TIMEOUT = 35


def read_json(path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def metric_value(item):
    values = item.get("values") or []
    if values and isinstance(values[0], dict):
        value = values[0].get("value")
        if isinstance(value, (int, float)):
            return value
    value = (item.get("total_value") or {}).get("value")
    return value if isinstance(value, (int, float)) else None


def api_get(path, params):
    response = requests.get(f"{BASE}/{path}", params={**params, "access_token": TOKEN}, timeout=TIMEOUT)
    if response.status_code >= 400:
        raise RuntimeError(f"Meta API {response.status_code}: {response.text[:350]}")
    return response.json()


def fetch_insights(media_id):
    # Metrics differ by media type, API version and permissions. Try a broad
    # request first, then individual metrics so one unsupported metric does
    # not hide all the others.
    wanted = ["views", "reach", "likes", "comments", "shares", "saved",
              "total_interactions", "accounts_engaged", "ig_reels_video_view_total_time",
              "ig_reels_avg_watch_time"]
    found = {}
    try:
        payload = api_get(f"{media_id}/insights", {"metric": ",".join(wanted)})
        for item in payload.get("data", []):
            value = metric_value(item)
            if value is not None:
                found[item.get("name", "unknown")] = value
    except Exception as broad_error:
        print("Combined insights unavailable; trying metrics individually:", str(broad_error)[:180])
        for metric in wanted:
            try:
                payload = api_get(f"{media_id}/insights", {"metric": metric})
                for item in payload.get("data", []):
                    value = metric_value(item)
                    if value is not None:
                        found[item.get("name", metric)] = value
            except Exception:
                continue

    # Public media counters are a fallback for likes/comments only.
    if "likes" not in found or "comments" not in found:
        try:
            basic = api_get(media_id, {"fields": "like_count,comments_count"})
            found.setdefault("likes", basic.get("like_count"))
            found.setdefault("comments", basic.get("comments_count"))
        except Exception as exc:
            print(f"Basic counters unavailable for {media_id}: {str(exc)[:150]}")
    return {k: v for k, v in found.items() if isinstance(v, (int, float))}


def engagement_score(m):
    # A simple transparent comparison score, not an official Instagram metric.
    return round((m.get("views") or m.get("reach") or 0)
                 + 10 * (m.get("likes") or 0)
                 + 30 * (m.get("comments") or 0)
                 + 40 * (m.get("shares") or 0)
                 + 40 * (m.get("saved") or 0), 2)


def ask_gemini(videos):
    if not GEMINI_KEY or len(videos) < 3:
        return {"status": "not_enough_data" if len(videos) < 3 else "no_api_key",
                "summary": "Kam se kam 3 measured Reels ke baad AI recommendations generate hongi.",
                "recommendations": [], "confidence": "low"}
    rows = []
    for v in videos[-40:]:
        m = v.get("metrics", {})
        rows.append({k: v.get(k) for k in ("date", "day", "topic", "category", "hook")}
                    | {"metrics": m, "score": engagement_score(m)})
    prompt = (
        "You are a careful Instagram creator analytics coach for a Hindi/Urdu Islamic educational Reels channel. "
        "Analyse only the supplied aggregated per-Reel metrics. Do not claim individual viewer identities, exact "
        "skip timestamps, or causation. Account for missing metrics and small samples. Do not invent facts. "
        "Recommend experiments, not guaranteed growth. Never suggest sensational or religiously unreliable claims. "
        "Return valid JSON only: {"
        '"summary":"short Hinglish summary",'
        '"recommendations":[{"topic_angle":"...","why":"...","hook_idea":"...","experiment":"..."}],'
        '"what_to_keep":"...", "what_to_test":"...", "confidence":"low|medium|high"}\n'
        "DATA=" + json.dumps(rows, ensure_ascii=False)
    )
    url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
    response = requests.post(url, headers={"x-goog-api-key": GEMINI_KEY, "Content-Type": "application/json"},
        json={"contents":[{"parts":[{"text":prompt}]}],
              "generationConfig":{"responseMimeType":"application/json","temperature":0.25}}, timeout=60)
    response.raise_for_status()
    raw = response.json()["candidates"][0]["content"]["parts"][0]["text"]
    raw = re.sub(r"^\s*```(?:json)?|\s*```\s*$", "", raw.strip())
    return json.loads(raw)


def send_email(report):
    host = os.getenv("REPORT_SMTP_HOST", "").strip()
    user = os.getenv("REPORT_SMTP_USER", "").strip()
    password = os.getenv("REPORT_SMTP_PASSWORD", "").strip()
    recipient = os.getenv("REPORT_TO_EMAIL", "").strip()
    if not all((host, user, password, recipient)):
        print("Email skipped: REPORT_SMTP_HOST/USER/PASSWORD/TO_EMAIL secrets are not all configured.")
        return
    msg = EmailMessage()
    msg["Subject"] = f"Islamic Reel report — {report['generated_at'][:10]}"
    msg["From"] = user
    msg["To"] = recipient
    ai = report.get("ai_analysis", {})
    top = report.get("top_reels", [])
    lines = ["Islamic Reel Analytics Report", "", ai.get("summary", "AI analysis not available."), "",
             "Top Reels:"]
    for row in top[:5]:
        lines.append(f"- {row.get('topic','Untitled')}: score {row.get('score')} | views {row.get('metrics',{}).get('views','N/A')} | likes {row.get('metrics',{}).get('likes','N/A')}")
    lines += ["", "Full dashboard data is stored in the private GitHub repository under analytics/report.json."]
    msg.set_content("\n".join(lines))
    port = int(os.getenv("REPORT_SMTP_PORT", "465"))
    with smtplib.SMTP_SSL(host, port, context=ssl.create_default_context(), timeout=25) as server:
        server.login(user, password)
        server.send_message(msg)
    print("Analytics email sent.")


def main():
    if not TOKEN:
        raise SystemExit("IG_ACCESS_TOKEN missing. Analytics stopped safely; no publishing code is called.")
    source = read_json(DATA_FILE, {"videos": []})
    videos = source.get("videos", []) if isinstance(source, dict) else []
    history = read_json(HISTORY_FILE, {"snapshots": []})
    snapshots = history.get("snapshots", [])
    now = datetime.datetime.now(datetime.timezone.utc).isoformat()
    measured = 0
    for video in videos:
        if not isinstance(video, dict):
            continue
        posted = video.get("posted") if isinstance(video.get("posted"), dict) else {}
        media_id = posted.get("instagram")
        if not media_id:
            continue
        try:
            metrics = fetch_insights(str(media_id))
            if metrics:
                snap = {"media_id": str(media_id), "date": now, "topic": video.get("topic", ""),
                        "category": video.get("category", ""), "metrics": metrics}
                snapshots.append(snap)
                video["analytics_latest"] = metrics
                measured += 1
        except Exception as exc:
            print(f"Metrics unavailable for media {media_id}: {str(exc)[:220]}")
    # Keep a bounded history; no personal commenters/DM content is collected.
    snapshots = snapshots[-3000:]
    history = {"updated_at": now, "snapshots": snapshots}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")

    # Deduplicate latest snapshot per media ID for the dashboard.
    latest = {}
    for snap in snapshots:
        latest[snap["media_id"]] = snap
    reel_rows = []
    for video in videos:
        posted = video.get("posted") if isinstance(video, dict) and isinstance(video.get("posted"), dict) else {}
        media_id = posted.get("instagram")
        if not media_id:
            continue
        snap = latest.get(str(media_id), {})
        metrics = snap.get("metrics") or video.get("metrics") or {}
        reel_rows.append({"media_id": str(media_id), "date": video.get("date"), "day": video.get("day"),
                          "topic": video.get("topic", "Untitled"), "category": video.get("category", ""),
                          "hook": video.get("hook", ""), "permalink": video.get("permalink"),
                          "metrics": metrics, "score": engagement_score(metrics)})
    reel_rows.sort(key=lambda x: x["score"], reverse=True)
    try:
        ai = ask_gemini(reel_rows)
    except Exception as exc:
        print("AI analysis unavailable; analytics still saved:", str(exc)[:220])
        ai = {"status": "error", "summary": "AI analysis abhi available nahi. Raw metrics save hain.",
              "recommendations": [], "confidence": "low"}
    report = {"schema_version": 1, "generated_at": now, "account": "Instagram Professional account",
              "reels_count": len(reel_rows), "measured_this_run": measured,
              "top_reels": reel_rows[:10], "all_reels": reel_rows, "ai_analysis": ai,
              "notes": ["Sirf Meta API se available aggregated metrics dikhaye jaate hain.",
                        "Individual viewers, unke naam, exact skip points ya viewer-level location available nahi.",
                        "AI suggestions advisory hain; ye existing publishing workflow/config ko automatically edit nahi karti."]}
    REPORT_FILE.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Analytics complete: {measured} media refreshed; {len(reel_rows)} Reels in report.")
    send_email(report)


if __name__ == "__main__":
    main()

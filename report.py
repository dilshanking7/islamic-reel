"""
Hafte ki report: pichle 7 din ke videos, followers, likes/comments (aur views agar permission ho) dekh kar
1) report likhta hai (reports/ folder + GitHub Issue, jiska email tumhe aata hai),
2) 'playbook' banata hai (kaunsa lane/hook/title/hashtag chala), jo agle videos ke script mein apne aap jata hai.

Dhyan: Instagram trending hashtags/titles ka koi API nahi deta. Ye bot sirf TUMHARE apne videos ke results se seekhta hai.
"""
import os, re, json, datetime
import requests
import ig_bot


def short_lanes():
    return [ig_bot.lane_key(c) for c in ig_bot.CATEGORIES]


def md_table(rows):
    out = ["| Day | Title | Lane | Likes | Comments | Views/Reach | Score |", "|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append(f"| {r['day']} | {r['title'][:48]} | {r['lane']} | {r['likes']} | {r['comments']} | {r['views']} | {r['score']} |")
    return "\n".join(out)


def analyse(rows, followers, has_views):
    prompt = f"""Tum ek Instagram Reels growth analyst ho. Ye mere Islamic jankari wale page ke pichle 7 din ke videos ka data (JSON):
{json.dumps(rows, ensure_ascii=False)}
Followers (tareekh ke saath): {json.dumps(followers, ensure_ascii=False)}
Views ka data {'hai' if has_views else 'NAHI hai (sirf likes/comments hain)'}.

Lane ke chhote naam (best_lanes/avoid_lanes mein inhi mein se chuno): {json.dumps(short_lanes(), ensure_ascii=False)}

Dekho kaunsa lane, hook ka andaz, title ka andaz, hashtag, posting ka ghanta (IST) aur theme zyada score la raha hai.
Chhote data se pakki baat mat kehna; confidence batao. Sirf JSON do (Hinglish mein):
{{"summary": "4-5 line: is hafte kya chala, kya nahi",
 "worked": ["..."], "change": ["agle hafte kya badalna hai"],
 "best_lanes": ["lane ka chhota naam"], "avoid_lanes": ["lane ka chhota naam"],
 "hook_styles": ["jo hook ka andaz chala (1 line)"], "title_style": "jo title ka andaz chala",
 "hashtags_top": ["#..."], "hashtags_avoid": ["#..."],
 "thumbnail_advice": "cover/thumbnail ke liye 2-3 line salah",
 "best_post_hour_ist": null,
 "next_week": ["agle 7 din ke liye 7 topic ideas, har ek alag lane ka"],
 "confidence": "kam|madhyam|zyada"}}"""
    return ig_bot.gemini(prompt, temperature=0.3)


def create_issue(title, body):
    token, repo = os.environ.get("GITHUB_TOKEN", "").strip(), os.environ.get("GITHUB_REPOSITORY", "").strip()
    if not (token and repo):
        print("GitHub Issue nahi bani (GITHUB_TOKEN/GITHUB_REPOSITORY nahi).")
        return
    r = requests.post(f"https://api.github.com/repos/{repo}/issues", timeout=60,
                      headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
                      json={"title": title, "body": body[:60000]})
    print("GitHub Issue:", r.status_code, (r.json().get("html_url") if r.status_code in (200, 201) else r.text[:150]))


def main():
    data = ig_bot.load_data()
    data["videos"] = [v for v in data["videos"] if isinstance(v, dict)]
    try:
        ig_bot.refresh_metrics(data)
        ig_bot.snapshot_followers(data)
    except Exception as e:
        print("Metrics refresh fail:", str(e)[:120])
    today = datetime.date.today()
    since = str(today - datetime.timedelta(days=7))
    vids = [v for v in data["videos"] if str(v.get("date", "")) >= since]
    rows = []
    for v in vids:
        m = v.get("metrics") or {}
        rows.append({"day": v.get("day"), "title": str(v.get("title") or v.get("topic") or ""), "topic": v.get("topic"),
                     "lane": ig_bot.lane_key(v.get("category", "")), "hook": v.get("hook"), "theme": v.get("theme"),
                     "hashtags": v.get("hashtags", []), "hour_ist": v.get("posted_hour_ist"),
                     "likes": m.get("likes", "-"), "comments": m.get("comments", "-"),
                     "views": m.get("views", m.get("reach", "-")), "shares": m.get("shares", "-"), "saved": m.get("saved", "-"),
                     "score": int(ig_bot.score_of(m)) if m else 0})
    has_views = any(r["views"] != "-" for r in rows)
    fl = [f for f in data.get("followers", []) if isinstance(f, dict)][-8:]
    lines = [f"# Hafte ki report ({today})", ""]
    if fl:
        a, b = fl[0], fl[-1]
        try:
            lines.append(f"**Followers:** {a['followers']} ({a['date']}) -> {b['followers']} ({b['date']}) = {int(b['followers']) - int(a['followers']):+d}")
        except Exception:
            lines.append(f"**Followers:** {b.get('followers')}")
    lines.append(f"**Is hafte post hue videos:** {len(rows)}")
    if not has_views:
        lines.append("\n> Views/reach ka data abhi nahi mil raha (token mein `instagram_manage_insights` permission nahi). "
                     "Isliye report sirf likes/comments par based hai. Permission jodne par views se bhi seekhega.")
    lines += ["", md_table(sorted(rows, key=lambda r: -r["score"])) if rows else "_Is hafte koi video nahi._", ""]

    pb = None
    if len(rows) >= 2:
        try:
            pb = analyse(rows, fl, has_views)
        except Exception as e:
            print("Analysis fail:", str(e)[:150])
    if isinstance(pb, dict):
        pb["updated"] = str(today)
        data["playbook"] = pb
        lines += ["## Analysis", pb.get("summary", ""), "", f"**Confidence:** {pb.get('confidence', '-')}", ""]
        for key, head in (("worked", "Kya chala"), ("change", "Agle hafte kya badlein"), ("hook_styles", "Hook ke andaz"),
                          ("next_week", "Agle hafte ke topic ideas")):
            vals = pb.get(key) or []
            if vals:
                lines += [f"### {head}"] + [f"- {x}" for x in vals] + [""]
        if pb.get("title_style"):
            lines += ["### Title ka andaz", str(pb["title_style"]), ""]
        if pb.get("hashtags_top"):
            lines += ["### Achhe hashtags", " ".join(str(x) for x in pb["hashtags_top"]), ""]
        if pb.get("hashtags_avoid"):
            lines += ["### Kam kaam ke hashtags", " ".join(str(x) for x in pb["hashtags_avoid"]), ""]
        if pb.get("thumbnail_advice"):
            lines += ["### Thumbnail/cover", str(pb["thumbnail_advice"]), ""]
        if pb.get("best_post_hour_ist") is not None:
            lines += [f"### Posting ka behtar samay\nIST {pb['best_post_hour_ist']} baje ke aas-paas (chhote data par, pakka nahi)", ""]
    else:
        lines.append("_Analysis ke liye abhi kam se kam 2 video chahiye._")
    lines += ["", "---", "_Ye bot sirf tumhare apne videos ke results se seekhta hai. Instagram trending hashtag/title ka API nahi deta._"]
    report = "\n".join(lines)
    os.makedirs("reports", exist_ok=True)
    with open(f"reports/report_{today}.md", "w", encoding="utf-8") as f:
        f.write(report)
    # Dashboard ka Reports tab isi index ko padhta hai — iske bina N/A dikhta hai.
    idx_file = "reports/index.json"
    try:
        with open(idx_file, encoding="utf-8") as f:
            idx = json.load(f)
        if not isinstance(idx, list):
            idx = []
    except Exception:
        idx = []
    entry = {"date": str(today), "file": f"reports/report_{today}.md",
             "email_status": "N/A: report repo + GitHub Issue mein save (SMTP optional)",
             "confidence": (pb or {}).get("confidence", "N/A"),
             "summary": (pb or {}).get("summary", f"Is hafte {len(rows)} videos ka data."),
             "reels": len(rows),
             "generated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    idx = [x for x in idx if isinstance(x, dict) and x.get("date") != str(today)] + [entry]
    with open(idx_file, "w", encoding="utf-8") as f:
        json.dump(idx[-30:], f, ensure_ascii=False, indent=1)
    data["last_report"] = str(today)
    ig_bot.save_data(data)
    print(report)
    create_issue(f"Hafte ki report {today}", report)


if __name__ == "__main__":
    main()

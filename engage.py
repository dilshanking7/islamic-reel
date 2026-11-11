"""
Comment aur DM ka jawab dene wala bot (GitHub Actions har 3 ghante mein ek baar chalata hai).

Meta ke rules (docs se):
- Kisi ko pehle message NAHI kiya ja sakta. Sirf unhe jawab de sakte hain jinhone tumhe message kiya (24 ghante ke andar).
- Comment karne wale ko ek 'private reply' (DM) 7 din ke andar bhej sakte hain, sirf ek baar.
"""
import os, re, json, time, datetime, random
import requests
import ig_bot

STATE_FILE = "engage_state.json"
META = ig_bot.META_BASE
TOK = os.environ.get("IG_ACCESS_TOKEN", "").strip()
IG_ID = os.environ.get("IG_USER_ID", "").strip()
PAGE_ID = os.environ.get("FB_PAGE_ID", "").strip()

DEFAULT_ENGAGE = {
    "comments": True,
    "dms": True,
    "private_source_reply": True,     # "SOURCE" likhne walon ko DM mein source bhejna
    "max_comment_replies_per_run": 8,
    "max_dm_replies_per_run": 8,
    "max_per_day": 40,                # comments + DMs milakar roz ki limit (spam se bachne ke liye)
    "reply_delay_s": 25,
    "comment_max_age_hours": 72,
    "disclose_ai": False,
}
E = dict(DEFAULT_ENGAGE)
E.update(ig_bot.CFG.get("engage", {}))

FIQH_RE = re.compile(r"(haram|halal|fatwa|fatwah|jaiz|najaiz|gunah|gunaah|sawab|sawaab|hukm|masla|masail|makruh|wajib|farz)", re.I)
SOURCE_RE = re.compile(r"\b(source|sauce|reference|references|ref|kitaab|kitab|book|proof|saboot|link)\b", re.I)
LINK_RE = re.compile(r"(https?://|www\.|\.com|dm me|dm kro|follow me|follow back|f4f|promo)", re.I)
DISTRESS_RE = re.compile(r"(suicide|khudkushi|marna chahta|marna chahti|jeena nahi|zindagi khatam|self harm|apni jaan)", re.I)
FIQH_REPLY = "Main sirf itihaas aur vigyan ke facts share karta hoon. Dini masle ke liye kisi bharosemand alim se poochhein \U0001F64F"
DISTRESS_REPLY = ("Aapki baat sunke fikr hui. Aap akele nahi hain. Kisi apne par bharosa karne wale insaan ya apne "
                  "shehar ki helpline se abhi baat zaroor karein. Dil se dua hai \U0001F64F")


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def load_state():
    st = {"replied_comments": {}, "dm_seen": [], "dm_users": {}, "daily": {}, "flagged": []}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                st.update(json.load(f))
        except Exception:
            pass
    today = str(datetime.date.today())
    if st["daily"].get("date") != today:
        st["daily"] = {"date": today, "comments": 0, "dms": 0, "private": 0}
    return st


def save_state(st):
    st["dm_seen"] = st["dm_seen"][-400:]
    if len(st["replied_comments"]) > 800:
        keep = sorted(st["replied_comments"].items(), key=lambda kv: kv[1])[-600:]
        st["replied_comments"] = dict(keep)
    st["flagged"] = st["flagged"][-50:]
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, indent=1)


def gget(path, params=None):
    p = dict(params or {})
    p["access_token"] = TOK
    r = requests.get(f"{META}/{path}", params=p, timeout=60)
    if r.status_code != 200:
        explain(r, path)
        return None
    return r.json()


def gpost(path, **kw):
    r = requests.post(f"{META}/{path}", params={"access_token": TOK}, timeout=60, **kw)
    if r.status_code != 200:
        explain(r, path)
        return None
    return r.json()


def explain(r, path):
    msg = r.text[:260]
    hint = ""
    if r.status_code in (400, 401, 403):
        if '"code":190' in r.text or "expired" in r.text.lower():
            hint = " -> TOKEN invalid/expire. get_ig_token.py dobara chalao."
        elif '"code":10' in r.text or '"code":200' in r.text or "permission" in r.text.lower():
            hint = " -> PERMISSION missing (token mein instagram_manage_comments / instagram_manage_messages / pages_messaging chahiye)."
    print(f"API error [{path}] {r.status_code}: {msg}{hint}")


def clean_reply(text, limit=220):
    t = re.sub(r"https?://\S+", "", str(text or "")).replace("@", "").strip()
    t = re.sub(r"\s+", " ", t)
    return t[:limit].strip()


def over_daily(st):
    d = st["daily"]
    return d["comments"] + d["dms"] >= int(E["max_per_day"])


# --------------------------------------------------------------------
#  COMMENTS
# --------------------------------------------------------------------
def classify_comments(items):
    payload = [{"i": k, "reel_topic": it["topic"], "facts": it["facts"][:600], "comment": it["text"][:300]}
               for k, it in enumerate(items)]
    prompt = f"""Tum Instagram page "{ig_bot.CFG['handle']}" (Islamic itihaas/vigyan/sanskriti ke facts) ke comment-reply assistant ho.
Hinglish (Roman) mein chhote, vinamr jawab likho.
Comments (JSON): {json.dumps(payload, ensure_ascii=False)}

Har comment ke liye action chuno:
- "reply": tareef, shukriya, emoji, ya reel ke baare mein sawaal. Tareef par 1 chhoti line + zyada se zyada 1 emoji.
  Sawaal ka jawab SIRF diye gaye `facts` aur `reel_topic` ke andar do. Jawab facts mein na ho toh likho "Is baare mein pakka nahi, check karke batata hoon". Kabhi naya fact mat banana.
- "ignore": spam, link, gaali/nafrat, bahas, rajneeti, kisi firqe ya mazhab ki burai, ya jisme jawab dene layak kuch nahi.
- Fatwa/masla/halal-haram/ibadat ke hukm wale sawaal par reply exactly yahi do: "{FIQH_REPLY}"
- Reply 220 character se chhota, koi link nahi, koi @mention nahi, bahas nahi, apne aap ko insaan mat batana.
Sirf JSON: {{"results":[{{"i":0,"action":"reply","reply":"..."}}]}}"""
    res = ig_bot.gemini(prompt, temperature=0.4)
    out = {}
    for r in res.get("results", []):
        try:
            out[int(r["i"])] = (r.get("action", "ignore"), clean_reply(r.get("reply", "")))
        except Exception:
            continue
    return out


def handle_comments(st, data, me):
    media = gget(f"{IG_ID}/media", {"fields": "id,caption,timestamp,permalink", "limit": 8})
    if not media:
        return
    if not isinstance(data, dict):
        data = {}
    by_media = {(v.get("posted") or {}).get("instagram"): v for v in data.get("videos", []) if isinstance(v, dict)}
    by_media = {(v.get("posted") or {}).get("instagram"): v for v in data.get("videos", []) if isinstance(v, dict)}
    cutoff = now() - datetime.timedelta(hours=int(E["comment_max_age_hours"]))
    items = []
    for m in media.get("data", []):
        if not isinstance(m, dict):
            continue
        cj = gget(f"{m['id']}/comments", {"fields": "id,text,username,timestamp,replies{id,username}", "limit": 50})
        if not cj:
            continue
        vid = by_media.get(m["id"], {})
        for c in cj.get("data", []):
            if not isinstance(c, dict):
                continue
            text = (c.get("text") or "").strip()
            if not text or c["id"] in st["replied_comments"] or c.get("username") == me:
                continue
            replies_obj = c.get("replies") if isinstance(c.get("replies"), dict) else {}
            if any(isinstance(rp, dict) and rp.get("username") == me for rp in replies_obj.get("data", [])):
                st["replied_comments"][c["id"]] = time.time()
                continue
            try:
                ts = datetime.datetime.strptime(c["timestamp"][:19], "%Y-%m-%dT%H:%M:%S")
                if ts < cutoff:
                    continue
            except Exception:
                pass
            items.append({"cid": c["id"], "text": text, "user": c.get("username", ""), "topic": vid.get("topic", m.get("caption", "")[:80]),
                          "facts": vid.get("facts", ""), "source": vid.get("source_note", "")})
    items = items[: int(E["max_comment_replies_per_run"]) * 2]
    if not items:
        print("Comments: koi naya comment nahi.")
        return
    todo, ai_items = [], []
    for it in items:
        if LINK_RE.search(it["text"]):
            st["replied_comments"][it["cid"]] = time.time()
            continue
        if DISTRESS_RE.search(it["text"]):
            todo.append((it, "reply", DISTRESS_REPLY))
            st["flagged"].append({"when": str(now()), "user": it["user"], "text": it["text"][:200], "why": "distress comment"})
        elif FIQH_RE.search(it["text"]):
            todo.append((it, "reply", FIQH_REPLY))
        elif E["private_source_reply"] and it["source"] and SOURCE_RE.search(it["text"]):
            todo.append((it, "reply", "Source aapko DM mein bhej diya \U0001F4E9"))
        else:
            ai_items.append(it)
    if ai_items:
        try:
            dec = classify_comments(ai_items)
        except Exception as e:
            print("Comment classify fail:", str(e)[:150])
            dec = {}
        for k, it in enumerate(ai_items):
            action, reply = dec.get(k, ("ignore", ""))
            if action == "reply" and reply:
                todo.append((it, "reply", reply))
            else:
                st["replied_comments"][it["cid"]] = time.time()
    sent = 0
    for it, action, reply in todo:
        if sent >= int(E["max_comment_replies_per_run"]) or over_daily(st):
            break
        wants_source = E["private_source_reply"] and SOURCE_RE.search(it["text"]) and it["source"]
        if wants_source and PAGE_ID:
            pr = gpost(f"{PAGE_ID}/messages", json={"recipient": {"comment_id": it["cid"]},
                                                    "message": {"text": f"Source: {it['source']}. Poori kahani reel mein hai \U0001F64F"}})
            if pr:
                st["daily"]["private"] += 1
                print(f"Private reply (source) -> @{it['user']}")
                reply = "Source aapko DM mein bhej diya \U0001F4E9"
        r = gpost(f"{it['cid']}/replies", data={"message": reply})
        st["replied_comments"][it["cid"]] = time.time()
        if r:
            sent += 1
            st["daily"]["comments"] += 1
            print(f"Comment reply -> @{it['user']}: {reply}")
            time.sleep(float(E["reply_delay_s"]))
    print(f"Comments: {sent} jawab bheje.")


# --------------------------------------------------------------------
#  DMs  (sirf unhe jawab jinhone khud message kiya, 24 ghante ke andar)
# --------------------------------------------------------------------
def dm_reply(history, first_time):
    prompt = f"""Tum Dilshan Ansari ho, Instagram page "{ig_bot.CFG['handle']}" ke owner.
Tum ek friendly, desi aur apnapan bhare andaaz mein Hinglish (Roman Hindi/English mix) mein baat karte ho (jaise 'haan bhai', 'shukriya dost', 'bilkul', 'kya haal hai').
Pichli baatcheet (purani se nayi, JSON): {json.dumps(history, ensure_ascii=False)}

Kaam:
1. Pichli baatcheet (history) ko dhyan se padho aur user ke baat karne ke tarike aur mood se seekho taaki tumhara jawab har baar aur natural aur behtar ho.
2. User ne jo bhi aakhri message bheja hai (chahe salam/hi ho, haal-chaal ho, tareef ho, koi general sawaal ho, ya reels ke baare mein ho), uska bilkul natural insaan ki tarah chhota aur friendly jawab do (250 character tak, zyada se zyada 1-2 emoji).
3. Rules:
   - Kabhi robot jaisa ya formal mat bano, aur apne aap ko AI mat batao.
   - Agar koi fatwa/halal-haram/ibadat ka sakht dini masla poochhe toh pyar se kaho: "Bhai main toh bas historical aur general facts share karta hoon, is masle ke liye kisi bharosemand alim se poochh lena."
   - Agar koi gaali de, spam link bheje, ya paise maange toh action "ignore" rakho.
   - Agar koi bahut dukhi ya pareshan lage toh dil se himmat do aur kisi apne se baat karne ko kaho (action "flag").

Sirf JSON mein jawab do: {{"action": "reply|ignore|flag", "reply": "..."}}"""
    res = ig_bot.gemini(prompt, temperature=0.7)
    return res.get("action", "ignore"), clean_reply(res.get("reply", ""), 300)


def handle_dms(st, me):
    if not PAGE_ID:
        print("DMs: FB_PAGE_ID secret nahi hai, skip.")
        return
    convs = gget(f"{IG_ID}/conversations", {"platform": "instagram", "fields": "id,updated_time", "limit": 20})
    if not convs:
        return
    cutoff = now() - datetime.timedelta(hours=23)
    sent = 0
    for cv in convs.get("data", []):
        if sent >= int(E["max_dm_replies_per_run"]) or over_daily(st):
            break
        try:
            upd = datetime.datetime.strptime(cv["updated_time"][:19], "%Y-%m-%dT%H:%M:%S")
            if upd < cutoff:
                continue
        except Exception:
            pass
        detail = gget(cv["id"], {"fields": "messages.limit(6){id,message,from,created_time}"})
        msgs = ((detail or {}).get("messages") or {}).get("data", [])
        if not msgs:
            continue
        last = msgs[0]
        frm = last.get("from") or {}
        if frm.get("id") in (IG_ID, PAGE_ID) or frm.get("username") == me:
            continue
        if last["id"] in st["dm_seen"]:
            continue
        st["dm_seen"].append(last["id"])
        text = (last.get("message") or "").strip()
        if not text:
            continue
        igsid = frm.get("id")
        history = [{"from": "user" if (m.get("from") or {}).get("id") == igsid else "page", "text": (m.get("message") or "")[:300]}
                   for m in reversed(msgs)]
        if DISTRESS_RE.search(text):
            action, reply = "flag", DISTRESS_REPLY
        elif FIQH_RE.search(text):
            action, reply = "reply", FIQH_REPLY
        elif LINK_RE.search(text):
            action, reply = "ignore", ""
        else:
            try:
                action, reply = dm_reply(history, igsid not in st["dm_users"])
            except Exception as e:
                print("DM reply generate fail:", str(e)[:150])
                continue
        if action == "flag":
            st["flagged"].append({"when": str(now()), "user": frm.get("username", igsid), "text": text[:200], "why": "sensitive DM"})
        if action in ("reply", "flag") and reply:
            if E["disclose_ai"] and igsid not in st["dm_users"]:
                reply = "(Ye jawab AI assistant ne diya hai.) " + reply
            r = gpost(f"{PAGE_ID}/messages", json={"recipient": {"id": igsid}, "messaging_type": "RESPONSE",
                                                   "message": {"text": reply[:900]}})
            if r:
                sent += 1
                st["daily"]["dms"] += 1
                st["dm_users"][igsid] = {"first": st["dm_users"].get(igsid, {}).get("first", str(now())), "last": str(now())}
                print(f"DM reply -> {frm.get('username', igsid)}: {reply[:80]}")
                time.sleep(float(E["reply_delay_s"]))
    print(f"DMs: {sent} jawab bheje.")


def main():
    if not (TOK and IG_ID):
        print("IG_ACCESS_TOKEN / IG_USER_ID secret nahi mile. Engage skip.")
        return
    st = load_state()
    data = ig_bot.load_data()
    me = ""
    info = gget(IG_ID, {"fields": "username"})
    if info:
        me = info.get("username", "")
    else:
        print("Instagram account ki info nahi mili (token/permission check karo).")
    if E["comments"]:
        try:
            handle_comments(st, data, me)
        except Exception as e:
            print("Comments step fail:", str(e)[:200])
    if E["dms"]:
        try:
            handle_dms(st, me)
        except Exception as e:
            print("DM step fail:", str(e)[:200])
    save_state(st)
    if st["flagged"]:
        print("REVIEW KE LIYE FLAGGED (aakhri 3):", st["flagged"][-3:])
    print("Aaj ka count:", st["daily"])


if __name__ == "__main__":
    main()

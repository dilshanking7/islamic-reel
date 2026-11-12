"""
Comment aur DM ka jawab dene wala bot (GitHub Actions har 2 ghante mein ek baar chalata hai).

Meta ke rules:
- Kisi ko pehle message NAHI kiya ja sakta. Sirf unhe jawab de sakte hain jinhone tumhe message kiya (24 ghante ke andar).
- Comment karne wale ko ek 'private reply' (DM) 7 din ke andar bhej sakte hain, sirf ek baar.

Gated notes system:
  Reel ke aakhir mein bola jata hai "comment mein NOTES likho aur follow karo".
  Comment mein keyword aaya  -> follow check -> follow karta hai toh notes DM (private reply) mein.
  Follow nahi karta         -> "pehle follow karo" ka jawab.
  Follow check na ho paye   -> DM mein "follow karke DONE likho" bheja jata hai, DONE aate hi notes.
  "nahi aaya" likhe         -> follow check, phir dobara notes ya "follow karo".
"""
import os, re, json, time, datetime
import requests
import ig_bot

STATE_FILE = "engage_state.json"
META = ig_bot.META_BASE
TOK = os.environ.get("IG_ACCESS_TOKEN", "").strip()
IG_ID = os.environ.get("IG_USER_ID", "").strip()
PAGE_ID = os.environ.get("FB_PAGE_ID", "").strip()
NAME = ig_bot.CFG.get("display_name", "Dilshan")
KW = str(ig_bot.CFG.get("gate_keyword", "NOTES")).upper()

DEFAULT_ENGAGE = {
    "comments": True,
    "dms": True,
    "gated_notes": True,              # keyword + follow wala notes system
    "require_follow": True,           # notes sirf follow karne walon ko
    "if_follow_unknown": "ask",       # follow check na ho paye: "ask" = follow karke DONE likhne ko kaho, "send" = seedha bhej do
    "max_comment_replies_per_run": 10,
    "max_dm_replies_per_run": 10,
    "max_per_day": 60,                # comments + DMs milakar roz ki limit (spam se bachne ke liye)
    "reply_delay_s": 20,
    "comment_max_age_hours": 72,
    "disclose_ai": True,              # pehle DM mein "ye AI assistant hai" likhna (sach batana, bharosa badhta hai)
}
E = dict(DEFAULT_ENGAGE)
E.update(ig_bot.CFG.get("engage", {}) if isinstance(ig_bot.CFG.get("engage", {}), dict) else {})

FIQH_RE = re.compile(r"(haram|halal|fatwa|fatwah|jaiz|najaiz|gunah|gunaah|hukm|masla|masail|makruh|wajib|farz)", re.I)
KEY_RE = re.compile(r"\b(%s|notes?|source|sauce|reference|references|kitaab|kitab|proof|saboot)\b" % re.escape(KW.lower()), re.I)
CLAIM_RE = re.compile(r"(done|kar diya|kr diya|kar liya|kr liya|follow kar|follow kr|follow ho|followed|bhejo|bhej do|send)", re.I)
NOTRECV_RE = re.compile(r"((nahi|nhi|nai|na)\s*(aaya|aya|mila|mili|ayi|aayi)|not received|didn.?t get|dm\s*(nahi|nhi)|msg\s*(nahi|nhi)|message\s*(nahi|nhi))", re.I)
LINK_RE = re.compile(r"(https?://|www\.|\.com|dm me|dm kro|follow me|follow back|f4f|promo)", re.I)
DISTRESS_RE = re.compile(r"(suicide|khudkushi|marna chahta|marna chahti|jeena nahi|zindagi khatam|self harm|apni jaan)", re.I)
FIQH_REPLY = "Main sirf aam jankari share karta hoon. Dini masle ke liye kisi bharosemand alim se poochhein \U0001F64F"
DISTRESS_REPLY = ("Aapki baat sunke fikr hui. Aap akele nahi hain. Kisi apne par bharosa karne wale insaan ya apne "
                  "shehar ki helpline se abhi baat zaroor karein. Dil se dua hai \U0001F64F")
FOLLOW_PUBLIC = f"Pehle page follow karein, phir {KW} dobara likhein, notes turant DM mein mil jayenge \U0001F64F"


def dd(x):
    return x if isinstance(x, dict) else {}


def is_keyword_msg(text):
    """Sirf chhota comment/message jisme keyword ho ('NOTES', 'notes please'). Lamba sawaal gate nahi hota."""
    return len(re.findall(r"\w+", text)) <= 5 and bool(KEY_RE.search(text))


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)


def parse_ts(s):
    try:
        return datetime.datetime.strptime(str(s)[:19], "%Y-%m-%dT%H:%M:%S")
    except Exception:
        return None


def load_state():
    st = {"replied_comments": {}, "dm_seen": [], "dm_users": {}, "daily": {}, "flagged": [], "pending": {}, "delivered": {}}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, encoding="utf-8") as f:
                loaded = json.load(f)
            if isinstance(loaded, dict):
                st.update(loaded)
        except Exception:
            pass
    for k, default in (("replied_comments", {}), ("dm_users", {}), ("pending", {}), ("delivered", {}), ("daily", {})):
        if not isinstance(st.get(k), dict):
            st[k] = default
    for k in ("dm_seen", "flagged"):
        if not isinstance(st.get(k), list):
            st[k] = []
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


def explain(r, path):
    msg = r.text[:240]
    hint = ""
    if '"code":190' in r.text or "expired" in r.text.lower():
        hint = " -> TOKEN invalid/expire. get_ig_token.py dobara chalao."
    elif '"code":10' in r.text and "window" in r.text.lower():
        hint = " -> 24 ghante ki messaging window nikal gayi."
    elif '"code":10' in r.text or '"code":200' in r.text or "permission" in r.text.lower():
        hint = " -> PERMISSION missing (instagram_manage_comments / instagram_manage_messages / pages_messaging)."
    elif '"code":100' in r.text:
        hint = " -> field/ID galat ya is token ke liye available nahi."
    print(f"API error [{path}] {r.status_code}: {msg}{hint}")


def gget(path, params=None, quiet=False):
    p = dict(params or {})
    p["access_token"] = TOK
    r = requests.get(f"{META}/{path}", params=p, timeout=60)
    if r.status_code != 200:
        if not quiet:
            explain(r, path)
        return None
    j = r.json()
    return j if isinstance(j, dict) else None


def gpost(path, **kw):
    r = requests.post(f"{META}/{path}", params={"access_token": TOK}, timeout=60, **kw)
    if r.status_code != 200:
        explain(r, path)
        return None
    j = r.json()
    return j if isinstance(j, dict) else {"ok": True}


def send_dm(recipient, text):
    """Page ID se bhejta hai, na chale toh IG ID se."""
    body = {"recipient": recipient, "messaging_type": "RESPONSE", "message": {"text": text[:900]}}
    if "comment_id" in recipient:
        body.pop("messaging_type")
    for owner in [x for x in (PAGE_ID, IG_ID) if x]:
        r = gpost(f"{owner}/messages", json=body)
        if r:
            return r
    return None


def clean_reply(text, limit=220):
    t = re.sub(r"https?://\S+", "", str(text or "")).replace("@", "").strip()
    t = re.sub(r"\s+", " ", t)
    return t[:limit].strip()


def over_daily(st):
    d = st["daily"]
    return d.get("comments", 0) + d.get("dms", 0) >= int(E["max_per_day"])


def check_follow(igsid):
    """True/False agar Meta batata hai ki user page ko follow karta hai, warna None."""
    if not igsid:
        return None
    j = gget(igsid, {"fields": "is_user_follow_business"}, quiet=True)
    if j and "is_user_follow_business" in j:
        return bool(j["is_user_follow_business"])
    return None


def notes_text(v):
    notes = str(v.get("notes") or "").strip() or str(v.get("facts") or "")[:500]
    src = str(v.get("source_note") or "").strip()
    if src and src.lower() not in notes.lower():
        notes += f"\nSource: {src}"
    txt = f"Assalamualaikum! \"{str(v.get('topic', ''))[:80]}\" ke notes:\n{notes}\n\nRoz naye videos ke liye page follow karte rahiye \U0001F64F"
    return txt[:900]


def latest_video_with_notes(data):
    for v in reversed(data.get("videos", [])):
        if isinstance(v, dict) and v.get("notes"):
            return v
    return {}


# --------------------------------------------------------------------
#  COMMENTS
# --------------------------------------------------------------------
def classify_comments(items):
    payload = [{"i": k, "reel_topic": it["topic"], "facts": it["facts"][:600], "comment": it["text"][:300]}
               for k, it in enumerate(items)]
    prompt = f"""Tum Instagram page "{ig_bot.CFG['handle']}" (Islamic jankari ke reels) ke comment-reply assistant ho.
Hinglish (Roman) mein chhote, apnepan wale, vinamr jawab likho.
Comments (JSON): {json.dumps(payload, ensure_ascii=False)}

Har comment ke liye action chuno:
- "reply": tareef, shukriya, emoji, dua, ya reel ke baare mein sawaal. Tareef par 1 chhoti line + zyada se zyada 1 emoji.
  Sawaal ka jawab SIRF diye gaye `facts` aur `reel_topic` ke andar do. Jawab facts mein na ho toh likho "Is baare mein pakka nahi, check karke batata hoon". Kabhi naya fact ya hadees mat banana.
- "ignore": spam, link, gaali/nafrat, bahas, rajneeti, kisi firqe ya mazhab ki burai, ya jisme jawab dene layak kuch nahi.
- Fatwa/masla/halal-haram ke sakht hukm wale sawaal par reply exactly yahi do: "{FIQH_REPLY}"
- Reply 220 character se chhota, koi link nahi, koi @mention nahi, bahas nahi.
Sirf JSON: {{"results":[{{"i":0,"action":"reply","reply":"..."}}]}}"""
    res = ig_bot.gemini(prompt, temperature=0.5)
    out = {}
    for r in dd(res).get("results", []):
        try:
            out[int(r["i"])] = (r.get("action", "ignore"), clean_reply(r.get("reply", "")))
        except Exception:
            continue
    return out


def fetch_comments(media_id):
    j = gget(f"{media_id}/comments", {"fields": "id,text,username,timestamp,from{id,username},replies{id,username}",
                                      "limit": 50}, quiet=True)
    if j is None:  # 'from' field available na ho toh uske bina
        j = gget(f"{media_id}/comments", {"fields": "id,text,username,timestamp,replies{id,username}", "limit": 50})
    return j


def gate_comment(st, it, video, me):
    """Keyword wale comment ka jawab. True agar jawab bheja gaya."""
    uname = it["user"].lower()
    key = f"{uname}|{it['media']}"
    if key in st["delivered"]:
        r = gpost(f"{it['cid']}/replies", data={"message": "Notes pehle hi DM mein bhej diye the. Message Requests folder bhi dekh lein \U0001F64F"})
        return bool(r)
    follows = check_follow(it.get("igsid"))
    notes = notes_text(video)
    print(f"Gate: @{it['user']} follow={follows}")
    if follows is True or (follows is None and not E["require_follow"]) or (follows is None and E["if_follow_unknown"] == "send"):
        if send_dm({"comment_id": it["cid"]}, notes):
            st["daily"]["private"] += 1
            st["delivered"][key] = time.time()
            st["pending"].pop(uname, None)
            return bool(gpost(f"{it['cid']}/replies", data={"message": "Notes DM mein bhej diye \U0001F4E9 (Message Requests bhi dekh lein)"}))
        return False
    if follows is False:
        return bool(gpost(f"{it['cid']}/replies", data={"message": FOLLOW_PUBLIC}))
    # follow check nahi ho paya: DM mein follow karke DONE likhne ko kaho
    ask = (f"Assalamualaikum! Notes follow karne walon ke liye hain. Page follow karke yahin 'DONE' likh dein, "
           f"main turant notes bhej dunga \U0001F64F")
    if send_dm({"comment_id": it["cid"]}, ask):
        st["daily"]["private"] += 1
        st["pending"][uname] = {"media": it["media"], "t": str(now())}
        return bool(gpost(f"{it['cid']}/replies", data={"message": "DM check karein \U0001F4E9 (Message Requests mein bhi dekhein)"}))
    return False


def handle_comments(st, data, me):
    media = gget(f"{IG_ID}/media", {"fields": "id,caption,timestamp,permalink", "limit": 8})
    if not media:
        return
    by_media = {ig_bot.posted_ids(v).get("instagram"): v for v in data.get("videos", []) if isinstance(v, dict)}
    cutoff = now() - datetime.timedelta(hours=int(E["comment_max_age_hours"]))
    items = []
    for m in media.get("data", []):
        if not isinstance(m, dict) or "id" not in m:
            continue
        cj = fetch_comments(m["id"])
        if not cj:
            continue
        vid = by_media.get(m["id"]) or {}
        for c in cj.get("data", []):
            if not isinstance(c, dict) or "id" not in c:
                continue
            text = str(c.get("text") or "").strip()
            if not text or c["id"] in st["replied_comments"] or c.get("username") == me:
                continue
            reps = dd(c.get("replies")).get("data", [])
            if any(dd(rp).get("username") == me for rp in reps if isinstance(reps, list)):
                st["replied_comments"][c["id"]] = time.time()
                continue
            ts = parse_ts(c.get("timestamp"))
            if ts and ts < cutoff:
                continue
            items.append({"cid": c["id"], "text": text, "user": str(c.get("username") or ""), "media": m["id"],
                          "igsid": dd(c.get("from")).get("id"),
                          "topic": vid.get("topic") or str(m.get("caption") or "")[:80],
                          "facts": str(vid.get("facts") or ""), "video": vid})
    print(f"Comments: {len(items)} naye comment mile.")
    items = items[: int(E["max_comment_replies_per_run"]) * 2]
    if not items:
        return
    todo, ai_items = [], []
    for it in items:
        t = it["text"]
        if LINK_RE.search(t):
            st["replied_comments"][it["cid"]] = time.time()
        elif DISTRESS_RE.search(t):
            todo.append((it, "text", DISTRESS_REPLY))
            st["flagged"].append({"when": str(now()), "user": it["user"], "text": t[:200], "why": "distress comment"})
        elif E["gated_notes"] and (is_keyword_msg(t) or NOTRECV_RE.search(t)):
            todo.append((it, "gate", ""))
        elif FIQH_RE.search(t):
            todo.append((it, "text", FIQH_REPLY))
        else:
            ai_items.append(it)
    if ai_items:
        try:
            dec = classify_comments(ai_items)
        except Exception as e:
            print("Comment classify fail:", str(e)[:150])
            dec = None
        for k, it in enumerate(ai_items):
            if dec is None:
                continue          # Gemini fail hua: ye comment agli baar dobara try hoga
            action, reply = dec.get(k, ("ignore", ""))
            if action == "reply" and reply:
                todo.append((it, "text", reply))
            else:
                st["replied_comments"][it["cid"]] = time.time()
    sent = 0
    for it, kind, reply in todo:
        if sent >= int(E["max_comment_replies_per_run"]) or over_daily(st):
            break
        if kind == "gate":
            vid = it["video"] if it["video"].get("notes") else latest_video_with_notes(data)
            if not vid:
                print("Gate: notes wali koi video nahi mili, skip.")
                st["replied_comments"][it["cid"]] = time.time()
                continue
            ok = gate_comment(st, it, vid, me)
        else:
            ok = bool(gpost(f"{it['cid']}/replies", data={"message": reply}))
            if ok:
                print(f"Comment reply -> @{it['user']}: {reply}")
        if ok:
            st["replied_comments"][it["cid"]] = time.time()
            sent += 1
            st["daily"]["comments"] += 1
            time.sleep(float(E["reply_delay_s"]))
        else:
            print(f"Comment reply nahi gaya (@{it['user']}); agli baar dobara try hoga.")
    print(f"Comments: {sent} jawab bheje.")


# --------------------------------------------------------------------
#  DMs  (sirf unhe jawab jinhone khud message kiya, 24 ghante ke andar)
# --------------------------------------------------------------------
def dm_reply(history):
    prompt = f"""Tum {NAME} ke Instagram page "{ig_bot.CFG['handle']}" ({ig_bot.CFG['series']}) ke friendly assistant ho.
Tum apnepan bhare desi Hinglish (Roman) mein baat karte ho (jaise 'haan bhai', 'shukriya dost', 'bilkul').
Baatcheet (purani se nayi, JSON): {json.dumps(history, ensure_ascii=False)}

Kaam:
1. Baatcheet padho aur user ke mood aur tarike se seekho, taaki jawab natural rahe.
2. Aakhri message ka chhota, friendly jawab do (250 character tak, zyada se zyada 1-2 emoji).
3. Rules:
   - Agar koi seedha poochhe "tum insaan ho ya AI/bot?" toh sach batao ki tum {NAME} ke page ke AI assistant ho.
   - Is page ke topics (Islamic jankari, hadees ka matlab, itihaas, vigyan) par madad karo. Pakka jawab na pata ho toh saaf kaho.
   - Sakht dini masle (fatwa, halal-haram ka hukm) par: "Bhai main toh aam jankari share karta hoon, is masle ke liye kisi bharosemand alim se poochh lena."
   - Gaali, spam link, paise maangna: action "ignore".
   - Koi bahut dukhi/pareshan lage: dil se himmat do, kisi apne se baat karne ko kaho, action "flag".
   - Link ya phone number mat bhejo.
Sirf JSON: {{"action": "reply|ignore|flag", "reply": "..."}}"""
    res = dd(ig_bot.gemini(prompt, temperature=0.7))
    return res.get("action", "ignore"), clean_reply(res.get("reply", ""), 300)


def list_conversations():
    seen, out = set(), []
    for owner in [x for x in (IG_ID, PAGE_ID) if x]:
        j = gget(f"{owner}/conversations", {"platform": "instagram", "fields": "id,updated_time", "limit": 20}, quiet=True)
        if j is None:
            print(f"Conversations [{owner}] nahi mile (permission/endpoint).")
            continue
        for c in j.get("data", []):
            if isinstance(c, dict) and c.get("id") and c["id"] not in seen:
                seen.add(c["id"])
                out.append(c)
    return out


def gate_dm(st, data, frm, text):
    """Notes wali DM baat. Return (action, reply) ya None (agar ye gate ki baat nahi)."""
    if not E["gated_notes"]:
        return None
    uname = str(frm.get("username") or "").lower()
    pend = dd(st["pending"].get(uname))
    asked = bool(is_keyword_msg(text) or NOTRECV_RE.search(text))
    claim = bool(pend and CLAIM_RE.search(text))
    if not (asked or claim):
        return None
    media = pend.get("media")
    by_media = {ig_bot.posted_ids(v).get("instagram"): v for v in data.get("videos", []) if isinstance(v, dict)}
    video = by_media.get(media) or latest_video_with_notes(data)
    if not video:
        return None
    key = f"{uname}|{media or video.get('topic')}"
    follows = check_follow(frm.get("id"))
    print(f"Gate DM: @{uname} follow={follows} pending={bool(pend)}")
    if follows is False and E["require_follow"]:
        st["pending"][uname] = {"media": media or ig_bot.posted_ids(video).get("instagram"), "t": str(now())}
        return "reply", f"Abhi aapka follow nahi dikh raha. Pehle page follow karein, phir 'DONE' likhein, main notes bhej dunga \U0001F64F"
    if follows is None and E["require_follow"] and E["if_follow_unknown"] == "ask" and not claim and not pend:
        st["pending"][uname] = {"media": ig_bot.posted_ids(video).get("instagram"), "t": str(now())}
        return "reply", "Notes follow karne walon ke liye hain. Page follow karke yahin 'DONE' likh dein, main turant bhej dunga \U0001F64F"
    st["delivered"][key] = time.time()
    st["pending"].pop(uname, None)
    return "reply", notes_text(video)


def handle_dms(st, data, me):
    if not (PAGE_ID or IG_ID):
        print("DMs: FB_PAGE_ID / IG_USER_ID nahi, skip.")
        return
    convs = list_conversations()
    print(f"DMs: {len(convs)} conversation mili.")
    cutoff = now() - datetime.timedelta(hours=23)
    sent = 0
    for cv in convs:
        if sent >= int(E["max_dm_replies_per_run"]) or over_daily(st):
            break
        upd = parse_ts(cv.get("updated_time"))
        if upd and upd < cutoff:
            print(f"  conv {cv['id'][-6:]}: 23 ghante se purani, skip.")
            continue
        detail = gget(cv["id"], {"fields": "messages.limit(6){id,message,from,created_time}"})
        msgs = dd(dd(detail).get("messages")).get("data", [])
        msgs = [m for m in msgs if isinstance(m, dict) and m.get("id")]
        if not msgs:
            print(f"  conv {cv['id'][-6:]}: messages nahi mile.")
            continue
        last = msgs[0]
        frm = dd(last.get("from"))
        who = frm.get("username") or frm.get("id")
        text = str(last.get("message") or "").strip()
        if frm.get("id") in (IG_ID, PAGE_ID) or (me and frm.get("username") == me):
            print(f"  conv {cv['id'][-6:]}: aakhri message hamara hi hai, skip.")
            continue
        if last["id"] in st["dm_seen"]:
            print(f"  conv {cv['id'][-6:]}: @{who} ka message pehle handle ho chuka.")
            continue
        if not text:
            st["dm_seen"].append(last["id"])
            print(f"  conv {cv['id'][-6:]}: @{who} ne text nahi bheja (photo/reaction), skip.")
            continue
        igsid = frm.get("id")
        print(f"  conv {cv['id'][-6:]}: @{who}: {text[:40]!r}")
        history = [{"from": "user" if dd(m.get("from")).get("id") == igsid else "page", "text": str(m.get("message") or "")[:300]}
                   for m in reversed(msgs)]
        action, reply = None, ""
        if DISTRESS_RE.search(text):
            action, reply = "flag", DISTRESS_REPLY
        elif LINK_RE.search(text):
            action, reply = "ignore", ""
        else:
            g = gate_dm(st, data, frm, text)
            if g:
                action, reply = g
            elif FIQH_RE.search(text):
                action, reply = "reply", FIQH_REPLY
            else:
                try:
                    action, reply = dm_reply(history)
                except Exception as e:
                    print("  DM reply generate fail (agli baar dobara try hoga):", str(e)[:150])
                    continue
        if action == "flag":
            st["flagged"].append({"when": str(now()), "user": str(who), "text": text[:200], "why": "sensitive DM"})
        if action in ("reply", "flag") and reply:
            if E["disclose_ai"] and igsid not in st["dm_users"]:
                reply = f"(Ye {NAME} ka AI assistant hai.) " + reply
            if send_dm({"id": igsid}, reply):
                sent += 1
                st["dm_seen"].append(last["id"])
                st["daily"]["dms"] += 1
                st["dm_users"][igsid] = {"first": dd(st["dm_users"].get(igsid)).get("first", str(now())), "last": str(now())}
                print(f"  DM reply -> @{who}: {reply[:80]}")
                time.sleep(float(E["reply_delay_s"]))
            else:
                print(f"  DM bheja nahi ja saka @{who} (upar API error dekho); agli baar dobara try hoga.")
        else:
            st["dm_seen"].append(last["id"])
    print(f"DMs: {sent} jawab bheje.")


def main():
    if not (TOK and IG_ID):
        print("IG_ACCESS_TOKEN / IG_USER_ID secret nahi mile. Engage skip.")
        return
    st = load_state()
    try:
        data = ig_bot.load_data()
    except Exception:
        data = {"videos": []}
    me = ""
    info = gget(IG_ID, {"fields": "username"})
    if info:
        me = str(info.get("username", ""))
        print(f"Account: @{me}")
    else:
        print("Instagram account ki info nahi mili (token/permission check karo).")
    if E["comments"]:
        try:
            handle_comments(st, data, me)
        except Exception as e:
            print("Comments step fail:", repr(e)[:200])
    if E["dms"]:
        try:
            handle_dms(st, data, me)
        except Exception as e:
            print("DM step fail:", repr(e)[:200])
    save_state(st)
    if st["flagged"]:
        print("REVIEW KE LIYE FLAGGED (aakhri 3):", st["flagged"][-3:])
    print("Aaj ka count:", st["daily"])


if __name__ == "__main__":
    main()

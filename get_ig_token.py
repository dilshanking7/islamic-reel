"""
Instagram auto-post ke liye IG_USER_ID aur IG_ACCESS_TOKEN nikalne wala helper.
Ye apne PC par chalana hai (GitHub par upload NAHI karna).

Chalane se pehle:  pip install requests
Chalane ka tarika:  python get_ig_token.py
"""
import getpass
import json
import requests

V = "v25.0"
G = f"https://graph.facebook.com/{V}"

app_id = input("1) Meta App ID: ").strip()
app_secret = getpass.getpass("2) Meta App Secret (type karoge toh screen par nahi dikhega): ").strip()
short = getpass.getpass("3) Graph API Explorer wala User Access Token (paste karo): ").strip()

r = requests.get(f"{G}/oauth/access_token", params={
    "grant_type": "fb_exchange_token", "client_id": app_id,
    "client_secret": app_secret, "fb_exchange_token": short}, timeout=60)
if r.status_code != 200:
    raise SystemExit("Long-lived token nahi bana. Error: " + r.text[:400])
long_user = r.json()["access_token"]

r = requests.get(f"{G}/me/accounts", params={
    "access_token": long_user, "fields": "id,name,access_token,instagram_business_account{id,username}"}, timeout=60)
if r.status_code != 200:
    raise SystemExit("Pages ki list nahi mili. Error: " + r.text[:400])
pages = r.json().get("data", [])
found = [p for p in pages if p.get("instagram_business_account")]
if not found:
    raise SystemExit("Koi Facebook Page nahi mila jisse Instagram Professional account jura ho. "
                     "Pehle Instagram ko apne Facebook Page se connect karo.")

print("\nMile hue accounts:")
for i, p in enumerate(found, 1):
    ig = p["instagram_business_account"]
    print(f"  {i}. Page: {p['name']}  |  Instagram: @{ig.get('username')}  |  IG id: {ig['id']}")
pick = 1
if len(found) > 1:
    pick = int(input("Kaunsa use karna hai? (number): ").strip())
p = found[pick - 1]
ig_id, page_token = p["instagram_business_account"]["id"], p["access_token"]

d = requests.get(f"{G}/debug_token", params={"input_token": page_token, "access_token": f"{app_id}|{app_secret}"},
                 timeout=60).json().get("data", {})
exp = d.get("expires_at")
print("\nToken expiry:", "kabhi expire nahi hota (0)" if exp in (0, None) else exp)

with open("ig_secrets.txt", "w", encoding="utf-8") as f:
    f.write(f"IG_USER_ID={ig_id}\nIG_ACCESS_TOKEN={page_token}\n")
print("\nHo gaya! 'ig_secrets.txt' file mein ye do cheezein save hain:")
print("  IG_USER_ID      ->", ig_id)
print("  IG_ACCESS_TOKEN ->", page_token[:12] + "..." + "(poora token file mein hai)")
print("\nInhe GitHub repo ke Settings > Secrets mein daalo, phir ig_secrets.txt delete kar do.")
print("Ye file aur token kisi ko mat bhejna, mujhe bhi nahi.")

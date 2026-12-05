"""Turns a long-lived user token (file USER_TOKEN) into the never-expiring Page token of the Page linked to the given
Instagram account and writes it into config.yaml for the given profile. Runs in Actions. Prints no token values."""
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

profile, ig_id = sys.argv[1], sys.argv[2]
user = open("USER_TOKEN").read().strip()


def api(path, tok, **p):
    p["access_token"] = tok
    try:
        with urllib.request.urlopen(f"https://graph.facebook.com/v27.0/{path}?" + urllib.parse.urlencode(p), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return {"error": json.loads(e.read().decode("utf-8", "ignore")).get("error", {}).get("message")}


d = api("debug_token", user, input_token=user).get("data", {})
print("user token:", {k: d.get(k) for k in ("type", "is_valid", "expires_at", "data_access_expires_at")})
pages = api("me/accounts", user, fields="name,access_token,instagram_business_account", limit=100)
if "error" in pages:
    sys.exit(f"me/accounts: {pages['error']}")
page = next((p for p in pages.get("data", []) if (p.get("instagram_business_account") or {}).get("id") == ig_id), None)
print("pages:", [p.get("name") for p in pages.get("data", [])])
if not page:
    sys.exit("no Page linked to that Instagram account")
tok = page["access_token"]
d = api("debug_token", tok, input_token=tok).get("data", {})
print("page token:", page["name"], {k: d.get(k) for k in ("type", "is_valid", "expires_at", "data_access_expires_at")})
print("ig check:", api(ig_id, tok, fields="username,followers_count,media_count"))
if not d.get("is_valid"):
    sys.exit("page token is not valid")
cfg = open("config.yaml", encoding="utf-8").read()
m = re.search(rf"(\n  {re.escape(profile)}:\n(?:    .*\n)*?    instagram_token: )\"[^\"]*\"", cfg)
if not m:
    sys.exit("profile block not found")
cfg = cfg[:m.start()] + m.group(1) + f'"{tok}"' + cfg[m.end():]
open("config.yaml", "w", encoding="utf-8").write(cfg)
print("config.yaml updated for", profile)

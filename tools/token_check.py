"""What is wrong with the Instagram token (runs in Actions). Prints no token values."""
import json, os, urllib.error, urllib.parse, urllib.request
import yaml
TOK = os.environ.get("IG_TOKEN") or yaml.safe_load(open("config.yaml", encoding="utf-8"))["instagram_token"]
def call(path, **p):
    p["access_token"] = TOK
    try:
        with urllib.request.urlopen(f"https://graph.facebook.com/v27.0/{path}?" + urllib.parse.urlencode(p), timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode("utf-8", "ignore"))
d = call("debug_token", input_token=TOK).get("data", {})
print("debug:", {k: d.get(k) for k in ("type", "is_valid", "expires_at", "data_access_expires_at", "error", "scopes")})
print("me:", call("me", fields="id,name"))
print("ig:", call("YOUR_IG_USER_ID", fields="username,followers_count,media_count"))
print("bd bino.reels:", json.dumps(call("YOUR_IG_USER_ID", fields="business_discovery.username(bino.reels){followers_count,media_count}"), ensure_ascii=False)[:600])

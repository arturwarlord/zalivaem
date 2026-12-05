"""Does the source meme / our published Reel have sound? (runs in Actions)"""
import json, os, subprocess, sys, urllib.parse, urllib.request
import yaml
TOK = os.environ.get("IG_TOKEN") or yaml.safe_load(open("config.yaml", encoding="utf-8"))["instagram_token"]
IG = "YOUR_IG_USER_ID"
def api(path, **p):
    p["access_token"] = TOK
    with urllib.request.urlopen(f"https://graph.facebook.com/v27.0/{path}?" + urllib.parse.urlencode(p), timeout=60) as r:
        return json.load(r)
def check(name, url):
    p = f"ig_out/{name}.mp4"
    with urllib.request.urlopen(url, timeout=120) as r:
        open(p, "wb").write(r.read())
    s = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,codec_name:format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout
    v = subprocess.run(["ffmpeg", "-i", p, "-af", "volumedetect", "-vn", "-f", "null", "-"], capture_output=True, text=True).stderr
    vol = [l.split("] ")[-1] for l in v.splitlines() if "_volume" in l]
    print(name, "|", s.replace("\n", " "), "|", vol)
os.makedirs("ig_out", exist_ok=True)
own = api("17921508765540891", fields="media_url,permalink")
check("our_reel", own["media_url"])
src_id = sys.argv[1] if len(sys.argv) > 1 else "18143969662719128"
after = None
for _ in range(5):
    page = f".after({after})" if after else ""
    d = api(IG, fields=f"business_discovery.username(kloperisos){{media.limit(50){page}{{id,media_url,view_count}}}}")["business_discovery"]["media"]
    hit = [m for m in d["data"] if m["id"] == src_id]
    if hit:
        print("source views", hit[0].get("view_count"))
        check("source", hit[0]["media_url"])
        break
    after = d.get("paging", {}).get("cursors", {}).get("after")
    if not after:
        print("source not found"); break
# how many of the top kloperisos videos come without sound?
d = api(IG, fields="business_discovery.username(kloperisos){media.limit(12){id,media_url,view_count}}")["business_discovery"]["media"]["data"]
for i, m in enumerate(d[:12]):
    if m.get("media_url"):
        try:
            check(f"k{i}_{m['view_count']}", m["media_url"])
        except Exception as e:
            print("k", i, e)

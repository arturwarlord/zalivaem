"""Probe (runs in Actions with IG_TOKEN): reads round-video meme accounts through the Instagram Graph API
(business_discovery), downloads the top videos and saves frames, so the circle cut-out can be tuned."""
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path("ig_out")
OUT.mkdir(exist_ok=True)
import yaml
TOK = os.environ.get("IG_TOKEN") or yaml.safe_load(open("config.yaml", encoding="utf-8")).get("instagram_token")
IG = "YOUR_IG_USER_ID"
users = sys.argv[1:] or ["kloperisos", "dragonvkruge", "yavkruge", "gamumu39"]


def api(path, **params):
    params["access_token"] = TOK
    with urllib.request.urlopen(f"https://graph.facebook.com/v27.0/{path}?" + urllib.parse.urlencode(params), timeout=60) as r:
        return json.load(r)


rep = {}
dbg = api("debug_token", input_token=TOK)["data"]
rep["_token"] = {k: dbg.get(k) for k in ("type", "is_valid", "expires_at", "data_access_expires_at", "profile_id", "scopes")}
for u in users:
    f = (f"business_discovery.username({u}){{followers_count,media_count,"
         "media.limit(40){id,media_type,media_product_type,like_count,comments_count,view_count,media_url,permalink,timestamp,caption}}")
    try:
        d = api(IG, fields=f)["business_discovery"]
    except urllib.error.HTTPError as e:
        rep[u] = f"ERR {e.code} {e.read().decode('utf-8', 'ignore')[:300]}"
        continue
    except Exception as e:
        rep[u] = f"ERR {e}"
        continue
    vids = [m for m in d.get("media", {}).get("data", []) if m.get("media_type") == "VIDEO"]
    vids.sort(key=lambda m: -(m.get("view_count") or 0))
    rep[u + "_views"] = sorted([m.get("view_count") or 0 for m in vids], reverse=True)
    rep[u] = {"followers": d.get("followers_count"), "videos": len(vids),
              "top": [{k: m.get(k) for k in ("id", "view_count", "like_count", "comments_count", "permalink", "timestamp")} |
                      {"caption": (m.get("caption") or "")[:120], "url": bool(m.get("media_url"))} for m in vids[:6]]}
    for i, m in enumerate([m for m in vids if m.get("media_url")][:3]):
        p = OUT / f"{u}_{i}.mp4"
        try:
            with urllib.request.urlopen(m["media_url"], timeout=120) as r:
                p.write_bytes(r.read())
        except Exception as e:
            rep[u]["top"][i]["dl"] = str(e)
            continue
        info = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                               "stream=width,height:format=duration", "-of", "json", str(p)],
                              capture_output=True, text=True).stdout
        rep[u].setdefault("files", {})[p.name] = json.loads(info)
        dur = float(json.loads(info)["format"]["duration"])
        for j, frac in enumerate((0.1, 0.5, 0.85)):
            subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{dur * frac:.2f}", "-i", str(p), "-frames:v", "1",
                            "-vf", "scale=360:-2", str(OUT / f"{u}_{i}_{j}.jpg")])
        if i > 0:
            p.unlink()
(OUT / "report.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(rep, ensure_ascii=False, indent=1)[:4000])

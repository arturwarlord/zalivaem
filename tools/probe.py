"""Checks the sources in the cloud: Telegram channel previews (videos, views) and Playerok banner folder."""
import html
import json
import re
import sys
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path("probe_out")
OUT.mkdir(exist_ok=True)
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}


def get(url, timeout=40):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def views(s):
    s = s.strip().replace(",", ".")
    m = re.match(r"([\d.]+)\s*([KM]?)", s)
    if not m:
        return 0
    v = float(m.group(1))
    return int(v * (1000 if m.group(2) == "K" else 1_000_000 if m.group(2) == "M" else 1))


channels = sys.argv[1:] or ["kruglyashiki", "community_memy", "video_smeshnye", "Fun_vidos", "memachh", "yu6_6kan",
                            "batek_official", "degrag"]
report = {}
for ch in channels:
    try:
        page = get(f"https://t.me/s/{ch}").decode("utf-8", "ignore")
    except Exception as e:
        report[ch] = f"ERROR {e}"
        continue
    posts = re.split(r'<div class="tgme_widget_message_wrap', page)[1:]
    items = []
    for p in posts:
        post = re.search(r'data-post="([^"]+)"', p)
        vid = re.search(r'<video[^>]+src="([^"]+)"', p)
        dur = re.search(r'tgme_widget_message_video_duration[^>]*>([^<]+)<', p)
        v = re.search(r'tgme_widget_message_views">([^<]+)<', p)
        txt = re.search(r'tgme_widget_message_text[^>]*>(.*?)</div>', p, re.S)
        items.append({"post": post.group(1) if post else None, "video": html.unescape(vid.group(1)) if vid else None,
                      "dur": dur.group(1) if dur else None, "views": views(v.group(1)) if v else 0,
                      "text": re.sub(r"<[^>]+>", " ", html.unescape(txt.group(1)))[:80] if txt else "",
                      "round": "tgme_widget_message_roundvideo" in p})
    vids = [i for i in items if i["video"]]
    report[ch] = {"posts": len(items), "videos": len(vids), "rounds": sum(i["round"] for i in items),
                  "sample": vids[:4]}
    if vids and not any(OUT.glob("sample_*.mp4")):
        best = max(vids, key=lambda i: i["views"])
        try:
            (OUT / f"sample_{ch}.mp4").write_bytes(get(best["video"], 120))
            report[ch]["downloaded"] = best["post"]
        except Exception as e:
            report[ch]["download_error"] = str(e)

# Playerok banners on Yandex Disk (public folder)
PK = "https://disk.yandex.ru/d/D_g2CsSWXOLs0g"
API = "https://cloud-api.yandex.net/v1/disk/public/resources"


def walk(path="/", depth=0, acc=None):
    acc = [] if acc is None else acc
    q = urllib.parse.urlencode({"public_key": PK, "path": path, "limit": 200})
    data = json.loads(get(f"{API}?{q}"))
    for it in data.get("_embedded", {}).get("items", []):
        acc.append({"path": it["path"], "type": it["type"], "size": it.get("size"), "file": it.get("file")})
        if it["type"] == "dir" and depth < 3:
            walk(it["path"], depth + 1, acc)
    return acc


try:
    files = [] if "--no-disk" in sys.argv or len(sys.argv) > 1 else walk()
    report["playerok_disk"] = [{k: v for k, v in f.items() if k != "file"} for f in files]
    bdir = OUT / "banners"
    bdir.mkdir(exist_ok=True)
    for f in files:
        name = f["path"].lower()
        if f["type"] == "file" and f["file"] and ("inst" in name or "reels" in name or "гта" in name or "gta" in name) \
                and (f["size"] or 0) < 60_000_000:
            (bdir / f["path"].strip("/").replace("/", "__")).write_bytes(get(f["file"], 180))
except Exception as e:
    report["playerok_disk"] = f"ERROR {e}"

(OUT / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(report, ensure_ascii=False, indent=1)[:20000])

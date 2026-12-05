"""Multi-frame fingerprints for memes our channels posted in the last days (before the check existed), so that
re-uploads of them by other accounts are recognised too. Writes frames_extra.json. Runs in Actions."""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from memebot import circle, insta, sources
from memebot.common import BASE, get, load_config

days = float(sys.argv[1]) if len(sys.argv) > 1 else 4
cfg = load_config()
want = {}
for f in BASE.glob("state*.json"):
    d = json.loads(f.read_text(encoding="utf-8"))
    for p in d.get("posted", []) + ([d["ready"]] if d.get("ready") else []):
        t = p.get("time")
        if t and time.time() - time.mktime(time.strptime(t, "%Y-%m-%d %H:%M")) > days * 86400:
            continue
        if str(p.get("post", "")).startswith("ig/"):
            _, user, mid = p["post"].split("/")
            want.setdefault(user, set()).add(mid)
W = Path("bf"); W.mkdir(exist_ok=True)
out = []
for user, ids in want.items():
    try:
        vids = {v["id"]: v for v in insta.account_videos(cfg, user, 100)}
    except Exception as e:
        print(user, "не прочитался:", e); continue
    for mid in ids:
        if mid not in vids:
            print(f"ig/{user}/{mid}: нет среди последних 100"); continue
        src = W / f"{mid}.mp4"
        try:
            src.write_bytes(get(vids[mid]["media_url"], timeout=180))
        except Exception as e:
            print(f"ig/{user}/{mid}: не скачался ({e})"); continue
        cut = W / f"{mid}_cut.mp4"
        v = cut if circle.cut(src, cut) else src
        h = sources.frame_hashes(v)
        out.append({"post": f"ig/{user}/{mid}", "h": h, "a": sources.audio_print(v)})
        print(f"ig/{user}/{mid}: {len(h)} кадров, звук {'есть' if out[-1]['a'] else 'нет'}")
Path("frames_extra.json").write_text(json.dumps(out, ensure_ascii=False), encoding="utf-8")
print("всего", len(out))
pairs = []
for i in range(len(out)):
    for j in range(i + 1, len(out)):
        pairs.append((sources.audio_distance(out[i]["a"], out[j]["a"]), out[i]["post"], out[j]["post"]))
pairs.sort()
print("самые похожие по звуку пары:")
for d, a, b in pairs[:25]:
    print(f"  {d:.3f}  {a}  {b}")
import statistics
ds = [d for d, _, _ in pairs if d < 1]
print("медиана", round(statistics.median(ds), 3), "1% самых близких до", round(ds[len(ds) // 100], 3))

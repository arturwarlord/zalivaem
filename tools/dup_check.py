"""Are these Instagram posts the same meme? Downloads them (Graph API), cuts the circle and compares
multi-frame fingerprints pairwise. Usage: python tools/dup_check.py user/id user/id …  (runs in Actions)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from memebot import circle, insta, sources
from memebot.common import get, load_config, probe

cfg = load_config()
W = Path("dup"); W.mkdir(exist_ok=True); Path("ig_out").mkdir(exist_ok=True)
items = {}
for arg in sys.argv[1:]:
    user, mid = arg.split("/")
    vids = {v["id"]: v for v in insta.account_videos(cfg, user, 100)}
    if mid not in vids:
        print(arg, "не найден среди последних 100"); continue
    src = W / f"{user}_{mid}.mp4"; src.write_bytes(get(vids[mid]["media_url"], timeout=180))
    cut = W / f"{user}_{mid}_cut.mp4"
    ok = circle.cut(src, cut)
    v = cut if ok else src
    items[arg] = (sources.frame_hashes(v, 0.25, 240), sources.frame_hashes(v), sources.fingerprint(v, min(1.0, (probe(v)[0] or 2) / 2)), probe(v)[0])
    import subprocess
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(v), "-vf", "fps=1/2,scale=160:160,tile=10x1", "-frames:v", "1",
                    str(Path("ig_out") / f"{user}_{mid}.jpg")])
    print(arg, "круг" if ok else "без круга", "длина %.1f" % (items[arg][3] or 0), "кадров", len(items[arg][1]))
keys = list(items)
for i, a in enumerate(keys):
    for b in keys[i + 1:]:
        na, oa, fa, _ = items[a]; nb, ob, fb, _ = items[b]
        hits = lambda new, old: sum(1 for y in old if any(bin(int(x, 16) ^ int(y, 16)).count("1") <= 6 for x in new))
        print(f"{a} vs {b}: новый метод {'ДУБЛЬ' if sources.same_meme(na, ob) or sources.same_meme(nb, oa) else 'разные'}"
              f" (совпало {hits(na, ob)}/{len(ob)} и {hits(nb, oa)}/{len(oa)}), старый: {'ДУБЛЬ' if sources.close(fa, fb) else 'разные'} ({bin(int(fa,16)^int(fb,16)).count('1')} бит)")

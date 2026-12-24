"""Settings, paths, state and small helpers."""
import json
import logging
import subprocess
import urllib.request
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
WORK = BASE / "work"
OUT = BASE / "out"
FONTS = BASE / "fonts"
log = logging.getLogger("meme")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"}

DEFAULTS = {
    "channels": ["community_memy", "video_smeshnye", "yu6_6kan", "kruglyashiki", "Fun_vidos", "degrag"],
    # Instagram «кружок» accounts (business/creator ones — the API sees only those)
    "ig_accounts": ["kloperisos"],
    "ig_check_banner": [],       # accounts whose videos are skipped when the original shows a Playerok banner
    "min_views": 50000,          # take only memes that already took off
    "min_seconds": 5,
    "max_seconds": 75,
    # Playerok banners (public Yandex Disk folder from the Playerok UGC rules)
    "banner_disk": "https://disk.yandex.ru/d/D_g2CsSWXOLs0g",
    "banner_paths": {"default": "/MP4/Instagram/instagram1.mp4", "2026-11": "/MP4/GTA VI/gta1.mp4"},
    "gemini_api_key": "",
    "gemini_model": "gemini-flash-lite-latest",  # ~3 s per check instead of ~2 min
    "telegram_token": "",
    "telegram_chat": "",
    "instagram_token": "",
    "instagram_user_id": "",
    "posts_per_run": 1,
    "caption_on_video": False,   # white plate with a caption on the video (off: the text goes only to the post)
    "circle_background": "backgrounds/banner.jpg",  # this repository's own static background image for circle reposts
}


class Config(dict):
    def __getattr__(self, k):
        return self.get(k)


def load_config(profile=None):
    """Main channel (Momo) settings; with profile — the same settings with that extra channel's overrides."""
    import yaml
    data = dict(DEFAULTS)
    p = BASE / "config.yaml"
    if p.exists():
        data.update(yaml.safe_load(p.read_text(encoding="utf-8")) or {})
    if profile:
        over = (data.get("profiles") or {}).get(profile) or {}
        main_token = data.get("instagram_token")
        data.update(over)
        data["profile"] = profile
        if data.get("instagram_token") == main_token and data.get("platform") != "youtube":
            data["instagram_token"] = ""  # an extra Instagram channel never borrows the main channel's key
        # (a YouTube channel only reads the meme sources through Momo's key, it never posts to Instagram)
    return Config(data)


class State:
    def __init__(self, name="state.json"):
        self.path = BASE / name
        self.data = json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}
        self.data.setdefault("used", [])      # telegram posts already taken ("channel/123")
        self.data.setdefault("hashes", [])    # picture fingerprints, so the same meme from another channel is skipped
        self.data.setdefault("rejected", [])  # posts the AI filter rejected
        self.data.setdefault("posted", [])    # what went to Instagram

    def save(self):
        self.path.write_text(json.dumps(self.data, ensure_ascii=False, indent=1), encoding="utf-8")


def get(url, timeout=60, data=None, headers=None):
    req = urllib.request.Request(url, data=data, headers={**UA, **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def probe(path):
    """(duration, width, height, has_audio)."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    v = next((s for s in d.get("streams", []) if s.get("codec_type") == "video"), {})
    a = any(s.get("codec_type") == "audio" for s in d.get("streams", []))
    return float(d.get("format", {}).get("duration") or 0), int(v.get("width") or 0), int(v.get("height") or 0), a


def loudness(path):
    """Mean volume in dB (-91 = silence)."""
    import re
    r = subprocess.run(["ffmpeg", "-v", "info", "-i", str(path), "-af", "volumedetect", "-vn", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    m = re.search(r"mean_volume:\s*(-?[\d.]+) dB", r)
    return float(m.group(1)) if m else -91.0


def tg(cfg, text):
    """Message to the owner's Telegram; never breaks the bot."""
    if not (cfg.telegram_token and cfg.telegram_chat):
        return
    import urllib.parse
    try:
        body = urllib.parse.urlencode({"chat_id": cfg.telegram_chat, "text": text[:4000],
                                       "disable_web_page_preview": "true"}).encode()
        get(f"https://api.telegram.org/bot{cfg.telegram_token}/sendMessage", data=body, timeout=20)
    except Exception as e:
        log.warning("Telegram: %s", e)

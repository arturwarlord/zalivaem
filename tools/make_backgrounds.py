"""Generates Minecraft-style landscape backgrounds (Cloudflare Workers AI, FLUX) for the meme circle."""
import base64
import io
import json
import sys
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import yaml
from PIL import Image

cfg = yaml.safe_load(open("config.yaml", encoding="utf-8"))
OUT = Path("bg_out")
OUT.mkdir(exist_ok=True)
STYLE = ("Minecraft-style voxel art, blocky cubes, vertical 9:16 phone wallpaper, highly detailed, vibrant colors, "
         "cinematic lighting, depth, no text, no letters, no logo, no people, no characters")
SCENES = [
    "cozy blocky village at sunset, warm lanterns, red poppy flowers in the foreground, pine trees, dramatic clouds",
    "blocky lake at night under a starry sky with a big moon, glowing purple flowers, fireflies, cabin with lit windows",
    "snowy blocky mountain village at night, snowfall, warm windows, spruce trees, lanterns",
    "blocky cherry blossom forest with pink leaves falling, small wooden bridge over a stream, soft morning light",
    "blocky waterfall cliff in a lush jungle, sunbeams, colorful flowers, river below",
    "blocky desert with a sandstone temple at golden hour, cactus, long shadows",
    "blocky autumn forest road with orange leaves, lanterns, misty evening",
    "blocky floating sky islands with waterfalls above the clouds, sunrise",
    "blocky beach at sunset with palm trees, turquoise water, small boat, pink sky",
    "blocky castle on a hill at night with torches, starry sky, meadow with blue flowers",
    "blocky farm with wheat fields and a windmill at sunset, sheep far away, golden light",
    "blocky underwater coral reef with glowing jellyfish and light rays, deep blue",
    "blocky rainy city street at night with neon-colored lamps and puddles reflections",
    "blocky mushroom forest with giant red mushrooms, glowing particles, twilight",
    "blocky parkour course of floating blocks over a sea of clouds, bright day, colorful blocks",
    "blocky lava cave with glowing ores, crystals, dramatic orange light",
]


def multipart(fields):
    b = uuid.uuid4().hex
    out = b""
    for k, v in fields.items():
        out += f"--{b}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode()
    return out + f"--{b}--\r\n".encode(), f"multipart/form-data; boundary={b}"


def gen(prompt, seed, size=(864, 1536)):
    model = "@cf/black-forest-labs/flux-2-klein-4b"
    url = f"https://api.cloudflare.com/client/v4/accounts/{cfg['cloudflare_account_id']}/ai/run/{model}"
    data, ct = multipart({"prompt": prompt, "width": size[0], "height": size[1], "seed": seed})
    req = urllib.request.Request(url, data=data, headers={"Authorization": f"Bearer {cfg['cloudflare_api_token']}",
                                                         "Content-Type": ct})
    with urllib.request.urlopen(req, timeout=180) as r:
        ctype, raw = r.headers.get("content-type", ""), r.read()
    if ctype.startswith("image"):
        return Image.open(io.BytesIO(raw))
    d = json.loads(raw)
    return Image.open(io.BytesIO(base64.b64decode(d["result"]["image"])))


if "--brand" in sys.argv:
    # one character for the whole page: avatar + the same cover on every Reel
    CAT = ("a cute small blocky voxel cat named Momo with big shiny eyes and a tiny red scarf, Minecraft-style, "
           "adorable, cartoon proportions")
    jobs = [("cover_a", f"{CAT} sitting on a grassy cliff at sunset looking at a glowing blocky village below, "
                        f"lanterns, flowers, dramatic clouds. {STYLE.replace(', no characters', '')}", (864, 1536)),
            ("cover_b", f"{CAT} on a floating blocky island above the clouds at night under a starry sky with a big "
                        f"moon, glowing purple flowers. {STYLE.replace(', no characters', '')}", (864, 1536)),
            ("cover_c", f"{CAT} walking on a blocky road through a cherry blossom forest, pink petals, warm light. "
                        f"{STYLE.replace(', no characters', '')}", (864, 1536)),
            ("avatar_a", f"close-up portrait of {CAT}, funny surprised face, bright simple background, centered, "
                         f"profile picture, Minecraft-style voxel art, no text", (768, 768)),
            ("avatar_b", f"close-up portrait of {CAT} wearing tiny sunglasses, smug funny face, bright simple "
                         f"background, centered, profile picture, Minecraft-style voxel art, no text", (768, 768))]
    for i, (name, prompt, size) in enumerate(jobs):
        try:
            img = gen(prompt, 2000 + i, size).convert("RGB")
            img = img.resize((1080, 1920) if size[1] > size[0] else (1080, 1080), Image.LANCZOS)
            img.save(OUT / f"{name}.jpg", quality=92)
            print("ok", name)
        except Exception as e:
            print("ERR", name, e)
    sys.exit(0)

if "--drako" in sys.argv:
    # third channel: Drakosha the blocky baby dragon — its own avatar, cover and fantasy backgrounds
    DR = ("a cute small blocky voxel baby dragon named Drakosha, bright green scales with a light yellow belly, tiny "
          "wings, big shiny eyes, small round horns, Minecraft-style, adorable, cartoon proportions")
    ST = STYLE.replace(", no characters", "")
    jobs = [("drako_cover_a", f"{DR} sitting on a pile of gold coins in a glowing blocky cave, warm torch light, "
                              f"sparkles. {ST}", (864, 1536)),
            ("drako_cover_b", f"{DR} flying over blocky mountains and a castle at sunset, pink and orange sky, "
                              f"clouds. {ST}", (864, 1536)),
            ("drako_avatar_a", f"close-up portrait of {DR}, happy laughing face with a tiny puff of smoke, bright simple "
                               f"orange background, centered, profile picture, Minecraft-style voxel art, no text", (768, 768)),
            ("drako_avatar_b", f"close-up portrait of {DR} wearing tiny sunglasses, cheeky funny face, bright simple "
                               f"purple background, centered, profile picture, Minecraft-style voxel art, no text",
             (768, 768))]
    fantasy = ["blocky medieval castle on a hill at sunset with banners, warm sky",
               "blocky volcano landscape with glowing lava rivers at night, dark red sky",
               "blocky dragon cave full of gold coins and treasure chests, torch light",
               "blocky floating islands with waterfalls in the sky, bright day",
               "blocky enchanted forest with glowing mushrooms and fireflies at night",
               "blocky mountain peaks above the clouds at sunrise, golden light",
               "blocky crystal cave with purple and blue glowing gems",
               "blocky fantasy village with lanterns and a market at dusk",
               "blocky snowy mountains with an ice castle under northern lights",
               "blocky stone bridge over a deep canyon with a river, epic view"]
    jobs += [(f"drako_bg_{i:02d}", f"{scene}. {STYLE}", (864, 1536)) for i, scene in enumerate(fantasy)]
    for i, (name, prompt, size) in enumerate(jobs):
        try:
            img = gen(prompt, 5000 + i, size).convert("RGB")
            img = img.resize((1080, 1920) if size[1] > size[0] else (1080, 1080), Image.LANCZOS)
            img.save(OUT / f"{name}.jpg", quality=92)
            print("ok", name)
        except Exception as e:
            print("ERR", name, e)
    sys.exit(0)

if "--delfi" in sys.argv:
    # second channel: Delfi the blocky dolphin — its own avatar, cover and sea-themed backgrounds
    DOL = ("a cute small blocky voxel dolphin named Delfi, light blue with a white belly, big shiny eyes, a tiny "
           "yellow cap, Minecraft-style, adorable, cartoon proportions")
    ST = STYLE.replace(", no characters", "")
    jobs = [("delfi_cover_a", f"{DOL} jumping out of turquoise blocky sea at sunset near a tropical island with palm "
                              f"trees, sparkling water, pink and orange sky. {ST}", (864, 1536)),
            ("delfi_cover_b", f"{DOL} swimming in a glowing blocky lagoon at night under a starry sky with a big moon, "
                              f"bioluminescent water. {ST}", (864, 1536)),
            ("delfi_avatar_a", f"close-up portrait of {DOL}, happy laughing face, bright simple sky-blue background, "
                               f"centered, profile picture, Minecraft-style voxel art, no text", (768, 768)),
            ("delfi_avatar_b", f"close-up portrait of {DOL} wearing tiny sunglasses, cheeky funny face, bright simple "
                               f"turquoise background, centered, profile picture, Minecraft-style voxel art, no text",
             (768, 768))]
    sea = ["blocky tropical beach at sunset with palm trees and turquoise water, small wooden pier",
           "blocky underwater coral reef with colorful fish and light rays, deep blue",
           "blocky lighthouse on a cliff above the sea at golden hour, seagulls far away",
           "blocky tropical island lagoon from above, crystal clear water, white sand",
           "blocky harbor village at night with lanterns reflecting in calm water, starry sky",
           "blocky ocean with big waves and a rainbow after rain, bright day",
           "blocky underwater kelp forest with sunbeams and bubbles",
           "blocky sea cave with glowing crystals and calm green water",
           "blocky beach bar with lights and hammocks at dusk, purple sky",
           "blocky icebergs in a blue polar sea under northern lights"]
    jobs += [(f"delfi_bg_{i:02d}", f"{scene}. {STYLE}", (864, 1536)) for i, scene in enumerate(sea)]
    for i, (name, prompt, size) in enumerate(jobs):
        try:
            img = gen(prompt, 3000 + i, size).convert("RGB")
            img = img.resize((1080, 1920) if size[1] > size[0] else (1080, 1080), Image.LANCZOS)
            img.save(OUT / f"{name}.jpg", quality=92)
            print("ok", name)
        except Exception as e:
            print("ERR", name, e)
    sys.exit(0)

n = int(sys.argv[1]) if len(sys.argv) > 1 else len(SCENES)
for i, scene in enumerate(SCENES[:n]):
    try:
        img = gen(f"{scene}. {STYLE}", 1000 + i).convert("RGB").resize((1080, 1920), Image.LANCZOS)
        img.save(OUT / f"bg_{i:02d}.jpg", quality=90)
        print("ok", i, scene[:50])
    except urllib.error.HTTPError as e:
        print("ERR", i, e.code, e.read()[:200])
    except Exception as e:
        print("ERR", i, e)

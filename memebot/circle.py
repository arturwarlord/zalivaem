"""Round-video extraction for reposted meme clips."""
import subprocess

import numpy as np

from .common import log, probe


def _frames(src, dur, n=10, width=360):
    out = []
    for i in range(n):
        t = dur * (0.08 + 0.84 * i / max(1, n - 1))
        raw = subprocess.run(
            ["ffmpeg", "-v", "error", "-ss", f"{t:.2f}", "-i", str(src), "-frames:v", "1",
             "-vf", f"scale={width}:-2,format=gray", "-f", "rawvideo", "-"],
            capture_output=True, check=True
        ).stdout
        out.append(raw)
    return out


def find(src):
    """Return (center_x, center_y, radius) for a stable, prominent circle."""
    import cv2

    dur, w, h, _ = probe(src)
    if not (dur and w and h):
        return None
    sw = 360
    sh = int(round(h * sw / w / 2) * 2)
    found = []
    for raw in _frames(src, dur, width=sw):
        if len(raw) < sw * sh:
            continue
        frame = np.frombuffer(raw[:sw * sh], np.uint8).reshape(sh, sw)
        frame = cv2.medianBlur(frame, 5)
        circles = cv2.HoughCircles(
            frame, cv2.HOUGH_GRADIENT, dp=1.2, minDist=sw,
            param1=90, param2=40, minRadius=int(sw * 0.28), maxRadius=int(sw * 0.52)
        )
        if circles is not None:
            found.append(circles[0][0])
    if len(found) < 4:
        return None
    values = np.asarray(found)
    median = np.median(values, axis=0)
    near = values[np.all(np.abs(values - median) < [sw * 0.04] * 3, axis=1)]
    if len(near) < max(4, len(found) * 0.6):
        return None
    cx, cy, radius = np.median(near, axis=0) * (w / sw)
    return float(cx), float(cy), float(radius)


def cut(src, out, inset=0.97):
    """Extract the detected circle as a square crop, retaining its original motion and audio."""
    circle = find(src)
    if not circle:
        return False
    cx, cy, radius = circle
    _, width, height, _ = probe(src)
    radius *= inset
    side = int(min(2 * radius, width, height)) // 2 * 2
    x = int(min(max(0, cx - side / 2), width - side))
    y = int(min(max(0, cy - side / 2), height - side))
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(src), "-vf", f"crop={side}:{side}:{x}:{y}",
         "-c:v", "libx264", "-preset", "veryfast", "-crf", "16", "-c:a", "copy", str(out)],
        check=True
    )
    log.info("  круг найден: центр %.0f,%.0f, радиус %.0f", cx, cy, radius)
    return True


def render_repost(src, out, background, work, cfg=None):
    """Composite the source circle over a configurable branded 9:16 background."""
    from pathlib import Path
    from PIL import Image, ImageDraw, ImageFilter

    duration, _, _, has_audio = probe(src)
    if not duration:
        raise ValueError("У исходного ролика не удалось определить длительность")
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)

    width = int(getattr(cfg, "circle_canvas_width", 1080) or 1080)
    height = int(getattr(cfg, "circle_canvas_height", 1920) or 1920)
    diameter = int(getattr(cfg, "circle_diameter", 920) or 920)
    center_x = int(getattr(cfg, "circle_center_x", width // 2) or width // 2)
    center_y = int(getattr(cfg, "circle_center_y", height // 2) or height // 2)
    diameter = max(200, min(diameter, width, height))
    center_x = max(diameter // 2, min(width - diameter // 2, center_x))
    center_y = max(diameter // 2, min(height - diameter // 2, center_y))
    background = Path(background)

    mask_path = work / "repost_circle_mask.png"
    shadow_path = work / "repost_circle_shadow.png"
    mask = Image.new("L", (diameter * 4, diameter * 4), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, diameter * 4 - 1, diameter * 4 - 1), fill=255)
    mask.resize((diameter, diameter), Image.Resampling.LANCZOS).save(mask_path)
    shadow = Image.new("RGBA", (diameter + 100, diameter + 100), (0, 0, 0, 0))
    sm = Image.new("L", shadow.size, 0)
    ImageDraw.Draw(sm).ellipse((50, 58, 50 + diameter, 58 + diameter), fill=175)
    sm = sm.filter(ImageFilter.GaussianBlur(24))
    shadow.putalpha(sm)
    shadow.save(shadow_path)

    cy = center_y - diameter // 2
    cx = center_x - diameter // 2
    args = [
        "ffmpeg", "-v", "error", "-y",
        "-loop", "1", "-framerate", "30", "-t", f"{duration + 0.2:.3f}", "-i", str(background),
        "-i", str(src), "-i", str(mask_path), "-i", str(shadow_path),
    ]
    vf = (
        f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,"
        f"crop={width}:{height},setsar=1,fps=30[bg];"
        f"[1:v]scale={diameter}:{diameter}:force_original_aspect_ratio=increase,"
        f"crop={diameter}:{diameter},setsar=1,fps=30,format=rgba[vid];"
        f"[2:v]format=gray[mask];[vid][mask]alphamerge[circle];"
        f"[bg][3:v]overlay={cx - 50}:{cy - 50}[shadow];"
        f"[shadow][circle]overlay={cx}:{cy}:shortest=1,format=yuv420p[v]"
    )
    if has_audio:
        audio = "[1:a]aresample=48000,aformat=channel_layouts=stereo,loudnorm=I=-14:TP=-1.5:LRA=11[a]"
        maps = ["-map", "[a]"]
    else:
        args += ["-f", "lavfi", "-t", f"{duration:.3f}", "-i", "anullsrc=r=48000:cl=stereo"]
        audio = "[4:a]anull[a]"
        maps = ["-map", "[a]"]
    subprocess.run(
        args + ["-filter_complex", vf + ";" + audio, "-map", "[v]", *maps, "-t", f"{duration:.3f}",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", "30",
                "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                "-movflags", "+faststart", str(out)],
        check=True
    )
    return out

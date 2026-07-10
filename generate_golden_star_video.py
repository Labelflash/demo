#!/usr/bin/env python3
"""
Replace green radar icons with sparkling golden five-pointed stars.
Lighting sequence: 1st → 2nd → 3rd → five together → five together … (28 total).
Outputs MP4 preview + reference icon assets.
"""

from __future__ import annotations

import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# Canvas
WIDTH, HEIGHT = 1280, 720
FPS = 30
OUT_DIR = Path("/workspace/output")
ASSET_DIR = Path("/workspace/assets")
ARTIFACT_DIR = Path("/opt/cursor/artifacts")

# Lighting waves: 3 singles + 5 groups of 5 = 28
LIGHT_WAVES = [1, 1, 1, 5, 5, 5, 5, 5]
assert sum(LIGHT_WAVES) == 28

# Timing (seconds)
HOLD_GREEN = 1.2
PER_SINGLE = 0.55
PER_GROUP = 0.85
HOLD_FINAL = 2.2
SPARKLE_TAIL = 0.45


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def star_points(cx: float, cy: float, outer_r: float, inner_r: float, rotation: float = -math.pi / 2):
    pts = []
    for i in range(10):
        angle = rotation + i * math.pi / 5
        r = outer_r if i % 2 == 0 else inner_r
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return pts


def draw_green_radar(size: int = 96) -> Image.Image:
    """Green radar / signal blip icon (source style)."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx = cy = size / 2
    # Soft glow
    for i, alpha in enumerate([18, 30, 48]):
        r = size * 0.48 - i * size * 0.06
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(46, 220, 120, alpha))
    # Outer ring
    r = size * 0.38
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(40, 210, 110, 220), width=max(2, size // 28))
    # Mid ring
    r2 = size * 0.24
    draw.ellipse([cx - r2, cy - r2, cx + r2, cy + r2], outline=(80, 240, 150, 180), width=max(2, size // 36))
    # Sweep wedge
    wedge = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    wdraw = ImageDraw.Draw(wedge)
    wdraw.pieslice([cx - r, cy - r, cx + r, cy + r], start=-40, end=25, fill=(60, 255, 140, 55))
    img = Image.alpha_composite(img, wedge)
    # Center core
    cr = size * 0.09
    draw = ImageDraw.Draw(img)
    draw.ellipse([cx - cr, cy - cr, cx + cr, cy + cr], fill=(180, 255, 210, 255))
    draw.ellipse([cx - cr * 0.45, cy - cr * 0.45, cx + cr * 0.45, cy + cr * 0.45], fill=(30, 160, 90, 255))
    # Crosshair ticks
    tick = size * 0.06
    for ang in (0, 90, 180, 270):
        rad = math.radians(ang)
        x0 = cx + (r - tick) * math.cos(rad)
        y0 = cy + (r - tick) * math.sin(rad)
        x1 = cx + r * math.cos(rad)
        y1 = cy + r * math.sin(rad)
        draw.line([(x0, y0), (x1, y1)], fill=(120, 255, 180, 200), width=max(2, size // 40))
    return img


def draw_golden_star(size: int = 128, sparkle: float = 1.0, glow: float = 1.0) -> Image.Image:
    """Golden five-pointed star with shine / sparkle."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    cx = cy = size / 2
    outer = size * 0.38
    inner = outer * 0.40

    # Outer glow bloom
    bloom = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    bdraw = ImageDraw.Draw(bloom)
    for i in range(6):
        t = i / 5
        r = outer * (1.15 + 0.55 * (1 - t)) * (0.85 + 0.25 * glow)
        alpha = int((55 - i * 8) * glow * sparkle)
        pts = star_points(cx, cy, r, r * 0.42)
        bdraw.polygon(pts, fill=(255, 200, 60, max(0, alpha)))
    bloom = bloom.filter(ImageFilter.GaussianBlur(radius=size * 0.06))
    img = Image.alpha_composite(img, bloom)

    draw = ImageDraw.Draw(img)
    pts = star_points(cx, cy, outer, inner)

    # Deep gold body
    draw.polygon(pts, fill=(212, 140, 20, 255))
    # Bright gold overlay (slightly smaller)
    pts2 = star_points(cx, cy, outer * 0.92, inner * 0.92)
    draw.polygon(pts2, fill=(255, 200, 55, 255))

    # Facet highlight (upper-left)
    highlight = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    hdraw = ImageDraw.Draw(highlight)
    hpts = [
        (cx, cy - outer * 0.85),
        (cx - outer * 0.18, cy - outer * 0.05),
        (cx, cy + outer * 0.08),
        (cx + outer * 0.12, cy - outer * 0.15),
    ]
    hdraw.polygon(hpts, fill=(255, 250, 200, int(160 * sparkle)))
    highlight = highlight.filter(ImageFilter.GaussianBlur(radius=size * 0.02))
    img = Image.alpha_composite(img, highlight)

    # Edge rim
    draw = ImageDraw.Draw(img)
    draw.polygon(pts, outline=(255, 230, 140, 220))

    # Center gem
    gr = size * 0.07
    draw.ellipse([cx - gr, cy - gr, cx + gr, cy + gr], fill=(255, 245, 180, 255))
    draw.ellipse(
        [cx - gr * 0.4, cy - gr * 0.55, cx + gr * 0.15, cy - gr * 0.05],
        fill=(255, 255, 255, int(200 * sparkle)),
    )

    # Sparkle rays
    if sparkle > 0.05:
        ray = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        rdraw = ImageDraw.Draw(ray)
        ray_len = outer * (0.55 + 0.45 * sparkle)
        for ang_deg in (20, 110, 200, 290):
            ang = math.radians(ang_deg + sparkle * 25)
            x1 = cx + math.cos(ang) * outer * 0.15
            y1 = cy + math.sin(ang) * outer * 0.15
            x2 = cx + math.cos(ang) * ray_len
            y2 = cy + math.sin(ang) * ray_len
            w = max(1, int(size * 0.018 * sparkle))
            rdraw.line([(x1, y1), (x2, y2)], fill=(255, 255, 220, int(180 * sparkle)), width=w)
        # Cross sparkle
        for ang_deg in (45, 135):
            ang = math.radians(ang_deg)
            L = outer * 0.95 * sparkle
            rdraw.line(
                [cx - L * math.cos(ang), cy - L * math.sin(ang), cx + L * math.cos(ang), cy + L * math.sin(ang)],
                fill=(255, 255, 255, int(140 * sparkle)),
                width=max(1, int(size * 0.012)),
            )
        ray = ray.filter(ImageFilter.GaussianBlur(radius=1.2))
        img = Image.alpha_composite(img, ray)

    return img


def layout_28_positions(cx: float, cy: float) -> list[tuple[float, float, float]]:
    """Radar-like concentric layout: 1 + 5 + 8 + 14 = 28. Returns (x, y, scale)."""
    positions: list[tuple[float, float, float]] = []
    positions.append((cx, cy, 1.15))

    def ring(n: int, radius: float, scale: float, phase: float = 0.0):
        for i in range(n):
            ang = phase + i * (2 * math.pi / n) - math.pi / 2
            positions.append((cx + radius * math.cos(ang), cy + radius * math.sin(ang), scale))

    ring(5, 95, 1.0, 0.0)
    ring(8, 175, 0.92, math.pi / 8)
    ring(14, 265, 0.82, 0.0)
    assert len(positions) == 28
    return positions


def make_background() -> Image.Image:
    """Atmospheric radar-map background."""
    ys, xs = np.mgrid[0:HEIGHT, 0:WIDTH]
    dx = (xs - WIDTH / 2) / WIDTH
    dy = (ys - HEIGHT / 2) / HEIGHT
    d = np.sqrt(dx * dx + dy * dy)
    falloff = np.clip(1.0 - d, 0, 1)
    base = (10 + 18 * falloff ** 2).astype(np.float32)
    noise = (((xs // 3) * 73856093) ^ ((ys // 3) * 19349663)) % 7 - 3
    r = np.clip(base + noise, 0, 255).astype(np.uint8)
    g = np.clip(base + 8 * falloff + noise, 0, 255).astype(np.uint8)
    b = np.clip(base + 16 * falloff + noise + 4, 0, 255).astype(np.uint8)
    arr = np.stack([r, g, b], axis=-1)
    img = Image.fromarray(arr, mode="RGB").convert("RGBA")

    draw = ImageDraw.Draw(img, "RGBA")
    cx, cy = WIDTH / 2, HEIGHT / 2 - 10
    # Concentric radar rings
    for r, a in [(90, 40), (170, 35), (255, 30), (340, 22)]:
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(40, 120, 100, a), width=2)
    # Cross lines
    draw.line([(cx - 360, cy), (cx + 360, cy)], fill=(40, 110, 95, 35), width=1)
    draw.line([(cx, cy - 320), (cx, cy + 320)], fill=(40, 110, 95, 35), width=1)
    # Diagonal
    for ang in (45, 135):
        rad = math.radians(ang)
        draw.line(
            [
                cx - 340 * math.cos(rad),
                cy - 340 * math.sin(rad),
                cx + 340 * math.cos(rad),
                cy + 340 * math.sin(rad),
            ],
            fill=(35, 100, 90, 25),
            width=1,
        )

    # Title
    font = None
    for fp in (
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ):
        try:
            font = ImageFont.truetype(fp, 36)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()

    title = "金色五角星点亮特效 · 28"
    bbox = draw.textbbox((0, 0), title, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(((WIDTH - tw) / 2, 28), title, font=font, fill=(220, 200, 140, 230))

    subtitle = "绿雷达 → 金色五角星  陆续点亮"
    sfont = font
    for fp in (
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    ):
        try:
            sfont = ImageFont.truetype(fp, 20)
            break
        except OSError:
            pass
    bbox = draw.textbbox((0, 0), subtitle, font=sfont)
    tw = bbox[2] - bbox[0]
    draw.text(((WIDTH - tw) / 2, 72), subtitle, font=sfont, fill=(120, 180, 160, 180))

    return img.convert("RGBA")


def paste_centered(base: Image.Image, overlay: Image.Image, x: float, y: float, scale: float = 1.0, opacity: float = 1.0):
    if scale != 1.0:
        w = max(1, int(overlay.width * scale))
        h = max(1, int(overlay.height * scale))
        overlay = overlay.resize((w, h), Image.Resampling.LANCZOS)
    if opacity < 0.999:
        overlay = overlay.copy()
        a = overlay.split()[3]
        a = a.point(lambda p: int(p * opacity))
        overlay.putalpha(a)
    px = int(x - overlay.width / 2)
    py = int(y - overlay.height / 2)
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    layer.paste(overlay, (px, py), overlay)
    return Image.alpha_composite(base, layer)


def compute_light_times() -> list[float]:
    """Absolute time when each star starts lighting."""
    times = []
    t = HOLD_GREEN
    idx = 0
    for wave_size in LIGHT_WAVES:
        for _ in range(wave_size):
            times.append(t)
            idx += 1
        if wave_size == 1:
            t += PER_SINGLE
        else:
            t += PER_GROUP
    return times


def total_duration(light_times: list[float]) -> float:
    return max(light_times) + SPARKLE_TAIL + HOLD_FINAL


def star_state(t: float, light_t: float) -> tuple[float, float, float]:
    """
    Returns (gold_amount, sparkle, scale_boost).
    gold_amount 0=green radar, 1=full gold star.
    """
    if t < light_t:
        return 0.0, 0.0, 0.0
    age = t - light_t
    appear = ease_out_back(min(1.0, age / 0.35))
    gold = ease_out_cubic(min(1.0, age / 0.28))
    # Sparkle peak then settle to shimmer
    if age < 0.4:
        sparkle = ease_out_cubic(age / 0.15) * (1.0 - age / 0.5)
        sparkle = max(sparkle, 0.35)
    else:
        sparkle = 0.35 + 0.25 * (0.5 + 0.5 * math.sin(age * 8 + light_t * 3))
    scale_boost = 0.25 * (1 - min(1.0, age / 0.4)) * appear
    return gold, sparkle, scale_boost


def build_star_cache(levels: int = 12) -> list[Image.Image]:
    cache = []
    for i in range(levels):
        sparkle = 0.25 + 0.75 * (i / (levels - 1))
        glow = 0.7 + 0.5 * (i / (levels - 1))
        cache.append(draw_golden_star(96, sparkle=sparkle, glow=glow))
    return cache


def pick_star(cache: list[Image.Image], sparkle: float) -> Image.Image:
    idx = int(max(0.0, min(0.999, sparkle)) * (len(cache) - 1))
    return cache[idx]


def render_frame(
    t: float,
    bg: Image.Image,
    positions: list[tuple[float, float, float]],
    light_times: list[float],
    green_icon: Image.Image,
    star_cache: list[Image.Image],
    rng: random.Random,
) -> Image.Image:
    frame = bg.copy()
    # Soft rotating sweep
    sweep = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(sweep)
    cx, cy = WIDTH / 2, HEIGHT / 2 - 10
    ang = (t * 40) % 360
    sdraw.pieslice([cx - 340, cy - 340, cx + 340, cy + 340], start=ang, end=ang + 28, fill=(50, 180, 130, 18))
    frame = Image.alpha_composite(frame, sweep)

    particle = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    pdraw = ImageDraw.Draw(particle)

    for i, ((x, y, base_scale), lt) in enumerate(zip(positions, light_times)):
        gold, sparkle, scale_boost = star_state(t, lt)
        scale = base_scale * (0.85 + scale_boost)

        if gold < 0.02:
            pulse = 0.92 + 0.08 * math.sin(t * 3.5 + i * 0.7)
            frame = paste_centered(frame, green_icon, x, y, scale=scale * 0.72 * pulse, opacity=0.95)
        elif gold < 0.98:
            pulse = 0.92 + 0.08 * math.sin(t * 3.5 + i * 0.7)
            frame = paste_centered(frame, green_icon, x, y, scale=scale * 0.72 * pulse, opacity=1.0 - gold)
            star = pick_star(star_cache, sparkle)
            frame = paste_centered(frame, star, x, y, scale=scale * (0.7 + 0.35 * gold), opacity=gold)
        else:
            star = pick_star(star_cache, sparkle)
            frame = paste_centered(frame, star, x, y, scale=scale * 1.05, opacity=1.0)
            age = t - lt
            if age < 0.7:
                for _ in range(3):
                    ang = rng.random() * 2 * math.pi
                    dist = 18 + rng.random() * 40 * (1 - age / 0.7)
                    px = x + math.cos(ang) * dist
                    py = y + math.sin(ang) * dist
                    pr = 1.5 + rng.random() * 2.5
                    alpha = int(200 * (1 - age / 0.7))
                    pdraw.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(255, 240, 160, alpha))

    frame = Image.alpha_composite(frame, particle)

    lit = sum(1 for lt in light_times if t >= lt)
    draw = ImageDraw.Draw(frame)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 22)
    except OSError:
        font = ImageFont.load_default()
    label = f"{lit} / 28"
    bbox = draw.textbbox((0, 0), label, font=font)
    tw = bbox[2] - bbox[0]
    draw.rounded_rectangle(
        [WIDTH / 2 - tw / 2 - 16, HEIGHT - 58, WIDTH / 2 + tw / 2 + 16, HEIGHT - 22],
        radius=14,
        fill=(0, 0, 0, 120),
    )
    draw.text(((WIDTH - tw) / 2, HEIGHT - 52), label, font=font, fill=(255, 220, 120, 240))

    return frame


def save_reference_assets():
    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    green = draw_green_radar(256)
    green.save(ASSET_DIR / "green_radar_icon.png")
    gold = draw_golden_star(256, sparkle=1.0, glow=1.0)
    gold.save(ASSET_DIR / "golden_star_icon.png")
    # Side-by-side comparison sheet
    sheet = Image.new("RGBA", (640, 360), (12, 22, 32, 255))
    sheet.paste(green.resize((200, 200), Image.Resampling.LANCZOS), (70, 80), green.resize((200, 200)))
    sheet.paste(gold.resize((200, 200), Image.Resampling.LANCZOS), (370, 80), gold.resize((200, 200)))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/wqy/wqy-microhei.ttc", 24)
    except OSError:
        font = ImageFont.load_default()
    d.text((90, 40), "绿色雷达", font=font, fill=(120, 230, 160, 255))
    d.text((390, 40), "金色五角星", font=font, fill=(255, 210, 80, 255))
    sheet.convert("RGB").save(ASSET_DIR / "icon_comparison.png")
    print(f"Saved assets to {ASSET_DIR}")


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    save_reference_assets()

    bg = make_background()
    positions = layout_28_positions(WIDTH / 2, HEIGHT / 2 - 10)
    light_times = compute_light_times()
    duration = total_duration(light_times)
    n_frames = int(duration * FPS) + 1
    green_icon = draw_green_radar(96)
    star_cache = build_star_cache(12)

    frames_dir = OUT_DIR / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    print(f"Rendering {n_frames} frames ({duration:.2f}s @ {FPS}fps)...")
    print(f"Light waves: {LIGHT_WAVES} (sum={sum(LIGHT_WAVES)})")
    preview_indices = {0, n_frames // 5, n_frames // 2, (n_frames * 3) // 4, n_frames - 1}

    for fi in range(n_frames):
        t = fi / FPS
        rng = random.Random(fi * 9973 + 13)
        frame = render_frame(t, bg, positions, light_times, green_icon, star_cache, rng)
        rgb = frame.convert("RGB")
        rgb.save(frames_dir / f"frame_{fi:05d}.png")
        if fi in preview_indices:
            rgb.save(OUT_DIR / f"preview_{fi:05d}.png")
            rgb.save(ARTIFACT_DIR / f"golden_stars_preview_{fi:05d}.png")
        if fi % 30 == 0:
            print(f"  frame {fi}/{n_frames}")

    mp4_path = OUT_DIR / "golden_stars_28_preview.mp4"
    artifact_mp4 = ARTIFACT_DIR / "golden_stars_28_preview.mp4"
    # Encode with ffmpeg
    import subprocess

    cmd = [
        "ffmpeg", "-y",
        "-framerate", str(FPS),
        "-i", str(frames_dir / "frame_%05d.png"),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        "-crf", "18",
        "-movflags", "+faststart",
        str(mp4_path),
    ]
    print("Encoding MP4...")
    subprocess.run(cmd, check=True, capture_output=True)
    import shutil
    shutil.copy2(mp4_path, artifact_mp4)

    # Also make a lighter gif preview for quick viewing
    gif_path = OUT_DIR / "golden_stars_28_preview.gif"
    artifact_gif = ARTIFACT_DIR / "golden_stars_28_preview.gif"
    # Sample every 2nd frame for gif
    gif_frames = []
    for fi in range(0, n_frames, 2):
        im = Image.open(frames_dir / f"frame_{fi:05d}.png")
        im = im.resize((854, 480), Image.Resampling.LANCZOS)
        gif_frames.append(im.convert("P", palette=Image.ADAPTIVE, colors=128))
    gif_frames[0].save(
        gif_path,
        save_all=True,
        append_images=gif_frames[1:],
        duration=int(1000 / (FPS / 2)),
        loop=0,
        optimize=True,
    )
    shutil.copy2(gif_path, artifact_gif)

    print(f"Done.")
    print(f"  MP4: {mp4_path} ({mp4_path.stat().st_size / 1e6:.2f} MB)")
    print(f"  GIF: {gif_path} ({gif_path.stat().st_size / 1e6:.2f} MB)")
    print(f"  Artifacts: {artifact_mp4}")


if __name__ == "__main__":
    main()

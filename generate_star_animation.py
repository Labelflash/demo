#!/usr/bin/env python3
"""Generate golden star radar animation with sparkle effects."""

from __future__ import annotations

import math
import random
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent
ASSETS = ROOT / "assets"
OUTPUT = ROOT / "output"
OUTPUT.mkdir(exist_ok=True)
ASSETS.mkdir(exist_ok=True)

WIDTH, HEIGHT = 1080, 1920
CENTER = (WIDTH // 2, HEIGHT // 2 - 40)
STAR_COUNT = 28
FPS = 30

# Lighting sequence: 1st, 2nd, 3rd, then five groups of five.
LIGHTING_STEPS: list[list[int]] = [
    [0],
    [1],
    [2],
    list(range(3, 8)),
    list(range(8, 13)),
    list(range(13, 18)),
    list(range(18, 23)),
    list(range(23, 28)),
]


def star_positions(count: int = STAR_COUNT) -> list[tuple[float, float]]:
    """Place stars on concentric radar rings."""
    positions: list[tuple[float, float]] = []
    rings = [
        (6, 220),
        (8, 300),
        (8, 380),
        (6, 460),
    ]
    idx = 0
    for ring_count, radius in rings:
        for i in range(ring_count):
            if idx >= count:
                return positions
            angle = (2 * math.pi * i / ring_count) - math.pi / 2
            x = CENTER[0] + radius * math.cos(angle)
            y = CENTER[1] + radius * math.sin(angle)
            positions.append((x, y))
            idx += 1
    return positions


def draw_radar_background(draw: ImageDraw.ImageDraw, size: tuple[int, int]) -> None:
    w, h = size
    cx, cy = CENTER

    for radius in (120, 200, 280, 360, 440, 520):
        draw.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius),
            outline=(45, 95, 75, 180),
            width=2,
        )

    for i in range(8):
        angle = (2 * math.pi * i / 8) - math.pi / 2
        x2 = cx + 540 * math.cos(angle)
        y2 = cy + 540 * math.sin(angle)
        draw.line((cx, cy, x2, y2), fill=(40, 85, 65, 140), width=2)

    labels = ["攻击", "防御", "速度", "暴击", "生命", "命中", "闪避", "韧性"]
    for i, label in enumerate(labels):
        angle = (2 * math.pi * i / 8) - math.pi / 2
        x = cx + 560 * math.cos(angle)
        y = cy + 560 * math.sin(angle)
        draw.text((x - 18, y - 12), label, fill=(170, 220, 190, 255))

    draw.text((w // 2 - 120, 90), "角色能力雷达图", fill=(220, 245, 230, 255))
    draw.text((w // 2 - 150, 150), "绿色雷达节点 · 待点亮", fill=(120, 200, 150, 255))


def draw_green_radar_icon(
    base: Image.Image,
    x: float,
    y: float,
    size: int = 44,
    alpha: int = 255,
) -> None:
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    r = size // 2

    draw.ellipse((x - r, y - r, x + r, y + r), fill=(20, 70, 45, alpha))
    draw.ellipse((x - r + 6, y - r + 6, x + r - 6, y + r - 6), fill=(55, 180, 95, alpha))
    draw.ellipse((x - 10, y - 10, x + 10, y + 10), fill=(120, 255, 170, alpha))

    # Radar sweep wedge
    bbox = (x - r + 8, y - r + 8, x + r - 8, y + r - 8)
    draw.pieslice(bbox, start=300, end=20, fill=(170, 255, 200, int(alpha * 0.8)))

    base.alpha_composite(overlay)


def create_reference_images() -> tuple[Path, Path]:
    """Create sample radar images when user uploads are unavailable."""
    img1 = Image.new("RGBA", (WIDTH, HEIGHT), (12, 24, 20, 255))
    draw1 = ImageDraw.Draw(img1)
    draw_radar_background(draw1, img1.size)

    img2 = Image.new("RGBA", (WIDTH, HEIGHT), (12, 24, 20, 255))
    draw2 = ImageDraw.Draw(img2)
    draw_radar_background(draw2, img2.size)

    positions = star_positions()
    for i, (x, y) in enumerate(positions):
        draw_green_radar_icon(img1, x, y, size=42, alpha=230)
        draw_green_radar_icon(img2, x, y, size=42, alpha=120)
        draw2.text((x - 8, y + 24), str(i + 1), fill=(255, 220, 120, 220))

    path1 = ASSETS / "radar_green_reference.png"
    path2 = ASSETS / "radar_positions_reference.png"
    img1.convert("RGB").save(path1)
    img2.convert("RGB").save(path2)
    return path1, path2


def five_point_star_points(
    cx: float,
    cy: float,
    outer_r: float,
    inner_r: float,
) -> list[tuple[float, float]]:
    points: list[tuple[float, float]] = []
    for i in range(10):
        angle = -math.pi / 2 + i * math.pi / 5
        radius = outer_r if i % 2 == 0 else inner_r
        points.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle)))
    return points


def draw_golden_star(
    layer: Image.Image,
    x: float,
    y: float,
    size: int,
    glow: float,
    sparkle_phase: float,
    lit_intensity: float,
) -> None:
    draw = ImageDraw.Draw(layer)
    outer = size * 0.5
    inner = outer * 0.42
    pts = five_point_star_points(x, y, outer, inner)

    glow_alpha = int(90 + 120 * glow * lit_intensity)
    glow_r = int(size * (1.2 + 0.5 * glow))
    draw.ellipse(
        (x - glow_r, y - glow_r, x + glow_r, y + glow_r),
        fill=(255, 210, 60, glow_alpha),
    )

    gold = (
        int(255 * lit_intensity),
        int(210 * lit_intensity + 40),
        int(40 + 30 * lit_intensity),
        255,
    )
    highlight = (
        int(255),
        int(245),
        int(170),
        int(220 * lit_intensity),
    )
    draw.polygon(pts, fill=gold)
    draw.polygon(
        [
            (x, y - outer * 0.75),
            (x + outer * 0.18, y - outer * 0.05),
            (x, y + outer * 0.2),
        ],
        fill=highlight,
    )

    sparkle_count = 6
    for i in range(sparkle_count):
        angle = sparkle_phase + i * (2 * math.pi / sparkle_count)
        dist = size * (0.75 + 0.15 * math.sin(sparkle_phase * 2 + i))
        sx = x + dist * math.cos(angle)
        sy = y + dist * math.sin(angle)
        sparkle_size = 3 + 2 * abs(math.sin(sparkle_phase * 3 + i))
        draw.ellipse(
            (
                sx - sparkle_size,
                sy - sparkle_size,
                sx + sparkle_size,
                sy + sparkle_size,
            ),
            fill=(255, 255, 220, int(180 * lit_intensity)),
        )
        if i % 2 == 0:
            draw.line(
                (sx - sparkle_size * 2, sy, sx + sparkle_size * 2, sy),
                fill=(255, 255, 255, int(150 * lit_intensity)),
                width=2,
            )
            draw.line(
                (sx, sy - sparkle_size * 2, sx, sy + sparkle_size * 2),
                fill=(255, 255, 255, int(150 * lit_intensity)),
                width=2,
            )


def render_frame(
    background: Image.Image,
    positions: list[tuple[float, float]],
    lit_mask: list[bool],
    lit_progress: list[float],
    frame_idx: int,
    global_phase: float,
) -> Image.Image:
    frame = background.copy().convert("RGBA")
    stars = Image.new("RGBA", frame.size, (0, 0, 0, 0))

    for i, ((x, y), lit, progress) in enumerate(zip(positions, lit_mask, lit_progress)):
        if not lit and progress <= 0:
            continue
        intensity = max(0.0, min(1.0, progress))
        pulse = 0.65 + 0.35 * math.sin(global_phase * 4 + i * 0.4)
        glow = pulse if lit else 0.2
        phase = global_phase * 2 + i * 0.7
        size = 52 if lit else int(52 * intensity)
        draw_golden_star(stars, x, y, size, glow=glow, sparkle_phase=phase, lit_intensity=intensity)

    stars = stars.filter(ImageFilter.GaussianBlur(radius=0.6))
    frame.alpha_composite(stars)

    # Dim unlit green icons
    dim = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    for i, ((x, y), lit) in enumerate(zip(positions, lit_mask)):
        if not lit:
            draw_green_radar_icon(dim, x, y, size=38, alpha=90)
    frame.alpha_composite(dim)

    # HUD text
    hud = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(hud)
    lit_count = sum(1 for v in lit_mask if v)
    draw.text(
        (WIDTH // 2 - 130, HEIGHT - 180),
        f"已点亮: {lit_count} / {STAR_COUNT}",
        fill=(255, 230, 120, 255),
    )
    frame.alpha_composite(hud)
    return frame


def build_animation_frames() -> list[np.ndarray]:
    bg_path, _ = create_reference_images()
    background = Image.open(bg_path).convert("RGBA")
    positions = star_positions()

    lit_mask = [False] * STAR_COUNT
    lit_progress = [0.0] * STAR_COUNT

    frames: list[np.ndarray] = []
    step_hold_frames = int(0.55 * FPS)
    pop_frames = int(0.35 * FPS)
    final_hold = int(1.2 * FPS)

    global_frame = 0
    for step_idx, step in enumerate(LIGHTING_STEPS):
        for f in range(step_hold_frames):
            for star_idx in step:
                if f < pop_frames:
                    lit_progress[star_idx] = min(1.0, lit_progress[star_idx] + 1.0 / pop_frames)
                else:
                    lit_progress[star_idx] = 1.0
                    lit_mask[star_idx] = True

            frame = render_frame(
                background,
                positions,
                lit_mask,
                lit_progress,
                global_frame,
                global_phase=global_frame / FPS,
            )
            frames.append(np.array(frame.convert("RGB")))
            global_frame += 1

    for f in range(final_hold):
        frame = render_frame(
            background,
            positions,
            lit_mask,
            lit_progress,
            global_frame,
            global_phase=global_frame / FPS,
        )
        frames.append(np.array(frame.convert("RGB")))
        global_frame += 1

    return frames


def export_video(frames: list[np.ndarray], output_path: Path) -> None:
    imageio.mimsave(
        output_path,
        frames,
        fps=FPS,
        codec="libx264",
        quality=8,
        pixelformat="yuv420p",
        macro_block_size=1,
    )


def main() -> None:
    random.seed(42)
    frames = build_animation_frames()
    video_path = OUTPUT / "golden_stars_preview.mp4"
    export_video(frames, video_path)

    preview_frame = Image.fromarray(frames[len(frames) // 2])
    preview_path = OUTPUT / "golden_stars_preview_frame.png"
    preview_frame.save(preview_path)

    print(f"Video: {video_path}")
    print(f"Preview frame: {preview_path}")
    print(f"Total frames: {len(frames)}")
    print(f"Duration: {len(frames) / FPS:.2f}s")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Generate 雷米守护 logo with transparent background."""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WIDTH, HEIGHT = 600, 720
CENTER_X = WIDTH // 2
HEX_TOP = 50
HEX_SIZE = 200

TEAL_TOP = (46, 204, 190)       # #2ECCBE
TEAL_BOTTOM = (14, 122, 126)    # #0E7A7E
TEXT_COLOR = (12, 108, 112)
WHITE = (255, 255, 255, 255)


def lerp_color(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def rounded_hex_points(cx, cy, size, corner_radius=18):
    """Vertical hexagon with slightly rounded feel via inset vertices."""
    raw = [
        (cx, cy - size),
        (cx + size * math.sqrt(3) / 2, cy - size / 2),
        (cx + size * math.sqrt(3) / 2, cy + size / 2),
        (cx, cy + size),
        (cx - size * math.sqrt(3) / 2, cy + size / 2),
        (cx - size * math.sqrt(3) / 2, cy - size / 2),
    ]
    return raw


def draw_gradient_hexagon(size, points, top_color, bottom_color):
    w, h = size
    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).polygon(points, fill=255)

    ys = [p[1] for p in points]
    y_min, y_max = min(ys), max(ys)

    result = Image.new("RGBA", size, (0, 0, 0, 0))
    mask_data = mask.load()
    result_data = result.load()

    for y in range(h):
        if y < y_min or y > y_max:
            continue
        t = (y - y_min) / max(y_max - y_min, 1)
        color = lerp_color(top_color, bottom_color, t) + (255,)
        for x in range(w):
            if mask_data[x, y]:
                result_data[x, y] = color

    return result


def draw_icon(draw, cx, cy, s=1.0):
    """White shield/person + signal icon."""
    # Signal arcs (top center-right)
    arc_center_y = cy - 72 * s
    for i, extra in enumerate([0, 16 * s, 32 * s]):
        r = 20 * s + extra
        bbox = [cx - 8 * s - r, arc_center_y - r, cx - 8 * s + r, arc_center_y + r]
        draw.arc(bbox, start=215, end=325, fill=WHITE, width=max(3, int(5.5 * s)))

    # Dot left of signal
    dot_x, dot_y = cx - 52 * s, cy - 78 * s
    dot_r = 6 * s
    draw.ellipse([dot_x - dot_r, dot_y - dot_r, dot_x + dot_r, dot_y + dot_r], fill=WHITE)

    # Head circle
    head_cy = cy - 18 * s
    head_r = 24 * s
    draw.ellipse(
        [cx - head_r, head_cy - head_r, cx + head_r, head_cy + head_r],
        fill=WHITE,
    )

    # Base platform
    base_y = cy + 58 * s
    draw.rounded_rectangle(
        [cx - 58 * s, base_y - 5 * s, cx + 58 * s, base_y + 5 * s],
        radius=int(4 * s),
        fill=WHITE,
    )

    # Main slanted arm (right, thicker)
    draw.rounded_rectangle(
        [
            cx - 2 * s,
            head_cy + head_r - 6 * s,
            cx + 22 * s,
            head_cy + head_r + 18 * s,
        ],
        radius=int(4 * s),
        fill=WHITE,
    )
    draw.polygon(
        [
            (cx + 10 * s, head_cy + head_r + 8 * s),
            (cx + 48 * s, base_y - 8 * s),
            (cx + 36 * s, base_y - 8 * s),
            (cx - 2 * s, head_cy + head_r + 2 * s),
        ],
        fill=WHITE,
    )

    # Shorter left arm
    draw.polygon(
        [
            (cx - 34 * s, head_cy + head_r + 10 * s),
            (cx - 12 * s, head_cy + head_r + 10 * s),
            (cx + 4 * s, base_y - 8 * s),
            (cx - 18 * s, base_y - 8 * s),
        ],
        fill=WHITE,
    )


def main():
    hex_cy = HEX_TOP + int(HEX_SIZE * 1.05)
    points = rounded_hex_points(CENTER_X, hex_cy, HEX_SIZE)

    img = draw_gradient_hexagon((WIDTH, HEIGHT), points, TEAL_TOP, TEAL_BOTTOM)

    # Soft inner highlight
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    highlight_cy = hex_cy - HEX_SIZE * 0.35
    odraw.ellipse(
        [
            CENTER_X - HEX_SIZE * 0.55,
            highlight_cy - HEX_SIZE * 0.25,
            CENTER_X + HEX_SIZE * 0.55,
            highlight_cy + HEX_SIZE * 0.25,
        ],
        fill=(255, 255, 255, 28),
    )
    img = Image.alpha_composite(img, overlay)

    draw = ImageDraw.Draw(img)
    draw_icon(draw, CENTER_X, hex_cy, s=1.1)

    font_paths = [
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/droid/DroidSansFallbackFull.ttf",
    ]
    font = None
    for fp in font_paths:
        try:
            font = ImageFont.truetype(fp, 80)
            break
        except OSError:
            continue
    if font is None:
        font = ImageFont.load_default()

    text = "雷米守护"
    bbox = draw.textbbox((0, 0), text, font=font)
    text_w = bbox[2] - bbox[0]
    text_x = CENTER_X - text_w // 2
    text_y = hex_cy + HEX_SIZE + 42

    for dx, dy in [(0, 0), (1, 0), (2, 0), (0, 1), (1, 1), (2, 1)]:
        draw.text((text_x + dx, text_y + dy), text, font=font, fill=TEXT_COLOR + (255,))

    out_path = Path("/workspace/leimi-shouhu-logo-transparent.png")
    img.save(out_path, "PNG", optimize=True)
    print(f"Saved: {out_path}")

    # Verify transparency
    alpha = img.split()[3]
    transparent_pixels = sum(1 for p in alpha.getdata() if p == 0)
    print(f"Size: {img.size}, transparent pixels: {transparent_pixels}")


if __name__ == "__main__":
    main()

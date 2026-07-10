#!/usr/bin/env python3
"""Replace radar markers with sparkling golden stars and export an MP4 preview.

Usage:
  python3 generate_star_video.py
  python3 generate_star_video.py --base cityscape_base.png
  python3 generate_star_video.py --base img1.jpg --detect-green
"""

from __future__ import annotations

import argparse
import math
import os
import subprocess
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent
DEFAULT_BASE = ROOT / "cityscape_base.png"
OUT_MP4 = ROOT / "golden_stars_preview.mp4"
ARTIFACT_DIR = Path("/opt/cursor/artifacts/assets")
ARTIFACT_MP4 = ARTIFACT_DIR / "golden_stars_preview.mp4"
DEBUG_OVERLAY = ROOT / "star_positions_debug.png"
PREVIEW_FRAME = ARTIFACT_DIR / "golden_stars_final_frame.png"

# Fallback layout (normalized) when green markers cannot be auto-detected.
STAR_POSITIONS_NORM = [
    (0.18, 0.42),
    (0.32, 0.28),
    (0.58, 0.48),
    (0.10, 0.55),
    (0.14, 0.38),
    (0.22, 0.50),
    (0.26, 0.35),
    (0.16, 0.62),
    (0.38, 0.22),
    (0.45, 0.18),
    (0.52, 0.24),
    (0.42, 0.34),
    (0.48, 0.40),
    (0.68, 0.36),
    (0.74, 0.30),
    (0.78, 0.42),
    (0.72, 0.48),
    (0.82, 0.34),
    (0.70, 0.58),
    (0.62, 0.62),
    (0.76, 0.55),
    (0.84, 0.50),
    (0.66, 0.44),
    (0.28, 0.68),
    (0.40, 0.72),
    (0.52, 0.66),
    (0.36, 0.58),
    (0.48, 0.78),
]

REVEAL_GROUPS = [
    [0],
    [1],
    [2],
    [3, 4, 5, 6, 7],
    [8, 9, 10, 11, 12],
    [13, 14, 15, 16, 17],
    [18, 19, 20, 21, 22],
    [23, 24, 25, 26, 27],
]

FPS = 24
STAR_BASE_R = 16


def ease_out_back(t: float) -> float:
    t = max(0.0, min(1.0, t))
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def star_polygon(cx: float, cy: float, r_outer: float, r_inner: float, rotation: float = -math.pi / 2):
    pts = []
    for i in range(10):
        ang = rotation + i * math.pi / 5
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return np.array(pts, dtype=np.int32)


def detect_green_markers(img: np.ndarray, expect: int = 28) -> list[tuple[int, int]]:
    """Detect small saturated green circular markers (radar icons)."""
    hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
    # Neon / UI green (exclude large tree canopies via size filter)
    mask = cv2.inRange(hsv, np.array([40, 90, 90]), np.array([90, 255, 255]))
    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cands: list[tuple[int, int, float]] = []
    for c in contours:
        area = cv2.contourArea(c)
        if not (15 < area < 1200):
            continue
        x, y, w, h = cv2.boundingRect(c)
        if max(w, h) > 70:
            continue
        aspect = w / max(h, 1)
        if not (0.45 < aspect < 2.2):
            continue
        m = cv2.moments(c)
        if m["m00"] == 0:
            continue
        cx, cy = int(m["m10"] / m["m00"]), int(m["m01"] / m["m00"])
        cands.append((cx, cy, area))

    # Deduplicate nearby detections
    cands.sort(key=lambda t: t[2], reverse=True)
    kept: list[tuple[int, int]] = []
    for cx, cy, _ in cands:
        if any((cx - kx) ** 2 + (cy - ky) ** 2 < 18**2 for kx, ky in kept):
            continue
        kept.append((cx, cy))
        if len(kept) >= expect:
            break

    # Stable order: top-to-bottom, then left-to-right-ish reading order,
    # but prioritize a pleasant reveal path by sorting y then x.
    kept.sort(key=lambda p: (p[1] // 80, p[0]))
    return kept


def make_star_sprite(size: int = 96) -> np.ndarray:
    sprite = np.zeros((size, size, 4), dtype=np.uint8)
    c = size // 2
    yy, xx = np.mgrid[0:size, 0:size]
    dist = np.sqrt((xx - c) ** 2 + (yy - c) ** 2)

    glow = np.clip(1.0 - dist / (size * 0.48), 0, 1) ** 1.8
    sprite[:, :, 0] = (glow * 40).astype(np.uint8)
    sprite[:, :, 1] = (glow * 170).astype(np.uint8)
    sprite[:, :, 2] = (glow * 255).astype(np.uint8)
    sprite[:, :, 3] = (glow * 140).astype(np.uint8)

    r_outer = size * 0.28
    r_inner = r_outer * 0.42
    pts = star_polygon(c, c, r_outer, r_inner)
    body = np.zeros((size, size), dtype=np.uint8)
    cv2.fillPoly(body, [pts], 255, lineType=cv2.LINE_AA)
    sprite[body > 0, 0] = 25
    sprite[body > 0, 1] = 175
    sprite[body > 0, 2] = 255
    sprite[body > 0, 3] = 255

    pts2 = star_polygon(c, c, r_outer * 0.62, r_inner * 0.62)
    inner = np.zeros((size, size), dtype=np.uint8)
    cv2.fillPoly(inner, [pts2], 255, lineType=cv2.LINE_AA)
    sprite[inner > 0, 0] = 120
    sprite[inner > 0, 1] = 225
    sprite[inner > 0, 2] = 255

    cv2.circle(sprite, (c, c), max(2, int(r_outer * 0.22)), (240, 250, 255, 255), -1, lineType=cv2.LINE_AA)
    cv2.polylines(sprite, [pts], True, (220, 245, 255, 255), 1, lineType=cv2.LINE_AA)

    arm = int(size * 0.42)
    for a in range(-1, 2):
        cv2.line(sprite, (c - arm, c + a), (c + arm, c + a), (255, 255, 255, 90), 1, cv2.LINE_AA)
        cv2.line(sprite, (c + a, c - arm), (c + a, c + arm), (255, 255, 255, 90), 1, cv2.LINE_AA)
    return sprite


def blit_rgba(dst: np.ndarray, sprite: np.ndarray, cx: int, cy: int, alpha_scale: float = 1.0):
    sh, sw = sprite.shape[:2]
    x0, y0 = cx - sw // 2, cy - sh // 2
    x1, y1 = x0 + sw, y0 + sh
    dh, dw = dst.shape[:2]
    sx0, sy0 = max(0, -x0), max(0, -y0)
    sx1, sy1 = sw - max(0, x1 - dw), sh - max(0, y1 - dh)
    dx0, dy0 = max(0, x0), max(0, y0)
    dx1, dy1 = min(dw, x1), min(dh, y1)
    if sx0 >= sx1 or sy0 >= sy1:
        return
    roi = dst[dy0:dy1, dx0:dx1]
    sp = sprite[sy0:sy1, sx0:sx1]
    a = (sp[:, :, 3].astype(np.float32) / 255.0) * alpha_scale
    if a.max() < 1e-3:
        return
    a3 = a[:, :, None]
    roi[:] = np.clip(roi.astype(np.float32) * (1 - a3) + sp[:, :, :3].astype(np.float32) * a3, 0, 255).astype(
        np.uint8
    )


def draw_dynamic_sparkles(frame: np.ndarray, cx: int, cy: int, r: float, t: float, alpha: float, idx: int):
    rng = np.random.default_rng(2000 + idx)
    for i in range(8):
        ang = rng.random() * math.tau + t * (1.5 + 0.25 * (i % 3))
        dist = r * (1.4 + 1.0 * rng.random()) * (0.75 + 0.25 * math.sin(t * 7 + i))
        px = int(cx + math.cos(ang) * dist)
        py = int(cy + math.sin(ang) * dist)
        tw = 0.4 + 0.6 * abs(math.sin(t * 9 + i * 1.9))
        a = alpha * tw
        if a < 0.15:
            continue
        size = 1 + int(2 * tw)
        color = (int(160 * a + 40), int(220 * a + 20), int(255 * a))
        cv2.circle(frame, (px, py), size, color, -1, lineType=cv2.LINE_AA)
        if tw > 0.8:
            arm = 2 + int(2 * tw)
            cv2.line(frame, (px - arm, py), (px + arm, py), (255, 255, 255), 1, cv2.LINE_AA)
            cv2.line(frame, (px, py - arm), (px, py + arm), (255, 255, 255), 1, cv2.LINE_AA)


def build_timeline(groups):
    events = []
    t = 0.5
    for g in groups:
        appear_dur = 0.4 if len(g) == 1 else 0.5
        hold = 0.5 if len(g) == 1 else 0.75
        events.append((t, t + appear_dur, g))
        t = t + appear_dur + hold
    t += 2.0
    return events, t


def star_progress_at(events, idx: int, time_s: float) -> float:
    for start, end, group in events:
        if idx in group:
            if time_s < start:
                return 0.0
            if time_s >= end:
                return 1.0
            return (time_s - start) / max(1e-6, end - start)
    return 0.0


def resolve_positions(base: np.ndarray, detect_green: bool) -> list[tuple[int, int]]:
    h, w = base.shape[:2]
    if detect_green:
        found = detect_green_markers(base, expect=28)
        print(f"Detected green markers: {len(found)}")
        if len(found) >= 20:
            # If not exactly 28, pad/truncate using fallback around image
            positions = found[:28]
            if len(positions) < 28:
                fallback = [(int(nx * w), int(ny * h)) for nx, ny in STAR_POSITIONS_NORM]
                for p in fallback:
                    if len(positions) >= 28:
                        break
                    if all((p[0] - x) ** 2 + (p[1] - y) ** 2 > 30**2 for x, y in positions):
                        positions.append(p)
            return positions[:28]
    return [(int(nx * w), int(ny * h)) for nx, ny in STAR_POSITIONS_NORM]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", type=Path, default=DEFAULT_BASE, help="Background aerial image")
    parser.add_argument(
        "--detect-green",
        action="store_true",
        help="Auto-detect green radar icons on the base image for star positions",
    )
    args = parser.parse_args()

    assert args.base.exists(), f"missing base image: {args.base}"
    base = cv2.imread(str(args.base), cv2.IMREAD_COLOR)
    h, w = base.shape[:2]
    # Prefer auto-detect when possible; falls back if fewer than 20 hits.
    positions = resolve_positions(base, detect_green=True)
    assert len(positions) == 28, len(positions)

    master = make_star_sprite(96)
    scale_cache: dict[int, np.ndarray] = {}

    def get_scaled(scale: float) -> np.ndarray:
        key = int(round(scale * 40))
        if key not in scale_cache:
            s = max(0.2, key / 40.0)
            nw = max(8, int(96 * s))
            scale_cache[key] = cv2.resize(master, (nw, nw), interpolation=cv2.INTER_AREA)
        return scale_cache[key]

    events, duration = build_timeline(REVEAL_GROUPS)
    n_frames = int(duration * FPS) + 1

    dbg = base.copy()
    for i, (x, y) in enumerate(positions):
        cv2.circle(dbg, (x, y), 10, (0, 255, 255), 2)
        cv2.putText(
            dbg, str(i + 1), (x + 8, y - 8), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1, cv2.LINE_AA
        )
    cv2.imwrite(str(DEBUG_OVERLAY), dbg)

    cmd = [
        "ffmpeg",
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "bgr24",
        "-s",
        f"{w}x{h}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        str(OUT_MP4),
    ]

    print(f"Rendering {n_frames} frames @ {FPS}fps, {w}x{h}, duration={duration:.2f}s")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    final_frame = None
    for fi in range(n_frames):
        t = fi / FPS
        frame = base.copy()
        for idx, (x, y) in enumerate(positions):
            p = star_progress_at(events, idx, t)
            if p <= 0:
                continue
            appear = ease_out_back(min(1.0, p / 0.85)) if p < 1 else 1.0
            alpha = ease_out_cubic(min(1.0, p))
            scale = 0.35 + 0.75 * appear
            if p >= 1:
                scale *= 1.0 + 0.05 * math.sin(t * 4.0 + idx)
            blit_rgba(frame, get_scaled(scale), x, y, alpha_scale=alpha)
            if alpha > 0.35:
                draw_dynamic_sparkles(frame, x, y, STAR_BASE_R * scale, t, alpha, idx)
        proc.stdin.write(frame.tobytes())
        final_frame = frame
        if fi % 24 == 0:
            print(f"  frame {fi}/{n_frames}")

    proc.stdin.close()
    err = proc.stderr.read() if proc.stderr is not None else b""
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(err.decode("utf-8", errors="ignore")[-2000:])

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    if final_frame is not None:
        cv2.imwrite(str(PREVIEW_FRAME), final_frame)
    os.system(f'cp "{OUT_MP4}" "{ARTIFACT_MP4}"')
    print(f"Wrote {OUT_MP4} ({OUT_MP4.stat().st_size} bytes)")
    print(f"Copied to {ARTIFACT_MP4}")


if __name__ == "__main__":
    main()

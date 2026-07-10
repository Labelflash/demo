#!/usr/bin/env python3
"""将地图上的绿色雷达图标替换为金色五角星，并按指定节奏生成点亮动画视频。"""

from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path

import cv2
import imageio.v2 as imageio
import numpy as np
from PIL import Image


def build_lighting_groups(total: int = 28) -> list[list[int]]:
    """点亮节奏：第1、2、3个依次，之后每5个一组。"""
    groups: list[list[int]] = [[0], [1], [2]]
    idx = 3
    while idx < total:
        groups.append(list(range(idx, min(idx + 5, total))))
        idx += 5
    return groups


def detect_green_markers(bgr: np.ndarray, expected: int = 28) -> list[tuple[int, int]]:
    """通过 HSV 颜色空间检测绿色圆形雷达标记。"""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)

    masks = []
    for lower, upper in (
        (np.array([35, 80, 80]), np.array([90, 255, 255])),
        (np.array([40, 50, 120]), np.array([85, 255, 255])),
        (np.array([45, 100, 100]), np.array([75, 255, 255])),
    ):
        masks.append(cv2.inRange(hsv, lower, upper))

    mask = masks[0]
    for m in masks[1:]:
        mask = cv2.bitwise_or(mask, m)

    kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)

    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    candidates: list[tuple[float, int, int, float]] = []

    for cnt in contours:
        area = cv2.contourArea(cnt)
        if area < 20:
            continue
        perimeter = cv2.arcLength(cnt, True)
        if perimeter <= 0:
            continue
        circularity = 4 * math.pi * area / (perimeter * perimeter)
        if circularity < 0.45:
            continue

        m = cv2.moments(cnt)
        if m["m00"] == 0:
            continue
        cx = int(m["m10"] / m["m00"])
        cy = int(m["m01"] / m["m00"])
        candidates.append((area, cx, cy, circularity))

    candidates.sort(key=lambda item: (-item[0], item[3]))
    points = [(x, y) for _, x, y, _ in candidates]

    if len(points) < expected:
        raise RuntimeError(f"仅检测到 {len(points)} 个绿色标记，期望 {expected} 个")

    if len(points) > expected:
        points = points[:expected]

    # 按阅读顺序排序：先上后下，同行先左后右
    points.sort(key=lambda p: (p[1] // 40, p[0]))
    return points


def load_star_rgba(path: Path, size: int) -> np.ndarray:
    """加载金色五角星并缩放到目标尺寸。"""
    img = Image.open(path).convert("RGBA")
    img = img.resize((size, size), Image.Resampling.LANCZOS)
    return np.array(img)


def remove_green_markers(frame_bgr: np.ndarray, centers: list[tuple[int, int]], radius: int) -> np.ndarray:
    """用周围像素修补绿色雷达图标区域。"""
    result = frame_bgr.copy()
    for x, y in centers:
        x0 = max(0, x - radius)
        y0 = max(0, y - radius)
        x1 = min(frame_bgr.shape[1], x + radius)
        y1 = min(frame_bgr.shape[0], y + radius)
        patch = frame_bgr[y0:y1, x0:x1].copy()
        blurred = cv2.GaussianBlur(patch, (0, 0), sigmaX=7, sigmaY=7)
        result[y0:y1, x0:x1] = blurred
    return result


def sparkle_overlay(size: int, phase: float, intensity: float) -> np.ndarray:
    """生成闪烁光晕层 (RGBA)。"""
    overlay = np.zeros((size, size, 4), dtype=np.float32)
    center = size / 2.0
    yy, xx = np.mgrid[0:size, 0:size]
    dist = np.sqrt((xx - center) ** 2 + (yy - center) ** 2)
    glow = np.clip(1.0 - dist / (size * 0.55), 0, 1)
    glow = glow ** 2.2
    alpha = glow * (0.35 + 0.25 * math.sin(phase * 2 * math.pi))

    for angle_deg in (0, 72, 144, 216, 288):
        rad = math.radians(angle_deg + phase * 120)
        sx = center + math.cos(rad) * size * 0.34
        sy = center + math.sin(rad) * size * 0.34
        spark = np.exp(-((xx - sx) ** 2 + (yy - sy) ** 2) / (size * 0.02) ** 2)
        alpha = np.maximum(alpha, spark * intensity)

    overlay[:, :, 0] = 255
    overlay[:, :, 1] = 220
    overlay[:, :, 2] = 80
    overlay[:, :, 3] = np.clip(alpha * 255, 0, 255)
    return overlay.astype(np.uint8)


def composite_star(
    canvas_bgr: np.ndarray,
    star_rgba: np.ndarray,
    center: tuple[int, int],
    scale: float,
    sparkle: np.ndarray | None,
    global_alpha: float,
) -> np.ndarray:
    """将带透明通道的五角星合成到画布上。"""
    h, w = canvas_bgr.shape[:2]
    star_h, star_w = star_rgba.shape[:2]
    draw_size = max(8, int(star_w * scale))
    if draw_size != star_w:
        star = cv2.resize(star_rgba, (draw_size, draw_size), interpolation=cv2.INTER_LINEAR)
    else:
        star = star_rgba

    if sparkle is not None:
        spark = cv2.resize(sparkle, (draw_size, draw_size), interpolation=cv2.INTER_LINEAR)
        star_alpha = star[:, :, 3:4].astype(np.float32) / 255.0
        spark_rgb = spark[:, :, :3].astype(np.float32)
        spark_a = spark[:, :, 3:4].astype(np.float32) / 255.0
        star_rgb = star[:, :, :3].astype(np.float32)
        merged_rgb = star_rgb * star_alpha + spark_rgb * spark_a * (1 - star_alpha)
        merged_alpha = np.clip(star_alpha + spark_a * (1 - star_alpha), 0, 1)
        star = np.concatenate([merged_rgb, merged_alpha * 255], axis=2).astype(np.uint8)

    cx, cy = center
    x0 = cx - draw_size // 2
    y0 = cy - draw_size // 2
    x1 = x0 + draw_size
    y1 = y0 + draw_size

    sx0 = max(0, -x0)
    sy0 = max(0, -y0)
    sx1 = draw_size - max(0, x1 - w)
    sy1 = draw_size - max(0, y1 - h)

    x0 = max(0, x0)
    y0 = max(0, y0)
    x1 = min(w, x1)
    y1 = min(h, y1)

    if x0 >= x1 or y0 >= y1:
        return canvas_bgr

    patch = star[sy0:sy1, sx0:sx1]
    roi = canvas_bgr[y0:y1, x0:x1].astype(np.float32)
    alpha = (patch[:, :, 3:4].astype(np.float32) / 255.0) * global_alpha
    rgb = patch[:, :, :3].astype(np.float32)
    blended = roi * (1 - alpha) + rgb * alpha
    canvas_bgr[y0:y1, x0:x1] = blended.astype(np.uint8)
    return canvas_bgr


def render_frame(
    base_bgr: np.ndarray,
    star_rgba: np.ndarray,
    centers: list[tuple[int, int]],
    lit_indices: set[int],
    frame_in_step: int,
    step_frames: int,
    sparkle_phase: float,
    star_size: int,
) -> np.ndarray:
    frame = base_bgr.copy()

    for idx in sorted(lit_indices):
        appear_progress = 1.0
        if idx in lit_indices and frame_in_step < step_frames:
            batch_start = min(lit_indices) if len(lit_indices) else idx
            if idx >= batch_start:
                local = max(0, frame_in_step - (idx - batch_start) * 2)
                appear_progress = min(1.0, local / max(step_frames * 0.45, 1))

        if appear_progress < 1.0:
            # 弹性弹出：略超过 1.0 再回落
            t = appear_progress
            scale = 0.2 + 1.15 * math.sin(t * math.pi * 0.9)
        else:
            scale = 1.0 + 0.06 * math.sin(sparkle_phase * 2 * math.pi + idx)

        sparkle = sparkle_overlay(star_size, sparkle_phase + idx * 0.13, intensity=0.85)
        frame = composite_star(
            frame,
            star_rgba,
            centers[idx],
            scale=scale,
            sparkle=sparkle,
            global_alpha=min(1.0, appear_progress + 0.05),
        )

    return frame


def generate_video(
    map_path: Path,
    star_path: Path,
    output_path: Path,
    fps: int = 30,
    hold_after: float = 2.0,
    step_duration: float = 0.9,
) -> dict:
    map_bgr = cv2.imread(str(map_path))
    if map_bgr is None:
        raise FileNotFoundError(f"无法读取地图图片: {map_path}")

    centers = detect_green_markers(map_bgr, expected=28)
    star_size = max(36, min(map_bgr.shape[0], map_bgr.shape[1]) // 28)
    star_rgba = load_star_rgba(star_path, star_size)
    base_bgr = remove_green_markers(map_bgr, centers, radius=star_size // 3)

    groups = build_lighting_groups(28)
    step_frames = max(1, int(step_duration * fps))
    hold_frames = int(hold_after * fps)

    frames: list[np.ndarray] = []
    lit: set[int] = set()

    for group_idx, group in enumerate(groups):
        for f in range(step_frames):
            phase = (group_idx * step_frames + f) / fps
            frame = render_frame(
                base_bgr,
                star_rgba,
                centers,
                lit | set(group),
                frame_in_step=f,
                step_frames=step_frames,
                sparkle_phase=phase,
                star_size=star_size,
            )
            frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

        lit.update(group)

    final_phase = len(groups) * step_duration
    for f in range(hold_frames):
        phase = final_phase + f / fps
        frame = render_frame(
            base_bgr,
            star_rgba,
            centers,
            lit,
            frame_in_step=step_frames,
            step_frames=step_frames,
            sparkle_phase=phase,
            star_size=star_size,
        )
        frames.append(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    imageio.mimsave(str(output_path), frames, fps=fps, codec="libx264", quality=8, macro_block_size=1)

    meta = {
        "total_stars": 28,
        "groups": groups,
        "centers": centers,
        "fps": fps,
        "frame_count": len(frames),
        "duration_sec": len(frames) / fps,
        "output": str(output_path),
    }
    return meta


def main() -> None:
    parser = argparse.ArgumentParser(description="生成金色五角星点亮动画 MP4")
    parser.add_argument("--map", type=Path, default=Path("assets/city_map.png"), help="带绿色雷达图标的地图")
    parser.add_argument("--star", type=Path, default=Path("assets/golden_star.png"), help="金色五角星素材")
    parser.add_argument("--output", type=Path, default=Path("output/star_lightup_preview.mp4"), help="输出视频路径")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--step-duration", type=float, default=0.9, help="每组点亮动画时长（秒）")
    parser.add_argument("--hold-after", type=float, default=2.5, help="全部点亮后停留时长（秒）")
    args = parser.parse_args()

    meta = generate_video(
        map_path=args.map,
        star_path=args.star,
        output_path=args.output,
        fps=args.fps,
        hold_after=args.hold_after,
        step_duration=args.step_duration,
    )

    meta_path = args.output.with_suffix(".json")
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(meta, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

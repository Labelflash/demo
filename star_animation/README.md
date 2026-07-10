# 金色五角星雷达点亮动画

将航拍图上的雷达标记替换为带闪烁特效的金色五角星，并按节奏点亮生成 MP4 预览。

## 点亮节奏（共 28 颗）

1. 第 1 个单独点亮  
2. 第 2 个单独点亮  
3. 第 3 个单独点亮  
4. 之后每组 5 个一起点亮（共 5 组）

## 生成

```bash
pip install pillow opencv-python-headless numpy
python3 star_animation/generate_star_video.py
```

输出：

- `star_animation/golden_stars_preview.mp4`
- `star_animation/star_positions_debug.png`（编号位置参考）

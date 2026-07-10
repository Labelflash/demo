# 金色五角星点亮特效

将绿色雷达图标替换为带闪烁特效的金色五角星，共 **28** 个，按序点亮。

## 点亮节奏

1 → 2 → 3（逐个）→ 五个一起 → 五个一起 → … 直至 28

波次：`[1, 1, 1, 5, 5, 5, 5, 5]`

## 预览

- 视频：`output/golden_stars_28_preview.mp4`
- GIF：`output/golden_stars_28_preview.gif`
- 图标对比：`assets/icon_comparison.png`

## 重新生成

```bash
python3 generate_golden_star_video.py
```

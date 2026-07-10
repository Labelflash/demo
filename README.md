# 金色五角星点亮动画

将地图上的绿色雷达图标替换为带闪光特效的金色五角星，并生成逐批点亮的 MP4 预览视频。

## 点亮节奏

共 28 颗五角星，按以下顺序出现：

1. 第 1 颗
2. 第 2 颗
3. 第 3 颗
4. 第 4–8 颗（5 颗一起）
5. 第 9–13 颗（5 颗一起）
6. 第 14–18 颗（5 颗一起）
7. 第 19–23 颗（5 颗一起）
8. 第 24–28 颗（5 颗一起）

## 使用方式

```bash
pip install -r requirements.txt

python generate_star_video.py \
  --map assets/city_map.png \
  --star assets/golden_star.png \
  --output output/star_lightup_preview.mp4
```

将 `--map` 替换为你自己的航拍地图（含绿色雷达圆点），将 `--star` 替换为你的金色五角星素材即可。

## 预览

生成结果见 `output/star_lightup_preview.mp4`。

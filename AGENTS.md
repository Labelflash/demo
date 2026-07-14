# demo

## Cursor Cloud specific instructions

### Repository layout (non-obvious)
- The `main` branch is essentially empty (this `README`/`AGENTS.md` only). **All actual projects live on their own `cursor/*` feature branches**, each a standalone Python media-generation script (golden-star radar animations, a transparent logo generator; branding: 雷米守护).
- Examples of product branches: `cursor/golden-star-video-6bdc` (`generate_star_video.py`, uses OpenCV + imageio), `cursor/golden-star-radar-animation-c8ef` (`generate_star_animation.py`), `cursor/transparent-logo-png-0c2e` (`generate_logo.py`, Pillow only).
- To run a branch's app **without leaving your current branch**, use a worktree, e.g. `git worktree add /tmp/wt origin/cursor/golden-star-video-6bdc` then `cd /tmp/wt`. Remove it afterward with `git worktree remove /tmp/wt --force`.

### Environment
- Python 3.12 with the core media libraries preinstalled by the update script: `numpy`, `Pillow`, `opencv-python-headless`, `imageio`, `imageio-ffmpeg`.
- `pip` installs require `--break-system-packages` (PEP 668 externally-managed env); packages land in `~/.local` for the `ubuntu` user.
- `imageio-ffmpeg` bundles its own `ffmpeg` binary, so no system ffmpeg is needed for MP4/GIF encoding.
- `opencv-python-headless` is used, so **no display/X server is required** — all rendering is offscreen.
- CJK fonts are available (`/usr/share/fonts/truetype/wqy/wqy-microhei.ttc`), which the logo generator needs to render "雷米守护".

### Running / building / testing
- There is **no build step, server, database, or long-running service** — each script reads bundled `assets/` and writes an image/video to `output/` (or, for `generate_logo.py`, a hardcoded `/workspace/...png`).
- There are **no automated tests and no lint config** in this repo. "Testing" means running a script and confirming the output file is produced.
- Typical run (from a product branch/worktree): `python3 generate_star_video.py --map assets/city_map.png --star assets/golden_star.png --output output/preview.mp4`.

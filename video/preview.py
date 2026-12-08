"""檢查版面：把一個場景的幾個時間點拼成一張圖。

用法：python video/preview.py 場景鍵 [時間1 時間2 …]
不給時間就取每句台詞講到七成的那一刻。
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image

import render
import timeline

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"


def main() -> int:
    key = sys.argv[1]
    timings, _ = timeline.build(BUILD / "voice")
    timing = next(s for s in timings if s.key == key)
    times = [float(v) for v in sys.argv[2:]] or [
        line.start + 0.7 * (line.end - line.start) for line in timing.lines]
    out_dir = BUILD / "preview"
    out_dir.mkdir(parents=True, exist_ok=True)
    frames = [Image.open(p) for p in render.preview(timings, key, times, out_dir)]
    cols = 2
    rows = -(-len(frames) // cols)
    w, h = 800, 450
    sheet = Image.new("RGB", (cols * w, rows * h), "black")
    for i, frame in enumerate(frames):
        sheet.paste(frame.resize((w, h), Image.LANCZOS), (i % cols * w, i // cols * h))
    for part in range(0, rows, 3):  # 每張最多 3 列，方便看
        crop = sheet.crop((0, part * h, cols * w, min(part + 3, rows) * h))
        crop.save(out_dir / f"sheet_{key}_{part // 3}.png")
    sys.stdout.write(f"{len(frames)} frames -> {out_dir}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

"""把場景畫成影格送進 ffmpeg；每個場景一支無聲的 mp4。"""
from __future__ import annotations

import subprocess
from pathlib import Path

from PIL import Image

from canvas import BLUE, CARD, HEIGHT_PX, INK, MUTE, RULE, WIDTH_PX, Canvas, ramp
from script import CHAPTERS, SCENES
from timeline import SceneTiming

FPS = 24
SUBTITLE_WRAP = 30
BREAKS = "，。：；？、"


class Cue:
    """場景內每一句台詞的起訖時間（秒，相對於場景開頭）。"""

    def __init__(self, timing: SceneTiming) -> None:
        self._lines = timing.lines
        self.T = timing.duration

    def s(self, i: int) -> float:
        return self._lines[i].start

    def e(self, i: int) -> float:
        return self._lines[i].end

    def current(self, t: float) -> str:
        for line in self._lines:
            if line.start - 0.1 <= t <= line.end + 0.25:
                return line.text
        return ""


def drawers() -> dict:
    import scenes_a
    import scenes_b
    import scenes_c
    import scenes_d
    return {
        "s0_title": scenes_a.s0_title, "s1_what": scenes_a.s1_what, "s2_how": scenes_a.s2_how,
        "s3_time": scenes_b.s3_time, "s4_space": scenes_c.s4_space,
        "s5_model": scenes_d.s5_model, "s6_practice": scenes_d.s6_practice,
        "s7_apps": scenes_b.s7_apps, "s8_end": scenes_b.s8_end,
    }


def wrap_subtitle(text: str) -> str:
    """太長就在最靠近中間的標點後面斷成兩行。"""
    if len(text) <= SUBTITLE_WRAP:
        return text
    middle = len(text) / 2
    cuts = [i + 1 for i, ch in enumerate(text[:-1]) if ch in BREAKS]
    cut = min(cuts, key=lambda i: abs(i - middle)) if cuts else round(middle)
    return text[:cut] + "\n" + text[cut:]


def draw_chrome(c: Canvas, scene_index: int, t: float, cue: Cue, progress: float) -> None:
    scene = SCENES[scene_index]
    if scene.chapter is not None:
        shown = ramp(t, 0.0, 0.5)
        c.text(0.6, 8.5, scene.title, size=22, bold=True, alpha=shown)
        for k, name in enumerate(CHAPTERS):
            active = k == scene.chapter
            c.chip(8.9 + k * 1.52, 8.52, name, color=BLUE if active else MUTE, filled=active,
                   size=11, w=1.42, h=0.44, alpha=shown if active else 0.55 * shown)
    text = wrap_subtitle(cue.current(t))
    if text:
        c.rect(0.8, 0.17, 14.4, 0.9, fc=CARD, ec=RULE, radius=0.12)
        c.text(8.0, 0.61, text, size=17 if "\n" in text else 20, ha="center", color=INK)
    c.rect(0, 0, 16, 0.07, fc=RULE)
    c.rect(0, 0, 16 * progress, 0.07, fc=BLUE)


def draw_frame(c: Canvas, draw, scene_index: int, t: float, timing: SceneTiming, total: float) -> bytes:
    cue = Cue(timing)
    c.begin()
    draw(c, t, cue)
    draw_chrome(c, scene_index, t, cue, (timing.start + t) / total)
    return c.frame()


def render_scene(job: tuple[int, SceneTiming, float, str]) -> str:
    """畫一個場景。參數包成 tuple 以便交給 multiprocessing。"""
    scene_index, timing, total, out_path = job
    draw = drawers()[timing.key]
    frames = round(timing.duration * FPS)
    command = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", f"{WIDTH_PX}x{HEIGHT_PX}", "-r", str(FPS), "-i", "-",
               "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", out_path]
    canvas = Canvas()
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        assert proc.stdin is not None
        for n in range(frames):
            proc.stdin.write(draw_frame(canvas, draw, scene_index, n / FPS, timing, total))
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg 編碼 {timing.key} 失敗")
    return out_path


def preview(timings: tuple[SceneTiming, ...], scene_key: str, times: list[float], out_dir: Path) -> list[Path]:
    """把某場景的幾個時間點存成 PNG，檢查版面用。"""
    total = timings[-1].start + timings[-1].duration
    index = next(i for i, s in enumerate(timings) if s.key == scene_key)
    draw = drawers()[scene_key]
    canvas = Canvas()
    paths = []
    for t in times:
        rgb = draw_frame(canvas, draw, index, t, timings[index], total)
        path = out_dir / f"{scene_key}_{t:06.1f}.png"
        Image.frombytes("RGB", (WIDTH_PX, HEIGHT_PX), rgb).save(path)
        paths.append(path)
    return paths

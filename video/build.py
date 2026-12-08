"""一鍵製作教學影片：配音 → 時間軸 → 畫面 → 合成。

用法：python video/build.py [--rate -1] [--voice "Microsoft Hanhan Desktop"] [--only 場景鍵 …]
輸出：video/out/重力探勘_十分鐘入門.mp4、同名 .srt、時間軸 timeline.json
"""
from __future__ import annotations

import argparse
import json
import logging
import subprocess
from multiprocessing import Pool
from pathlib import Path

import render
import timeline

HERE = Path(__file__).resolve().parent
BUILD = HERE / "build"
OUT = HERE / "out"
NAME = "重力探勘_十分鐘入門"
log = logging.getLogger("build")


def run(command: list[str]) -> None:
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"{command[0]} 失敗：\n{result.stderr[-2000:]}")


def synthesize(voice: str, rate: int) -> None:
    lines = BUILD / "lines.json"
    timeline.export_lines(lines)
    run(["pwsh", "-NoProfile", "-File", str(HERE / "tts.ps1"), "-Lines", str(lines),
         "-OutDir", str(BUILD / "voice"), "-Voice", voice, "-Rate", str(rate)])


def render_scenes(timings, only: list[str]) -> list[Path]:
    total = timings[-1].start + timings[-1].duration
    scene_dir = BUILD / "scenes"
    scene_dir.mkdir(parents=True, exist_ok=True)
    paths = [scene_dir / f"{i:02d}_{s.key}.mp4" for i, s in enumerate(timings)]
    jobs = [(i, s, total, str(paths[i])) for i, s in enumerate(timings) if not only or s.key in only]
    jobs.sort(key=lambda job: -job[1].duration)  # 長的先跑
    with Pool(processes=min(len(jobs), 8)) as pool:
        for done in pool.imap_unordered(render.render_scene, jobs):
            log.info("畫好 %s", Path(done).name)
    return paths


def assemble(paths: list[Path], narration: Path, output: Path) -> None:
    listing = BUILD / "concat.txt"
    listing.write_text("".join(f"file '{p.as_posix()}'\n" for p in paths), encoding="utf-8")
    silent = BUILD / "silent.mp4"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
         "-c", "copy", str(silent)])
    run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(silent), "-i", str(narration),
         "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-c:a", "aac", "-b:a", "160k",
         "-ar", "48000", "-movflags", "+faststart", "-shortest", str(output)])


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice", default="Microsoft Hanhan Desktop")
    parser.add_argument("--rate", type=int, default=-1)
    parser.add_argument("--only", nargs="*", default=[], help="只重畫這些場景（其餘沿用舊檔）")
    args = parser.parse_args()
    BUILD.mkdir(exist_ok=True)
    OUT.mkdir(exist_ok=True)

    synthesize(args.voice, args.rate)
    timings, track = timeline.build(BUILD / "voice")
    total = timings[-1].start + timings[-1].duration
    log.info("片長 %d:%04.1f，%d 句", total // 60, total % 60, sum(len(s.lines) for s in timings))
    narration = BUILD / "narration.wav"
    timeline.write_wav(narration, track)
    timeline.write_srt(OUT / f"{NAME}.srt", timings)
    (BUILD / "timeline.json").write_text(
        json.dumps([s._asdict() | {"lines": [ln._asdict() for ln in s.lines]} for s in timings],
                   ensure_ascii=False, indent=1), encoding="utf-8")

    paths = render_scenes(timings, args.only)
    assemble(paths, narration, OUT / f"{NAME}.mp4")
    log.info("完成：%s", OUT / f"{NAME}.mp4")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

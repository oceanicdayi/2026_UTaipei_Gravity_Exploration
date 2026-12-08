"""交件前的檢查：片長、規格、畫面凍結、黑畫面、音量、長時間無聲，並輸出縮圖總覽。

用法：python video/qc.py [影片路徑]
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT = HERE / "out" / "重力探勘_十分鐘入門.mp4"
FREEZE_SECONDS = 3.0
FREEZE_NOISE = "-90dB"  # 幾乎逐像素相同才算；講解時圖停著、只有小標記在動不算
SILENCE_SECONDS = 2.5


def ffmpeg_log(args: list[str]) -> str:
    result = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args, "-f", "null", "-"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
    return result.stderr


def probe(path: Path) -> dict:
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format",
                          "-show_streams", str(path)], capture_output=True, text=True, encoding="utf-8")
    return json.loads(out.stdout)


def intervals(log: str, start_key: str, duration_key: str) -> list[tuple[float, float]]:
    starts = [float(v) for v in re.findall(rf"{start_key}[:=]\s*([\d.]+)", log)]
    durations = [float(v) for v in re.findall(rf"{duration_key}[:=]\s*([\d.]+)", log)]
    return list(zip(starts, durations))


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT
    info = probe(path)
    video = next(s for s in info["streams"] if s["codec_type"] == "video")
    audio = next(s for s in info["streams"] if s["codec_type"] == "audio")
    duration = float(info["format"]["duration"])
    report = [
        f"檔案：{path.name}（{int(info['format']['size']) / 1e6:.1f} MB）",
        f"片長：{int(duration // 60)}:{duration % 60:04.1f}",
        f"畫面：{video['width']}×{video['height']}，{video['r_frame_rate']} fps，{video['codec_name']}",
        f"聲音：{audio['codec_name']}，{audio['sample_rate']} Hz，{audio['channels']} 聲道",
    ]
    freezes = intervals(ffmpeg_log(["-i", str(path), "-vf", f"freezedetect=n={FREEZE_NOISE}:d={FREEZE_SECONDS}", "-an"]),
                        "freeze_start", "freeze_duration")
    report.append(f"畫面完全靜止 ≥ {FREEZE_SECONDS:g} 秒：{len(freezes)} 處"
                  + "".join(f"\n  {s:7.1f} 秒起，{d:.1f} 秒" for s, d in freezes))
    blacks = intervals(ffmpeg_log(["-i", str(path), "-vf", "blackdetect=d=0.3:pix_th=0.05", "-an"]),
                       "black_start", "black_duration")
    report.append(f"黑畫面：{len(blacks)} 處")
    audio_log = ffmpeg_log(["-i", str(path), "-vn", "-af",
                            f"silencedetect=noise=-45dB:d={SILENCE_SECONDS},ebur128=peak=true"])
    silences = intervals(audio_log, "silence_start", "silence_duration")
    report.append(f"無聲超過 {SILENCE_SECONDS:g} 秒：{len(silences)} 處"
                  + "".join(f"\n  {s:7.1f} 秒起，{d:.1f} 秒" for s, d in silences))
    loudness = re.findall(r"I:\s*(-?[\d.]+) LUFS", audio_log)
    peak = re.findall(r"Peak:\s*(-?[\d.]+) dBFS", audio_log)
    report.append(f"整體響度：{loudness[-1] if loudness else '?'} LUFS，峰值 {peak[-1] if peak else '?'} dBFS")

    sheet = path.with_name(path.stem + "_縮圖.jpg")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-vf",
                    "fps=1/20,scale=320:-1,tile=6x6", "-frames:v", "1", str(sheet)], check=True)
    report.append(f"縮圖總覽（每 20 秒一格）：{sheet.name}")
    sys.stdout.write("\n".join(report) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

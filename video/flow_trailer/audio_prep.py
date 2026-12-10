"""步驟 1–2：依 storyboard.json 合成中文旁白、以 numpy 精準排入時間軸、並生成柔和連續 BGM。

用法：python video/flow_trailer/audio_prep.py [--engine neural|sapi]
"""
from __future__ import annotations

import argparse
import json
import logging
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
VIDEO_DIR = HERE.parent
STORYBOARD = HERE / "storyboard.json"
BUILD = HERE / "build"
ASSETS = HERE / "assets"
OUT = HERE / "out"

SAMPLE_RATE = 44100
SILENCE_LEVEL = 200
SHOT_LEAD_IN = 0.35     # 鏡頭開頭緩衝（給轉場與畫面建立）
LINE_GAP = 0.25         # 同鏡頭內句與句間隔
SHOT_TAIL = 0.45        # 鏡頭尾端緩衝
OPEN_EXTRA_LEAD = 0.45  # 片頭多留一點畫面建立感
OUTRO_EXTRA_TAIL = 0.90 # 片尾多留餘韻與字卡停留

_MARK = re.compile(r"\{([^|{}]*)\|([^|{}]*)\}")
log = logging.getLogger("audio_prep")


def subtitle_of(line: str) -> str:
    return _MARK.sub(lambda m: m.group(1), line)


def speech_of(line: str) -> str:
    return _MARK.sub(lambda m: m.group(2), line)


def run_cmd(cmd: list[str]) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"{cmd[0]} 失敗：\n{res.stderr[-2000:]}")


def read_voice(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as fh:
        if (fh.getframerate(), fh.getnchannels(), fh.getsampwidth()) != (SAMPLE_RATE, 1, 2):
            raise ValueError(f"{path.name} 格式不是 44.1 kHz 單聲道 16-bit")
        samples = np.frombuffer(fh.readframes(fh.getnframes()), dtype=np.int16)
    loud = np.flatnonzero(np.abs(samples.astype(np.int32)) > SILENCE_LEVEL)
    if loud.size == 0:
        raise ValueError(f"{path.name} 是空的")
    pad = int(0.03 * SAMPLE_RATE)
    return samples[max(loud[0] - pad, 0): loud[-1] + pad]


def write_wav_mono(path: Path, track: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(SAMPLE_RATE)
        fh.writeframes(track.tobytes())


def write_wav_stereo(path: Path, stereo: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    interleaved = np.empty((stereo.shape[0] * 2,), dtype=np.int16)
    interleaved[0::2] = stereo[:, 0]
    interleaved[1::2] = stereo[:, 1]
    with wave.open(str(path), "wb") as fh:
        fh.setnchannels(2)
        fh.setsampwidth(2)
        fh.setframerate(SAMPLE_RATE)
        fh.writeframes(interleaved.tobytes())


def stamp(sec: float) -> str:
    ms = round(sec * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def generate_ambient_bgm(duration: float, out_path: Path) -> None:
    """生成一條連續、柔和、無鼓點突變的科普紀錄片風格環境弦樂／鋼琴墊音（立體聲 44.1kHz）。"""
    n = int(round((duration + 2.0) * SAMPLE_RATE))
    t = np.arange(n, dtype=np.float64) / SAMPLE_RATE

    # 溫暖大調科普和聲進行：Cadd9 -> G/B -> Am7 -> Fmaj7（每小節 8 秒緩慢推進，不搶旁白）
    chords = [
        [130.81, 196.00, 261.63, 293.66, 329.63],  # Cadd9
        [123.47, 196.00, 246.94, 293.66, 392.00],  # G/B
        [110.00, 164.81, 220.00, 261.63, 329.63],  # Am7
        [87.31,  174.61, 220.00, 261.63, 329.63],  # Fmaj7
    ]
    bar_sec = 8.0
    left = np.zeros(n, dtype=np.float64)
    right = np.zeros(n, dtype=np.float64)

    num_bars = int(np.ceil((duration + 2.0) / bar_sec))
    for b in range(num_bars):
        chord = chords[b % len(chords)]
        start_s = b * bar_sec
        # 重疊前後各 2.0 秒讓和弦平滑交叉淡化
        win_start = max(0, int((start_s - 1.5) * SAMPLE_RATE))
        win_end = min(n, int((start_s + bar_sec + 1.5) * SAMPLE_RATE))
        tw = t[win_start:win_end] - start_s
        # 平滑升餘弦窗（總長 bar_sec + 3.0s）
        env = np.ones_like(tw)
        fade_in = tw < 1.5
        fade_out = tw > (bar_sec - 1.5)
        env[fade_in] = 0.5 * (1 - np.cos(np.pi * np.clip((tw[fade_in] + 1.5) / 3.0, 0, 1)))
        env[fade_out] = 0.5 * (1 + np.cos(np.pi * np.clip((tw[fade_out] - (bar_sec - 1.5)) / 3.0, 0, 1)))

        pad_l = np.zeros_like(tw)
        pad_r = np.zeros_like(tw)
        for idx, freq in enumerate(chord):
            # 溫潤雙微調諧波（模擬寬廣柔和弦樂群，避開尖銳高頻）
            detune = 0.0018 * (idx - 2)
            lfo = 1.0 + 0.06 * np.sin(2 * np.pi * (0.11 + 0.03 * idx) * t[win_start:win_end] + idx)
            w_l = (
                0.70 * np.sin(2 * np.pi * freq * (1.0 + detune) * t[win_start:win_end])
                + 0.22 * np.sin(2 * np.pi * freq * 2.0 * (1.0 + detune) * t[win_start:win_end] + 0.4)
                + 0.08 * np.sin(2 * np.pi * freq * 3.0 * t[win_start:win_end] + 1.1)
            ) * lfo
            w_r = (
                0.70 * np.sin(2 * np.pi * freq * (1.0 - detune) * t[win_start:win_end] + 0.2)
                + 0.22 * np.sin(2 * np.pi * freq * 2.0 * (1.0 - detune) * t[win_start:win_end] + 0.7)
                + 0.08 * np.sin(2 * np.pi * freq * 3.0 * t[win_start:win_end] + 1.5)
            ) * lfo
            weight = 0.22 if idx == 0 else 0.16
            pad_l += weight * w_l
            pad_r += weight * w_r

        # 加入柔和的空靈高音鐘琴/鋼琴點綴（每小節第 0 秒與第 4 秒各一顆極輕柔音符）
        for pulse_offset, note_idx in ((0.4, 4), (4.4, 3)):
            pulse_t = tw - pulse_offset
            active = pulse_t >= 0
            if np.any(active):
                pt = pulse_t[active]
                bell_env = (1.0 - np.exp(-pt / 0.04)) * np.exp(-pt / 2.2)
                f_bell = chord[note_idx] * 2.0
                bell = (0.75 * np.sin(2 * np.pi * f_bell * pt)
                        + 0.25 * np.sin(2 * np.pi * f_bell * 2.0 * pt)) * bell_env * 0.09
                pad_l[active] += bell * (0.65 if note_idx == 4 else 0.35)
                pad_r[active] += bell * (0.35 if note_idx == 4 else 0.65)

        left[win_start:win_end] += pad_l * env
        right[win_start:win_end] += pad_r * env

    # 整體片頭 2 秒淡入、片尾 3 秒淡出
    master_env = np.ones(n, dtype=np.float64)
    fi = int(2.0 * SAMPLE_RATE)
    fo = int(3.0 * SAMPLE_RATE)
    master_env[:fi] = np.linspace(0.0, 1.0, fi) ** 1.5
    master_env[-fo:] = np.linspace(1.0, 0.0, fo) ** 1.5
    left *= master_env
    right *= master_env

    # 正規化到適中峰值（0.55）
    peak = max(np.max(np.abs(left)), np.max(np.abs(right)), 1e-6)
    scale = 0.55 / peak
    stereo = np.stack([
        np.clip(left * scale * 32767, -32767, 32767).astype(np.int16),
        np.clip(right * scale * 32767, -32767, 32767).astype(np.int16),
    ], axis=1)
    write_wav_stereo(out_path, stereo)
    log.info("已生成連續環境配樂：%s（%.1f 秒）", out_path.name, n / SAMPLE_RATE)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("--engine", choices=("neural", "sapi"), default="neural")
    parser.add_argument("--regen-bgm", action="store_true")
    parser.add_argument("--export-only", action="store_true")
    args = parser.parse_args()

    sb = json.loads(STORYBOARD.read_text(encoding="utf-8"))
    BUILD.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    # 1. 輸出 lines.json 給 tts_neural.py
    items = []
    for si, shot in enumerate(sb["shots"]):
        for li, text in enumerate(shot["lines"]):
            items.append({"id": f"{si + 1:02d}_{li:02d}", "say": speech_of(text)})
    lines_path = BUILD / "lines.json"
    lines_path.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
    if args.export_only:
        log.info("已匯出 %d 句至 %s", len(items), lines_path)
        return 0

    # 2. 合成每句配音
    voice_dir = BUILD / "voice"
    if args.engine == "neural":
        run_cmd([
            sys.executable, str(VIDEO_DIR / "tts_neural.py"),
            str(lines_path), str(voice_dir),
            "--voice", sb.get("voice", "zh-TW-HsiaoChenNeural"),
            "--rate", str(sb.get("rate", -6)),
        ])
    else:
        run_cmd([
            "pwsh", "-NoProfile", "-File", str(VIDEO_DIR / "tts.ps1"),
            "-Lines", str(lines_path), "-OutDir", str(voice_dir),
            "-Voice", "Microsoft Hanhan Desktop", "-Rate", "-1",
        ])

    # 3. 用 numpy 精準排入時間軸（不靠 ffmpeg adelay）
    timeline = []
    placed: list[tuple[int, np.ndarray]] = []
    shot_start = 0.0
    total_shots = len(sb["shots"])

    for si, shot in enumerate(sb["shots"]):
        lead = SHOT_LEAD_IN + (OPEN_EXTRA_LEAD if si == 0 else 0.0)
        tail = SHOT_TAIL + (OUTRO_EXTRA_TAIL if si == total_shots - 1 else 0.0)
        cursor = lead
        line_entries = []
        for li, raw_text in enumerate(shot["lines"]):
            lid = f"{si + 1:02d}_{li:02d}"
            voice = read_voice(voice_dir / f"{lid}.wav")
            length = voice.size / SAMPLE_RATE
            line_entries.append({
                "id": lid,
                "text": subtitle_of(raw_text),
                "start": round(cursor, 3),
                "end": round(cursor + length, 3),
                "abs_start": round(shot_start + cursor, 3),
                "abs_end": round(shot_start + cursor + length, 3),
            })
            placed.append((round((shot_start + cursor) * SAMPLE_RATE), voice))
            cursor += length + LINE_GAP
        duration = round(cursor - LINE_GAP + tail, 3)
        timeline.append({
            "id": shot["id"],
            "badge": shot.get("badge", ""),
            "title_card": shot.get("title_card", ""),
            "subtitle_card": shot.get("subtitle_card", ""),
            "outro_card": shot.get("outro_card", False),
            "start": round(shot_start, 3),
            "duration": duration,
            "lines": line_entries,
        })
        shot_start += duration

    total_sec = round(shot_start, 3)
    track = np.zeros(round(total_sec * SAMPLE_RATE) + 1, dtype=np.int16)
    for offset, voice in placed:
        track[offset: offset + voice.size] = voice

    write_wav_mono(BUILD / "narration.wav", track)
    (BUILD / "timeline.json").write_text(
        json.dumps({"total_duration": total_sec, "shots": timeline}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # 輸出 SRT 字幕檔
    srt_blocks = []
    idx = 0
    for s in timeline:
        for ln in s["lines"]:
            idx += 1
            srt_blocks.append(f"{idx}\n{stamp(ln['abs_start'])} --> {stamp(ln['abs_end'])}\n{ln['text']}\n")
    (OUT / f"{sb['output_name']}.srt").write_text("\n".join(srt_blocks), encoding="utf-8")

    # 若尚未放入 Lyria bgm.wav，先生成本機柔和環境配樂作為預設（--regen-bgm 可重建）
    bgm_path = ASSETS / "bgm.wav"
    if not bgm_path.exists() or args.regen_bgm:
        generate_ambient_bgm(total_sec, bgm_path)

    log.info("========================================")
    log.info("總片長：%d:%04.1f（%.2f 秒），共 %d 支鏡頭、%d 句旁白",
             int(total_sec // 60), total_sec % 60, total_sec, len(timeline), idx)
    for s in timeline:
        flag = "  [注意 >10s]" if s["duration"] > 10.0 else ""
        log.info("  %-14s  start=%6.2fs  dur=%5.2fs%s", s["id"], s["start"], s["duration"], flag)
    log.info("========================================")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

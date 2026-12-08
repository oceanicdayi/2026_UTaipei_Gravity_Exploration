"""由劇本與每句配音的長度排出時間軸，並合成整條旁白音軌、輸出字幕檔。"""
from __future__ import annotations

import json
import wave
from pathlib import Path
from typing import NamedTuple

import numpy as np

from script import SCENES, line_id, speech_of, subtitle_of

SAMPLE_RATE = 44100
LEAD_IN = 0.9      # 每場開頭先出畫面再開口
GAP = 0.40         # 句與句之間
TAIL = 0.8         # 每場最後一句講完後停留
SILENCE_LEVEL = 200  # 低於這個振幅視為靜音（16-bit）


class Line(NamedTuple):
    id: str
    text: str     # 字幕
    start: float  # 相對於場景開頭
    end: float


class SceneTiming(NamedTuple):
    key: str
    start: float  # 相對於全片開頭
    duration: float
    lines: tuple[Line, ...]


def export_lines(path: Path) -> None:
    """寫出語音合成要用的清單。"""
    items = [
        {"id": line_id(si, li), "say": speech_of(text)}
        for si, scene in enumerate(SCENES)
        for li, text in enumerate(scene.lines)
    ]
    path.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")


def read_voice(path: Path) -> np.ndarray:
    """讀一句配音，切掉頭尾靜音。"""
    with wave.open(str(path), "rb") as fh:
        if (fh.getframerate(), fh.getnchannels(), fh.getsampwidth()) != (SAMPLE_RATE, 1, 2):
            raise ValueError(f"{path.name} 不是 44.1 kHz 單聲道 16-bit")
        samples = np.frombuffer(fh.readframes(fh.getnframes()), dtype=np.int16)
    loud = np.flatnonzero(np.abs(samples.astype(np.int32)) > SILENCE_LEVEL)
    if loud.size == 0:
        raise ValueError(f"{path.name} 是空的")
    pad = int(0.03 * SAMPLE_RATE)
    return samples[max(loud[0] - pad, 0): loud[-1] + pad]


def build(voice_dir: Path) -> tuple[tuple[SceneTiming, ...], np.ndarray]:
    """回傳時間軸與整條旁白（int16）。配音位置直接用陣列索引放，不靠 ffmpeg 延遲濾鏡。"""
    timings: list[SceneTiming] = []
    placed: list[tuple[int, np.ndarray]] = []
    scene_start = 0.0
    for si, scene in enumerate(SCENES):
        cursor = LEAD_IN
        lines: list[Line] = []
        for li, text in enumerate(scene.lines):
            voice = read_voice(voice_dir / f"{line_id(si, li)}.wav")
            length = voice.size / SAMPLE_RATE
            lines.append(Line(line_id(si, li), subtitle_of(text), cursor, cursor + length))
            placed.append((round((scene_start + cursor) * SAMPLE_RATE), voice))
            cursor += length + GAP
        duration = cursor - GAP + TAIL
        timings.append(SceneTiming(scene.key, scene_start, duration, tuple(lines)))
        scene_start += duration
    track = np.zeros(round(scene_start * SAMPLE_RATE) + 1, dtype=np.int16)
    for offset, voice in placed:
        track[offset: offset + voice.size] = voice
    return tuple(timings), track


def write_wav(path: Path, track: np.ndarray) -> None:
    with wave.open(str(path), "wb") as fh:
        fh.setnchannels(1)
        fh.setsampwidth(2)
        fh.setframerate(SAMPLE_RATE)
        fh.writeframes(track.tobytes())


def _stamp(seconds: float) -> str:
    ms = round(seconds * 1000)
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def write_srt(path: Path, timings: tuple[SceneTiming, ...]) -> None:
    blocks = []
    number = 0
    for scene in timings:
        for line in scene.lines:
            number += 1
            begin, end = scene.start + line.start, scene.start + line.end
            blocks.append(f"{number}\n{_stamp(begin)} --> {_stamp(end)}\n{line.text}\n")
    path.write_text("\n".join(blocks), encoding="utf-8")

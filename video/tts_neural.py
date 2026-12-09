"""用神經網路語音把每一句台詞合成 wav（比 Windows 內建語音自然）。

走 Microsoft Edge「大聲朗讀」的線上語音服務（edge-tts 套件），不需要金鑰，但要連網，
台詞文字會送到 Microsoft 的伺服器。沒有網路時改用 tts.ps1（build.py --engine sapi）。

用法：python video/tts_neural.py build/lines.json build/voice [--voice zh-TW-HsiaoChenNeural] [--rate 0]
lines.json：[{"id": "01_00", "say": "……"}, …]；已存在且文字、語音、語速都沒變的句子不重做。
輸出格式和 tts.ps1 相同：44.1 kHz 單聲道 16-bit wav，旁邊一個同名 .txt 記錄合成條件。
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import subprocess
from pathlib import Path
from typing import NamedTuple

import edge_tts

DEFAULT_VOICE = "zh-TW-HsiaoChenNeural"
SAMPLE_RATE = 44100
PARALLEL = 4       # 同時送出的句數；太多會被服務拒絕
ATTEMPTS = 4       # 每句最多試幾次（線上服務偶爾斷線）
RETRY_WAIT = 2.0   # 第一次重試前等幾秒，之後每次加倍
log = logging.getLogger("tts_neural")


class Job(NamedTuple):
    id: str
    say: str
    wav: Path
    stamp: Path
    key: str


def rate_text(rate: int) -> str:
    """語速百分比，寫成服務要的格式：0 → "+0%"，-8 → "-8%"。"""
    return f"{rate:+d}%"


def pending_jobs(lines: Path, out_dir: Path, voice: str, rate: int) -> tuple[list[Job], int]:
    """回傳還沒做（或條件變了）的句子，以及總句數。"""
    items = json.loads(lines.read_text(encoding="utf-8"))
    jobs = []
    for item in items:
        wav, stamp = out_dir / f"{item['id']}.wav", out_dir / f"{item['id']}.txt"
        key = f"{voice}|{rate_text(rate)}|{item['say']}"
        if wav.exists() and stamp.exists() and stamp.read_text(encoding="utf-8").strip() == key:
            continue
        jobs.append(Job(item["id"], item["say"], wav, stamp, key))
    return jobs, len(items)


def to_wav(mp3: Path, wav: Path) -> None:
    result = subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-ar", str(SAMPLE_RATE), "-ac", "1",
         "-c:a", "pcm_s16le", str(wav)],
        capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode != 0:
        raise RuntimeError(f"ffmpeg 轉檔失敗（{mp3.name}）：{result.stderr[-500:]}")


async def synthesize(job: Job, voice: str, rate: int, gate: asyncio.Semaphore) -> None:
    mp3 = job.wav.with_suffix(".mp3")
    async with gate:
        for attempt in range(1, ATTEMPTS + 1):
            try:
                await edge_tts.Communicate(job.say, voice, rate=rate_text(rate)).save(str(mp3))
                break
            except Exception as error:  # noqa: BLE001 - 網路錯誤種類很多，一律重試後再往外丟
                if attempt == ATTEMPTS:
                    raise RuntimeError(f"第 {job.id} 句合成失敗（試了 {ATTEMPTS} 次）：{error}") from error
                log.warning("第 %s 句失敗，%d 秒後重試：%s", job.id, RETRY_WAIT * attempt, error)
                await asyncio.sleep(RETRY_WAIT * attempt)
    await asyncio.to_thread(to_wav, mp3, job.wav)
    mp3.unlink()
    job.stamp.write_text(job.key, encoding="utf-8")


async def run(lines: Path, out_dir: Path, voice: str, rate: int) -> int:
    out_dir.mkdir(parents=True, exist_ok=True)
    jobs, total = pending_jobs(lines, out_dir, voice, rate)
    gate = asyncio.Semaphore(PARALLEL)
    await asyncio.gather(*(synthesize(job, voice, rate, gate) for job in jobs))
    log.info("合成 %d 句（共 %d 句）-> %s", len(jobs), total, out_dir)
    return len(jobs)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("lines", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--voice", default=DEFAULT_VOICE)
    parser.add_argument("--rate", type=int, default=0, help="語速，百分比（-10 表示慢一成）")
    args = parser.parse_args()
    asyncio.run(run(args.lines, args.out_dir, args.voice, args.rate))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

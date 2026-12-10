"""步驟 5：將 Google Flow 下載的分鏡影片與旁白、連續配樂、電影式字幕與字卡合成最終成片。

用法：python video/flow_trailer/compose.py [--width 1920] [--height 1080] [--bgm-vol 0.16]
"""
from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
STORYBOARD = HERE / "storyboard.json"
ASSETS = HERE / "assets"
CLIPS_DIR = ASSETS / "clips"
BUILD = HERE / "build"
OUT = HERE / "out"

FPS = 24
TRIM_HEAD = 0.35      # 裁掉 Veo 開頭常見靜止段
XFADE = 0.40          # 鏡頭間柔和交叉淡化
SUBTITLE_WRAP = 26
BREAKS = "，。：；？、！"

FONT_BOLD_CANDIDATES = [
    Path("C:/Windows/Fonts/msjhbd.ttc"),
    Path("C:/Windows/Fonts/msyhbd.ttc"),
    Path("C:/Windows/Fonts/kaiu.ttf"),
]
FONT_REG_CANDIDATES = [
    Path("C:/Windows/Fonts/msjh.ttc"),
    Path("C:/Windows/Fonts/msyh.ttc"),
]

log = logging.getLogger("compose")


def pick_font(candidates: list[Path], size: int) -> ImageFont.FreeTypeFont:
    for p in candidates:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def run_cmd(cmd: list[str]) -> None:
    res = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if res.returncode != 0:
        raise RuntimeError(f"指令失敗：{' '.join(cmd[:6])}\n{res.stderr[-2500:]}")


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    return float(out.stdout.strip())


def wrap_subtitle(text: str) -> str:
    if len(text) <= SUBTITLE_WRAP:
        return text
    mid = len(text) / 2
    cuts = [i + 1 for i, ch in enumerate(text[:-1]) if ch in BREAKS]
    cut = min(cuts, key=lambda i: abs(i - mid)) if cuts else round(mid)
    return text[:cut].strip() + "\n" + text[cut:].strip()


def draw_shadow_text(
    base: Image.Image,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill: tuple[int, int, int, int],
    anchor: str = "mm",
    align: str = "center",
    spacing: int = 10,
    shadow_alpha: int = 185,
    shadow_offset: int = 3,
    blur: int = 5,
) -> None:
    shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sd.multiline_text(
        (xy[0] + shadow_offset, xy[1] + shadow_offset),
        text, font=font, fill=(0, 0, 0, shadow_alpha),
        anchor=anchor, align=align, spacing=spacing,
    )
    shadow = shadow.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(shadow)
    draw = ImageDraw.Draw(base)
    draw.multiline_text(xy, text, font=font, fill=fill, anchor=anchor, align=align, spacing=spacing)


def make_vignette(w: int, h: int) -> Image.Image:
    """底部與頂部極輕微漸層暗角，提升字幕與章節標籤可讀性。"""
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    bot_start = int(h * 0.72)
    top_end = int(h * 0.14)
    for y in range(bot_start, h):
        r = (y - bot_start) / max(h - bot_start, 1)
        a = int(165 * (r ** 1.5))
        for x in range(w):
            px[x, y] = (6, 12, 24, a)
    for y in range(0, top_end):
        r = 1.0 - y / max(top_end, 1)
        a = int(95 * (r ** 1.6))
        for x in range(w):
            px[x, y] = (6, 12, 24, a)
    return img


def render_overlay_png(
    w: int,
    h: int,
    *,
    badge: str = "",
    subtitle: str = "",
    title_card: str = "",
    subtitle_card: str = "",
    outro_card: bool = False,
    progress: float = 0.0,
) -> Image.Image:
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    scale = h / 1080.0

    # 1. 章節標籤（左上角）
    if badge:
        f_badge = pick_font(FONT_BOLD_CANDIDATES, int(28 * scale))
        bx, by = int(56 * scale), int(44 * scale)
        bbox = draw.textbbox((0, 0), badge, font=f_badge)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pad_x, pad_y = int(24 * scale), int(12 * scale)
        box = [bx, by, bx + tw + 2 * pad_x, by + th + 2 * pad_y]
        draw.rounded_rectangle(box, radius=int(24 * scale), fill=(10, 22, 42, 175),
                               outline=(92, 184, 255, 190), width=max(1, int(2 * scale)))
        draw.text((bx + pad_x, by + pad_y - int(3 * scale)), badge, font=f_badge, fill=(235, 245, 255, 250))

    # 2. 片頭主標題字卡（加上半透明深色玻璃襯底，避免日出強光吃字）
    if title_card:
        f_main = pick_font(FONT_BOLD_CANDIDATES, int(88 * scale))
        f_sub = pick_font(FONT_REG_CANDIDATES, int(34 * scale))
        lines = title_card.split("\n")
        cx, cy = w * 0.5, h * 0.44
        cw, ch = int(860 * scale), int(350 * scale)
        x0, y0 = int(cx - cw / 2), int(cy - ch / 2)
        draw.rounded_rectangle(
            [x0, y0, x0 + cw, y0 + ch],
            radius=int(26 * scale),
            fill=(8, 18, 34, 170),
            outline=(110, 195, 255, 165),
            width=max(1, int(2 * scale)),
        )
        draw_shadow_text(img, (cx, cy - int(66 * scale)), lines[0], f_main, (255, 255, 255, 255), blur=6)
        if len(lines) > 1:
            f_line2 = pick_font(FONT_BOLD_CANDIDATES, int(50 * scale))
            draw_shadow_text(img, (cx, cy + int(22 * scale)), lines[1], f_line2, (255, 214, 122, 255), blur=5)
        line_w = int(280 * scale)
        ly = int(cy + int(76 * scale))
        draw.rounded_rectangle([cx - line_w / 2, ly, cx + line_w / 2, ly + max(2, int(4 * scale))],
                               radius=2, fill=(100, 195, 255, 230))
        if subtitle_card:
            draw_shadow_text(img, (cx, cy + int(118 * scale)), subtitle_card, f_sub, (225, 238, 252, 245), blur=4)

    # 3. 片尾重點整理卡
    if outro_card:
        f_h = pick_font(FONT_BOLD_CANDIDATES, int(46 * scale))
        f_item = pick_font(FONT_BOLD_CANDIDATES, int(34 * scale))
        f_foot = pick_font(FONT_REG_CANDIDATES, int(26 * scale))
        cw, ch = int(1160 * scale), int(320 * scale)
        x0, y0 = (w - cw) // 2, int(h * 0.24)
        draw.rounded_rectangle(
            [x0, y0, x0 + cw, y0 + ch],
            radius=int(24 * scale),
            fill=(10, 20, 38, 185),
            outline=(110, 190, 255, 165),
            width=max(1, int(2 * scale)),
        )
        draw_shadow_text(img, (w * 0.5, y0 + int(64 * scale)), "重力探勘核心三要點", f_h, (255, 214, 122, 255), blur=4)
        pillars = ["01  量的是密度差", "02  關鍵在修正", "03  力量來自整合"]
        for i, p in enumerate(pillars):
            px = x0 + cw * (0.19 + i * 0.31)
            py = y0 + int(162 * scale)
            draw_shadow_text(img, (px, py), p, f_item, (242, 248, 255, 255), blur=3)
        draw_shadow_text(img, (w * 0.5, y0 + int(258 * scale)),
                         "臺北市立大學・地球物理探勘實習", f_foot, (180, 210, 240, 230), blur=3)

    # 4. 電影式底部繁中字幕
    if subtitle:
        wrapped = wrap_subtitle(subtitle)
        f_sub = pick_font(FONT_BOLD_CANDIDATES, int(42 * scale) if "\n" not in wrapped else int(38 * scale))
        bbox = draw.multiline_textbbox((0, 0), wrapped, font=f_sub, align="center", spacing=int(10 * scale))
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        pad_x, pad_y = int(34 * scale), int(16 * scale)
        cx, cy = w * 0.5, h - int(96 * scale)
        draw.rounded_rectangle(
            [cx - tw / 2 - pad_x, cy - th / 2 - pad_y, cx + tw / 2 + pad_x, cy + th / 2 + pad_y],
            radius=int(14 * scale),
            fill=(8, 15, 28, 165),
        )
        draw_shadow_text(img, (cx, cy), wrapped, f_sub, (255, 255, 255, 255),
                         spacing=int(10 * scale), shadow_alpha=200, blur=4)

    # 5. 極細進度條
    bar_h = max(3, int(5 * scale))
    draw.rectangle([0, h - bar_h, w, h], fill=(255, 255, 255, 35))
    draw.rectangle([0, h - bar_h, int(w * max(0.0, min(1.0, progress))), h], fill=(96, 194, 255, 230))
    return img


def prepare_shot_clip(
    src_mp4: Path,
    dst_mp4: Path,
    target_len: float,
    w: int,
    h: int,
) -> None:
    """裁除開頭靜止幀、微調速度與補幀（零停格）、統一 1080p 24fps。"""
    raw_dur = probe_duration(src_mp4)
    trim = TRIM_HEAD if raw_dur > 4.0 else 0.0
    avail = max(raw_dur - trim, 0.5)
    pts_factor = target_len / avail

    filters = [
        f"scale={w}:{h}:force_original_aspect_ratio=increase",
        f"crop={w}:{h}",
    ]

    if pts_factor > 1.00:
        # 畫面略短於旁白：平順調慢並補幀至 24fps，避免定格（多留 0.12s 裕度避免四捨五入少 1 格）
        stretch = (target_len + 0.12) / avail
        if stretch > 1.85:
            log.warning("  注意：%s 需放慢 %.2fx（來源 %.2fs → 目標 %.2fs），建議日後在 Flow 用 Extend 延長",
                        src_mp4.name, stretch, avail, target_len)
        filters.append(f"setpts={stretch:.6f}*PTS")
        filters.append(f"minterpolate=fps={FPS}:mi_mode=blend")
    else:
        # 畫面夠長：略微加速（最多 1.12x）或直接原速截取
        if pts_factor >= 0.89:
            filters.append(f"setpts={(target_len + 0.08) / avail:.6f}*PTS")
        filters.append(f"fps={FPS}")

    filters.append("tpad=stop_mode=clone:stop_duration=0.15")
    filters.append("format=yuv420p")
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-ss", f"{trim:.3f}", "-i", str(src_mp4),
        "-t", f"{target_len:.3f}",
        "-vf", ",".join(filters),
        "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        str(dst_mp4),
    ]
    run_cmd(cmd)


def concat_with_xfade(shot_paths: list[Path], durations: list[float], out_mp4: Path) -> None:
    """使用 xfade 將所有分鏡以柔和淡化串接成單一無聲底片。"""
    if len(shot_paths) == 1:
        run_cmd(["ffmpeg", "-y", "-loglevel", "error", "-i", str(shot_paths[0]), "-c", "copy", str(out_mp4)])
        return

    cmd = ["ffmpeg", "-y", "-loglevel", "error"]
    for p in shot_paths:
        cmd.extend(["-i", str(p)])

    filter_parts = []
    # 計算每個 xfade 的精確 offset，讓轉場中心對齊時間軸邊界
    cum = durations[0] - XFADE / 2.0
    prev = "[0:v]"
    for i in range(1, len(shot_paths)):
        out_label = f"[v{i}]" if i < len(shot_paths) - 1 else "[vout]"
        filter_parts.append(
            f"{prev}[{i}:v]xfade=transition=fade:duration={XFADE:.3f}:offset={cum:.3f}{out_label}"
        )
        prev = out_label
        cum += durations[i]

    cmd.extend([
        "-filter_complex", ";".join(filter_parts),
        "-map", "[vout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        str(out_mp4),
    ])
    run_cmd(cmd)


def burn_overlays_and_audio(
    base_video: Path,
    narration_wav: Path,
    bgm_wav: Path,
    timeline: dict,
    out_mp4: Path,
    w: int,
    h: int,
    bgm_vol: float,
) -> None:
    """用 Pillow 產生逐格透明字幕與字卡疊層，同步送進 ffmpeg 與主底片＋混音合成。"""
    total_dur = float(timeline["total_duration"])
    total_frames = int(round(total_dur * FPS))
    vignette = make_vignette(w, h)

    # 先把時間區間整理好，加速逐格查表
    shots = timeline["shots"]
    all_lines = []
    for s in shots:
        for ln in s["lines"]:
            all_lines.append((ln["abs_start"], ln["abs_end"], ln["text"]))

    def state_at(t: float) -> tuple[str, str, str, str, bool]:
        badge = ""
        title_card = ""
        subtitle_card = ""
        outro_card = False
        for s in shots:
            if s["start"] <= t < s["start"] + s["duration"]:
                badge = s.get("badge", "")
                if s.get("title_card") and (t - s["start"]) <= 4.0:
                    title_card = s["title_card"]
                    subtitle_card = s.get("subtitle_card", "")
                if s.get("outro_card") and (t - s["start"]) >= 3.2:
                    outro_card = True
                break
        sub = ""
        for a, b, txt in all_lines:
            if a - 0.08 <= t <= b + 0.18:
                sub = txt
                break
        return badge, sub, title_card, subtitle_card, outro_card

    # 預先渲染靜態文字畫布快取（key -> RGBA bytes），只需畫極少次，合成超快！
    cache: dict[tuple[str, str, str, str, bool], Image.Image] = {}

    # 混音濾鏡：旁白置中轉立體聲＋正規化 + 連續立體聲 BGM 低音量襯底 + 片頭片尾淡入淡出
    audio_fc = (
        f"[2:a]loudnorm=I=-16:TP=-1.5:LRA=11,aformat=channel_layouts=stereo[nar];"
        f"[3:a]atrim=0:{total_dur:.3f},asetpts=PTS-STARTPTS,"
        f"afade=t=in:st=0:d=1.8,afade=t=out:st={max(total_dur - 2.6, 0):.3f}:d=2.6,"
        f"volume={bgm_vol:.3f}[bgm];"
        f"[nar][bgm]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,"
        f"alimiter=limit=0.95[aout]"
    )
    video_fc = (
        f"[0:v][1:v]overlay=0:0:shortest=1,"
        f"fade=t=in:st=0:d=0.6,fade=t=out:st={max(total_dur - 1.0, 0):.3f}:d=1.0[vfinal]"
    )

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", str(base_video),
        "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
        "-i", str(narration_wav),
        "-i", str(bgm_wav),
        "-filter_complex", f"{video_fc};{audio_fc}",
        "-map", "[vfinal]", "-map", "[aout]",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-movflags", "+faststart",
        "-t", f"{total_dur:.3f}",
        str(out_mp4),
    ]

    log.info("正在疊加電影字幕、字卡並混音輸出（共 %d 格）...", total_frames)
    bar_h = max(3, int(5 * h / 1080.0))
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        assert proc.stdin is not None
        for f in range(total_frames):
            t = f / FPS
            key = state_at(t)
            if key not in cache:
                base_ov = vignette.copy()
                layer = render_overlay_png(
                    w, h,
                    badge=key[0], subtitle=key[1],
                    title_card=key[2], subtitle_card=key[3],
                    outro_card=key[4], progress=0.0,
                )
                base_ov.alpha_composite(layer)
                cache[key] = base_ov
            frame_img = cache[key].copy()
            # 畫即時進度條
            d = ImageDraw.Draw(frame_img)
            d.rectangle([0, h - bar_h, int(w * (t / max(total_dur, 0.1))), h], fill=(96, 194, 255, 235))
            proc.stdin.write(frame_img.tobytes())
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("最終 ffmpeg 疊字與混音失敗")


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--bgm-vol", type=float, default=0.16)
    parser.add_argument("--reuse-base", action="store_true", help="沿用既有 base_concat.mp4，只重算字幕字卡與混音")
    args = parser.parse_args()

    sb = json.loads(STORYBOARD.read_text(encoding="utf-8"))
    timeline = json.loads((BUILD / "timeline.json").read_text(encoding="utf-8"))
    shots = timeline["shots"]

    missing = [s["id"] for s in shots if not (CLIPS_DIR / f"{s['id']}.mp4").exists()]
    if missing:
        log.error("尚缺少 %d 支 Google Flow 影片素材（應放在 %s）：", len(missing), CLIPS_DIR)
        for m in missing:
            log.error("  - %s.mp4", m)
        return 1

    base_mp4 = BUILD / "base_concat.mp4"
    if not (args.reuse_base and base_mp4.exists()):
        shots_dir = BUILD / "shots"
        shots_dir.mkdir(parents=True, exist_ok=True)
        prepared: list[Path] = []
        durations: list[float] = []

        n = len(shots)
        for i, s in enumerate(shots):
            d = float(s["duration"])
            durations.append(d)
            # 為前後交叉淡化預留長度，確保合成後總長與每句旁白毫秒對齊
            extra = (XFADE / 2.0) if (i == 0 or i == n - 1) else XFADE
            target_len = d + extra
            src = CLIPS_DIR / f"{s['id']}.mp4"
            dst = shots_dir / f"{i + 1:02d}_{s['id']}.mp4"
            log.info("處理鏡頭 %02d/%02d：%s（目標 %.2fs）", i + 1, n, s["id"], target_len)
            prepare_shot_clip(src, dst, target_len, args.width, args.height)
            prepared.append(dst)

        log.info("串接 %d 支鏡頭（xfade=%.2fs）...", n, XFADE)
        concat_with_xfade(prepared, durations, base_mp4)
    else:
        log.info("沿用既有串接底片：%s", base_mp4)

    out_mp4 = OUT / f"{sb['output_name']}.mp4"
    burn_overlays_and_audio(
        base_mp4,
        BUILD / "narration.wav",
        ASSETS / "bgm.wav",
        timeline,
        out_mp4,
        args.width,
        args.height,
        args.bgm_vol,
    )
    log.info("完成成片：%s", out_mp4)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

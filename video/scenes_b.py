"""場景：潮汐與漂移、應用案例、結尾。"""
from __future__ import annotations

import numpy as np

import physics
from canvas import (BLUE, CARD, DENSE, GREEN, INK, MUTE, ORANGE, PURPLE, RED, ROCK, RULE, SKY, SOIL,
                    SOIL2, Canvas, Panel, mix, ramp, window)
from scenes_a import ground_strip

LOOP_POINTS = np.array([(0.17, 0.18), (0.22, 0.50), (0.42, 0.80), (0.68, 0.84),
                        (0.86, 0.60), (0.82, 0.30), (0.54, 0.12)])


def loop_map(c: Canvas, x: float, y: float, w: float, h: float, u: float, alpha: float = 1.0) -> None:
    """迴圈觀測示意：從基站 K 出發繞一圈回來，u 是走了幾圈。"""
    pts = LOOP_POINTS * (w, h) + (x, y)
    closed = np.vstack([pts, pts[:1]])
    c.line(closed[:, 0], closed[:, 1], color=RULE, lw=3, alpha=alpha, ls="--")
    for k, (px, py) in enumerate(pts):
        if k == 0:
            c.rect(px - 0.2, py - 0.2, 0.4, 0.4, fc=RED, alpha=alpha, radius=0.05)
            c.text(px - 0.35, py - 0.02, "基站 K", size=14, color=RED, ha="right", bold=True, alpha=alpha)
        else:
            c.circle(px, py, 0.14, fc=INK, alpha=alpha)
            c.text(px, py + 0.34, str(k), size=13, color=MUTE, ha="center", alpha=alpha)
    seg = (u % 1.0) * len(pts)
    k = int(seg) % len(pts)
    pos = closed[k] + (closed[k + 1] - closed[k]) * (seg - int(seg))
    c.circle(pos[0], pos[1], 0.22, fc=BLUE, ec="white", alpha=alpha, lw=2)


# ---------- 潮汐與漂移 ----------

def _tide(hours):
    return 0.11 * np.sin(2 * np.pi * hours / 12.42) + 0.045 * np.sin(2 * np.pi * hours / 24 + 0.8)


def _phase_tide(c: Canvas, t: float, cue, alpha: float) -> None:
    panel = Panel(c, 1.9, 2.1, 12.7, 4.9, (0, 36), (-0.25, 0.65))
    panel.axes("時間（小時）", "讀數的變化 (mGal)", xticks=(0, 6, 12, 18, 24, 30, 36),
               yticks=(-0.2, 0, 0.2, 0.4, 0.6), alpha=alpha)
    hours = np.linspace(0, 36, 400)
    drift = ramp(t, cue.s(3), 1.5)
    values = _tide(hours) + 0.012 * hours * drift
    reveal = min(max((t - 0.4) / (cue.s(1) + 3.0 - 0.4), 0.0), 1.0)
    c.text(2.1, 7.45, "儀器固定在同一點，讀數還是會變", size=18, alpha=alpha)
    panel.plot(hours, 0.012 * hours * drift, color=ORANGE, lw=2.5, ls="--", alpha=alpha * drift)
    panel.plot(hours, values, color=BLUE, lw=3.5, alpha=alpha, upto=reveal)
    now = 36 * reveal if reveal < 1 else 18 + 17.5 * np.sin((t - cue.s(1) - 3.0) * 0.35 + np.pi / 2)
    panel.dots([now], [_tide(now) + 0.012 * now * drift], color=BLUE, size=11, alpha=alpha, edge="white")
    a = alpha * ramp(t, cue.s(1) + 5.0, 0.6) * (1 - drift)
    hi, lo = hours[np.argmax(_tide(hours[:160]))], hours[np.argmin(_tide(hours[:200]))]
    c.line([float(panel.px(hi))] * 2, [float(panel.py(_tide(lo))), float(panel.py(_tide(hi)))],
           color=RED, lw=2, alpha=a)
    panel.text(hi, 0.24, "潮汐：一天起伏兩次，最大約 0.3 mGal", dx=0.2, size=17, color=RED, bold=True, alpha=a)
    c.chip(11.9, 2.6, "可用理論公式算出來扣掉", color=GREEN, size=15, w=4.6,
           alpha=alpha * window(t, cue.s(2), cue.s(3)))
    panel.text(27, 0.012 * 27, "儀器漂移", dy=-0.5, size=18, color=ORANGE, bold=True, alpha=alpha * drift)


def _phase_loop(c: Canvas, t: float, cue, alpha: float) -> None:
    c.card(0.9, 1.45, 6.9, 6.4, alpha=alpha)
    c.text(1.2, 7.45, "迴圈觀測", size=20, bold=True, alpha=alpha)
    first = (t - cue.s(4) - 2.5) / 5.0
    u = min(max(first, 0.0), 1.0) if t < cue.s(5) else 1.0 + (t - cue.s(5)) / 9.0
    loop_map(c, 0.9, 1.5, 6.9, 5.7, u, alpha)

    a = alpha * ramp(t, cue.s(5), 0.6)
    panel = Panel(c, 9.6, 3.2, 5.5, 3.6, (-2, 32), (140.07, 140.19))
    panel.axes("時間（分）", "基站讀數", xticks=(0, 10, 20, 30), yticks=(140.10, 140.15),
               alpha=a, fmt="{:.2f}")
    bend = 0.03 * ramp(t, cue.s(6), 1.5)
    minutes = np.linspace(0, 30, 80)
    straight = 140.10 + 0.05 * minutes / 30
    curved = straight + bend * np.sin(np.pi * minutes / 30)
    if bend > 0.001:
        panel.fill(minutes, straight, curved, color=ORANGE, alpha=0.25 * a)
        panel.plot(minutes, curved, color=ORANGE, lw=2.5, alpha=a)
    panel.plot(minutes, straight, color=BLUE, lw=3, alpha=a)
    panel.dots([0, 30], [140.10, 140.15], color=RED, size=11, alpha=a, edge="white")
    panel.text(0, 140.10, "出發 140.10", dx=0.1, dy=-0.35, size=13, color=RED, alpha=a)
    panel.text(30, 140.15, "回來 140.15", dx=-0.1, dy=0.35, size=13, color=RED, ha="right", alpha=a)
    c.text(9.2, 7.35, "基站前後的差 = 潮汐 + 漂移", size=18, bold=True, alpha=a)
    c.text(9.2, 2.05, "0.05 mGal ÷ 30 分 ≈ 0.0017 mGal／分\n按時間比例，從每個測點扣掉", size=15,
           alpha=a * (1 - ramp(t, cue.s(6), 0.5)))
    c.text(9.2, 2.05, "迴圈越長，真實的變化越不像直線\n→ 每個迴圈不要太長", size=15, color=ORANGE,
           alpha=alpha * ramp(t, cue.s(6) + 0.3, 0.6))


def _phase_field(c: Canvas, t: float, cue, alpha: float) -> None:
    data = physics.field_data()
    minutes, values, stations = data["minutes"], data["means"] - 2446, data["stations"]
    panel = Panel(c, 1.9, 2.0, 8.5, 5.2, (-5, 97), (0.28, 0.50))
    panel.axes("時間（分，從第一次基站讀數起算）", "讀數 − 2446 (mGal)", xticks=(0, 20, 40, 60, 80),
               yticks=(0.30, 0.35, 0.40, 0.45, 0.50), alpha=alpha, fmt="{:.2f}", xfmt="{:g}")
    c.text(1.9, 7.5, "12 月 2 日實習：測點 0（基站）→ 2 → … → 26 → 回到 0", size=16, bold=True, alpha=alpha)
    shown = int(np.clip((t - cue.s(7)) / (cue.e(7) - cue.s(7)), 0, 1) * len(minutes) + 0.999)
    for k in range(shown):
        is_base = stations[k] == 0
        panel.dots([minutes[k]], [values[k]], color=RED if is_base else INK, size=9 if is_base else 7,
                   alpha=alpha)
        panel.text(minutes[k], values[k], str(stations[k]), dy=0.26, size=11, color=MUTE, ha="center",
                   alpha=alpha)
    if shown >= len(minutes):
        k = int((t - cue.e(7)) * 2.5) % len(minutes)
        c.circle(float(panel.px(minutes[k])), float(panel.py(values[k])), 0.17, fc="none", ec=BLUE,
                 alpha=alpha, lw=2.5)
    pulse = 0.16 + 0.05 * np.sin(t * 5)
    a8, a9 = alpha * ramp(t, cue.s(8), 0.5), alpha * ramp(t, cue.s(9), 0.5)
    c.circle(float(panel.px(minutes[0])), float(panel.py(values[0])), pulse, fc="none", ec=RED,
             alpha=a8 * (1 - ramp(t, cue.s(10), 0.5)), lw=2.5)
    panel.text(minutes[0], values[0], f"出發 {data['means'][0]:.3f}", dx=0.35, dy=0.3, size=14, color=RED,
               bold=True, alpha=a8)
    c.circle(float(panel.px(minutes[-1])), float(panel.py(values[-1])), pulse, fc="none", ec=RED,
             alpha=a9 * (1 - ramp(t, cue.s(10), 0.5)), lw=2.5)
    panel.text(minutes[-2], values[-1], f"回來 {data['means'][-1]:.3f}", dx=0.1, dy=0.3, size=14,
               color=RED, bold=True, ha="right", alpha=a9)

    inset = Panel(c, 11.9, 4.5, 3.4, 2.5, (-8, 100), (0.4755, 0.4830))
    inset.axes("", "", yticks=(0.477, 0.481), alpha=a9, fmt="{:.3f}", size=11)
    c.text(11.9, 7.25, "放大看兩次基站讀數", size=14, color=MUTE, alpha=a9)
    inset.dots([minutes[0], minutes[-1]], [values[0], values[-1]], color=RED, size=10, alpha=a9, edge="white")
    a10 = alpha * ramp(t, cue.s(10), 0.6)
    grow = ramp(t, cue.s(10), 1.5)
    inset.plot([minutes[0], minutes[0] + (minutes[-1] - minutes[0]) * grow],
               [values[0], values[0] + (values[-1] - values[0]) * grow], color=ORANGE, lw=3, alpha=a10)
    c.text(11.0, 3.75, f"差 {data['means'][-1] - data['means'][0]:+.4f} mGal／{minutes[-1]:.0f} 分", size=15,
           bold=True, color=ORANGE, alpha=a10)
    c.text(11.0, 3.3, "按時間比例從各測點扣掉", size=13, color=MUTE, alpha=a10)

    a11 = alpha * ramp(t, cue.s(11), 0.6)
    x_mark = float(panel.px(minutes[-2])) + 0.35
    c.line([float(panel.px(minutes[0])), x_mark + 0.15], [float(panel.py(values[0]))] * 2, color=BLUE,
           lw=1.5, ls="--", alpha=a11)
    c.arrow(x_mark, float(panel.py(values[0])), x_mark, float(panel.py(values[-2])), color=BLUE, alpha=a11)
    panel.text(minutes[-2], 0.385, f"{data['corrected'][-2]:.2f} mGal", dx=-0.25, size=17, color=BLUE,
               bold=True, ha="right", alpha=a11)
    a12 = alpha * ramp(t, cue.s(12), 0.6)
    c.card(11.0, 1.35, 4.4, 1.6, alpha=a12, accent=PURPLE)
    c.text(11.3, 2.5, "地下構造造成的？", size=17, bold=True, alpha=a12)
    c.text(11.3, 1.9, "還不能下結論", size=17, color=PURPLE, bold=True, alpha=a12)
    c.text(2.1, 2.25, "每站 5 筆取平均；讀數為紀錄表照片的初步判讀", size=11, color=MUTE, alpha=alpha)


def s3_time(c: Canvas, t: float, cue) -> None:
    a = 1 - ramp(t, cue.s(4) - 0.5, 0.5)
    if a > 0.01:
        _phase_tide(c, t, cue, a)
    b = ramp(t, cue.s(4), 0.5) * (1 - ramp(t, cue.s(7) - 0.5, 0.5))
    if b > 0.01:
        _phase_loop(c, t, cue, b)
    d = ramp(t, cue.s(7), 0.5)
    if d > 0.01:
        _phase_field(c, t, cue, d)


# ---------- 應用 ----------

def _phase_southwest(c: Canvas, t: float, cue, alpha: float) -> None:
    for k, name in enumerate(("構造在哪裡？", "有多深？", "是什麼岩石？")):
        c.chip(4.0 + k * 4.0, 4.6, name, color=BLUE, size=20, w=3.4, h=0.9,
               alpha=alpha * window(t, 0.6 + k * 0.7, cue.s(1) - 0.2))
    a = alpha * ramp(t, cue.s(1), 0.6)
    c.card(0.8, 1.7, 7.1, 6.15, alpha=a)
    c.text(1.1, 7.45, "台灣西南部：泥岩貫入體", size=18, bold=True, alpha=a)
    c.chip(7.0, 7.45, "示意圖", color=MUTE, filled=False, size=11, w=1.2, h=0.4, alpha=a)
    xs = np.linspace(1.1, 7.6, 120)
    grow = ramp(t, cue.s(2), 3.0)
    arch = np.exp(-((xs - 4.35) / 1.3) ** 2)
    c.rect(1.1, 2.0, 6.5, 2.6, fc=SOIL, alpha=a)
    for k in range(4):
        c.line(xs, 2.45 + k * 0.52 + (0.25 + 0.3 * grow) * arch, color=ROCK, lw=1.8, alpha=a)
    dome = 2.0 + (0.3 + 1.75 * grow) * np.exp(-((xs - 4.35) / 0.55) ** 2)
    c.poly(np.concatenate([xs, [7.6, 1.1]]), np.concatenate([dome, [2.0, 2.0]]),
           fc=mix(SOIL2, DENSE, 0.75), alpha=a * (0.35 + 0.65 * grow))
    c.text(4.35, 2.4, "較密的泥岩", size=13, color="white", ha="center", alpha=a * grow)
    c.text(1.25, 4.35, "厚層泥岩", size=12, color=MUTE, alpha=a)
    c.line([1.1, 7.6], [4.6, 4.6], color=ROCK, lw=2.5, alpha=a)
    panel = Panel(c, 1.1, 5.1, 6.5, 1.9, (1.1, 7.6), (-0.5, 2.2))
    c.line([1.1, 7.6], [float(panel.py(0))] * 2, color=RULE, lw=1.2, ls="--", alpha=a)
    panel.plot(xs, 1.6 * grow * np.exp(-((xs - 4.35) / 1.0) ** 2), color=BLUE, lw=3.5, alpha=a)
    xg = 4.35 + 2.9 * np.sin((t - cue.s(1)) * 0.6)
    panel.dots([xg], [1.6 * grow * np.exp(-((xg - 4.35) / 1.0) ** 2)], color=BLUE, size=10, alpha=a, edge="white")
    c.text(1.2, 6.85, "剩餘重力異常", size=12, color=MUTE, alpha=a)
    c.text(5.2, 6.5, "+1～2 mGal", size=17, color=BLUE, bold=True, alpha=a * grow)

    b = alpha * ramp(t, cue.s(3), 0.6)
    c.card(8.2, 1.7, 7.1, 6.15, alpha=b)
    c.text(8.5, 7.45, "屏東平原：基盤有多深", size=18, bold=True, alpha=b)
    c.chip(14.4, 7.45, "示意圖", color=MUTE, filled=False, size=11, w=1.2, h=0.4, alpha=b)
    xb = np.linspace(8.5, 15.0, 120)
    depth = 4 + 5 * np.exp(-((xb - 11.75) / 1.6) ** 2)          # km
    base = 4.6 - depth * 0.26
    c.rect(8.5, 2.0, 6.5, 2.6, fc=ROCK, alpha=b)
    c.poly(np.concatenate([xb, [15.0, 8.5]]), np.concatenate([base, [4.6, 4.6]]), fc=SOIL, alpha=b)
    c.line(xb, base, color=INK, lw=2, alpha=b)
    c.line([8.5, 15.0], [4.6, 4.6], color=ROCK, lw=2.5, alpha=b)
    c.text(8.65, 4.3, "沉積層", size=12, color=MUTE, alpha=b)
    c.text(8.65, 2.22, "基盤", size=12, color="white", alpha=b)
    k = int((0.5 + 0.48 * np.sin(t * 0.7)) * (len(xb) - 1))
    c.line([xb[k], xb[k]], [4.6, base[k]], color=RED, lw=2, alpha=b)
    c.dots([xb[k]], [base[k]], color=RED, size=9, alpha=b, edge="white")
    c.text(xb[k] + 0.15, (4.6 + base[k]) / 2, f"{depth[k]:.0f} km", size=15, color=RED, bold=True, alpha=b)
    panel = Panel(c, 8.5, 5.1, 6.5, 1.9, (8.5, 15.0), (-55, 0))
    panel.plot(xb, -10 - (depth - 4) * 8, color=BLUE, lw=3.5, alpha=b)
    c.text(8.6, 6.85, "布蓋異常：中央最低", size=12, color=MUTE, alpha=b)
    c.text(8, 1.38, "Lo, Ching, Yen & Chen (2023), Tectonophysics 848, 229730", size=11, color=MUTE,
           ha="center", alpha=a)


def _phase_joint(c: Canvas, t: float, cue, alpha: float) -> None:
    c.text(8, 7.3, "中央山脈南段：重力和地震走時輪流逆推", size=22, bold=True, ha="center", alpha=alpha)
    c.card(1.6, 3.6, 5.0, 2.3, alpha=alpha, accent=MUTE)
    c.text(4.1, 5.15, "地震走時", size=22, bold=True, ha="center", alpha=alpha)
    c.text(4.1, 4.3, "→ 速度 Vp、Vs", size=17, color=MUTE, ha="center", alpha=alpha)
    c.card(9.4, 3.6, 5.0, 2.3, alpha=alpha, accent=GREEN)
    c.text(11.9, 5.15, "重力", size=22, bold=True, ha="center", color=GREEN, alpha=alpha)
    c.text(11.9, 4.3, "→ 密度的橫向變化", size=17, color=MUTE, ha="center", alpha=alpha)
    c.arrow(6.8, 5.4, 9.2, 5.4, color=INK, alpha=alpha)
    c.text(8, 5.75, "速度 → 密度", size=13, color=MUTE, ha="center", alpha=alpha)
    c.arrow(9.2, 4.1, 6.8, 4.1, color=INK, alpha=alpha)
    c.text(8, 3.75, "密度 → 速度", size=13, color=MUTE, ha="center", alpha=alpha)
    phase = (t - cue.s(4)) * 1.5
    c.circle(8 + 1.2 * np.cos(-phase), 4.75 + 0.65 * np.sin(-phase), 0.15, fc=BLUE, alpha=alpha)
    c.text(8, 2.75, "密度幫忙分辨地下的岩性", size=19, ha="center", bold=True, color=BLUE,
           alpha=alpha * ramp(t, cue.s(4) + 4.0, 0.6))
    c.text(8, 2.2, "四輪後，重力 RMS 36.9 → 9.9 mGal", size=15, ha="center", color=MUTE,
           alpha=alpha * ramp(t, cue.s(4) + 4.5, 0.6))
    c.text(8, 1.55, "Lo, Huang, Yen & Chang (2026), JGR Solid Earth, doi:10.1029/2026JB034508", size=11,
           color=MUTE, ha="center", alpha=alpha)


SIGNALS = (("淺層空洞", 0.1, "約 0.1"), ("潮汐", 0.3, "最大約 0.3"), ("升高 1 m", 0.309, "0.309"),
           ("泥岩貫入體", 1.5, "1～2"), ("西南部布蓋異常", 30, "10～50"), ("赤道 → 兩極", 5200, "約 5,200"))


def _phase_cavity(c: Canvas, t: float, cue, alpha: float) -> None:
    left, width, surface, bottom = 0.9, 6.9, 4.05, 1.4
    xs = np.linspace(-60, 60, 200)
    curve = physics.cylinder(xs, 0, 12, 4, -2.0)
    scale = width / 120  # 橫向、縱向同一比例
    c.rect(left, bottom, width, surface - bottom, fc=SOIL, alpha=alpha)
    c.line([left, left + width], [surface, surface], color=ROCK, lw=3, alpha=alpha)
    cx = left + width / 2
    c.circle(cx, surface - 12 * scale, 4 * width / 120, ry=4 * scale, fc=CARD,
             ec=INK, ls="--", alpha=alpha)
    c.text(cx + 0.55, surface - 12 * scale, "空洞：半徑 4 m、深 12 m", size=14, alpha=alpha)
    panel = Panel(c, left, 4.75, width, 2.75, (-60, 60), (-0.15, 0.06))
    panel.axes("", "", yticks=(-0.1, 0), alpha=alpha, fmt="{:g}")
    panel.fill(xs, -0.045, 0.045, color=MUTE, alpha=0.18 * alpha)
    panel.text(-58, 0.045, "±3σ（σ = 0.015 mGal）", dy=-0.17, size=11, color=MUTE, alpha=alpha)
    reveal = min(max((t - cue.s(5) - 0.5) / 5.0, 0.0), 1.0)
    panel.plot(xs, curve, color=BLUE, lw=3.5, alpha=alpha, upto=reveal)
    xg = 52 * np.sin((t - cue.s(5)) * 0.6)
    panel.dots([xg], [physics.cylinder(xg, 0, 12, 4, -2.0)], color=BLUE, size=10,
               alpha=alpha * ramp(t, cue.s(5) + 5.5, 0.4), edge="white")
    panel.text(0, -0.112, f"{curve.min():.2f} mGal", dy=-0.22, size=16, color=BLUE, bold=True, ha="center",
               alpha=alpha * ramp(t, cue.s(5) + 5.5, 0.5))

    a = alpha * ramp(t, cue.s(6), 0.6)
    c.text(8.5, 7.45, "先算訊號有多大（mGal，對數刻度）", size=17, bold=True, alpha=a)
    lo, hi = np.log10(0.03), np.log10(10000)
    for k, (name, value, shown) in enumerate(SIGNALS):
        y = 6.6 - k * 0.92
        grow = ramp(t, cue.s(6) + 0.5 + k * 0.6, 0.9)
        length = 3.0 * (np.log10(value) - lo) / (hi - lo) * grow
        c.text(11.3, y, name, size=14, ha="right", alpha=a)
        c.rect(11.5, y - 0.2, max(length, 0.01), 0.4, fc=ORANGE if value < 2 else MUTE, alpha=a, radius=0.05)
        c.text(11.65 + length, y, shown, size=14, bold=True, alpha=a * grow)
    c.text(8.5, 1.35, "訊號越小，測站要越密、修正要越準", size=14, color=ORANGE, alpha=a)


def s7_apps(c: Canvas, t: float, cue) -> None:
    a = 1 - ramp(t, cue.s(4) - 0.5, 0.5)
    if a > 0.01:
        _phase_southwest(c, t, cue, a)
    b = ramp(t, cue.s(4), 0.5) * (1 - ramp(t, cue.s(5) - 0.5, 0.5))
    if b > 0.01:
        _phase_joint(c, t, cue, b)
    d = ramp(t, cue.s(5), 0.5)
    if d > 0.01:
        _phase_cavity(c, t, cue, d)


# ---------- 結尾 ----------

TAKEAWAYS = ("重力量的是密度差 Δρ，而且訊號很小",
             "修正做得仔細，布蓋異常才可信；高程最關鍵",
             "定得出「哪裡」，定不準「多深、多大」→ 要配合其他資料")


def s8_end(c: Canvas, t: float, cue) -> None:
    ground_strip(c, t + 40, y=1.2, h=0.75, alpha=0.9, amp=0.5)
    c.text(8, 8.25, "重點整理", size=28, bold=True, ha="center", alpha=ramp(t, 0.3, 0.6))
    for k, text in enumerate(TAKEAWAYS):
        a = ramp(t, cue.s(k + 1), 0.6)
        y = 6.55 - k * 1.3
        c.card(1.8, y, 12.4, 1.1, alpha=a, accent=(BLUE, GREEN, ORANGE)[k])
        c.chip(2.55, y + 0.55, str(k + 1), color=(BLUE, GREEN, ORANGE)[k], alpha=a, size=18, w=0.7, h=0.7)
        c.text(3.2, y + 0.55, text, size=21, bold=True, alpha=a)
    a = ramp(t, cue.s(4) + 2.2, 0.6)
    c.text(8, 3.42, "謝謝收看", size=22, bold=True, ha="center", color=BLUE, alpha=a)
    c.text(8, 3.0, "依據課程簡報《重力探勘：原理、資料處理、實習與應用》製作　｜　旁白為電腦合成語音　｜　圖為示意動畫",
           size=11, color=MUTE, ha="center", alpha=a)

"""場景：片頭、重力在量什麼、怎麼量。"""
from __future__ import annotations

import numpy as np

import physics
from canvas import (BLUE, CARD, DENSE, GREEN, INK, LIGHT, MUTE, ORANGE, RED, ROCK, RULE, SKY, SOIL,
                    SOIL2, Canvas, Panel, mix, ramp, window)
from script import CHAPTERS


def ground_strip(c: Canvas, t: float, y: float = 1.25, h: float = 1.5, alpha: float = 1.0,
                 amp: float = 1.05) -> None:
    """底部的裝飾：地下一顆重球左右移動，上面的重力曲線跟著走。"""
    x0 = 8 + 4.6 * np.sin(t * 0.33)
    c.rect(0, y, 16, h, fc=SOIL, alpha=alpha)
    c.rect(0, y, 16, h * 0.45, fc=SOIL2, alpha=alpha)
    c.line([0, 16], [y + h, y + h], color=ROCK, lw=2.5, alpha=alpha)
    c.circle(x0, y + h * 0.5, 0.38, fc=DENSE, alpha=alpha)
    xs = np.linspace(0, 16, 200)
    ys = y + h + 0.18 + amp / (1 + ((xs - x0) / 1.25) ** 2) ** 1.5
    c.line(xs, ys, color=BLUE, lw=3.5, alpha=alpha)


def s0_title(c: Canvas, t: float, cue) -> None:
    ground_strip(c, t, alpha=ramp(t, 0.0, 1.0))
    c.text(8, 7.35, "重力探勘", size=66, bold=True, ha="center", alpha=ramp(t, 0.2, 0.8))
    c.text(8, 6.15, "十分鐘入門", size=30, color=BLUE, ha="center", alpha=ramp(t, 0.7, 0.8))
    for k, name in enumerate(CHAPTERS):
        shown = ramp(t, cue.s(1) + 2.4 + k * 1.72, 0.5)
        c.chip(2.2 + k * 2.9, 4.95 - 0.25 * (1 - shown), name, color=BLUE, alpha=shown, size=18,
               w=2.6, h=0.78)


# ---------- 重力探勘在量什麼 ----------

def _drho_at(t: float, cue) -> float:
    """地下物體的密度差隨台詞變：重 → 輕 → 一樣。"""
    to_negative = ramp(t, cue.s(8) + 3.2, 1.2)
    to_zero = ramp(t, cue.s(9) + 0.4, 1.2)
    return (0.4 - 0.8 * to_negative) * (1 - to_zero)


def s1_what(c: Canvas, t: float, cue) -> None:
    left, width, surface, bottom = 0.8, 8.6, 4.05, 1.35
    xs = np.linspace(-500, 500, 220)
    body_in = ramp(t, cue.s(1), 1.0)
    drho = _drho_at(t, cue)
    px = lambda v: left + (np.asarray(v) + 500) / 1000 * width  # noqa: E731
    scale = (surface - bottom) / 330  # 畫布單位／公尺
    c.rect(left, surface, width, 7.9 - surface, fc=SKY)
    c.rect(left, bottom, width, surface - bottom, fc=SOIL)
    c.line([left, left + width], [surface, surface], color=ROCK, lw=3)
    c.text(left + 0.15, bottom + 0.25, "地下剖面", size=13, color=MUTE)

    # 第 0 句：到處一樣大的重力箭頭
    arrows = window(t, 0.3, cue.s(1) + 0.3)
    for k in range(7):
        xk = left + 0.9 + k * 1.15
        bob = 0.05 * np.sin(t * 2.2 + k)
        c.arrow(xk, 6.5 + bob, xk, 4.35 + bob, color=MUTE, lw=2.5, alpha=arrows)
    c.text(left + width / 2, 7.2, "重力 g：整個地球的吸引力", size=20, ha="center", alpha=arrows)

    # 地下物體
    by, radius = surface - 150 * scale, 80 * scale
    if abs(drho) < 0.02:
        c.circle(float(px(0)), by, radius, fc=SOIL, ec=MUTE, ls="--", alpha=body_in)
    else:
        target = DENSE if drho > 0 else LIGHT
        c.circle(float(px(0)), by, radius, fc=mix(SOIL, target, abs(drho) / 0.4), alpha=body_in)
    label = f"Δρ = {drho:+.1f} g/cm³" if abs(drho) >= 0.05 else "Δρ = 0"
    c.text(float(px(0)), by - radius - 0.32, label, size=16, ha="center", bold=True,
           alpha=ramp(t, cue.s(7), 0.6))
    c.text(float(px(0)) + radius + 0.2, by, "較重的岩石", size=15, color=DENSE,
           alpha=window(t, cue.s(1) + 0.5, cue.s(7)))

    # 重力曲線
    panel = Panel(c, left, 4.75, width, 2.9, (-500, 500), (-0.32, 0.32))
    curve = physics.sphere(xs, 0, 150, 80, drho) * body_in
    show = ramp(t, cue.s(1) + 0.4, 0.8)
    c.text(left + 0.15, 7.42, "地表量到的重力變化 Δg (mGal)", size=13, color=MUTE, alpha=show)
    y0 = float(panel.py(0))
    c.line([left, left + width], [y0, y0], color=RULE, lw=1.5, ls="--", alpha=show)
    panel.plot(xs, curve, color=BLUE, lw=4, alpha=show)
    # 沿地表移動的重力儀
    xg = 420 * np.sin(t * 0.55)
    gv = float(physics.sphere(xg, 0, 150, 80, drho)) * body_in
    c.rect(float(px(xg)) - 0.16, surface, 0.32, 0.26, fc=INK, alpha=show, radius=0.04)
    c.line([float(px(xg))] * 2, [surface + 0.26, float(panel.py(gv))], color=BLUE, lw=1.2, ls=":", alpha=show)
    panel.dots([xg], [gv], color=BLUE, size=10, alpha=show, edge="white")
    sign = "正異常" if drho > 0.05 else ("負異常" if drho < -0.05 else "沒有異常")
    c.chip(left + width - 1.2, 7.3, sign, color=RED if drho > 0.05 else (BLUE if drho < -0.05 else MUTE),
           alpha=ramp(t, cue.s(8), 0.5), size=16, w=1.9)

    # 右側：單位與量級
    rx, rw = 9.9, 5.4
    rows = (
        (cue.s(2), "單位", "1 Gal = 1 cm/s²\n1 mGal = 0.001 Gal", BLUE),
        (cue.s(3), "地表的重力", "g ≈ 980,000 mGal", GREEN),
        (cue.s(4), "探勘要找的異常", "0.1 ～ 數十 mGal", ORANGE),
    )
    for k, (start, head, body, color) in enumerate(rows):
        a = ramp(t, start, 0.6)
        y = 6.35 - k * 1.55
        c.card(rx, y, rw, 1.35, alpha=a, accent=color)
        two = "\n" in body
        c.text(rx + 0.3, y + (1.13 if two else 1.02), head, size=12 if two else 13, color=MUTE, alpha=a)
        c.text(rx + 0.3, y + (0.47 if two else 0.5), body, size=17 if two else 23, bold=True, alpha=a)
    a = ramp(t, cue.s(5), 0.6)
    c.text(rx + 0.05, 2.75, "異常 ÷ g", size=14, color=MUTE, alpha=a)
    c.rect(rx, 2.2, rw, 0.26, fc=RULE, alpha=a, radius=0.05)
    blink = 0.6 + 0.4 * np.sin(t * 5)
    c.rect(rx, 2.2, 0.05, 0.26, fc=RED, alpha=a * blink)
    c.text(rx + 0.25, 1.8, "只有 g 的 10⁻⁷ ～ 10⁻⁵", size=18, bold=True, color=RED, alpha=a)
    c.text(rx + 0.25, 1.35, "→ 其他影響都要仔細修正掉", size=15, alpha=ramp(t, cue.s(6), 0.6))


# ---------- 怎麼量 ----------

def _spring(c: Canvas, x: float, top: float, bottom: float, color=INK, alpha: float = 1.0,
            coils: int = 9, half: float = 0.28) -> None:
    ys = np.linspace(top - 0.2, bottom + 0.2, coils * 2 + 1)
    xs = x + half * np.array([0] + [(-1) ** k for k in range(1, coils * 2)] + [0])
    c.line(np.concatenate([[x], xs, [x]]), np.concatenate([[top], ys, [bottom]]), color=color,
           lw=2.5, alpha=alpha)


def _phase_absolute_relative(c: Canvas, t: float, cue, alpha: float) -> None:
    c.text(8, 7.55, "兩種量法：量 g 本身，或只量兩地的差", size=24, bold=True, ha="center",
           alpha=alpha * ramp(t, 0.3, 0.6))
    a = alpha * ramp(t, cue.s(1), 0.6)
    c.card(1.0, 1.5, 6.4, 5.4, alpha=a, accent=GREEN)
    c.text(1.4, 6.45, "絕對重力測量", size=22, bold=True, alpha=a)
    c.text(1.4, 5.9, "直接量出 g 的大小", size=16, color=MUTE, alpha=a)
    c.rect(5.2, 1.9, 0.9, 3.6, fc=SKY, ec=RULE, alpha=a, radius=0.08)
    fall = (t * 0.75) % 1.0
    c.circle(5.65, 5.2 - 3.0 * fall**2, 0.16, fc=GREEN, alpha=a)
    c.text(1.4, 4.3, "自由落體\n量加速度", size=18, alpha=a)
    c.text(1.4, 2.6, "也可以用單擺、複擺", size=14, color=MUTE, alpha=a)

    a = alpha * ramp(t, cue.s(2), 0.6)
    c.card(8.4, 1.5, 6.6, 5.4, alpha=a, accent=BLUE)
    c.text(8.8, 6.45, "相對重力測量", size=22, bold=True, alpha=a)
    c.text(8.8, 5.9, "只量兩地之間的重力差 Δg", size=16, color=MUTE, alpha=a)
    c.line([8.9, 14.6], [3.3, 3.3], color=ROCK, lw=3, alpha=a)
    move = 0.5 - 0.5 * np.cos(max(t - cue.s(2), 0) * 0.9)
    gx = 10.0 + 3.4 * move
    for name, xk in (("A", 10.0), ("B", 13.4)):
        c.line([xk, xk], [3.3, 3.0], color=INK, lw=2, alpha=a)
        c.text(xk, 2.75, f"測點 {name}", size=15, ha="center", alpha=a)
    c.rect(gx - 0.3, 3.3, 0.6, 0.55, fc=BLUE, alpha=a, radius=0.06)
    c.arrow(10.3, 4.6, 13.1, 4.6, color=BLUE, alpha=a)
    c.text(11.7, 4.95, "Δg = g(B) − g(A)", size=18, bold=True, ha="center", color=BLUE, alpha=a)
    c.text(11.7, 2.05, "g(A) 已知 → g(B) = g(A) + Δg", size=17, ha="center",
           alpha=alpha * ramp(t, cue.s(3), 0.6))


def _phase_spring(c: Canvas, t: float, cue, alpha: float) -> None:
    quartz = ramp(t, cue.s(6), 0.6)
    pull = ramp(t, cue.s(5) + 0.6, 1.6) * (1 - ramp(t, cue.s(6) - 0.4, 0.8))  # 第 5 句：重力變大
    kick = ramp(t, cue.s(7) + 0.4, 1.5)                                       # 第 7 句：重力再變大
    tau = max(t - (cue.s(7) + 0.4), 0.0)
    sag = 0.75 * pull + 0.32 * kick * np.exp(-tau / 0.9) * (tau > 0)           # 回饋把它拉回原位
    bob = 0.03 * np.sin(t * 2.6)
    x, top = 5.2, 7.5
    mass_top = 4.4 - sag + bob
    c.rect(3.6, top, 3.2, 0.18, fc=INK, alpha=alpha)
    _spring(c, x, top, mass_top, alpha=alpha, color=mix(INK, BLUE, quartz))
    c.rect(x - 0.55, mass_top - 0.8, 1.1, 0.8, fc=ORANGE, alpha=alpha, radius=0.08)
    c.text(x, mass_top - 0.4, "重錘", size=15, color="white", ha="center", bold=True, alpha=alpha)
    g_len = 0.9 + 0.7 * max(pull, kick)
    c.arrow(x, mass_top - 0.9, x, mass_top - 0.9 - g_len, color=RED, lw=3.5, alpha=alpha, head=20)
    c.text(x + 0.25, mass_top - 1.3, "重力", size=16, color=RED, bold=True, alpha=alpha)
    c.line([x + 1.0, x + 1.5], [3.6, 3.6], color=MUTE, lw=1.5, ls="--", alpha=alpha)
    c.text(x + 1.6, 3.6, "原位", size=13, color=MUTE, alpha=alpha)
    c.text(x - 0.9, 6.0, "石英彈簧" if quartz > 0.5 else "彈簧", size=16, ha="right",
           color=mix(INK, BLUE, quartz), alpha=alpha)

    rx = 8.6
    a = alpha * (1 - quartz)
    c.text(rx, 6.6, "彈簧重力儀的原理", size=24, bold=True, alpha=a)
    c.text(rx, 5.6, "重力變大 → 重錘被拉低 → 彈簧伸長", size=18, alpha=a * ramp(t, cue.s(5), 0.6))
    c.card(rx, 3.5, 5.6, 1.4, alpha=a * ramp(t, cue.s(5), 0.6), accent=ORANGE)
    c.text(rx + 0.35, 4.2, "k · Δx = m · Δg", size=26, bold=True, alpha=a * ramp(t, cue.s(5), 0.6))
    c.text(rx, 2.85, "伸長量 Δx 和重力的變化 Δg 成正比", size=16, color=MUTE,
           alpha=a * ramp(t, cue.s(5) + 1.0, 0.6))

    a = alpha * quartz
    c.text(rx, 6.6, "Scintrex CG-6", size=24, bold=True, alpha=a)
    c.text(rx, 5.9, "石英彈簧＋電容感測＋電壓回饋", size=17, color=MUTE, alpha=a)
    for dy in (0.18, -0.98):  # 電容極板
        c.line([x - 0.9, x + 0.9], [4.4 + dy] * 2, color=BLUE, lw=3, alpha=a)
    c.text(x - 1.05, 3.6, "電容\n感測位置", size=13, color=BLUE, ha="right", alpha=a)
    fb = alpha * ramp(t, cue.s(7), 0.6)
    c.arrow(x - 0.75, mass_top - 0.95, x - 0.75, mass_top - 0.95 + 0.8 * kick + 0.001, color=BLUE,
            lw=3.5, alpha=fb * kick, head=20)
    c.card(rx, 2.6, 5.6, 2.6, alpha=fb, accent=BLUE)
    c.text(rx + 0.35, 4.75, "回饋電壓", size=15, color=MUTE, alpha=fb)
    level = kick * (1 - np.exp(-tau / 0.9)) + 0.01 * np.sin(t * 7) * kick
    c.rect(rx + 0.35, 3.85, 4.9, 0.45, fc=RULE, alpha=fb, radius=0.06)
    c.rect(rx + 0.35, 3.85, max(4.9 * 0.7 * level, 0.02), 0.45, fc=BLUE, alpha=fb, radius=0.06)
    c.text(rx + 0.35, 3.15, "電壓 ∝ 重力的變化 Δg", size=20, bold=True, alpha=fb)
    c.text(rx, 1.95, "重錘不動，量的是把它拉回原位需要多少電壓", size=15, color=MUTE, alpha=fb)


def _phase_difference(c: Canvas, t: float, cue, alpha: float) -> None:
    data = physics.field_data()
    c.text(8, 7.4, "讀數本身沒有意義，有意義的是「差」", size=26, bold=True, ha="center", alpha=alpha)
    rows = (("測點 0 的讀數", data["means"][0], INK), ("測點 2 的讀數", data["means"][1], INK))
    for k, (head, value, color) in enumerate(rows):
        a = alpha * ramp(t, cue.s(8) + 0.3 + k * 0.9, 0.5)
        c.card(2.2 + k * 6.0, 4.6, 5.4, 1.8, alpha=a, accent=MUTE)
        c.text(2.6 + k * 6.0, 5.95, head, size=15, color=MUTE, alpha=a)
        c.text(2.6 + k * 6.0, 5.15, f"{value:.3f}", size=32, bold=True, color=color, alpha=a)
    a = alpha * ramp(t, cue.s(8) + 2.6, 0.6)
    pulse = 1 + 0.03 * np.sin(t * 4)
    c.card(4.4, 2.0, 7.2, 1.9, alpha=a, accent=BLUE)
    c.text(4.8, 3.4, "兩站的重力差", size=15, color=MUTE, alpha=a)
    c.text(4.8, 2.6, f"Δg = {data['means'][1] - data['means'][0]:+.3f} mGal", size=30 * pulse,
           bold=True, color=BLUE, alpha=a)
    c.text(8, 1.45, "相對重力儀的零點是任意的", size=15, color=MUTE, ha="center", alpha=a)


def s2_how(c: Canvas, t: float, cue) -> None:
    a = 1 - ramp(t, cue.s(4) - 0.5, 0.5)
    if a > 0.01:
        _phase_absolute_relative(c, t, cue, a)
    b = ramp(t, cue.s(4), 0.5) * (1 - ramp(t, cue.s(8) - 0.5, 0.5))
    if b > 0.01:
        _phase_spring(c, t, cue, b)
    d = ramp(t, cue.s(8), 0.5)
    if d > 0.01:
        _phase_difference(c, t, cue, d)

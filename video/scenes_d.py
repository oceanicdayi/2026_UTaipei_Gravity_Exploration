"""場景：從異常到地下構造、作業的做法。"""
from __future__ import annotations

import numpy as np

import physics
from canvas import (BLUE, CARD, DENSE, GREEN, INK, LIGHT, MUTE, ORANGE, PURPLE, RED, ROCK, RULE, SOIL,
                    SOIL2, Canvas, Panel, mix, ramp)
from scenes_b import loop_map

LEFT, WIDTH, SURFACE, BOTTOM = 1.0, 8.6, 3.95, 1.4
RIGHT = 10.2


def _section(c: Canvas, alpha: float, half_width: float, max_depth: float):
    """畫地下剖面的底，回傳把（x 公尺、深度公尺）換成畫布座標的函式。"""
    c.rect(LEFT, BOTTOM, WIDTH, SURFACE - BOTTOM, fc=SOIL, alpha=alpha)
    c.line([LEFT, LEFT + WIDTH], [SURFACE, SURFACE], color=ROCK, lw=3, alpha=alpha)
    sx = WIDTH / (2 * half_width)
    sy = (SURFACE - BOTTOM) / max_depth
    return (lambda x: LEFT + (np.asarray(x) + half_width) * sx), (lambda d: SURFACE - np.asarray(d) * sy), sx, sy


def _curve_panel(c: Canvas, alpha: float, half_width: float, ylim, yticks) -> Panel:
    panel = Panel(c, LEFT, 4.65, WIDTH, 3.0, (-half_width, half_width), ylim)
    panel.axes("", "", yticks=yticks, alpha=alpha)
    c.text(LEFT + 0.15, 7.4, "Δg (mGal)", size=12, color=MUTE, alpha=alpha)
    return panel


def _info(c: Canvas, y: float, h: float, head: str, body: str, alpha: float, color=BLUE,
          body_size: float = 14) -> None:
    c.card(RIGHT, y, 5.2, h, alpha=alpha, accent=color)
    c.text(RIGHT + 0.35, y + h - 0.42, head, size=18, bold=True, alpha=alpha)
    c.text(RIGHT + 0.35, y + (h - 0.75) / 2 + 0.05, body, size=body_size, color=INK, alpha=alpha)


# ---------- 區域與剩餘 ----------

def _phase_regional(c: Canvas, t: float, cue, alpha: float) -> None:
    xs = np.linspace(0, 20, 300)
    regional = -4 + 3.0 * np.tanh((xs - 10) / 7)
    residual = 1.7 * np.exp(-((xs - 6) / 0.9) ** 2) - 1.3 * np.exp(-((xs - 13) / 0.8) ** 2)
    top = Panel(c, 1.9, 4.6, 12.6, 3.1, (0, 20), (-8.5, 0.5))
    top.axes("", "布蓋異常 (mGal)", yticks=(-6, -3, 0), alpha=alpha)
    reveal = min(max((t - 0.4) / 4.0, 0.0), 1.0)
    a1, a2 = alpha * ramp(t, cue.s(1), 0.6), alpha * ramp(t, cue.s(2), 0.6)
    top.fill(xs, regional, regional + residual, color=PURPLE, alpha=0.3 * a2)
    top.plot(xs, regional + residual, color=BLUE, lw=3.5, alpha=alpha, upto=reveal)
    top.plot(xs, regional, color=ORANGE, lw=3, ls="--", alpha=a1)
    top.text(16.2, -5.9, "區域異常：來源深，又寬又緩", dy=0.0, size=16, color=ORANGE, bold=True, ha="center", alpha=a1)
    top.text(1.0, -1.6, "剩餘異常：來源淺，又窄又尖", dx=0.0, dy=0.0, size=16, color=PURPLE, bold=True, alpha=a2)
    scan = 10 + 9.5 * np.sin(t * 0.5)
    k = int(scan / 20 * (len(xs) - 1))
    top.dots([xs[k]], [(regional + residual)[k]], color=BLUE, size=10, alpha=alpha * (reveal >= 1), edge="white")
    a3 = alpha * ramp(t, cue.s(3), 0.6)
    low = Panel(c, 1.9, 1.95, 12.6, 2.0, (0, 20), (-1.7, 2.1))
    low.axes("沿測線的距離 (km)", "", xticks=(0, 5, 10, 15, 20), yticks=(-1, 0, 1), alpha=a3)
    low.text(19.7, 1.6, "剩餘異常 = 布蓋異常 − 區域異常", size=14, bold=True, color=PURPLE, ha="right", alpha=a3)
    low.plot(xs, residual, color=PURPLE, lw=3.5, alpha=a3, upto=min(max((t - cue.s(3) - 0.6) / 4.5, 0.0), 1.0))


# ---------- 球與圓柱 ----------

def _phase_sphere(c: Canvas, t: float, cue, alpha: float) -> None:
    is_cylinder = t >= cue.s(7) - 0.2
    swing = max(t - cue.s(5), 0.0)
    depth = 200 - 100 * np.cos(swing * 0.8) if not is_cylinder else 175 - 75 * np.cos((t - cue.s(7)) * 0.8)
    xs = np.linspace(-600, 600, 240)
    px, py, sx, sy = _section(c, alpha, 600, 360)
    if is_cylinder:
        radius, curve, ylim, ticks, ratio = 30, physics.cylinder(xs, 0, depth, 30, 0.5), (0, 0.21), (0, 0.1, 0.2), 1.0
    else:
        radius, curve, ylim, ticks, ratio = 60, physics.sphere(xs, 0, depth, 60, 0.5), (0, 0.34), (0, 0.1, 0.2, 0.3), 0.766
    panel = _curve_panel(c, alpha, 600, ylim, ticks)
    panel.plot(xs, curve, color=BLUE, lw=3.5, alpha=alpha)
    k = int((0.5 + 0.47 * np.sin(t * 0.7)) * (len(xs) - 1))
    panel.dots([xs[k]], [curve[k]], color=BLUE, size=10, alpha=alpha, edge="white")
    c.circle(float(px(0)), float(py(depth)), radius * sx, ry=radius * sy, fc=DENSE, alpha=alpha)
    c.text(float(px(0)) + radius * sx + 0.2, float(py(depth)),
           "水平圓柱（垂直畫面延伸）" if is_cylinder else "球", size=14, color=DENSE, alpha=alpha)

    half = ramp(t, cue.s(6), 0.6) * alpha
    x_half, peak = ratio * depth, float(curve.max())
    for side in (-1, 1):
        c.line([float(px(side * x_half))] * 2, [SURFACE, float(panel.py(peak / 2))], color=RED, lw=1.5, ls=":", alpha=half)
    c.line([float(px(-x_half)), float(px(x_half))], [float(panel.py(peak / 2))] * 2, color=RED, lw=3, alpha=half)
    panel.text(0, peak / 2, "半高寬", dy=-0.28, size=14, color=RED, bold=True, ha="center", alpha=half)
    if is_cylinder:
        tri = alpha * ramp(t, cue.s(7) + 2.5, 0.6)
        c.line([float(px(0)), float(px(0))], [SURFACE, float(py(depth))], color=GREEN, lw=3, alpha=tri)
        c.line([float(px(0)), float(px(x_half))], [SURFACE - 0.04] * 2, color=GREEN, lw=4, alpha=tri)
        c.text(float(px(0)) - 0.15, (SURFACE + float(py(depth))) / 2, "z", size=17, color=GREEN, bold=True, ha="right", alpha=tri)
        c.text(float(px(x_half / 2)), SURFACE - 0.3, "x½", size=15, color=GREEN, bold=True, ha="center", alpha=tri)

    c.text(RIGHT, 7.4, "用簡單形狀理解異常", size=20, bold=True, alpha=alpha)
    if is_cylinder:
        _info(c, 5.0, 1.9, "水平圓柱", "Δg = 2πG·Δρ·R²·z / (x² + z²)", alpha, body_size=13)
        _info(c, 2.7, 1.9, "半高半寬 x½ = z", f"z = {depth:.0f} m　→　x½ = {x_half:.0f} m",
              alpha * ramp(t, cue.s(7) + 2.5, 0.6), color=GREEN, body_size=16)
    else:
        _info(c, 5.0, 1.9, "球", "Δg = (4/3)πG·Δρ·R³·z / (x² + z²)^1.5", alpha * ramp(t, cue.s(5), 0.6), body_size=13)
        _info(c, 2.7, 1.9, f"深度 z = {depth:.0f} m", f"最大值 {peak:.3f} mGal",
              alpha * ramp(t, cue.s(5) + 1.0, 0.6), color=ORANGE, body_size=17)
        c.text(RIGHT, 2.05, "越深：越小、越寬\n→ 寬度可以估深度（球：x½ ≈ 0.77 z）", size=14, color=RED, alpha=half)


# ---------- 斷層階梯 ----------

def _basement(c: Canvas, px, py, x0: float, depth: float, throw: float, half_width: float, alpha: float) -> None:
    """左邊深、右邊淺的基盤（密度較高）。"""
    left, right = depth + throw / 2, depth - throw / 2
    xs = [px(-half_width), px(x0), px(x0), px(half_width), px(half_width), px(-half_width)]
    ys = [py(left), py(left), py(right), py(right), BOTTOM, BOTTOM]
    c.poly(xs, ys, fc=ROCK, alpha=alpha)
    c.line(xs[:4], ys[:4], color=INK, lw=2, alpha=alpha)


def _phase_fault(c: Canvas, t: float, cue, alpha: float) -> None:
    throw = 150 * ramp(t, cue.s(8) + 0.5, 2.0) + 12 * np.sin((t - cue.s(8)) * 1.1)
    throw = max(throw, 1.0)
    xs = np.linspace(-1000, 1000, 240)
    px, py, _, _ = _section(c, alpha, 1000, 593)
    _basement(c, px, py, 0, 200, throw, 1000, alpha)
    c.text(LEFT + 0.2, SURFACE - 0.3, "沉積層", size=13, color=MUTE, alpha=alpha)
    c.text(LEFT + WIDTH - 0.2, BOTTOM + 0.3, "基盤（密度較高）", size=13, color="white", ha="right", alpha=alpha)
    panel = _curve_panel(c, alpha, 1000, (-0.3, 2.9), (0, 1, 2))
    curve = physics.step(xs, 0, 200, throw, 0.4)
    panel.plot(xs, curve, color=BLUE, lw=3.5, alpha=alpha)
    a = alpha * ramp(t, cue.s(9), 0.6)
    c.line([float(px(0))] * 2, [BOTTOM, 7.65], color=RED, lw=2, ls="--", alpha=a)
    mid = float(physics.step(0, 0, 200, throw, 0.4))
    slope = physics.TWO_G * 0.4 * throw / 200
    panel.plot([-260, 260], [mid - slope * 260, mid + slope * 260], color=RED, lw=3, alpha=a)
    panel.dots([0], [mid], color=RED, size=10 + 2 * np.sin(t * 5), alpha=a, edge="white")
    panel.text(0, 2.55, "梯度最陡 ≈ 斷層位置", dx=0.2, size=15, color=RED, bold=True, alpha=a)
    c.text(RIGHT, 7.4, "斷層 = 階梯", size=20, bold=True, alpha=alpha)
    _info(c, 4.7, 2.2, "斷層階梯", "Δg = 2G·Δρ·t·[π/2 + arctan((x − x₀)/z)]\nt：落差　z：中點深度", alpha, body_size=12)
    _info(c, 2.4, 1.9, f"落差 t = {throw:.0f} m", f"兩側相差 {physics.TWO_PI_G * 0.4 * throw:.2f} mGal", alpha,
          color=ORANGE, body_size=17)


# ---------- 疊加 ----------

def _phase_sum(c: Canvas, t: float, cue, alpha: float) -> None:
    xs = np.linspace(-1000, 1000, 260)
    px, py, sx, sy = _section(c, alpha, 1000, 593)
    _basement(c, px, py, -450, 180, 60, 1000, alpha)
    c.circle(float(px(100)), float(py(100)), 50 * sx, ry=50 * sy, fc=LIGHT, ec=INK, alpha=alpha, lw=1)
    c.circle(float(px(600)), float(py(120)), 80 * sx, ry=80 * sy, fc=DENSE, alpha=alpha)
    parts = ((physics.step(xs, -450, 180, 60, 0.4) - 0.5, ORANGE, "斷層階梯"),
             (physics.cylinder(xs, 100, 100, 50, -1.0), PURPLE, "低密度圓柱"),
             (physics.sphere(xs, 600, 120, 80, 0.6), GREEN, "高密度球"))
    panel = _curve_panel(c, alpha, 1000, (-1.6, 1.4), (-1, 0, 1))
    c.text(RIGHT, 7.4, "疊加原理", size=20, bold=True, alpha=alpha)
    total = np.zeros_like(xs)
    for k, (curve, color, name) in enumerate(parts):
        start = cue.s(10) + 0.6 + k * 1.7
        panel.plot(xs, curve, color=color, lw=2.2, alpha=alpha, upto=min(max((t - start) / 1.3, 0.0), 1.0))
        a = alpha * ramp(t, start, 0.5)
        c.line([RIGHT + 0.1, RIGHT + 0.9], [6.5 - k * 0.6] * 2, color=color, lw=3, alpha=a)
        c.text(RIGHT + 1.1, 6.5 - k * 0.6, name, size=16, alpha=a)
        total = total + curve
    start = cue.s(10) + 6.0
    panel.plot(xs, total, color=INK, lw=4, alpha=alpha, upto=min(max((t - start) / 2.0, 0.0), 1.0))
    a = alpha * ramp(t, start, 0.5)
    c.line([RIGHT + 0.1, RIGHT + 0.9], [4.5, 4.5], color=INK, lw=4.5, alpha=a)
    c.text(RIGHT + 1.1, 4.5, "總和 = 地表量到的重力", size=17, bold=True, alpha=a)
    c.text(RIGHT, 3.3, "各自算出重力，再全部加起來", size=15, color=MUTE, alpha=a)


# ---------- 非唯一性 ----------

def _phase_nonunique(c: Canvas, t: float, cue, alpha: float) -> None:
    radius = 113 - 13 * np.cos(max(t - cue.s(11), 0.0) * 0.85)
    drho = 0.4 * (100 / radius) ** 3
    xs = np.linspace(-600, 600, 240)
    px, py, sx, sy = _section(c, alpha, 600, 356)
    c.circle(float(px(0)), float(py(220)), radius * sx, ry=radius * sy, alpha=alpha,
             fc=mix(SOIL2, DENSE, (drho - 0.1) / 0.3))
    c.text(float(px(0)) + 126 * sx + 0.25, float(py(220)), f"R = {radius:.0f} m\nΔρ = {drho:.2f} g/cm³", size=15,
           bold=True, alpha=alpha)
    panel = _curve_panel(c, alpha, 600, (0, 0.27), (0, 0.1, 0.2))
    panel.plot(xs, physics.sphere(xs, 0, 220, radius, drho), color=BLUE, lw=3.5, alpha=alpha)
    panel.text(-580, 0.24, "曲線完全沒變", dy=-0.45, size=15, color=BLUE, bold=True, alpha=alpha * ramp(t, cue.s(12) + 6.0, 0.6))
    c.text(RIGHT, 7.4, "非唯一性", size=22, bold=True, color=RED, alpha=alpha)
    _info(c, 5.2, 1.7, "多出來的質量一樣", "Δρ × R³ 不變 → 曲線相同", alpha * ramp(t, cue.s(12), 0.6), body_size=15)
    a = alpha * ramp(t, cue.s(13), 0.5)
    c.rect(RIGHT, 3.75, 5.2, 1.1, fc=RED, alpha=a, radius=0.12)
    c.text(RIGHT + 2.6, 4.3, "擬合得好 ≠ 模型正確", size=21, bold=True, color="white", ha="center", alpha=a)
    for k, name in enumerate(("鑽井", "岩石密度", "地質", "其他地球物理")):
        c.chip(RIGHT + 1.25 + (k % 2) * 2.65, 3.05 - (k // 2) * 0.8, name, color=GREEN, size=14, w=2.45, h=0.62,
               alpha=alpha * ramp(t, cue.s(14) + 0.6 + k * 1.1, 0.5))


def s5_model(c: Canvas, t: float, cue) -> None:
    phases = ((_phase_regional, None, 4), (_phase_sphere, 4, 8), (_phase_fault, 8, 10),
              (_phase_sum, 10, 11), (_phase_nonunique, 11, None))
    for draw, first, after in phases:
        alpha = 1.0 if first is None else ramp(t, cue.s(first), 0.5)
        if after is not None:
            alpha *= 1 - ramp(t, cue.s(after) - 0.5, 0.5)
        if alpha > 0.01:
            draw(c, t, cue, alpha)


# ---------- 作業的做法 ----------

STEPS = ("野外迴圈觀測", "資料修正", "估計誤差 σ", "畫剖面草圖", "驗證與解釋")
SIGMA = 0.015
_RNG = np.random.default_rng(7)
OBS_X = np.linspace(0, 400, 41)
NOISE = _RNG.normal(0, SIGMA, OBS_X.size)
OBS = physics.step(OBS_X, 150, 30, 20, -0.4) + physics.cylinder(OBS_X, 300, 15, 5, -2.0) + NOISE
AX, AY, AW, AH = 6.6, 1.4, 8.8, 6.45  # 右側說明區


def _error_bars(panel: Panel, xs, ys, alpha: float, count: int | None = None) -> None:
    n = len(xs) if count is None else count
    for x, y in zip(xs[:n], ys[:n]):
        panel.c.line([float(panel.px(x))] * 2, [float(panel.py(y - SIGMA)), float(panel.py(y + SIGMA))],
                     color=MUTE, lw=1.2, alpha=alpha)
    panel.dots(xs[:n], ys[:n], color=INK, size=5, alpha=alpha)


def _illus_chain(c: Canvas, t: float, start: float, alpha: float) -> None:
    names = ("原始讀數", "漂移・潮汐", "緯度", "自由空間", "布蓋（＋地形）", "布蓋異常")
    for k, name in enumerate(names):
        x = 8.2 + (k % 3) * 2.8
        y = 5.6 - (k // 3) * 2.2
        lit = ramp(t, start + 0.4 + k * 0.85, 0.5)
        color = GREEN if k == 5 else BLUE
        c.rect(x - 1.2, y - 0.45, 2.4, 0.9, fc=mix(CARD, color, lit), ec=color, alpha=alpha, radius=0.1)
        c.text(x, y, name, size=15, bold=True, ha="center", color=mix(color, "#FFFFFF", lit), alpha=alpha)
        if k % 3 < 2:
            c.arrow(x + 1.25, y, x + 1.55, y, color=MUTE, alpha=alpha)
    c.line([13.8, 13.8, 8.2], [5.1, 4.5, 4.5], color=MUTE, lw=2.2, alpha=alpha)
    c.arrow(8.2, 4.5, 8.2, 3.9, color=MUTE, alpha=alpha)
    c.text(11.0, 2.2, "每一步都只用到讀數的「差」", size=15, color=MUTE, ha="center", alpha=alpha)


def _illus_sigma(c: Canvas, t: float, start: float, alpha: float, caption: str) -> None:
    panel = Panel(c, 7.7, 2.3, 7.2, 4.4, (0, 400), (-0.12, 0.12))
    panel.axes("沿測線的距離 (m)", "", xticks=(0, 100, 200, 300, 400), yticks=(-0.1, 0, 0.1), alpha=alpha)
    panel.fill([0, 400], -3 * SIGMA, 3 * SIGMA, color=MUTE, alpha=0.16 * alpha)
    panel.fill([0, 400], -SIGMA, SIGMA, color=MUTE, alpha=0.2 * alpha)
    panel.text(396, 3 * SIGMA, "±3σ", dy=0.2, size=13, color=MUTE, ha="right", alpha=alpha)
    count = int(np.clip((t - start - 0.5) / 4.0, 0, 1) * OBS_X.size)
    wiggle = NOISE * (1 + 0.04 * np.sin(t * 2 + OBS_X))
    _error_bars(panel, OBS_X, wiggle, alpha, count)
    c.text(7.7, 7.25, caption, size=16, bold=True, alpha=alpha)


def _illus_sketch(c: Canvas, t: float, start: float, alpha: float) -> None:
    panel = Panel(c, 7.7, 5.2, 7.2, 2.2, (0, 400), (-0.52, 0.08))
    panel.axes("", "", yticks=(-0.4, 0), alpha=alpha)
    _error_bars(panel, OBS_X, OBS, alpha)
    c.text(7.85, 5.45, "觀測的重力曲線", size=12, color=MUTE, alpha=alpha)
    px = lambda v: 7.7 + np.asarray(v) / 400 * 7.2  # noqa: E731
    py = lambda d: 4.6 - np.asarray(d) / 60 * 2.6   # noqa: E731
    c.rect(7.7, 2.0, 7.2, 2.6, fc=SOIL, alpha=alpha)
    c.line([7.7, 14.9], [4.6, 4.6], color=ROCK, lw=3, alpha=alpha)
    strokes = (([0, 150], [20, 20]), ([150, 150], [20, 40]), ([150, 400], [40, 40]))
    for k, (sx, sy) in enumerate(strokes):
        grow = ramp(t, start + 1.0 + k * 1.2, 1.0)
        c.line([float(px(sx[0])), float(px(sx[0] + (sx[1] - sx[0]) * grow))],
               [float(py(sy[0])), float(py(sy[0] + (sy[1] - sy[0]) * grow))], color=INK, lw=3, alpha=alpha * (grow > 0))
    a = alpha * ramp(t, start + 4.6, 0.6)
    c.circle(float(px(300)), float(py(15)), 0.22, fc=CARD, ec=INK, ls="--", alpha=a)
    c.text(float(px(300)) + 0.3, float(py(15)), "空洞？", size=13, alpha=a)
    c.text(float(px(150)) + 0.15, float(py(30)), "斷層？", size=13, color=RED, alpha=alpha * ramp(t, start + 2.4, 0.5))
    c.text(7.85, float(py(8)), "礫石層", size=13, color=MUTE, alpha=alpha)
    c.text(7.85, float(py(52)), "岩盤", size=13, color=MUTE, alpha=alpha)


def _illus_fit(c: Canvas, t: float, cue, alpha: float) -> None:
    fit = ramp(t, cue.s(5) + 3.0, cue.e(6) - cue.s(5) - 3.5)
    model = (physics.step(OBS_X, 100 + 50 * fit, 30, 10 + 10 * fit, -0.4)
             + physics.cylinder(OBS_X, 300, 15, 5 * fit, -2.0))
    residual = OBS - model
    chi = float(np.sqrt(np.mean((residual / SIGMA) ** 2)))
    top = Panel(c, 7.7, 4.4, 7.2, 3.0, (0, 400), (-0.52, 0.08))
    top.axes("", "", yticks=(-0.4, -0.2, 0), alpha=alpha)
    _error_bars(top, OBS_X, OBS, alpha)
    top.plot(OBS_X, model, color=BLUE, lw=3.5, alpha=alpha)
    top.text(8, -0.44, "點：觀測 ± σ　藍線：剖面算出來的重力", size=12, color=MUTE, alpha=alpha)
    low = Panel(c, 7.7, 2.3, 7.2, 1.6, (0, 400), (-0.13, 0.13))
    low.axes("", "", yticks=(-0.1, 0, 0.1), alpha=alpha)
    low.fill([0, 400], -SIGMA, SIGMA, color=MUTE, alpha=0.25 * alpha)
    low.dots(OBS_X, np.clip(residual, -0.125, 0.125), color=RED if chi > 1.5 else GREEN, size=5, alpha=alpha)
    low.text(8, 0.1, "殘差（觀測 − 計算）", size=12, color=MUTE, alpha=alpha)
    xc = 200 + 190 * np.sin((t - cue.s(5)) * 0.6)  # 對照觀測與殘差的游標
    c.line([float(top.px(xc))] * 2, [low.y, top.y + top.h], color=BLUE, lw=1.2, ls=":", alpha=alpha)
    c.chip(13.7, 3.6, f"χ = {chi:.1f}", color=RED if chi > 1.5 else GREEN, size=16, w=2.0, h=0.55, alpha=alpha)
    c.text(7.7, 1.85, "χ ≈ 1，殘差沒有長段偏同一邊 → 可以停手", size=15, bold=True, color=GREEN,
           alpha=alpha * ramp(t, cue.s(7), 0.6))


def s6_practice(c: Canvas, t: float, cue) -> None:
    starts = [cue.s(k) for k in (1, 2, 3, 4, 5)]
    active = sum(t >= s for s in starts) - 1
    for k, name in enumerate(STEPS):
        shown = ramp(t, 0.5 + k * 0.5, 0.5)
        on = k == active
        y = 6.75 - k * 1.2
        c.rect(0.6, y, 5.4, 1.0, fc=BLUE if on else CARD, ec=BLUE if on else RULE, alpha=shown, radius=0.12)
        c.text(1.1, y + 0.5, str(k + 1), size=22, bold=True, ha="center", color="white" if on else MUTE, alpha=shown)
        c.text(1.6, y + 0.5, name, size=19, bold=on, color="white" if on else (MUTE if k > active else INK), alpha=shown)
    c.rect(AX, AY, AW, AH, fc=CARD, ec=RULE, radius=0.15, alpha=ramp(t, cue.s(1) - 0.3, 0.5))
    ends = starts[1:] + [cue.s(8)]
    alphas = [ramp(t, starts[k], 0.5) * (1 - ramp(t, ends[k] - 0.5, 0.5)) for k in range(5)]
    if alphas[0] > 0.01:
        loop_map(c, 7.2, 1.9, 7.6, 5.4, (t - cue.s(1)) / 7.0, alphas[0])
        c.text(7.0, 7.4, "回到基站，才能扣掉漂移和潮汐", size=16, bold=True, alpha=alphas[0])
    if alphas[1] > 0.01:
        _illus_chain(c, t, cue.s(2), alphas[1])
    if alphas[2] > 0.01:
        _illus_sigma(c, t, cue.s(3), alphas[2], "比 3σ 小的單點起伏，不必解釋")
    if alphas[3] > 0.01:
        _illus_sketch(c, t, cue.s(4), alphas[3])
    if alphas[4] > 0.01:
        _illus_fit(c, t, cue, alphas[4])
    last = ramp(t, cue.s(8), 0.5)
    if last > 0.01:
        _illus_sigma(c, t, cue.s(8) - 5.0, last, "整條線都在誤差內：「沒有可解釋的異常」也是結論")

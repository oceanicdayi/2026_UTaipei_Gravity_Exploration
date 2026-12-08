"""場景：從讀數到布蓋異常（緯度、自由空間、布蓋、地形修正與布蓋密度）。"""
from __future__ import annotations

import numpy as np

import physics
from canvas import (BLUE, CARD, GREEN, INK, MUTE, ORANGE, RED, ROCK, RULE, SKY, SOIL, SOIL2, Canvas,
                    Panel, ramp, window)

CORRECTIONS = ("緯度修正", "自由空間修正", "布蓋修正", "地形修正")
STARTS = (1, 4, 8, 11, 13)  # 各修正開始的台詞編號；最後一個是全部做完


def _sidebar(c: Canvas, t: float, cue) -> None:
    for k, name in enumerate(CORRECTIONS):
        shown = ramp(t, 0.8 + k * 0.9, 0.5)
        active = cue.s(STARTS[k]) <= t < cue.s(STARTS[k + 1])
        done = t >= cue.s(STARTS[k + 1])
        y = 6.75 - k * 0.95
        c.rect(0.6, y, 3.4, 0.78, fc=BLUE if active else CARD, ec=BLUE if active else RULE, alpha=shown,
               radius=0.1)
        mark = "✓" if done else str(k + 1)
        c.text(0.95, y + 0.39, mark, size=17, bold=True, ha="center", alpha=shown,
               color="white" if active else (GREEN if done else MUTE))
        c.text(1.3, y + 0.39, name, size=17, bold=active, alpha=shown, color="white" if active else INK)
    a = ramp(t, cue.s(15), 0.6)
    c.text(0.7, 3.3, "常見的布蓋密度 (g/cm³)", size=12, color=MUTE, alpha=a)
    for k, (value, where) in enumerate((("2.67", "地殼平均"), ("2.57", "台灣西南部"), ("2.0", "鬆散礫石層"))):
        ak = ramp(t, cue.s(15) + 0.5 + k * 3.0, 0.5)
        c.text(0.7, 2.8 - k * 0.5, value, size=17, bold=True, color=ORANGE, alpha=ak)
        c.text(1.6, 2.8 - k * 0.5, where, size=15, alpha=ak)


def _phase_latitude(c: Canvas, t: float, cue, alpha: float) -> None:
    cx, cy, a_axis, b_axis = 7.9, 4.65, 2.3, 1.9
    c.line([cx, cx], [cy - b_axis - 0.45, cy + b_axis + 0.45], color=MUTE, lw=1.5, ls="--", alpha=alpha)
    c.circle(cx, cy, a_axis, ry=b_axis, fc="#BFDBFE", ec=BLUE, alpha=alpha, lw=2.5)
    for k in range(5):  # 轉動的經線
        phase = (t * 0.45 + k * np.pi / 5) % np.pi
        c.circle(cx, cy, a_axis * abs(np.cos(phase)), ry=b_axis, fc="none", ec=BLUE, lw=1.2,
                 alpha=alpha * 0.45)
    c.line([cx - a_axis, cx + a_axis], [cy, cy], color=BLUE, lw=1.5, alpha=alpha * 0.7)
    c.text(cx + 0.15, cy - b_axis - 0.35, "自轉軸", size=12, color=MUTE, alpha=alpha)
    pulse = 0.04 * np.sin(t * 3)
    c.arrow(cx - a_axis - 1.0 + pulse, cy, cx - a_axis - 0.1 + pulse, cy, color=RED, lw=3.5, alpha=alpha)
    c.text(cx - a_axis - 0.6, cy + 0.65, "赤道\n978,033", size=14, color=RED, ha="center", bold=True, alpha=alpha)
    c.arrow(cx, cy + b_axis + 1.35 + pulse, cx, cy + b_axis + 0.1 + pulse, color=RED, lw=3.5, alpha=alpha)
    c.text(cx + 0.25, cy + b_axis + 0.95, "兩極 983,219", size=14, color=RED, bold=True, alpha=alpha)
    c.text(7.9, 2.0, "赤道：離地心較遠＋離心力最大 → 重力最小", size=15, ha="center", alpha=alpha * ramp(t, cue.s(1) + 3.0, 0.6))
    c.chip(7.9, 1.45, "相差約 5,200 mGal", color=RED, size=15, w=3.6, h=0.5,
           alpha=alpha * ramp(t, cue.s(1) + 9.0, 0.6))

    a = alpha * ramp(t, cue.s(2), 0.6)
    lats = np.linspace(0, 90, 91)
    excess = physics.normal_gravity(lats) - physics.normal_gravity(0)
    panel = Panel(c, 12.2, 3.2, 3.1, 3.5, (0, 90), (0, 5600))
    panel.axes("緯度 (°)", "", xticks=(0, 30, 60, 90), yticks=(0, 2500, 5000), alpha=a)
    c.text(11.3, 7.3, "正常重力公式 γ(φ)（GRS80）", size=14, bold=True, alpha=a)
    c.text(11.3, 6.92, "相對於赤道 (mGal)", size=11, color=MUTE, alpha=a)
    panel.plot(lats, excess, color=BLUE, lw=3.5, alpha=a)
    settle = ramp(t, cue.s(3), 1.2)
    lat = (45 + 40 * np.sin((t - cue.s(2)) * 0.8)) * (1 - settle) + 25 * settle
    here = float(physics.normal_gravity(lat) - physics.normal_gravity(0))
    panel.dots([lat], [here], color=RED, size=11, alpha=a, edge="white")
    c.text(11.3, 2.0, "台灣（約 25°N）\n往北 1 km ≈ +0.6 mGal", size=15, color=RED, bold=True,
           alpha=alpha * ramp(t, cue.s(3), 0.6))


def _phase_freeair(c: Canvas, t: float, cue, alpha: float) -> None:
    tower = alpha * (1 - ramp(t, cue.s(6) - 0.4, 0.5))
    if tower > 0.01:
        ground, unit = 2.3, 1.4
        height = 1.5 - 1.5 * np.cos((t - cue.s(4)) * 0.75)
        c.rect(4.5, 1.4, 5.3, ground - 1.4, fc=SOIL, alpha=tower)
        c.line([4.5, 9.8], [ground, ground], color=ROCK, lw=3, alpha=tower)
        c.line([5.8, 5.8], [ground, ground + 3.3 * unit], color=INK, lw=2.5, alpha=tower)
        for m in range(4):
            c.line([5.65, 5.95], [ground + m * unit] * 2, color=INK, lw=2, alpha=tower)
            c.text(5.5, ground + m * unit, f"{m} m", size=13, color=MUTE, ha="right", alpha=tower)
        y = ground + height * unit
        c.line([5.8, 8.2], [y, y], color=INK, lw=3, alpha=tower)
        c.rect(6.6, y, 0.9, 0.6, fc=BLUE, alpha=tower, radius=0.06)
        c.text(8.35, y + 0.1, f"h = {height:.2f} m", size=15, alpha=tower)
        c.card(10.2, 4.9, 5.1, 2.7, alpha=tower, accent=BLUE)
        c.text(10.55, 7.15, "自由空間修正", size=19, bold=True, alpha=tower)
        c.text(10.55, 6.55, "每升高 1 m：−0.3086 mGal", size=16, alpha=tower)
        c.text(10.55, 5.55, f"Δg = {-physics.FREE_AIR * height:+.3f} mGal", size=24, bold=True, color=BLUE,
               alpha=tower)
        a = tower * ramp(t, cue.s(5), 0.6)
        c.card(10.2, 2.6, 5.1, 1.9, alpha=a, accent=RED)
        c.text(10.55, 3.95, "高程差 1 cm ≈ 0.003 mGal", size=18, bold=True, alpha=a)
        c.text(10.55, 3.2, "高程一定要量準", size=16, color=RED, alpha=a)
    back = alpha * ramp(t, cue.s(6), 0.5)
    if back > 0.01:
        data = physics.field_data()
        stations, values = data["stations"][:-1], data["corrected"][:-1]
        panel = Panel(c, 5.6, 2.3, 4.6, 4.6, (-2, 28), (-0.21, 0.03))
        panel.axes("測點編號", "相對基站 (mGal)", xticks=(0, 10, 20), yticks=(-0.2, -0.1, 0), alpha=back)
        c.text(5.6, 7.3, "12 月 2 日的測線（漂移修正後）", size=15, bold=True, alpha=back)
        panel.plot(stations, values, color=RULE, lw=2, alpha=back)
        panel.dots(stations, values, color=INK, size=7, alpha=back)
        k = int((t - cue.s(6)) * 3) % len(stations)
        panel.dots([stations[k]], [values[k]], color=BLUE, size=12, alpha=back, edge="white")
        c.card(10.8, 4.6, 4.5, 2.4, alpha=back, accent=BLUE)
        c.text(11.15, 6.5, "降了約 0.18 mGal", size=19, bold=True, alpha=back)
        c.text(11.15, 5.85, "0.18 ÷ 0.3086 ≈ 0.6 m", size=17, color=BLUE, alpha=back)
        c.text(11.15, 5.2, "不到 1 m 的高程差就夠", size=15, alpha=back)
        a = back * ramp(t, cue.s(7), 0.6)
        c.card(10.8, 2.5, 4.5, 1.6, alpha=a, accent=RED)
        c.text(11.15, 3.3, "沒有高程，\n無法解釋這條曲線", size=17, bold=True, color=RED, alpha=a)


def _phase_bouguer(c: Canvas, t: float, cue, alpha: float) -> None:
    datum = 2.6
    thick = 1.9 + 0.3 * np.sin((t - cue.s(8)) * 0.9)
    c.rect(4.5, 1.4, 5.6, datum - 1.4, fc=SOIL, alpha=alpha)
    c.rect(4.5, datum, 5.6, thick, fc=SOIL2, ec=ROCK, alpha=alpha * ramp(t, cue.s(8) + 3.0, 0.8))
    c.line([4.5, 10.1], [datum, datum], color=INK, lw=2, ls="--", alpha=alpha)
    c.text(4.65, datum - 0.28, "基準面", size=13, color=MUTE, alpha=alpha)
    top = datum + thick
    c.line([4.5, 10.1], [top, top], color=ROCK, lw=3, alpha=alpha)
    c.rect(6.85, top, 0.9, 0.6, fc=BLUE, alpha=alpha, radius=0.06)
    c.text(7.3, top + 0.9, "測點", size=14, ha="center", alpha=alpha)
    a = alpha * ramp(t, cue.s(8) + 4.5, 0.6)
    c.arrow(7.3, top - 0.1, 7.3, datum + 0.25, color=RED, lw=3.5, alpha=a)
    c.text(7.5, datum + thick / 2, "岩層的引力", size=15, color=RED, bold=True, alpha=a)
    c.arrow(5.3, datum + thick / 2, 4.6, datum + thick / 2, color=MUTE, alpha=a)
    c.arrow(9.3, datum + thick / 2 - 0.5, 10.0, datum + thick / 2 - 0.5, color=MUTE, alpha=a)
    c.text(5.4, datum + thick / 2, "厚度 h", size=14, color=INK, alpha=a)
    c.text(4.5, 7.4, "把測點下方的岩層當成無限大的平板", size=16, alpha=alpha * ramp(t, cue.s(9), 0.6))
    rows = ((cue.s(8) + 1.0, "布蓋修正 = 2πG·ρ·h", "= 0.0419 × ρ × h　(mGal；ρ: g/cm³，h: m)", BLUE),
            (cue.s(9) + 3.0, "ρ = 2.67 → 每公尺 0.112 mGal", "", ORANGE),
            (cue.s(10), "自由空間 − 布蓋", "0.309 − 0.112 ≈ 0.2 mGal／m", GREEN))
    for k, (start, head, body, color) in enumerate(rows):
        a = alpha * ramp(t, start, 0.6)
        y = 5.75 - k * 1.75
        c.card(10.5, y, 4.9, 1.5, alpha=a, accent=color)
        c.text(10.85, y + (1.0 if body else 0.75), head, size=17, bold=True, alpha=a)
        c.text(10.85, y + 0.42, body, size=12 if k == 0 else 16, color=MUTE if k == 0 else color, alpha=a)


def _phase_terrain(c: Canvas, t: float, cue, alpha: float) -> None:
    ground, station = 3.3, 9.9
    xs = np.linspace(4.5, 15.3, 260)
    hill = ramp(t, cue.s(11) + 1.5, 1.2)
    valley = ramp(t, cue.s(11) + 5.6, 1.2)
    profile = ground + 2.1 * hill * np.exp(-((xs - 6.9) / 0.95) ** 2) - 1.45 * valley * np.exp(-((xs - 13.0) / 0.85) ** 2)
    c.poly(np.concatenate([xs, [15.3, 4.5]]), np.concatenate([profile, [1.4, 1.4]]), fc=SOIL, alpha=alpha)
    c.line(xs, profile, color=ROCK, lw=3, alpha=alpha)
    c.line([11.4, 14.6], [ground, ground], color=MUTE, lw=1.5, ls="--", alpha=alpha * valley)
    c.rect(station - 0.45, ground, 0.9, 0.6, fc=BLUE, alpha=alpha, radius=0.06)
    c.text(station, ground - 0.35, "測點", size=14, ha="center", alpha=alpha)
    pulse = 0.5 + 0.5 * np.sin(t * 3.5)
    c.arrow(station - 0.5, ground + 0.45, station - 0.5 - (1.6 + 0.15 * pulse), ground + 0.45 + (0.75 + 0.07 * pulse),
            color=ORANGE, lw=3.5, alpha=alpha * hill)
    c.text(6.9, ground + 2.55, "山：把重錘往上拉", size=16, color=ORANGE, bold=True, ha="center", alpha=alpha * hill)
    c.text(13.0, ground - 0.55, "缺少的質量", size=13, color=MUTE, ha="center", alpha=alpha * valley)
    c.text(13.0, ground + 0.5, "谷：少了向下的引力", size=16, color=ORANGE, bold=True, ha="center",
           alpha=alpha * valley)
    a = alpha * ramp(t, cue.s(12), 0.6)
    c.card(6.0, 6.5, 8.6, 1.25, alpha=a, accent=GREEN)
    c.text(6.35, 7.12, "山或谷，都讓讀數變小 → 地形修正永遠是正的", size=18, bold=True, alpha=a)
    c.text(6.35, 6.72, "平地常可省略；地形起伏大時一定要做", size=13, color=MUTE, alpha=a)


def _phase_formula(c: Canvas, t: float, cue, alpha: float) -> None:
    terms = (("觀測重力", INK), ("− 正常重力", BLUE), ("+ 自由空間", BLUE), ("− 布蓋", BLUE), ("+ 地形", BLUE))
    c.text(9.9, 6.9, "布蓋異常 =", size=28, bold=True, ha="center", alpha=alpha)
    for k, (name, color) in enumerate(terms):
        a = alpha * ramp(t, cue.s(13) + 0.4 + k * 0.75, 0.5)
        c.chip(5.55 + k * 2.18, 5.55, name, color=color, size=15, w=2.05, h=0.75, alpha=a, filled=k > 0)
    a = alpha * ramp(t, cue.s(13) + 4.6, 0.6)
    drift = 0.12 * np.sin(t * 2.2)
    c.arrow(9.9, 4.85 + drift, 9.9, 4.15 + drift, color=GREEN, lw=3.5, alpha=a)
    c.card(6.2, 2.5, 7.4, 1.4, alpha=a, accent=GREEN)
    c.text(9.9, 3.2, "反映地下密度的橫向變化", size=22, bold=True, ha="center", color=GREEN, alpha=a)


def _density_at(t: float, cue) -> float:
    low = ramp(t, cue.s(16) + 0.2, 1.5)
    high = ramp(t, cue.s(16) + 4.6, 1.8)
    return 2.3 + 0.03 * np.sin(t * 0.9) * (1 - low) - 0.4 * low + 0.8 * high


def _phase_density(c: Canvas, t: float, cue, alpha: float) -> None:
    xs = np.linspace(0, 10, 200)
    terrain = 12 + 60 * np.exp(-((xs - 4.0) / 1.5) ** 2)
    true_anomaly = 0.35 * np.exp(-((xs - 7.4) / 0.55) ** 2)
    rho = _density_at(t, cue)
    anomaly = true_anomaly + (2.3 - rho) * physics.TWO_PI_G * terrain
    c.text(5.4, 7.55, f"布蓋密度 ρ = {rho:.2f} g/cm³", size=20, bold=True, alpha=alpha)
    c.line([10.9, 15.0], [7.55, 7.55], color=RULE, lw=5, alpha=alpha)
    knob = 10.9 + 4.1 * (rho - 1.8) / 1.0
    c.circle(knob, 7.55, 0.17, fc=ORANGE, ec="white", alpha=alpha, lw=2)
    c.text(10.9, 7.22, "1.8", size=11, color=MUTE, ha="center", alpha=alpha)
    c.text(15.0, 7.22, "2.8", size=11, color=MUTE, ha="center", alpha=alpha)
    top = Panel(c, 5.4, 5.35, 9.8, 1.55, (0, 10), (0, 85))
    top.axes("", "", yticks=(0, 60), alpha=alpha)
    top.fill(xs, 0, terrain, color=SOIL2, alpha=alpha)
    top.plot(xs, terrain, color=ROCK, lw=2.5, alpha=alpha)
    top.text(0.2, 70, "地形高程 (m)", size=12, color=MUTE, alpha=alpha)
    bottom = Panel(c, 5.4, 1.6, 9.8, 3.35, (0, 10), (-1.5, 1.5))
    bottom.axes("", "", yticks=(-1, 0, 1), alpha=alpha)
    bottom.text(0.2, 1.25, "算出來的布蓋異常 (mGal)", size=12, color=MUTE, alpha=alpha)
    bottom.plot(xs, true_anomaly, color=GREEN, lw=2, ls="--", alpha=alpha)
    bottom.plot(xs, anomaly, color=BLUE, lw=3.5, alpha=alpha)
    if rho < 2.2:
        note, color = "ρ 選太小：跟著地形一起變高", RED
    elif rho > 2.4:
        note, color = "ρ 選太大：和地形相反", RED
    else:
        note, color = "ρ 合適：只剩真正的異常（綠色虛線）", GREEN
    bottom.text(9.8, -1.2, note, size=16, color=color, bold=True, ha="right", alpha=alpha)


def s4_space(c: Canvas, t: float, cue) -> None:
    _sidebar(c, t, cue)
    c.text(9.9, 4.8, "同一個時刻，不同的位置，\n重力也不一樣", size=26, bold=True, ha="center",
           alpha=window(t, 0.6, cue.s(1) - 0.3))
    phases = ((_phase_latitude, 1, 4), (_phase_freeair, 4, 8), (_phase_bouguer, 8, 11),
              (_phase_terrain, 11, 13), (_phase_formula, 13, 14))
    for draw, first, after in phases:
        alpha = ramp(t, cue.s(first), 0.5) * (1 - ramp(t, cue.s(after) - 0.5, 0.5))
        if alpha > 0.01:
            draw(c, t, cue, alpha)
    alpha = ramp(t, cue.s(14), 0.5)
    if alpha > 0.01:
        _phase_density(c, t, cue, alpha)

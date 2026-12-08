"""畫面用的畫布：16 × 9 單位的座標，後畫的蓋在先畫的上面。"""
from __future__ import annotations

from typing import Sequence

import matplotlib
import numpy as np
from matplotlib import colors as mcolors
from matplotlib import patches
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

matplotlib.rcParams["font.family"] = ["Microsoft JhengHei", "DejaVu Sans"]
matplotlib.rcParams["axes.unicode_minus"] = False

WIDTH_PX, HEIGHT_PX, DPI = 1280, 720, 100
W, H = 16.0, 9.0

BG = "#F7F5F0"
INK = "#1F2937"
MUTE = "#6B7280"
RULE = "#D1D5DB"
CARD = "#FFFFFF"
BLUE = "#2563EB"
ORANGE = "#EA580C"
GREEN = "#059669"
RED = "#DC2626"
PURPLE = "#7C3AED"
SOIL = "#E9DCC7"
SOIL2 = "#D8C4A4"
ROCK = "#B59F82"
DENSE = "#9A3412"
LIGHT = "#93C5FD"
SKY = "#EAF2FB"


def smooth(x: float) -> float:
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ramp(t: float, start: float, duration: float = 0.6) -> float:
    """t 在 start 之後 duration 秒內由 0 平滑升到 1。"""
    return smooth((t - start) / duration)


def window(t: float, start: float, end: float, fade: float = 0.5) -> float:
    """在 [start, end] 之間為 1，兩端淡入淡出。"""
    return ramp(t, start, fade) * (1 - ramp(t, end, fade))


def mix(a: str, b: str, k: float) -> tuple[float, float, float]:
    """顏色 a 到 b 的線性內插。"""
    ra, rb = np.array(mcolors.to_rgb(a)), np.array(mcolors.to_rgb(b))
    return tuple(ra + (rb - ra) * min(max(k, 0.0), 1.0))


class Canvas:
    def __init__(self) -> None:
        self.fig = Figure(figsize=(WIDTH_PX / DPI, HEIGHT_PX / DPI), dpi=DPI)
        self._agg = FigureCanvasAgg(self.fig)
        self.ax = self.fig.add_axes((0, 0, 1, 1))
        self._z = 0

    def begin(self) -> None:
        self.ax.clear()
        self.ax.set_xlim(0, W)
        self.ax.set_ylim(0, H)
        self.ax.axis("off")
        self.fig.patch.set_facecolor(BG)
        self._z = 0

    def frame(self) -> bytes:
        self._agg.draw()
        return np.asarray(self._agg.buffer_rgba())[:, :, :3].tobytes()

    def _next(self) -> int:
        self._z += 1
        return self._z

    def text(self, x: float, y: float, s: str, size: float = 18, color=INK, ha: str = "left",
             va: str = "center", alpha: float = 1.0, bold: bool = False, rotation: float = 0) -> None:
        if alpha <= 0.01 or not s:
            return
        self.ax.text(x, y, s, fontsize=size, color=color, ha=ha, va=va, alpha=min(alpha, 1.0),
                     fontweight="bold" if bold else "normal", rotation=rotation,
                     zorder=self._next(), linespacing=1.35)

    def line(self, xs: Sequence[float], ys: Sequence[float], color=INK, lw: float = 2.0,
             alpha: float = 1.0, ls: str = "-") -> None:
        if alpha <= 0.01 or len(xs) < 2:
            return
        self.ax.plot(xs, ys, color=color, lw=lw, alpha=min(alpha, 1.0), ls=ls, zorder=self._next(),
                     solid_capstyle="round", solid_joinstyle="round")

    def dots(self, xs: Sequence[float], ys: Sequence[float], color=INK, size: float = 7,
             alpha: float = 1.0, edge=None) -> None:
        if alpha <= 0.01 or len(xs) == 0:
            return
        self.ax.plot(xs, ys, ls="", marker="o", ms=size, color=color, alpha=min(alpha, 1.0),
                     mec=edge or color, mew=1.5, zorder=self._next())

    def poly(self, xs: Sequence[float], ys: Sequence[float], fc=SOIL, ec=None, alpha: float = 1.0,
             lw: float = 1.5, ls: str = "-") -> None:
        if alpha <= 0.01:
            return
        self.ax.add_patch(patches.Polygon(np.column_stack([xs, ys]), closed=True, fc=fc,
                                          ec=ec if ec else "none", lw=lw, ls=ls,
                                          alpha=min(alpha, 1.0), zorder=self._next()))

    def rect(self, x: float, y: float, w: float, h: float, fc=CARD, ec=None, alpha: float = 1.0,
             radius: float = 0.0, lw: float = 1.5) -> None:
        if alpha <= 0.01 or w <= 0 or h <= 0:
            return
        radius = min(radius, w / 2, h / 2)
        if radius > 0:
            patch = patches.FancyBboxPatch((x + radius, y + radius), w - 2 * radius, h - 2 * radius,
                                           boxstyle=f"round,pad={radius}", fc=fc, mutation_aspect=1,
                                           ec=ec if ec else "none", lw=lw)
        else:
            patch = patches.Rectangle((x, y), w, h, fc=fc, ec=ec if ec else "none", lw=lw)
        patch.set_alpha(min(alpha, 1.0))
        patch.set_zorder(self._next())
        self.ax.add_patch(patch)

    def circle(self, x: float, y: float, r: float, fc=DENSE, ec=None, alpha: float = 1.0,
               lw: float = 1.5, ls: str = "-", ry: float | None = None) -> None:
        if alpha <= 0.01 or r <= 0:
            return
        self.ax.add_patch(patches.Ellipse((x, y), 2 * r, 2 * (ry if ry is not None else r), fc=fc,
                                          ec=ec if ec else "none", lw=lw, ls=ls,
                                          alpha=min(alpha, 1.0), zorder=self._next()))

    def arrow(self, x0: float, y0: float, x1: float, y1: float, color=INK, lw: float = 2.2,
              alpha: float = 1.0, head: float = 16) -> None:
        if alpha <= 0.01 or (abs(x1 - x0) + abs(y1 - y0)) < 0.03:
            return
        self.ax.annotate("", xy=(x1, y1), xytext=(x0, y0), zorder=self._next(),
                         arrowprops=dict(arrowstyle="-|>", color=color, lw=lw, alpha=min(alpha, 1.0),
                                         mutation_scale=head, shrinkA=0, shrinkB=0))

    def card(self, x: float, y: float, w: float, h: float, alpha: float = 1.0, accent=None) -> None:
        self.rect(x, y, w, h, fc=CARD, ec=RULE, alpha=alpha, radius=0.12)
        if accent:
            self.rect(x, y + 0.1, 0.09, h - 0.2, fc=accent, alpha=alpha)

    def chip(self, x: float, y: float, s: str, color=BLUE, alpha: float = 1.0, size: float = 16,
             filled: bool = True, w: float | None = None, h: float = 0.62) -> None:
        """以 (x, y) 為中心的圓角標籤。"""
        width = w if w is not None else 0.3 * len(s) * size / 16 + 0.6
        self.rect(x - width / 2, y - h / 2, width, h, fc=color if filled else CARD,
                  ec=color, alpha=alpha, radius=h / 2)
        self.text(x, y - 0.01, s, size=size, color="white" if filled else color, ha="center",
                  alpha=alpha, bold=True)


class Panel:
    """畫布上的一塊資料圖：把資料座標換成畫布座標。"""

    def __init__(self, c: Canvas, x: float, y: float, w: float, h: float,
                 xlim: tuple[float, float], ylim: tuple[float, float]) -> None:
        self.c, self.x, self.y, self.w, self.h = c, x, y, w, h
        self.xlim, self.ylim = xlim, ylim

    def px(self, v):
        return self.x + (np.asarray(v, dtype=float) - self.xlim[0]) / (self.xlim[1] - self.xlim[0]) * self.w

    def py(self, v):
        return self.y + (np.asarray(v, dtype=float) - self.ylim[0]) / (self.ylim[1] - self.ylim[0]) * self.h

    def axes(self, xlabel: str = "", ylabel: str = "", xticks: Sequence[float] = (),
             yticks: Sequence[float] = (), alpha: float = 1.0, zero: bool = True,
             fmt: str = "{:g}", size: float = 12, xfmt: str = "{:g}") -> None:
        c = self.c
        c.rect(self.x, self.y, self.w, self.h, fc=CARD, ec=RULE, alpha=alpha, lw=1.2)
        if zero and self.ylim[0] < 0 < self.ylim[1]:
            y0 = float(self.py(0))
            c.line([self.x, self.x + self.w], [y0, y0], color=RULE, lw=1.2, alpha=alpha, ls="--")
        for v in xticks:
            xv = float(self.px(v))
            c.line([xv, xv], [self.y, self.y - 0.08], color=MUTE, lw=1.2, alpha=alpha)
            c.text(xv, self.y - 0.25, xfmt.format(v), size=size, color=MUTE, ha="center", alpha=alpha)
        for v in yticks:
            yv = float(self.py(v))
            c.line([self.x, self.x - 0.08], [yv, yv], color=MUTE, lw=1.2, alpha=alpha)
            c.text(self.x - 0.15, yv, fmt.format(v), size=size, color=MUTE, ha="right", alpha=alpha)
        if xlabel:
            c.text(self.x + self.w / 2, self.y - (0.58 if xticks else 0.25), xlabel, size=size + 1,
                   color=MUTE, ha="center", alpha=alpha)
        if ylabel:
            c.text(self.x - (0.95 if yticks else 0.25), self.y + self.h / 2, ylabel, size=size + 1,
                   color=MUTE, ha="center", alpha=alpha, rotation=90)

    def plot(self, xs, ys, color=BLUE, lw: float = 3.0, alpha: float = 1.0, ls: str = "-",
             upto: float = 1.0) -> None:
        """upto：只畫前面這個比例（0–1），用來做「逐漸畫出」。"""
        xs, ys = np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)
        n = int(round(len(xs) * min(max(upto, 0.0), 1.0)))
        if n < 2:
            return
        ys = np.clip(ys[:n], *self.ylim)
        self.c.line(self.px(xs[:n]), self.py(ys), color=color, lw=lw, alpha=alpha, ls=ls)

    def dots(self, xs, ys, color=INK, size: float = 7, alpha: float = 1.0, edge=None) -> None:
        self.c.dots(self.px(xs), self.py(ys), color=color, size=size, alpha=alpha, edge=edge)

    def fill(self, xs, y1, y2, color=BLUE, alpha: float = 0.2) -> None:
        xs = np.asarray(xs, dtype=float)
        y1 = np.clip(np.broadcast_to(np.asarray(y1, dtype=float), xs.shape), *self.ylim)
        y2 = np.clip(np.broadcast_to(np.asarray(y2, dtype=float), xs.shape), *self.ylim)
        self.c.poly(np.concatenate([self.px(xs), self.px(xs)[::-1]]),
                    np.concatenate([self.py(y1), self.py(y2)[::-1]]), fc=color, alpha=alpha)

    def text(self, xv: float, yv: float, s: str, dx: float = 0.0, dy: float = 0.0, **kw) -> None:
        self.c.text(float(self.px(xv)) + dx, float(self.py(yv)) + dy, s, **kw)

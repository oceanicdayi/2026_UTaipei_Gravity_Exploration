"""影片裡用到的重力公式與 12/2 實習資料。

長度用公尺、密度差用 g/cm³、重力用 mGal（和作業二的 Excel 一致）。
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from build_gravity_csv import READ_INTERVAL_S, VISITS  # noqa: E402

TWO_G = 0.01335          # 2G，斷層階梯
TWO_PI_G = 0.04194       # 2πG，水平圓柱、無限平板
FOUR_THIRDS_PI_G = 0.02796  # (4/3)πG，球
FREE_AIR = 0.3086        # mGal/m


def sphere(x, x0: float, z: float, radius: float, drho: float):
    return FOUR_THIRDS_PI_G * drho * radius**3 * z / ((np.asarray(x) - x0) ** 2 + z**2) ** 1.5


def cylinder(x, x0: float, z: float, radius: float, drho: float):
    return TWO_PI_G * drho * radius**2 * z / ((np.asarray(x) - x0) ** 2 + z**2)


def step(x, x0: float, z: float, throw: float, drho: float):
    return TWO_G * drho * throw * (np.pi / 2 + np.arctan((np.asarray(x) - x0) / z))


def normal_gravity(lat_deg):
    """GRS80 正常重力（mGal）。"""
    s2 = np.sin(np.radians(lat_deg)) ** 2
    return 978032.67715 * (1 + 0.0052790414 * s2 + 0.0000232718 * s2**2
                           + 0.0000001262 * s2**3 + 0.0000000007 * s2**4)


def _seconds(hms: str) -> int:
    h, m, s = (int(p) for p in hms.split(":"))
    return h * 3600 + m * 60 + s


def field_data() -> dict[str, np.ndarray]:
    """12/2 實習：每次設站的中間時間（分）、平均讀數、漂移修正後相對基站的值。"""
    mid_offset = (len(VISITS[0][4]) - 1) * READ_INTERVAL_S / 2
    start = _seconds(VISITS[0][3]) + mid_offset
    minutes = np.array([(_seconds(v[3]) + mid_offset - start) / 60 for v in VISITS])
    means = np.array([float(np.mean(v[4])) for v in VISITS])
    stations = np.array([int(v[1]) for v in VISITS])
    rate = (means[-1] - means[0]) / (minutes[-1] - minutes[0])  # mGal/分：漂移＋潮汐
    corrected = means - means[0] - rate * minutes
    return {"minutes": minutes, "means": means, "stations": stations,
            "rate": np.array(rate), "corrected": corrected}

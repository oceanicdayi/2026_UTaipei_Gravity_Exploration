"""把 1202 重力量測實驗的手寫紀錄表（兩張照片）轉成 CSV。

讀數是人工從照片逐格判讀後鍵入的；判讀沒把握的格子在 NOTES 註記，
輸出時寫進「備註」欄，使用前請對照原始照片。

用法：python scripts/build_gravity_csv.py
輸出：data/1202重力量測_讀數.csv（每次讀數一列）
      data/1202重力量測_測站平均.csv（每次設站一列）
"""
from __future__ import annotations

import csv
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data"
PHOTO_1 = "1202重力量測實驗數據-1.jpg"
PHOTO_2 = "1202重力量測實驗數據-2.jpg"
READ_INTERVAL_S = 30

# (設站序, 測點編號, 照片, 第一筆時間 hh:mm:ss, 五筆重力讀數)
# 時間照紀錄表原樣（儀器顯示時間，每 30 秒一筆）。
VISITS: tuple[tuple[int, str, str, str, tuple[float, ...]], ...] = (
    (1, "0", PHOTO_1, "01:53:43", (2446.4696, 2446.4776, 2446.4840, 2446.4801, 2446.4737)),
    (2, "2", PHOTO_1, "01:59:59", (2446.4409, 2446.4440, 2446.4391, 2446.4394, 2446.4403)),
    (3, "4", PHOTO_1, "02:05:46", (2446.4371, 2446.4356, 2446.4429, 2446.4447, 2446.4402)),
    (4, "6", PHOTO_1, "02:11:29", (2446.4274, 2446.4249, 2446.4263, 2446.4272, 2446.4325)),
    (5, "8", PHOTO_1, "02:18:23", (2446.4163, 2446.4266, 2446.4231, 2446.4249, 2446.4251)),
    (6, "10", PHOTO_1, "02:24:23", (2446.4132, 2446.4195, 2446.4161, 2446.4223, 2446.4115)),
    (7, "12", PHOTO_1, "02:31:20", (2446.4206, 2446.4077, 2446.4197, 2446.4101, 2446.4109)),
    (8, "14", PHOTO_1, "02:38:34", (2446.3934, 2446.3890, 2446.4087, 2446.3996, 2446.3913)),
    (9, "16", PHOTO_1, "02:44:42", (2446.3823, 2446.3723, 2446.3773, 2446.3746, 2446.3822)),
    (10, "18", PHOTO_1, "02:50:38", (2446.3606, 2446.3646, 2446.3675, 2446.3961, 2446.3664)),
    (11, "20", PHOTO_2, "02:57:03", (2446.3445, 2446.3405, 2446.3402, 2446.3469, 2446.3440)),
    (12, "22", PHOTO_2, "03:02:40", (2446.3185, 2446.3095, 2446.3122, 2446.3300, 2446.3160)),
    (13, "24", PHOTO_2, "03:09:35", (2446.3039, 2446.3037, 2446.3047, 2446.2996, 2446.3037)),
    (14, "26", PHOTO_2, "03:15:39", (2446.2985, 2446.2932, 2446.2990, 2446.3022, 2446.2950)),
    (15, "0", PHOTO_2, "03:25:22", (2446.4817, 2446.4802, 2446.4811, 2446.4829, 2446.4803)),
)

# (設站序, 讀次) -> 判讀備註
NOTES: dict[tuple[int, int], str] = {
    (2, 2): "末位被格線遮住，只看得出 2446.444x，暫記 0",
    (5, 1): "照片寫 .4163，與同站其餘讀數差約 0.009，可能是 .4263 的筆誤",
    (6, 1): "原寫數字劃掉，上方改寫為 .4132",
    (8, 1): "末兩位字跡重疊，判讀為 34，不確定",
    (10, 4): "照片寫 .3961，與同站其餘讀數差約 0.03，可能是 .3661 的筆誤",
    (14, 3): "末位有塗改，只看得出 2446.299x，暫記 0",
}


def add_seconds(hms: str, seconds: int) -> str:
    h, m, s = (int(part) for part in hms.split(":"))
    total = h * 3600 + m * 60 + s + seconds
    return f"{total // 3600:02d}:{total % 3600 // 60:02d}:{total % 60:02d}"


def reading_rows() -> list[list[object]]:
    rows: list[list[object]] = []
    for seq, station, photo, start, values in VISITS:
        for k, value in enumerate(values, start=1):
            time = add_seconds(start, (k - 1) * READ_INTERVAL_S)
            rows.append([seq, station, k, time, f"{value:.4f}", photo, NOTES.get((seq, k), "")])
    return rows


def station_rows() -> list[list[object]]:
    rows: list[list[object]] = []
    for seq, station, _photo, start, values in VISITS:
        mid = add_seconds(start, (len(values) - 1) * READ_INTERVAL_S // 2)
        flagged = sum(1 for k in range(1, len(values) + 1) if (seq, k) in NOTES)
        rows.append([
            seq, station, mid, len(values),
            f"{statistics.fmean(values):.5f}",
            f"{statistics.median(values):.4f}",
            f"{statistics.stdev(values):.5f}",
            flagged,
        ])
    return rows


def write_csv(path: Path, header: list[str], rows: list[list[object]]) -> None:
    # utf-8-sig：Excel 直接開啟中文不會亂碼
    with path.open("w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(header)
        writer.writerows(rows)


def main() -> None:
    OUT_DIR.mkdir(exist_ok=True)
    write_csv(
        OUT_DIR / "1202重力量測_讀數.csv",
        ["設站序", "測點編號", "讀次", "時間", "重力讀數_mGal", "來源照片", "備註"],
        reading_rows(),
    )
    write_csv(
        OUT_DIR / "1202重力量測_測站平均.csv",
        ["設站序", "測點編號", "中間時間", "讀數筆數", "平均_mGal", "中位數_mGal", "標準差_mGal", "存疑讀數筆數"],
        station_rows(),
    )
    print(f"寫出 {len(reading_rows())} 筆讀數、{len(station_rows())} 次設站 -> {OUT_DIR}")


if __name__ == "__main__":
    main()

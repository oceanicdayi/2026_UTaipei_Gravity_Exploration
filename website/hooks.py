"""MkDocs 建置掛鉤：把專案裡的資料帶進網站，並擋下不能公開的檔案。

- 12/2 實習的每站平均（data/ 的 CSV）轉成互動元件讀的 JavaScript。
- 教學影片與發給學生的作業壓縮檔放到 downloads/。
- 建置完檢查輸出目錄：路徑（含資料夾名、壓縮檔內的檔名）出現「解答」「評分」就中止。
  這只比對名稱：改了檔名的解答檔擋不住，內容仍要靠人把關。
"""
from __future__ import annotations

import csv
import io
import json
import zipfile
from pathlib import Path

from mkdocs.config.defaults import MkDocsConfig
from mkdocs.exceptions import PluginError
from mkdocs.structure.files import File, Files

PROJECT = Path(__file__).resolve().parent.parent
FIELD_CSV = PROJECT / "data" / "1202重力量測_測站平均.csv"
FIELD_JS_URI = "assets/js/data-field1202.js"
DOWNLOADS = {
    "downloads/gravity-trailer.mp4": PROJECT / "video" / "flow_trailer" / "out" / "重力探勘_前導短片_720p.mp4",
    "downloads/gravity-intro.mp4": PROJECT / "video" / "out" / "重力探勘_十分鐘入門.mp4",
    "downloads/作業一_學生版.zip": PROJECT / "作業一_學生版.zip",
    "downloads/作業二_野外測線作業.zip": PROJECT / "作業二_野外測線作業.zip",
}
HW1_DOCX = PROJECT / "作業一_學生版" / "作業一說明.docx"
HW2_DOCX = PROJECT / "作業二_野外測線作業" / "作業二說明.docx"
SLIDE_IMAGES = PROJECT / "簡報擷取" / "images"
# 作業說明（學生版）裡的圖，直接從 docx 取出，不另存一份。
DOCX_FIGURES = {
    "assets/hw/hw1-fig1.png": (HW1_DOCX, "word/media/image3.png"),
    "assets/hw/hw1-fig2.png": (HW1_DOCX, "word/media/image1.png"),
    "assets/hw/hw1-fig3.png": (HW1_DOCX, "word/media/image2.png"),
    "assets/hw/hw1-fig4.png": (HW1_DOCX, "word/media/image4.png"),
    "assets/hw/hw2-figA.png": (HW2_DOCX, "word/media/image2.png"),
    "assets/hw/hw2-figB.png": (HW2_DOCX, "word/media/image1.png"),
}
# 簡報裡課程自製的 Excel 範本截圖。
SLIDE_FIGURES = {
    "assets/hw/hw1-excel.png": SLIDE_IMAGES / "s45_01.png",
    "assets/hw/hw2-excel.png": SLIDE_IMAGES / "s47_01.png",
}
FORBIDDEN_WORDS = ("解答", "評分")
# zip 沒標 UTF-8 時，檔名可能是這些編碼之一（台灣的 Windows 多半是 cp950）。
LEGACY_ENCODINGS = ("utf-8", "cp950", "gbk")
ZIP_UTF8_FLAG = 0x800
MAX_ZIP_DEPTH = 3


def _minutes(clock: str) -> float:
    try:
        hours, minutes, seconds = (int(part) for part in clock.split(":"))
    except ValueError as error:
        raise PluginError(f"時間「{clock}」不是 時:分:秒 的格式") from error
    return hours * 60 + minutes + seconds / 60


def field_data_script(csv_path: Path) -> str:
    """把每站平均整理成 window.GRAV_FIELD_1202（測站名稱、經過分鐘、平均讀數）。"""
    with csv_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) < 2:
        raise PluginError(f"{csv_path.name} 的資料不到兩列，無法做漂移修正的例子")
    start = _minutes(rows[0]["中間時間"])
    last = len(rows) - 1
    stations = [
        f"測點 {row['測點編號']}" + ("（基站）" if i == 0 else "（回基站）" if i == last else "")
        for i, row in enumerate(rows)
    ]
    data = {
        "stations": stations,
        "minutes": [round(_minutes(row["中間時間"]) - start, 2) for row in rows],
        "means": [float(row["平均_mGal"]) for row in rows],
    }
    return "window.GRAV_FIELD_1202 = Object.freeze(" + json.dumps(data, ensure_ascii=False) + ");\n"


def _readings(info: zipfile.ZipInfo) -> list[str]:
    """zip 內一個檔名的所有可能讀法。

    沒標 UTF-8 的檔名，zipfile 一律當 cp437 解；中文會變亂碼，
    所以還原成位元組後用幾種常見編碼各解一次，任何一種讀法中了就算。
    """
    if info.flag_bits & ZIP_UTF8_FLAG:
        return [info.filename]
    try:
        raw = info.filename.encode("cp437")
    except UnicodeEncodeError:
        return [info.filename]
    return [info.filename] + [raw.decode(encoding, errors="replace") for encoding in LEGACY_ENCODINGS]


def _zip_members(source: Path | io.BytesIO, label: str, depth: int = 0) -> list[str]:
    """列出 zip 內所有檔名的讀法；zip 裡的 zip 也打開看（最多 MAX_ZIP_DEPTH 層）。"""
    names: list[str] = []
    try:
        with zipfile.ZipFile(source) as archive:
            for info in archive.infolist():
                names.extend(_readings(info))
                if depth < MAX_ZIP_DEPTH and info.filename.lower().endswith(".zip"):
                    names.extend(_zip_members(io.BytesIO(archive.read(info)), info.filename, depth + 1))
    except (zipfile.BadZipFile, OSError, RuntimeError) as error:
        raise PluginError(f"無法檢查壓縮檔 {label}：{error}") from error
    return names


def forbidden_names(site_dir: Path) -> list[str]:
    """回傳輸出目錄裡不能公開的名稱：路徑的每一段，加上壓縮檔內的檔名。"""
    found = []
    for path in sorted(site_dir.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(site_dir)
        names = list(relative.parts)
        if zipfile.is_zipfile(path):
            names.extend(_zip_members(path, str(relative)))
        found.extend(f"{relative}：{name}" for name in names
                     if any(word in name for word in FORBIDDEN_WORDS))
    return found


def docx_image(docx_path: Path, member: str) -> bytes:
    """從 docx（其實是 zip）取出一張內嵌的圖。"""
    try:
        with zipfile.ZipFile(docx_path) as archive:
            return archive.read(member)
    except (OSError, KeyError, zipfile.BadZipFile) as error:
        raise PluginError(f"無法從 {docx_path.name} 取出 {member}：{error}") from error


def on_files(files: Files, config: MkDocsConfig) -> Files:
    if not FIELD_CSV.exists():
        raise PluginError(f"找不到 {FIELD_CSV}，請先跑 python scripts/build_gravity_csv.py")
    files.append(File.generated(config, FIELD_JS_URI, content=field_data_script(FIELD_CSV)))
    for uri, (docx_path, member) in DOCX_FIGURES.items():
        files.append(File.generated(config, uri, content=docx_image(docx_path, member)))
    for uri, source in {**DOWNLOADS, **SLIDE_FIGURES}.items():
        if not source.exists():
            raise PluginError(f"找不到要放進網站的檔案：{source}")
        files.append(File.generated(config, uri, abs_src_path=str(source)))
    return files


def on_post_build(config: MkDocsConfig) -> None:
    found = forbidden_names(Path(config["site_dir"]))
    if found:
        raise PluginError("輸出目錄裡有不能公開的檔案，已中止：\n  " + "\n  ".join(found))

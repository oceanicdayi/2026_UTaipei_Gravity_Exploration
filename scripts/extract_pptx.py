"""擷取簡報的文字與圖片。

用法：python scripts/extract_pptx.py [簡報路徑]
輸出：簡報擷取/slides.md      每張投影片的標題、文字、表格、圖片連結
      簡報擷取/slides.json    同樣內容的結構化版本（給網站建置用）
      簡報擷取/images/        圖片，檔名 sNN_MM.副檔名（NN＝投影片、MM＝該頁第幾張）

EMF／WMF 向量圖瀏覽器不能顯示，會照原格式存檔並在 slides.md 標註，需另行轉檔。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PPTX = ROOT / "重力探勘_原理處理實習應用(北市大).pptx"
OUT_DIR = ROOT / "簡報擷取"
IMG_DIR = OUT_DIR / "images"
NOT_WEB_FORMATS = {"emf", "wmf"}


def iter_shapes(shapes):
    """依畫面位置（上到下、左到右）走訪，群組展開。"""
    ordered = sorted(shapes, key=lambda s: (s.top or 0, s.left or 0))
    for shape in ordered:
        if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from iter_shapes(shape.shapes)
        else:
            yield shape


def paragraphs_of(shape) -> list[dict]:
    result = []
    for para in shape.text_frame.paragraphs:
        text = "".join(run.text for run in para.runs).replace("\x0b", " ").strip()
        if text:
            result.append({"level": para.level, "text": text})
    return result


def table_of(shape) -> list[list[str]]:
    return [[cell.text.strip().replace("\n", " ") for cell in row.cells] for row in shape.table.rows]


def save_picture(shape, slide_no: int, index: int) -> dict:
    image = shape.image
    ext = image.ext.lower()
    name = f"s{slide_no:02d}_{index:02d}.{ext}"
    (IMG_DIR / name).write_bytes(image.blob)
    return {"file": f"images/{name}", "alt": shape.name, "web": ext not in NOT_WEB_FORMATS}


def extract_slide(slide, slide_no: int) -> dict:
    title_shape = slide.shapes.title
    title = title_shape.text.strip().replace("\n", " ") if title_shape is not None else ""
    blocks: list[dict] = []
    picture_count = 0
    for shape in iter_shapes(slide.shapes):
        if title_shape is not None and shape.shape_id == title_shape.shape_id:
            continue
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            picture_count += 1
            blocks.append({"type": "image", **save_picture(shape, slide_no, picture_count)})
        elif getattr(shape, "has_table", False):
            blocks.append({"type": "table", "rows": table_of(shape)})
        elif shape.shape_type == MSO_SHAPE_TYPE.EMBEDDED_OLE_OBJECT:
            blocks.append({"type": "ole", "name": shape.name})
        elif shape.has_text_frame:
            paragraphs = paragraphs_of(shape)
            if paragraphs:
                blocks.append({"type": "text", "paragraphs": paragraphs})
    notes = ""
    if slide.has_notes_slide:
        notes = slide.notes_slide.notes_text_frame.text.strip()
    return {"no": slide_no, "layout": slide.slide_layout.name, "title": title, "blocks": blocks, "notes": notes}


def escape_cell(text: str) -> str:
    return text.replace("|", "\\|")


def block_to_md(block: dict) -> list[str]:
    kind = block["type"]
    if kind == "text":
        return [f"{'  ' * p['level']}- {p['text']}" for p in block["paragraphs"]] + [""]
    if kind == "image":
        suffix = "" if block["web"] else "（向量圖 EMF/WMF，瀏覽器無法顯示，需轉檔）"
        return [f"![{block['alt']}]({block['file']}){suffix}", ""]
    if kind == "table":
        rows = block["rows"]
        if not rows:
            return []
        lines = ["| " + " | ".join(escape_cell(c) for c in rows[0]) + " |",
                 "|" + " --- |" * len(rows[0])]
        lines += ["| " + " | ".join(escape_cell(c) for c in row) + " |" for row in rows[1:]]
        return lines + [""]
    return [f"（內嵌物件：{block['name']}，未擷取）", ""]


def to_markdown(slides: list[dict], source: Path) -> str:
    lines = [f"# {source.stem}", "", f"由 `scripts/extract_pptx.py` 自 `{source.name}` 擷取，共 {len(slides)} 張。", ""]
    for slide in slides:
        lines += [f"## {slide['no']:02d}. {slide['title'] or '（無標題）'}", ""]
        for block in slide["blocks"]:
            lines += block_to_md(block)
        if slide["notes"]:
            lines += ["> 備忘稿：" + slide["notes"].replace("\n", " "), ""]
    return "\n".join(lines)


def main() -> int:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_PPTX
    if not source.is_file():
        print(f"找不到簡報：{source}", file=sys.stderr)
        return 1
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    slides = [extract_slide(s, i) for i, s in enumerate(Presentation(str(source)).slides, start=1)]
    (OUT_DIR / "slides.json").write_text(json.dumps(slides, ensure_ascii=False, indent=2), encoding="utf-8")
    (OUT_DIR / "slides.md").write_text(to_markdown(slides, source), encoding="utf-8")
    images = sum(1 for s in slides for b in s["blocks"] if b["type"] == "image")
    print(f"{len(slides)} 張投影片、{images} 張圖片 -> {OUT_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

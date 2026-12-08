"""hooks.py 的測試：資料轉成 JS、以及「解答／評分」防呆。在 website/ 底下跑：python -m pytest tests/test_hooks.py"""
from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import pytest
from mkdocs.exceptions import PluginError

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import hooks  # noqa: E402

CSV_HEAD = "測點編號,中間時間,平均_mGal\n"


def write_zip(path: Path, members: dict[str, bytes]) -> None:
    with zipfile.ZipFile(path, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)


def legacy_zip(path: Path, name: str, encoding: str) -> None:
    """做一個檔名用舊編碼、沒標 UTF-8 的 zip（Windows 內建壓縮常見）。"""
    placeholder = "x" * len(name.encode(encoding))
    write_zip(path, {placeholder: b"data"})
    path.write_bytes(path.read_bytes().replace(placeholder.encode("ascii"), name.encode(encoding)))


def test_clean_site_passes(tmp_path: Path) -> None:
    (tmp_path / "downloads").mkdir()
    (tmp_path / "index.html").write_text("ok", encoding="utf-8")
    write_zip(tmp_path / "downloads" / "作業一_學生版.zip", {"作業一說明.docx": b"x", "資料/測線.csv": b"y"})
    assert hooks.forbidden_names(tmp_path) == []


@pytest.mark.parametrize("relative", ["解答.txt", "解答/a.txt", "downloads/深/評分標準/表.html", "解答與評分標準.docx"])
def test_forbidden_word_anywhere_in_path(tmp_path: Path, relative: str) -> None:
    target = tmp_path / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("x", encoding="utf-8")
    assert len(hooks.forbidden_names(tmp_path)) >= 1


def test_forbidden_zip_member(tmp_path: Path) -> None:
    write_zip(tmp_path / "a.zip", {"作業/解答與評分標準.docx": b"x"})
    assert hooks.forbidden_names(tmp_path)


def test_zip_with_other_suffix_is_opened(tmp_path: Path) -> None:
    write_zip(tmp_path / "package.dat", {"評分表.xlsx": b"x"})
    assert hooks.forbidden_names(tmp_path)


def test_nested_zip_member(tmp_path: Path) -> None:
    inner = io.BytesIO()
    with zipfile.ZipFile(inner, "w") as archive:
        archive.writestr("解答.docx", b"x")
    write_zip(tmp_path / "outer.zip", {"inner.zip": inner.getvalue()})
    assert hooks.forbidden_names(tmp_path)


@pytest.mark.parametrize("encoding", ["cp950", "gbk"])
def test_zip_member_in_legacy_encoding(tmp_path: Path, encoding: str) -> None:
    legacy_zip(tmp_path / "old.zip", "解答.docx", encoding)
    with zipfile.ZipFile(tmp_path / "old.zip") as archive:
        assert "解答" not in archive.namelist()[0]  # zipfile 自己讀出來是亂碼
    assert hooks.forbidden_names(tmp_path)


def test_post_build_aborts(tmp_path: Path) -> None:
    (tmp_path / "解答.html").write_text("x", encoding="utf-8")
    with pytest.raises(PluginError):
        hooks.on_post_build({"site_dir": str(tmp_path)})  # type: ignore[arg-type]


def test_field_data_script(tmp_path: Path) -> None:
    csv_path = tmp_path / "mean.csv"
    csv_path.write_text(CSV_HEAD + "0,01:54:30,5.1000\n8,02:04:30,5.2000\n0,02:24:30,5.1500\n", encoding="utf-8-sig")
    script = hooks.field_data_script(csv_path)
    prefix, suffix = "window.GRAV_FIELD_1202 = Object.freeze(", ");\n"
    assert script.startswith(prefix) and script.endswith(suffix)
    data = json.loads(script[len(prefix):-len(suffix)])
    assert data["stations"] == ["測點 0（基站）", "測點 8", "測點 0（回基站）"]
    assert data["minutes"] == [0.0, 10.0, 30.0]
    assert data["means"] == [5.1, 5.2, 5.15]


def test_field_data_script_rejects_bad_input(tmp_path: Path) -> None:
    short = tmp_path / "short.csv"
    short.write_text(CSV_HEAD + "0,01:54:30,5.1\n", encoding="utf-8-sig")
    with pytest.raises(PluginError):
        hooks.field_data_script(short)
    bad_time = tmp_path / "bad.csv"
    bad_time.write_text(CSV_HEAD + "0,上午,5.1\n1,02:00:00,5.2\n", encoding="utf-8-sig")
    with pytest.raises(PluginError):
        hooks.field_data_script(bad_time)

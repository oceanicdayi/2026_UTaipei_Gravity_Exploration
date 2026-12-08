"""用瀏覽器打開建置好的每一頁，檢查數學式、互動元件與圖片。

用法：python website/tests/check_site.py [--shots 截圖資料夾] [--dark]
先跑 python -m mkdocs build（在 website/ 底下）。需要 playwright 與它的 Chromium。
"""
from __future__ import annotations

import argparse
import logging
import sys
from dataclasses import dataclass
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

SITE = Path(__file__).resolve().parent.parent / "site"
PAGES = ("index", "measure", "corrections", "processing", "practice", "applications",
         "hw1", "hw2", "fitting", "formulas", "glossary")
# 每一頁應該有的互動元件。
WIDGETS = {
    "measure": ("shapes",),
    "corrections": ("tide", "corrections", "nettleton"),
    "processing": ("regional", "shapes", "superpose", "nonunique"),
    "practice": ("loop",),
    "fitting": ("fit",),
}
VIEWPORTS = {"desktop": (1280, 900), "phone": (390, 800)}
log = logging.getLogger("check_site")


@dataclass(frozen=True)
class Problem:
    page: str
    message: str


def page_problems(page: Page, name: str) -> list[str]:
    """回傳這一頁靜態內容的問題。"""
    found = []
    if page.locator(".katex-error").count():
        found.append(f"有 {page.locator('.katex-error').count()} 個數學式排版失敗")
    raw = page.locator(".arithmatex").filter(has_not=page.locator(".katex")).count()
    if raw:
        found.append(f"有 {raw} 個數學式沒有被 KaTeX 處理")
    if page.locator(".gv-error").count():
        found.append("互動元件顯示錯誤訊息：" + page.locator(".gv-error").first.inner_text())
    broken = page.evaluate(
        "() => Array.from(document.images).filter(i => !i.complete || i.naturalWidth === 0).map(i => i.src)")
    found.extend(f"圖片載入失敗：{src}" for src in broken)
    for widget in WIDGETS.get(name, ()):
        box = page.locator(f'.grav-widget[data-widget="{widget}"]')
        if box.count() == 0:
            found.append(f"找不到互動元件 {widget}")
        elif widget != "corrections" and box.first.locator("svg").count() == 0:
            found.append(f"互動元件 {widget} 沒有畫出圖")
        elif box.first.locator(".gv-stat").count() == 0:
            found.append(f"互動元件 {widget} 沒有數值讀出")
    overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
    if overflow > 2:
        found.append(f"頁面比視窗寬 {overflow}px（會出現橫向捲軸）")
    return found


def interaction_problems(page: Page, name: str) -> list[str]:
    """拉每個元件的第一個滑桿，數值讀出應該跟著變。"""
    found = []
    for widget in WIDGETS.get(name, ()):
        box = page.locator(f'.grav-widget[data-widget="{widget}"]').first
        slider = box.locator('input[type="range"]:visible').first
        if slider.count() == 0:
            continue
        before = box.locator(".gv-readout").inner_text()
        low, high = float(slider.get_attribute("min")), float(slider.get_attribute("max"))
        target = low + 0.8 * (high - low) if float(slider.input_value()) < (low + high) / 2 else low + 0.2 * (high - low)
        slider.evaluate("(el, v) => { el.value = v; el.dispatchEvent(new Event('input', {bubbles: true})); }", str(target))
        if box.locator(".gv-readout").inner_text() == before:
            found.append(f"拉動 {widget} 的滑桿後，數值讀出沒有變")
    if "loop" in WIDGETS.get(name, ()):
        found += loop_problems(page)
    return found


def loop_problems(page: Page) -> list[str]:
    """迴圈元件是唯一能自由輸入的：清空一格要出現錯誤訊息並清掉舊結果，填回去要恢復。"""
    found = []
    box = page.locator('.grav-widget[data-widget="loop"]').first
    field = box.locator('input[data-row="1"][data-col="2"]')
    original = field.input_value()
    field.fill("")
    if box.locator(".gv-note.gv-error").count() == 0:
        found.append("loop：清空讀數後沒有出現錯誤訊息")
    if box.locator(".gv-stat").count() != 0 or box.locator('[data-out="fixed"]').first.inner_text() != "—":
        found.append("loop：輸入有誤時，舊的結果沒有清掉")
    field.fill(original)
    if box.locator(".gv-note.gv-error").count() != 0 or box.locator(".gv-stat").count() == 0:
        found.append("loop：把讀數填回去後沒有恢復")
    buttons = box.locator(".gv-segment")
    if buttons.count() < 2:
        found.append("loop：沒有 12/2 實習資料可以切換")
    else:
        buttons.nth(1).click()
        if box.locator("tbody tr").count() != 15:
            found.append(f"loop：12/2 資料應該有 15 站，實際 {box.locator('tbody tr').count()} 站")
    return found


def check(shots: Path | None, dark: bool) -> list[Problem]:
    problems: list[Problem] = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        for label, (width, height) in VIEWPORTS.items():
            context = browser.new_context(viewport={"width": width, "height": height},
                                          color_scheme="dark" if dark else "light")
            for name in PAGES:
                page = context.new_page()
                errors: list[str] = []
                page.on("console", lambda m, sink=errors: sink.append(m.text) if m.type == "error" else None)
                page.on("pageerror", lambda e, sink=errors: sink.append(str(e)))
                page.goto((SITE / f"{name}.html").as_uri())
                page.wait_for_load_state("networkidle")
                found = errors + page_problems(page, name)
                if shots:
                    page.screenshot(path=str(shots / f"{name}_{label}{'_dark' if dark else ''}.png"), full_page=True)
                if label == "desktop":
                    found += interaction_problems(page, name)
                problems.extend(Problem(f"{name}（{label}）", message) for message in found)
                page.close()
            context.close()
        browser.close()
    return problems


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser()
    parser.add_argument("--shots", type=Path, help="把每一頁的整頁截圖存到這個資料夾")
    parser.add_argument("--dark", action="store_true", help="用深色模式檢查")
    args = parser.parse_args()
    if not (SITE / "index.html").exists():
        log.error("找不到 %s，請先在 website/ 底下跑 python -m mkdocs build", SITE)
        return 2
    if args.shots:
        args.shots.mkdir(parents=True, exist_ok=True)
    problems = check(args.shots, args.dark)
    for problem in problems:
        log.error("%s：%s", problem.page, problem.message)
    log.info("檢查 %d 頁 × %d 種寬度，發現 %d 個問題", len(PAGES), len(VIEWPORTS), len(problems))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

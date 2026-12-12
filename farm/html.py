"""Kind html: shoot each page at an exact size in Chromium (or the runner's Google Chrome). The request's own page
scripts run in the page first (fit, then measure, then the smallest-text reading after the shot), so the measuring
rules travel with the pages and this renderer stays generic. Writes NN.png per page and report.json."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, TextIO


def _wrap(html: str, w: int, h: int) -> str:
    return f"<html><body style='margin:0;width:{w}px;height:{h}px;overflow:hidden'>{html}</body></html>"


def run(params: dict[str, Any], inp: Path, out: Path, work: Path, log: TextIO) -> None:
    from playwright.sync_api import sync_playwright

    data = json.loads((inp / "pages.json").read_text(encoding="utf-8"))
    pages, js = data["pages"], data.get("scripts") or {}
    w, h, min_px, zone = int(params["w"]), int(params["h"]), float(params["min_px"]), list(params["zone"])
    if len(pages) != int(params["n"]) or not 0 < len(pages) <= 40:
        raise ValueError("page count does not match the request")
    report = []
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome" if params.get("channel") == "chrome" else None)
        page = browser.new_page(viewport={"width": w, "height": h})
        for k, html in enumerate(pages, 1):
            page.set_content(_wrap(html, w, h))
            page.evaluate("document.fonts.ready")
            if js.get("fit"):
                page.evaluate(js["fit"], min_px)
            issues = page.evaluate(js["measure"], [*zone, min_px]) if js.get("measure") else []
            page.screenshot(path=str(out / f"{k:02d}.png"), clip={"x": 0, "y": 0, "width": w, "height": h})
            smallest = page.evaluate(js["min_text"]) if js.get("min_text") else 0
            report.append({"min_text_px": smallest or 0, "issues": issues or []})
            log.write(f"page {k}: shot\n")
        browser.close()
    (out / "report.json").write_text(json.dumps({"pages": report}), encoding="utf-8")

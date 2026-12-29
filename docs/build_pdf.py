"""Builds the PDF manual: Sphinx writes one HTML page, headless Chromium prints it.

    pip install -r requirements.txt && playwright install chromium
    python build_pdf.py [output.pdf]        # default: ../MetaMove-Technical-Documentation.pdf
"""
import subprocess
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

DOCS = Path(__file__).resolve().parent
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else DOCS.parent / "MetaMove-Technical-Documentation.pdf"
PAGE = DOCS / "_build" / "singlehtml"

subprocess.run([sys.executable, "-m", "sphinx", "-q", "-W", "-b", "singlehtml", str(DOCS), str(PAGE)], check=True)
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(color_scheme="light")
    page.goto((PAGE / "index.html").as_uri(), wait_until="networkidle")
    page.pdf(path=str(OUT), format="A4", print_background=True, outline=True, tagged=True,
             display_header_footer=True, header_template="<span></span>",
             footer_template="<div style='width:100%;font:8pt sans-serif;color:#667;text-align:center'>"
                             "MetaMove - <span class='pageNumber'></span> / <span class='totalPages'></span></div>",
             margin={"top": "18mm", "bottom": "18mm", "left": "18mm", "right": "18mm"})
    browser.close()
print(OUT)

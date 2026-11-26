"""Render the technical documentation to PDF with headless Chrome.

Chrome is used rather than a Python PDF library because the document is written as
HTML and CSS: that keeps the charts, tables and page breaks in one readable source
that can be edited without touching layout code.

    python docs/build_pdf.py
"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "technical_documentation.html"
OUT = HERE / "Technical_Documentation.pdf"

CHROME = [
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
]


def browser():
    for path in CHROME:
        if path.exists():
            return path
    raise SystemExit("no Chrome or Edge found; install one or render the HTML by hand")


def main():
    if not SRC.exists():
        raise SystemExit(f"missing {SRC}")

    subprocess.run([
        str(browser()),
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        "--virtual-time-budget=10000",      # let the chart images finish loading
        f"--print-to-pdf={OUT}",
        SRC.as_uri(),
    ], check=True, capture_output=True)

    if not OUT.exists():
        raise SystemExit("Chrome reported success but wrote no file")

    pages = OUT.read_bytes().count(b"/Type /Page") or OUT.read_bytes().count(b"/Type/Page")
    print(f"wrote {OUT}  ({OUT.stat().st_size / 1024:.0f} KB, about {pages} pages)")


if __name__ == "__main__":
    sys.exit(main())

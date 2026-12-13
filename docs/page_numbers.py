"""Read the exported PDF and record which page each figure, table and section is on.

The report's contents pages are filled from the result, so they match the real
pagination instead of being left blank.

    python docs/build_report.py      # build
    <export to PDF with Word>
    python docs/page_numbers.py      # record the pages
    python docs/build_report.py      # rebuild with the numbers filled in
"""
import json
import re
from pathlib import Path

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
PDF = HERE / "Project_Report.pdf"
OUT = HERE / "_page_numbers.json"

SECTIONS = ["CERTIFICATE", "ABSTRACT", "LIST OF FIGURES", "LIST OF TABLES",
            "TABLE OF CONTENTS", "1. INTRODUCTION", "2. MODULES AND DESCRIPTION",
            "3. DATA FLOW DIAGRAM", "4. DATASET IMPLEMENTATION", "5. LITERATURE SURVEY",
            "6. SYSTEM ARCHITECTURE", "7. VISUALIZATION", "8. FUTURE ENHANCEMENTS",
            "9. CONCLUSION", "10. REFERENCES"]


def main():
    if not PDF.exists():
        raise SystemExit(f"{PDF} not found - export the .docx to PDF first")

    pages = [" ".join((p.extract_text() or "").split()) for p in PdfReader(PDF).pages]
    found = {}

    for i, text in enumerate(pages, 1):
        for key in re.findall(r"(Figure \d+\.\d+):", text):
            found.setdefault(key, i)
        for key in re.findall(r"(Table \d+(?:\.\d+)+):", text):
            found.setdefault(key, i)
        for name in SECTIONS:
            if name in text.upper():
                found.setdefault(name, i)

    # The report numbers its front matter i, ii, iii and restarts the body at 1,
    # so the recorded numbers have to be expressed the same way.
    front = {"CERTIFICATE", "ABSTRACT", "LIST OF FIGURES", "LIST OF TABLES",
             "TABLE OF CONTENTS"}
    front_pages = max((v for k, v in found.items() if k in front), default=0)
    roman = ["", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"]
    shown = {}
    for key, page in found.items():
        shown[key] = roman[page] if key in front else str(page - front_pages)

    OUT.write_text(json.dumps(shown, indent=2), encoding="utf-8")
    found = shown
    print(f"wrote {OUT}  ({len(found)} entries)")
    for key in SECTIONS:
        print(f"  {key:<30} page {found.get(key, '-')}")


if __name__ == "__main__":
    main()

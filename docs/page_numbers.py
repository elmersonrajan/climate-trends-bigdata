"""Read the exported PDF and record which page each figure, table and heading is on.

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

FRONT = ["BONAFIDE CERTIFICATE", "ABSTRACT", "LIST OF FIGURES", "LIST OF TABLES",
         "TABLE OF CONTENTS"]

CHAPTERS = [
    "CHAPTER 1: INTRODUCTION", "CHAPTER 2: LITERATURE SURVEY",
    "CHAPTER 3: PROPOSED WORK", "CHAPTER 4: MODULE DESCRIPTION",
    "CHAPTER 5: SYSTEM REQUIREMENTS", "CHAPTER 6: DATASET DESCRIPTION",
    "CHAPTER 7: IMPLEMENTATION AND RESULTS", "CHAPTER 8: CONCLUSION",
    "CHAPTER 9: FUTURE ENHANCEMENTS", "CHAPTER 10: REFERENCES",
]

SECTIONS = [
    "1.1 Background", "1.2 Problem Statement", "1.3 Objectives",
    "1.4 Existing System", "3.1 Data Flow Diagram", "3.2 System Architecture",
    "3.3 Processing Algorithm", "5.1 Software and Tools",
    "5.2 Performance Requirements", "5.3 Hardware Requirements",
    "6.1 Dataset Overview", "6.2 Data Storage in HDFS", "6.3 Hive Table Design",
    "6.4 HiveQL Analysis Queries", "6.5 Data Cleaning and Validation",
    "6.6 Dataset Screenshots",
]


def main():
    if not PDF.exists():
        raise SystemExit(f"{PDF} not found - export the .docx to PDF first")

    pages = [" ".join((p.extract_text() or "").split()) for p in PdfReader(PDF).pages]
    found = {}

    # Pass one: the front matter, which also tells us where the body begins.
    for i, text in enumerate(pages, 1):
        upper = text.upper()
        for name in FRONT:
            if name in upper:
                found.setdefault(name, i)
    front_pages = max(found.values(), default=0)
    # The contents pages list every chapter and section by name, so they have
    # to be skipped or each heading would be recorded on the contents page.
    while front_pages < len(pages) and "CHAPTER NO." in pages[front_pages].upper():
        front_pages += 1

    # Pass two: the body.
    for i, text in enumerate(pages[front_pages:], front_pages + 1):
        upper = text.upper()
        for key in re.findall(r"(Figure \d+\.\d+):", text):
            found.setdefault(key, i)
        for key in re.findall(r"(Table \d+(?:\.\d+)+):", text):
            found.setdefault(key, i)
        for name in CHAPTERS + SECTIONS:
            if name.upper() in upper:
                found.setdefault(name, i)

    # The report numbers its front matter i, ii, iii and restarts the body at 1,
    # so the recorded numbers have to be expressed the same way.
    roman = ["", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"]
    shown = {}
    for key, page in found.items():
        shown[key] = roman[page] if key in FRONT else str(page - front_pages)

    OUT.write_text(json.dumps(shown, indent=2), encoding="utf-8")
    print(f"wrote {OUT}  ({len(shown)} entries)")
    for key in FRONT + CHAPTERS:
        print(f"  {key:<40} page {shown.get(key, '-')}")
    missing = [k for k in FRONT + CHAPTERS + SECTIONS if k not in shown]
    if missing:
        print("  NOT FOUND:", ", ".join(missing))


if __name__ == "__main__":
    main()

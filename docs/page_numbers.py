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

FRONT = ["BONAFIDE", "ABSTRACT", "LIST OF FIGURES", "LIST OF TABLES",
         "TABLE OF CONTENTS"]

# The chapter number and its name are two separate centred lines, so the text
# comes back out of the PDF with a space between them.
CHAPTERS = [
    "CHAPTER - 1 INTRODUCTION", "CHAPTER - 2 LITERATURE SURVEY",
    "CHAPTER - 3 PROPOSED WORK", "CHAPTER - 4 MODULE DESCRIPTION",
    "CHAPTER - 5 SYSTEM REQUIREMENTS", "CHAPTER - 6 DATASET DESCRIPTION",
    "CHAPTER - 7 IMPLEMENTATION AND RESULTS", "CHAPTER - 8 CONCLUSION",
    "CHAPTER - 9 FUTURE ENHANCEMENT", "CHAPTER - 10 REFERENCES",
]

SECTIONS = [
    "3.1 Data Flow Diagram", "3.2 System Architecture",
    "3.3 Processing Algorithm",
    "4.1 Data Collection Module", "4.2 Data Storage Module",
    "4.3 Data Preprocessing Module", "4.4 Aggregation Module",
    "4.5 Query Module", "4.6 Analysis and Forecasting Module",
    "4.7 Benchmark Module", "4.8 Visualization and Deployment Module",
    "5.1 Software and Tools",
    "5.2 Performance Requirements", "5.3 Hardware Requirements",
    "6.1 Dataset Overview", "6.2 Data Storage in HDFS", "6.3 Hive Table Design",
    "6.4 HiveQL Analysis Queries", "6.5 Data Cleaning and Validation",
    "6.6 Dataset Screenshots",
    "7.1 Preprocessing Program", "7.2 MapReduce Program",
    "7.3 Dashboard Program", "7.4 Environment Setup and Run Commands",
    "7.5 Pipeline Execution and Verification", "7.6 Dashboard Results",
    "7.7 Analysis Charts", "7.8 Output Parameters",
]


def main():
    if not PDF.exists():
        raise SystemExit(f"{PDF} not found - export the .docx to PDF first")

    pages = [" ".join((p.extract_text() or "").split()) for p in PdfReader(PDF).pages]
    found = {}

    # Pass one: the front matter, which also tells us where the body begins.
    # The contents and the two lists name every heading in the report, so on
    # those pages only their own title counts; anything else found there would
    # be recorded against the contents page instead of the real heading.
    def is_list_page(text):
        upper = text.upper()
        return any(h in upper for h in
                   ("SECTION TITLE", "FIGURE TITLE", "TABLE NAME"))

    for i, text in enumerate(pages, 1):
        upper = text.upper()
        for name in FRONT:
            # The footer number comes out of the PDF ahead of the body text,
            # so the title is near the start of the page rather than at it.
            if is_list_page(text) and name not in upper[:40]:
                continue
            if name in upper:
                found.setdefault(name, i)
    front_pages = max(found.values(), default=0)
    # A list that runs over its first page keeps the body from starting there.
    while front_pages < len(pages) and is_list_page(pages[front_pages]):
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

    # The title page carries no number, so the certificate is page i: the
    # Roman numeral is one behind the sheet it is printed on. The body then
    # restarts at 1.
    roman = ["", "i", "ii", "iii", "iv", "v", "vi", "vii", "viii", "ix", "x"]
    shown = {}
    for key, page in found.items():
        shown[key] = roman[page - 1] if key in FRONT else str(page - front_pages)

    OUT.write_text(json.dumps(shown, indent=2), encoding="utf-8")
    print(f"wrote {OUT}  ({len(shown)} entries)")
    for key in FRONT + CHAPTERS:
        print(f"  {key:<40} page {shown.get(key, '-')}")
    missing = [k for k in FRONT + CHAPTERS + SECTIONS if k not in shown]
    if missing:
        print("  NOT FOUND:", ", ".join(missing))


if __name__ == "__main__":
    main()

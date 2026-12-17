"""Match the title page and certificate to the template, line by line.

The department's template is a Word document that was handed over as a PDF, so
the only way to reproduce it exactly is to measure it. This script reads the
baseline position of every line in the sample, builds our report, measures the
same lines in it, and adjusts the paragraph spacing until the two agree. Two or
three passes bring every line within a point.

    python docs/calibrate_front.py
"""
import collections
import json
import subprocess
import sys
from pathlib import Path

from pypdf import PdfReader

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
DOCX = HERE / "Project_Report.docx"
PDF = HERE / "Project_Report.pdf"
LAYOUT = HERE / "_layout.json"
PYTHON = ROOT / ".venv" / "Scripts" / "python.exe"

# Baselines measured from the department's format, in PDF points from the
# bottom of a US Letter page (792 pt tall). The title page is set fourteen
# points lower than the reference, because this project's title runs to three
# lines where the reference's runs to two, and Submitted By needs clear air
# under it or it reads as a fourth line of the title. The key is the line's id in
# build_report.py.
TARGET = {
    1: [("submitted_by", 590), ("student", 556), ("course", 519),
        ("experiential", 463), ("fulfillment", 402), ("of", 342),
        ("master", 305), ("cse", 275), ("anna", 220), ("nec", 191),
        ("autonomous", 163), ("month", 135)],
    2: [("cert_body", 664), ("place", 576), ("instructor", 540), ("asst", 522),
        ("dept", 504), ("college", 486), ("submitted_to", 354), ("viva", 336),
        ("examiners", 129)],
}

# The text that identifies each line when reading our own PDF back.
MATCH = {
    "submitted_by": "Submitted By", "student": "ELMERSON",
    "course": "BIG DATA ANALYTICS",
    "experiential": "EXPERIENTIAL LEARNING", "fulfillment": "In partial",
    "of": "=OF", "master": "MASTER OF ENGINEERING",
    "cse": "COMPUTER SCIENCE",
    "anna": "ANNA UNIVERSITY", "nec": "NATIONAL ENGINEERING COLLEGE, K",
    "autonomous": "Autonomous", "month": "DECEMBER",
    "cert_body": "This report titled", "place": "Place:",
    "instructor": "Vijaya Kumar", "asst": "Assistant Professor",
    "dept": "Department of CSE",
    "college": "National Engineering College, Kovilpatti",
    "submitted_to": "Submitted to", "viva": "viva voice",
    "examiners": "Internal Examiner",
}


def baselines(page):
    """Lowest baseline for each line of text on the page, by y position."""
    rows = collections.defaultdict(list)

    def visit(text, cm, tm, font, size):
        t = text.strip()
        if t:
            y = tm[4] * cm[1] + tm[5] * cm[3] + cm[5]
            rows[round(y)].append(t)

    page.extract_text(visitor_text=visit)
    return {y: " ".join(parts) for y, parts in rows.items()}


def measure():
    reader = PdfReader(PDF)
    found = {}
    for page_no in (1, 2):
        rows = baselines(reader.pages[page_no - 1])
        for key, needle in MATCH.items():
            if key not in dict(TARGET[page_no]):
                continue
            # A needle written as "=TEXT" has to match the whole line. The
            # line that reads just IN would otherwise be found inside
            # EXPERIENTIAL LEARNING, which sits higher up the page.
            if needle.startswith("="):
                hits = [y for y, text in rows.items() if text == needle[1:]]
            else:
                hits = [y for y, text in rows.items() if needle in text]
            if hits:
                found[key] = max(hits)       # the line's first (highest) baseline
    return found


def export_pdf():
    ps = (f'$w = New-Object -ComObject Word.Application; $w.Visible = $false; '
          f'$d = $w.Documents.Open("{DOCX}", $false, $true); '
          f'$d.ExportAsFixedFormat("{PDF}", 17); $d.Close($false); $w.Quit()')
    subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                   check=True, capture_output=True)


def main():
    layout = json.loads(LAYOUT.read_text(encoding="utf-8")) if LAYOUT.exists() else {}
    targets = {k: v for page in TARGET.values() for k, v in page}

    for attempt in range(1, 5):
        subprocess.run([str(PYTHON), str(HERE / "build_report.py")],
                       check=True, capture_output=True)
        export_pdf()
        actual = measure()

        worst, report = 0, []
        for page_no in (1, 2):
            # Each line sits below the one before it, so it inherits that line's
            # error. Only the change in error belongs to this line's own gap.
            previous = 0
            for key, want in TARGET[page_no]:
                got = actual.get(key)
                if got is None:
                    report.append(f"  {key:<14} not found")
                    continue
                error = round(got - want)
                worst = max(worst, abs(error))
                report.append(f"  {key:<14} want {want:>4}  got {got:>5.0f}  off {error:>+4}")
                layout[key] = round(layout.get(key, 0) + (error - previous), 1)
                previous = error

        print(f"pass {attempt}: worst error {worst} pt")
        print("\n".join(report))
        LAYOUT.write_text(json.dumps(layout, indent=2), encoding="utf-8")
        if worst <= 1:
            print("\nmatched - rebuilding once more with the final spacing")
            subprocess.run([str(PYTHON), str(HERE / "build_report.py")],
                           check=True, capture_output=True)
            export_pdf()
            return 0
    print("\nstopped after 4 passes")
    return 1


if __name__ == "__main__":
    sys.exit(main())

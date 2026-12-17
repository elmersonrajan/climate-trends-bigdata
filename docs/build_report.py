"""Build the Big Data lab project report in the department's required format.

    python docs/build_report.py   ->  docs/Project_Report.docx

The structure, page size, heading levels and front matter follow the format
the course instructor circulated: US Letter, Times New Roman at one-and-a-half
line spacing, eight numbered chapters and an unnumbered References chapter.
The certificate is page i, the rest of the front matter runs on in Roman, and
the body restarts at 1.
"""
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import (WD_ALIGN_PARAGRAPH, WD_LINE_SPACING,
                            WD_TAB_ALIGNMENT)
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CHARTS = ROOT / "output" / "charts"
LOGOS = HERE / "logos"
SHOTS = HERE / "screenshots"
OUT = HERE / "Project_Report.docx"

# Page numbers recorded from the previous PDF export, so the contents pages are
# real rather than blank. Regenerate with docs/page_numbers.py after a rebuild.
_LAYOUT = HERE / "_layout.json"
NUDGE = json.loads(_LAYOUT.read_text(encoding="utf-8")) if _LAYOUT.exists() else {}


def space(key, points):
    """Measured gap for a line of the front matter, plus any correction the
    calibrator has worked out for it."""
    return points + NUDGE.get(key, 0)


_PM = HERE / "_page_numbers.json"
PAGEMAP = json.loads(_PM.read_text(encoding="utf-8")) if _PM.exists() else {}


def pg(key):
    return str(PAGEMAP.get(key, ""))


# ---- details to confirm before submitting -------------------------------
STUDENT = "ELMERSON R"
REGISTER = "2603957640521006"
COURSE = "23CT20E"
TITLE = ("Tamil Nadu Climate Explorer: A Hadoop, MapReduce and Spark Based "
         "Climate Trend Analysis and Weather Intelligence System")
INSTRUCTOR = "D. Vijaya Kumar, B.E, M.S"
INSTRUCTOR_RANK = "Assistant Professor(Sr.Grade),"
CERT_DATE = ""        # left blank to be written in by hand
MONTH_YEAR = "DECEMBER 2026"

BODY_FONT = "Times New Roman"

# A4, which is what the department's format uses.
# US Letter with one-inch margins all round, as the format uses.
PAGE_W, PAGE_H = 8.5, 11.0
TOP, BOTTOM, LEFT, RIGHT = 1.0, 1.0, 1.0, 1.0
TEXT_W = PAGE_W - LEFT - RIGHT        # 6.5 in
LINE = 1.5                            # the format is one-and-a-half spaced
# The college crest is square. It is set larger than the university seal
# because the square includes the motto and the ESTD line below the gear, so
# the gear itself has to be bigger for the two marks to read the same weight.
NEC_SIDE = 1.07
ANNA_HIGH = 1.07


# ----------------------------------------------------------------- helpers
def style_document(doc):
    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(12)
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.line_spacing = LINE
    rpr = normal.element.get_or_add_rPr().get_or_add_rFonts()
    rpr.set(qn("w:eastAsia"), BODY_FONT)
    for section in doc.sections:
        section.page_width = Inches(PAGE_W)
        section.page_height = Inches(PAGE_H)
        section.top_margin = Inches(TOP)
        section.bottom_margin = Inches(BOTTOM)
        section.left_margin = Inches(LEFT)
        section.right_margin = Inches(RIGHT)
        section.footer_distance = Inches(0.30)


def page_number_footer(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        run._r.append(el)
    run.font.name = BODY_FONT
    run.font.size = Pt(11)


def exact(p, points, before=0):
    """Fix the baseline-to-baseline distance, so the page matches the format."""
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(points)
    pf.space_before = Pt(before)
    pf.space_after = Pt(0)
    return p


def number_format(section, fmt, start=1):
    """Front matter is numbered i, ii, iii and the body 1, 2, 3."""
    pr = section._sectPr
    for existing in pr.findall(qn('w:pgNumType')):
        pr.remove(existing)
    el = OxmlElement('w:pgNumType')
    el.set(qn('w:fmt'), fmt)
    el.set(qn('w:start'), str(start))
    pr.append(el)


def para(doc, text="", size=12, bold=False, italic=False, align=None,
         space_after=10, space_before=0, caps=False, colour=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    if align is not None:
        p.alignment = align
    if text:
        run = p.add_run(text.upper() if caps else text)
        run.font.name = BODY_FONT
        run.font.size = Pt(size)
        run.bold = bold
        run.italic = italic
        if colour:
            run.font.color.rgb = RGBColor(*colour)
    return p


def chapter(doc, number, name, new_page=True):
    """The chapter number and its name on two centred lines, 14 pt bold, at
    the top of a new page, which is how the format sets a chapter."""
    first = para(doc, f"CHAPTER - {number}", size=14, bold=True,
                 align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
    exact(first, 27)
    if new_page:
        first.paragraph_format.page_break_before = True
    second = para(doc, name, size=14, bold=True,
                  align=WD_ALIGN_PARAGRAPH.CENTER, caps=True)
    exact(second, 27)
    second.paragraph_format.space_after = Pt(10)
    return first


def unnumbered_chapter(doc, text):
    """References carries no chapter number, so it is just the name, set on a
    new page like the name line of a chapter."""
    p = para(doc, text, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
             caps=True)
    exact(p, 27)
    p.paragraph_format.space_after = Pt(10)
    p.paragraph_format.page_break_before = True
    return p


def front_heading(doc, text, new_page=True):
    """A front-matter heading: one centred 16 pt line."""
    p = para(doc, text, size=16, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
             space_after=18, caps=True)
    if new_page:
        p.paragraph_format.page_break_before = True
    return p


def sec(doc, text):
    """A numbered section heading such as 6.2 DATA STORAGE IN HDFS."""
    return keep_with_next(para(doc, text, size=12, bold=True, space_before=12,
                               space_after=6, caps=True))


def subsec(doc, text):
    """An unnumbered bold heading inside a section, in title case."""
    return keep_with_next(para(doc, text, size=12, bold=True, space_before=10,
                               space_after=5))


def body(doc, text):
    return para(doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY)


def bullets(doc, items, marker="\u2022", indent=0.35):
    for item in items:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(indent)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(f"{marker}  {item}")
        run.font.name = BODY_FONT
        run.font.size = Pt(12)


def numbered(doc, items, indent=0.35):
    for i, item in enumerate(items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(indent)
        p.paragraph_format.space_after = Pt(4)
        run = p.add_run(f"{i}.  {item}")
        run.font.name = BODY_FONT
        run.font.size = Pt(12)


def labelled(doc, label, text, indent=0.0):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Inches(indent)
    p.paragraph_format.space_after = Pt(8)
    run = p.add_run(f"{label}: ")
    run.font.name = BODY_FONT
    run.font.size = Pt(12)
    run.bold = True
    run2 = p.add_run(text)
    run2.font.name = BODY_FONT
    run2.font.size = Pt(12)
    return p


def tools_line(doc, text):
    labelled(doc, "Tools used", text)


def code(doc, lines):
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(line)
        run.font.name = "Consolas"
        run.font.size = Pt(9.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(4)


def no_borders(t):
    """The report's tables are set without rules, as asked."""
    pr = t._tbl.tblPr
    for existing in pr.findall(qn("w:tblBorders")):
        pr.remove(existing)
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "none")
        el.set(qn("w:sz"), "0")
        el.set(qn("w:space"), "0")
        borders.append(el)
    pr.append(borders)


def keep_with_next(paragraph):
    """Stop Word from leaving a caption stranded on a page of its own."""
    pr = paragraph._p.get_or_add_pPr()
    el = OxmlElement('w:keepNext')
    el.set(qn('w:val'), '1')
    pr.append(el)
    return paragraph


def table(doc, headers, rows, widths=None, caption=None, font=10.5, pad=1):
    # A table's caption goes above it, where it cannot be separated from the
    # rows it names.
    if caption:
        keep_with_next(para(doc, caption, size=11, bold=True,
                            align=WD_ALIGN_PARAGRAPH.CENTER,
                            space_before=10, space_after=4))
    t = doc.add_table(rows=1, cols=len(headers))
    no_borders(t)
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    def fill(cell, text, bold=False):
        cell.text = ""
        p = cell.paragraphs[0]
        # Table cells inherit the body's 10 pt paragraph spacing, which would
        # make every row a third taller than it needs to be.
        p.paragraph_format.space_after = Pt(pad)
        p.paragraph_format.space_before = Pt(pad)
        p.paragraph_format.line_spacing = 1.0
        run = p.add_run(str(text))
        run.bold = bold
        run.font.name = BODY_FONT
        run.font.size = Pt(font)

    for i, text in enumerate(headers):
        fill(t.rows[0].cells[i], text, bold=True)
    for row in rows:
        cells = t.add_row().cells
        for i, text in enumerate(row):
            fill(cells[i], text)
    if widths:
        for row in t.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Inches(width)
    # No row splits down the middle, and every row but the last holds on to
    # the one after it, so a short table moves whole instead of leaving a
    # couple of rows stranded.
    for row in t.rows:
        pr = row._tr.get_or_add_trPr()
        el = OxmlElement('w:cantSplit')
        pr.append(el)
    if len(t.rows) <= 20:
        for row in t.rows[:-1]:
            for cell in row.cells:
                for paragraph in cell.paragraphs:
                    keep_with_next(paragraph)
    if caption:
        # The paragraph after a table keeps the next block from touching it.
        para(doc, "", space_after=12)
    return t


def figure(doc, path, caption, width=5.9, break_before=False, max_height=7.0):
    path = Path(path)
    if not path.exists():
        para(doc, f"[missing figure: {path.name}]", italic=True,
             align=WD_ALIGN_PARAGRAPH.CENTER)
    else:
        with Image.open(path) as im:
            ratio = im.height / im.width
        if width * ratio > max_height:
            width = max_height / ratio
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        if break_before:
            p.paragraph_format.page_break_before = True
        p.add_run().add_picture(str(path), width=Inches(width))
        keep_with_next(p)
    para(doc, caption, size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
         space_after=8)


# =========================================================== front matter
def title_page(doc):
    """The crests and the title in one band across the top, then the same
    lines at the same sizes and the same gaps as the department's format.
    The numbers are baseline distances measured from it, in points."""
    # The band starts at the top margin in this format, with no gap above it.
    exact(doc.add_paragraph(), space('band_top', 1))

    band = doc.add_table(rows=1, cols=3)
    no_borders(band)
    band.autofit = False
    left, mid, right = band.rows[0].cells
    # The college crest is square, so its column is as wide as it is tall.
    for cell, width in ((left, NEC_SIDE + 0.09), (mid, TEXT_W - 2 * NEC_SIDE - 0.18),
                        (right, NEC_SIDE + 0.09)):
        cell.width = Inches(width)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.BOTTOM
    lp = left.paragraphs[0]
    lp.paragraph_format.space_after = Pt(0)
    lp.add_run().add_picture(str(LOGOS / 'nec.png'), height=Inches(NEC_SIDE))
    rp = right.paragraphs[0]
    rp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    rp.paragraph_format.space_after = Pt(0)
    rp.add_run().add_picture(str(LOGOS / 'anna_university.jpg'),
                             height=Inches(ANNA_HIGH))
    # Lift the university seal so the two sit optically level, since the
    # square college crest is the taller of the two.
    exact(right.add_paragraph(), round((NEC_SIDE - ANNA_HIGH) * 72 / 2, 1))
    tp = mid.paragraphs[0]
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_after = Pt(0)
    exact(tp, 20.7)
    trun = tp.add_run(TITLE)
    trun.font.name = BODY_FONT
    trun.font.size = Pt(14)
    trun.bold = True

    # (id, text, size, bold, italic, gap above this line's baseline)
    lines = [
        ('submitted_by', 'Submitted By', 12, True, False, 59),
        ('student', f'{STUDENT} ({REGISTER})', 14, True, False, 34),
        ('course', f'{COURSE} \u2013 BIG DATA ANALYTICS AND MANAGEMENT LABORATORY',
         11, True, False, 37),
        ('experiential', 'EXPERIENTIAL LEARNING PROJECT REPORT', 14, True, False, 56),
        ('fulfillment', 'In partial fulfillment for the award of the degree',
         14, False, True, 61),
        ('of', 'OF', 14, False, False, 60),
        ('master', 'MASTER OF ENGINEERING IN', 14, True, False, 37),
        ('cse', 'COMPUTER SCIENCE AND ENGINEERING', 14, True, False, 30),
        ('anna', 'ANNA UNIVERSITY, CHENNAI', 14, True, False, 55),
        ('nec', 'NATIONAL ENGINEERING COLLEGE, KOVILPATTI', 14, True, False, 29),
        ('autonomous', '(An Autonomous Institution)', 14, True, False, 28),
        ('month', MONTH_YEAR, 14, True, False, 28),
    ]
    for key, text, size, bold, italic, gap in lines:
        p = para(doc, text, size=size, bold=bold, italic=italic,
                 align=WD_ALIGN_PARAGRAPH.CENTER)
        exact(p, space(key, gap))


def certificate(doc):
    """The format heads this page BONAFIDE, not Bonafide Certificate, and sets
    the instructor's details as a left-aligned block under Course Instructor."""
    SZ = 12
    INDENT = 3.57          # where the instructor block starts, measured

    def run_in(p, text, bold=False):
        r = p.add_run(text)
        r.font.name = BODY_FONT
        r.font.size = Pt(SZ)
        r.bold = bold
        return r

    # The front matter is its own section, so this page is already fresh and
    # must not ask for another break.
    h = front_heading(doc, 'Bonafide', new_page=False)
    h.paragraph_format.space_after = Pt(space('cert_body', 24))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    exact(p, 20.5, before=0)
    for text, bold in (('This report titled ', False),
                       (f'\u201c{TITLE}\u201d', True),
                       (' is the bonafide work of \u201c', False),
                       (f'{STUDENT.title()} ({REGISTER})', True),
                       ('\u201d, who successfully carried out the Experiential '
                        'Learning work under my supervision.', False)):
        run_in(p, text, bold)

    def split_row(gap, left_plain, right_text, left_bold='', bold_right=True):
        """A bold label and plain text at the margin, with a heading at the
        instructor column. Only the label is bold, as the format has it."""
        row = doc.add_paragraph()
        exact(row, gap)
        row.paragraph_format.tab_stops.add_tab_stop(
            Inches(INDENT), WD_TAB_ALIGNMENT.LEFT)
        if left_bold:
            run_in(row, left_bold, bold=True)
        run_in(row, left_plain or ' ')
        row.runs[-1].add_tab()
        run_in(row, right_text, bold=bold_right)
        return row

    def indented(text, gap):
        row = doc.add_paragraph()
        exact(row, gap)
        row.paragraph_format.left_indent = Inches(INDENT)
        run_in(row, text)
        return row

    split_row(space('place', 100), 'K. R. Nagar, Kovilpatti', 'Course Instructor',
              left_bold='Place: ')
    # The date sits level with the instructor's name, in the white space the
    # format leaves beside the signature block.
    split_row(space('instructor', 36), CERT_DATE, INSTRUCTOR,
              left_bold='Date: ', bold_right=False)
    indented(INSTRUCTOR_RANK, space('asst', 18))
    indented('Department of CSE,', space('dept', 18))
    indented('National Engineering College, Kovilpatti.', space('college', 18))

    sp = doc.add_paragraph()
    exact(sp, 20.5, before=space('submitted_to', 30))
    run_in(sp, f'Submitted to {COURSE} \u2013 BIG DATA ANALYTICS AND MANAGEMENT '
               f'LABORATORY')
    vv = doc.add_paragraph()
    exact(vv, space('viva', 18))
    run_in(vv, 'viva voice examination held on____________________________')

    ex = doc.add_paragraph()
    exact(ex, 16, before=space('examiners', 190))
    ex.paragraph_format.tab_stops.add_tab_stop(
        Inches(TEXT_W), WD_TAB_ALIGNMENT.RIGHT)
    run_in(ex, 'Internal Examiner')
    ex.runs[-1].add_tab()
    run_in(ex, 'Co-Examiner')


def abstract(doc):
    front_heading(doc, "Abstract")
    body(doc,
         "Everyone agrees that the weather has changed, but questions such as how much "
         "hotter a district has become, in which season, and how often the temperature "
         "now crosses 40 \u00b0C cannot be answered from memory. They need a long, complete, "
         "hour-by-hour record, and that record is far too large to open in a spreadsheet "
         "or to study by hand. This project builds a Big Data pipeline that measures how "
         "the climate of Tamil Nadu has changed over 86 years, using 28,647,554 hourly "
         "weather readings for all 38 districts of the state, covering 1940 to 2025 and "
         "occupying 942 MB on disk.")
    body(doc,
         "The hourly archive is collected from the Open-Meteo Historical Weather API, "
         "which serves the ERA5 reanalysis produced by the European Centre for "
         "Medium-Range Weather Forecasts. The data is stored in the Hadoop Distributed "
         "File System on a cluster and on local disk in this single-node setup. Apache "
         "Spark cleans the archive and reduces it to 39,216 district-month rows. The same "
         "aggregation is written twice, once as Hadoop Streaming MapReduce with an "
         "in-mapper combiner and once as HiveQL, and the two produce identical results, "
         "which confirms that the aggregation is correct. Spark SQL then computes "
         "least-squares warming trends per district, anomalies against the 1961\u20131990 "
         "normal used by the WMO and the IMD, seasonal rainfall shares and extreme-heat "
         "counts, while statsmodels fits a seasonal ARIMA model for forecasting.")
    body(doc,
         "The results show that Tamil Nadu is warming at +0.60 \u00b0C per century since 1950 "
         "and at +1.45 \u00b0C per century since 1990, that 26 of the 38 districts recorded "
         "their hottest month ever in 2010 or later, and that nights are warming more than "
         "twice as fast as days, at +0.69 \u00b0C per century against +0.30. The project also "
         "reports its negative findings rather than hiding them: a benchmark shows that "
         "plain pandas is faster than Spark at this data size, and the seasonal ARIMA model "
         "forecasts monthly temperature well, with a holdout error of 0.61 \u00b0C, but fails on "
         "monthly rainfall. A public web dashboard presents every result together with live "
         "weather for all 38 districts and real thermometer readings from ten airports, and "
         "it is deployed automatically through GitHub Actions.")


FIGURES = [
    ("3.1", "Data Flow Diagram"),
    ("3.2", "System Architecture"),
    ("6.1", "Raw Hourly Archive (data_tn/raw/Chennai.csv)"),
    ("6.2", "District-Month Table from MapReduce (mr_tn_district_monthly.csv)"),
    ("6.3", "Per-District Warming Trends (tn_district_trends.csv)"),
    ("7.1", "Dashboard \u2013 Live Conditions for all 38 Districts"),
    ("7.2", "Dashboard \u2013 Date and District Lookup with Seasonal ARIMA"),
    ("7.3", "Dashboard \u2013 Warming Trends and Warming Stripes"),
    ("7.4", "Dashboard \u2013 District Ranking and District Explorer"),
    ("7.5", "Dashboard \u2013 Engine Benchmark, Pipeline and Limitations"),
    ("7.6", "Dashboard \u2013 Mobile View"),
    ("7.7", "Annual Mean Temperature of Tamil Nadu, 1940\u20132025"),
    ("7.8", "All 38 Districts Ranked by Warming Rate"),
    ("7.9", "Month by Decade Temperature Anomaly Grid"),
    ("7.10", "Rainfall by Season and the Wettest Districts"),
    ("7.11", "Hours at or above 40 \u00b0C in each Year"),
    ("7.12", "Annual Rainfall and its Trend"),
    ("7.13", "Decade in which each District set its Hottest Month"),
    ("7.14", "Seasonal ARIMA Forecast of Monthly Temperature"),
    ("7.15", "Processing Time by Engine"),
]

TABLES = [
    ("5.1", "Tools and Technologies Used"),
    ("5.2", "Measured Execution Time"),
    ("5.3", "System Configuration"),
    ("6.1", "Columns of the Hourly Dataset"),
    ("6.2", "Data Cleaning Steps and Row Counts"),
    ("7.1", "Output Parameters"),
]


def lists(doc):
    front_heading(doc, "List of Figures")
    table(doc, ["Figure No", "Figure Title", "Page No"],
          [[n, t, pg(f"Figure {n}")] for n, t in FIGURES],
          widths=[0.9, 4.45, 1.15], font=11)

    front_heading(doc, "List of Tables")
    table(doc, ["Table No", "Table Name", "Page No"],
          [[n, t, pg(f"Table {n}")] for n, t in TABLES],
          widths=[0.9, 4.45, 1.15], font=11)


# The chapter number and the section number share the first column, which is
# how the format sets the contents.
CONTENTS = [
    ("", "Abstract", "ABSTRACT"),
    ("", "List of Figures", "LIST OF FIGURES"),
    ("", "List of Tables", "LIST OF TABLES"),
    ("1", "Introduction", "CHAPTER - 1 INTRODUCTION"),
    ("2", "Literature Survey", "CHAPTER - 2 LITERATURE SURVEY"),
    ("3", "Proposed Work", "CHAPTER - 3 PROPOSED WORK"),
    ("3.1", "Data Flow Diagram", "3.1 Data Flow Diagram"),
    ("3.2", "System Architecture", "3.2 System Architecture"),
    ("3.3", "Processing Algorithm", "3.3 Processing Algorithm"),
    ("4", "Module Description", "CHAPTER - 4 MODULE DESCRIPTION"),
    ("4.1", "Data Collection Module", "4.1 Data Collection Module"),
    ("4.2", "Data Storage Module (HDFS)", "4.2 Data Storage Module"),
    ("4.3", "Data Preprocessing Module (PySpark)", "4.3 Data Preprocessing Module"),
    ("4.4", "Aggregation Module (Hadoop MapReduce)", "4.4 Aggregation Module"),
    ("4.5", "Query Module (Apache Hive)", "4.5 Query Module"),
    ("4.6", "Analysis and Forecasting Module", "4.6 Analysis and Forecasting Module"),
    ("4.7", "Benchmark Module", "4.7 Benchmark Module"),
    ("4.8", "Visualization and Deployment Module",
     "4.8 Visualization and Deployment Module"),
    ("5", "System Requirements", "CHAPTER - 5 SYSTEM REQUIREMENTS"),
    ("5.1", "Software and Tools", "5.1 Software and Tools"),
    ("5.2", "Performance Requirements", "5.2 Performance Requirements"),
    ("5.3", "Hardware Requirements", "5.3 Hardware Requirements"),
    ("6", "Dataset Description", "CHAPTER - 6 DATASET DESCRIPTION"),
    ("6.1", "Dataset Overview", "6.1 Dataset Overview"),
    ("6.2", "Data Storage in HDFS", "6.2 Data Storage in HDFS"),
    ("6.3", "Hive Table Design", "6.3 Hive Table Design"),
    ("6.4", "HiveQL Analysis Queries", "6.4 HiveQL Analysis Queries"),
    ("6.5", "Data Cleaning and Validation", "6.5 Data Cleaning and Validation"),
    ("6.6", "Dataset Screenshots", "6.6 Dataset Screenshots"),
    ("7", "Implementation and Results", "CHAPTER - 7 IMPLEMENTATION AND RESULTS"),
    ("7.1", "Preprocessing Program", "7.1 Preprocessing Program"),
    ("7.2", "MapReduce Program", "7.2 MapReduce Program"),
    ("7.3", "Dashboard Program", "7.3 Dashboard Program"),
    ("7.4", "Environment Setup and Run Commands",
     "7.4 Environment Setup and Run Commands"),
    ("7.5", "Pipeline Execution and Verification",
     "7.5 Pipeline Execution and Verification"),
    ("7.6", "Dashboard Results", "7.6 Dashboard Results"),
    ("7.7", "Analysis Charts", "7.7 Analysis Charts"),
    ("7.8", "Output Parameters", "7.8 Output Parameters"),
    ("8", "Conclusion", "CHAPTER - 8 CONCLUSION"),
    ("9", "Future Enhancement", "CHAPTER - 9 FUTURE ENHANCEMENT"),
    ("", "References", "REFERENCES"),
]


def contents(doc):
    front_heading(doc, "Table of Contents")
    # Forty-odd entries, so the rows are set a little tighter than the lists
    # to keep the contents on a single page.
    table(doc, ["S. No", "Section Title", "Page No"],
          [[n, t, pg(k)] for n, t, k in CONTENTS],
          widths=[0.9, 4.45, 1.15], font=10, pad=0)


# ============================================================== chapter 1
def introduction(doc):
    # The body already begins on a fresh page because it is a new section, so
    # this chapter must not ask for another break or it leaves a blank page.
    chapter(doc, 1, "Introduction", new_page=False)

    subsec(doc, "Background")
    body(doc,
         "Weather affects farming, water supply, electricity demand and public health in "
         "Tamil Nadu every single day. Over long periods the weather also changes, and "
         "those changes decide which crops can be grown, how much water a district can "
         "expect and how often people are exposed to dangerous heat. Measuring that change "
         "needs a long record with no gaps, and such a record is very large: 86 years of "
         "hourly readings for 38 districts comes to more than 28 million rows. A spreadsheet "
         "cannot open a file of that size, and a single program working row by row is slow "
         "and cannot grow with the data. This project therefore uses Big Data technologies "
         "\u2013 Hadoop HDFS, Hadoop MapReduce, Apache Hive and Apache Spark \u2013 to store, clean, "
         "aggregate and analyse the archive, and presents the results through a public web "
         "dashboard that also shows live weather for every district.")

    subsec(doc, "Problem Statement")
    body(doc,
         "Long-term climate records for Tamil Nadu are too large, too detailed and too "
         "continuous to be analysed by hand or by ordinary single-machine tools. Because "
         "of this, simple and important questions remain unanswered at district level: how "
         "fast is each district warming, which season is changing most, how much of the "
         "rain now comes from the northeast monsoon, and how many hours in a year cross "
         "40 \u00b0C. Existing public weather services report today's weather, not the long-term "
         "change, and published climate studies work at national or global scale rather "
         "than at district scale. A Big Data pipeline is therefore required to process the "
         "full hourly archive and turn it into clear, district-level answers.")

    subsec(doc, "Objectives")
    body(doc,
         "The main objective of the Tamil Nadu Climate Explorer is to measure, at district "
         "level, how the climate of the state has changed over 86 years, and to do so with "
         "tools that would continue to work if the data were twenty times larger. The "
         "specific objectives are as follows.")
    bullets(doc, [
        "To collect 86 years of hourly weather data for all 38 districts of Tamil Nadu "
        "from an open scientific archive.",
        "To store the collected data using the Hadoop Distributed File System.",
        "To clean and preprocess 28.6 million hourly readings using Apache Spark.",
        "To aggregate the hourly data into monthly records using Hadoop Streaming "
        "MapReduce with an in-mapper combiner.",
        "To write the same aggregation and seven analysis queries in HiveQL and to "
        "cross-check both results.",
        "To compute warming trends, anomalies, seasonal rainfall shares and extreme-heat "
        "counts using Spark SQL.",
        "To build day-by-day climate normals for every district and every calendar day.",
        "To forecast monthly temperature and rainfall using a seasonal ARIMA model and to "
        "validate it on held-out data.",
        "To compare the processing time of pandas, Spark and MapReduce on the same job.",
        "To present every result through an interactive web dashboard with live weather "
        "and real airport station readings, deployed automatically.",
    ])

    subsec(doc, "Existing System")
    body(doc,
         "At present, climate information for Tamil Nadu is obtained either from daily "
         "weather applications or from published climate reports. Weather applications show "
         "the current temperature and a short forecast, but they do not show how the climate "
         "of a district has changed over decades. Published climate studies do measure "
         "long-term change, but they usually work with monthly data at national or global "
         "scale, so district-level questions cannot be answered from them.")
    body(doc,
         "Analysis of large climate files using spreadsheets or single-machine programs is "
         "also limited, because a spreadsheet can hold only about one million rows while "
         "this archive contains more than 28 million, and because a single process is "
         "restricted by the memory of one computer. In addition, monthly averages hide "
         "short events: a very hot afternoon disappears inside the average of a mild month, "
         "so questions about extreme heat cannot be answered at all. These limitations "
         "highlight the need for a Big Data solution that stores the hourly archive in HDFS "
         "and processes it with MapReduce, Hive and Spark.")


# ============================================================== chapter 2
def literature(doc):
    chapter(doc, 2, "Literature Survey")

    paragraphs = [
        "Rohde et al. (2013) describe how scattered weather station records are combined "
        "into a single estimate of land surface temperature on a map grid. They explain "
        "why each gridded value carries an uncertainty and why nearby places can share the "
        "same estimate. This project follows that reasoning by treating every ERA5 value "
        "as an area average rather than a point reading, and by showing real station "
        "readings beside the modelled values. [1]",

        "Hersbach et al. (2020) present ERA5, the reanalysis used as the dataset of this "
        "project. They explain how a weather model is constrained by observations hour by "
        "hour to produce a complete and consistent record of the atmosphere. The paper "
        "establishes that reanalysis gives an unbroken hourly record where real stations "
        "have gaps, which is exactly the property this project depends on. [2]",

        "Dean and Ghemawat (2008) introduce the MapReduce programming model. They describe "
        "how a large computation is expressed as a map function and a reduce function, how "
        "input is divided into splits, how intermediate results are sorted and grouped by "
        "key, and how a combiner reduces the amount of data that must be transferred. The "
        "MapReduce stage of this project follows that structure directly, including the "
        "in-mapper combiner. [3]",

        "Thusoo et al. (2009) introduce Hive and explain how SQL can be executed over files "
        "stored in HDFS by translating queries into MapReduce jobs. They argue that most "
        "users of a data platform know SQL rather than distributed programming. This "
        "project applies that argument by writing the same aggregation in HiveQL as well "
        "as in MapReduce, so that the analysis is open to anyone who knows SQL. [4]",

        "Zaharia et al. (2016) describe Spark and its in-memory execution model, and "
        "explain why keeping data in memory between stages is faster than writing it to "
        "disk after every step. They also note that the advantage depends on the size of "
        "the data and the nature of the job, which is consistent with the benchmark "
        "measured in this project, where a single pandas process is faster than Spark at "
        "this data size. [5]",

        "Radhika, Gouda and Sathish Kumar (2022) apply a seasonal ARIMA model to Indian "
        "climate data and report the model orders that fit the monthly series. The "
        "forecasting stage of this project follows the same method, and the model order "
        "selected independently by information criterion here, (2,0,2)(0,1,1,12), is the "
        "same order the paper reports, which is a useful confirmation. [6]",

        "Wu (2016) applies Hadoop MapReduce to weather log files and shows how daily and "
        "monthly summaries can be produced from large volumes of raw observations. The "
        "work demonstrates the practical pattern of aggregating weather records by key, "
        "which this project implements for district and month. [7]",

        "Shvachko et al. (2010) describe the Hadoop Distributed File System, its division "
        "of large files into blocks, the replication that protects against the loss of a "
        "machine, and the separation of the NameNode metadata from the DataNode blocks. "
        "This is the storage model used for the 942 MB hourly archive in this project. [8]",
    ]
    for text in paragraphs:
        body(doc, text)

    subsec(doc, "Summary of the Survey")
    body(doc,
         "The surveyed work establishes the four foundations this project stands on: "
         "gridded temperature estimates carry uncertainty and must be treated as area "
         "averages; reanalysis provides the complete hourly record that station data "
         "cannot; MapReduce, HDFS and Hive provide the distributed storage and aggregation "
         "model, including the combiner optimisation; and seasonal ARIMA is an accepted "
         "method for monthly climate series in India. This project combines them at a "
         "scale and resolution that the surveyed work does not address, namely 28.6 "
         "million hourly readings for all 38 districts of a single Indian state over 86 "
         "years, and it adds a measurement the literature rarely reports, which is a "
         "direct comparison of pandas, Spark and MapReduce on the identical job.")


# ============================================================== chapter 3
def proposed_work(doc):
    chapter(doc, 3, "Proposed Work")
    body(doc,
         "The Tamil Nadu Climate Explorer is a Big Data climate-analysis and weather "
         "intelligence system built for all 38 districts of Tamil Nadu. Hourly data from "
         "1940 to 2025 is downloaded from the Open-Meteo Historical Weather API in "
         "resumable ten-year chunks and stored in HDFS. Apache Spark reads all 38 files in "
         "parallel, applies an explicit schema, converts missing values written as the text "
         "NaN into true nulls, removes impossible readings and duplicates, and derives year, "
         "month, decade, hour and season for every row. Hadoop Streaming MapReduce then "
         "reduces 28.6 million hourly rows to 39,216 district-month rows, combining partial "
         "sums inside each mapper so that only a few thousand records are shuffled. The same "
         "aggregation is expressed in HiveQL, and seven HiveQL analysis queries answer "
         "questions such as which decade set each district's temperature record. Spark SQL "
         "computes least-squares trends, anomalies and extremes; a separate stage builds "
         "day-by-day normals; and a seasonal ARIMA model projects the statewide monthly "
         "series two years ahead. All results are exported as a single JSON file and shown "
         "in a web dashboard, which also fetches live conditions for all 38 districts and "
         "live thermometer readings from ten airport stations.")

    sec(doc, "3.1 Data Flow Diagram")
    body(doc,
         "Figure 3.1 illustrates the end-to-end data flow: the hourly archive is collected "
         "from an open scientific API, stored in HDFS, cleaned with Apache Spark, "
         "aggregated with MapReduce and Hive, analysed with Spark SQL and statsmodels, and "
         "passed to the dashboard. Each stage reduces the amount of data and increases its "
         "meaning: 28.6 million hourly readings become 39,216 monthly rows, and those "
         "become a small set of trends, normals and forecasts that a browser can display "
         "instantly.")
    figure(doc, CHARTS / "dfd.png", "Figure 3.1: Data Flow Diagram", width=6.2)

    subsec(doc, "Data Source and HDFS Storage")
    body(doc,
         "The input layer uses the ERA5 hourly archive served by the Open-Meteo Historical "
         "Weather API, which is free, keyless and licensed under CC BY 4.0. It covers 1 "
         "January 1940 to 31 December 2025 for the headquarters point of all 38 districts "
         "and contains temperature, relative humidity, rainfall and wind speed for every "
         "hour. The 38 district files, 942 MB in total, are stored in HDFS under "
         "/climate/tn/raw on a cluster, and on local disk in this single-node setup. HDFS "
         "divides each file into blocks, distributes them and replicates them, so that "
         "large files can be read by many machines at once without risk of data loss.")

    subsec(doc, "Data Processing and Aggregation")
    body(doc,
         "Apache Spark reads every file in parallel, applies the schema, converts NaN text "
         "into nulls, drops rows without a temperature, rejects values outside \u221220 \u00b0C to "
         "60 \u00b0C, removes duplicate district and hour pairs and derives the time and season "
         "columns. Of 28,647,820 raw lines, 28,647,554 survive, a loss of 0.0009 per cent. "
         "Hadoop Streaming MapReduce then reduces the hourly rows to 39,216 district-month "
         "rows using 64 MB input splits, parallel mappers, an in-mapper combiner, a sort "
         "that acts as the shuffle, and a reducer that enforces the rule that a month needs "
         "at least 672 hourly readings. The same aggregation is written in HiveQL, and both "
         "routes produce identical output.")

    subsec(doc, "Analysis and Forecasting")
    body(doc,
         "Spark SQL computes least-squares warming trends per district in degrees per "
         "century with R-squared, anomalies against the 1961\u20131990 normal used by the WMO "
         "and the IMD, seasonal rainfall shares for the four IMD seasons, and extreme-heat "
         "counts. A separate stage builds 13,870 day-by-day normals, one for each district "
         "and each calendar day, and statsmodels fits a seasonal ARIMA model whose order is "
         "selected by information criterion and which is validated on 24 held-out months. "
         "Twenty-three small CSV aggregates are written to the output directory and then "
         "exported as a single JSON document.")

    subsec(doc, "Dashboard Output")
    body(doc,
         "The web dashboard presents the results in five views \u2013 Now, Predict, Trends, "
         "Districts and Method \u2013 with charts drawn by Chart.js from the inlined JSON, so "
         "the page opens with no server and no database. A separate live layer bypasses "
         "the archive completely: current conditions for all 38 districts are fetched from "
         "the Open-Meteo forecast API on every page load, and real thermometer readings "
         "from ten airport stations are fetched from the Iowa State mesonet. Every value "
         "shown is labelled as a forecast, an observation or a long-term normal, so the "
         "reader always knows what kind of number is on screen.")

    sec(doc, "3.2 System Architecture")
    body(doc,
         "The system is built as six layers. Each layer uses only the layer below it, so "
         "any layer can be replaced without rewriting the others: the storage layer can "
         "move from local disk to a real HDFS cluster, and the aggregation layer can run as "
         "MapReduce or as Hive, without changing any other stage. Figure 3.2 shows how "
         "these layers work together.")
    figure(doc, CHARTS / "architecture.png", "Figure 3.2: System Architecture", width=5.6)

    subsec(doc, "Data Source and Storage Layers")
    body(doc,
         "The data source layer supplies the ERA5 hourly archive for 38 district points "
         "from 1940 to 2025. Two further sources feed the live layer: the Open-Meteo "
         "forecast API for current conditions and the 16-day forecast, and the Iowa State "
         "mesonet for real METAR thermometer readings from ten airports. The storage layer "
         "holds the 38 CSV files, 942 MB in total, in HDFS under /climate/tn/raw on a "
         "cluster and on local disk in this setup; the Hadoop 3.3.4 client libraries are on "
         "the classpath and perform the file reading in both cases.")

    subsec(doc, "Processing and Aggregation Layers")
    body(doc,
         "Apache Spark 3.5.3 running as local[*] across eight cores reads, cleans and "
         "reshapes the archive, applying the schema, the NaN conversion, the range check "
         "and the de-duplication, and deriving the time and season columns. Hadoop "
         "Streaming MapReduce reduces the hourly data to monthly records using 64 MB "
         "splits, parallel mappers, an in-mapper combiner, a sort that acts as the shuffle "
         "and a single reducer. HiveQL expresses the same aggregation and seven analysis "
         "queries over the tables tn_hourly and tn_monthly.")

    subsec(doc, "Analysis and Presentation Layers")
    body(doc,
         "Spark SQL computes least-squares trends in degrees per century with R-squared, "
         "anomalies against the 1961\u20131990 normal, seasonal rainfall shares and "
         "extreme-heat counts. statsmodels fits the seasonal ARIMA model, and a separate "
         "stage builds the 13,870 day-by-day normals. The presentation layer is a single "
         "self-contained HTML page that displays all results in five views using Chart.js, "
         "fetches the live layer directly in the browser, and is published to GitHub Pages "
         "by a GitHub Actions workflow on every push.")

    sec(doc, "3.3 Processing Algorithm")
    numbered(doc, [
        "Download the hourly archive for 38 districts in resumable ten-year chunks.",
        "Store the merged district files in HDFS.",
        "Read all files in Spark with an explicit schema.",
        "Convert NaN text to null, drop rows without temperature, apply the range check "
        "and remove duplicates.",
        "Derive year, month, decade, hour and season for every row.",
        "Cut the input into 64 MB line-aligned splits and run one mapper per split.",
        "Emit partial sums per district-month from each mapper, which is in-mapper "
        "combining.",
        "Sort the mapper output by key, which performs the shuffle.",
        "Combine the partial sums in the reducer and emit a month only if it has at least "
        "672 hourly readings.",
        "Register the cleaned data as Hive tables and execute the seven HiveQL queries.",
        "Compute per-district least-squares trends from distributed sums.",
        "Compute anomalies against the 1961\u20131990 baseline and the month by decade grid.",
        "Count hours at or above 40 \u00b0C and compare day with night warming.",
        "Build day-by-day normals for every district and calendar day.",
        "Select the seasonal ARIMA order by AIC, refit without the last 24 months and "
        "measure the error against them.",
        "Benchmark pandas, Spark on one core, Spark on eight cores and MapReduce.",
        "Export every result table as one JSON document and inline it into the dashboard.",
        "Publish the dashboard through GitHub Actions to GitHub Pages.",
    ])


# ============================================================== chapter 4
def modules(doc):
    chapter(doc, 4, "Module Description")

    mods = [
        ("Data Collection Module",
         "This module collects the hourly weather archive for the headquarters town of "
         "each of the 38 districts of Tamil Nadu from the Open-Meteo Historical Weather "
         "API, which serves the ERA5 reanalysis. Because the archive limits the size of a "
         "single request, the module downloads the data in small resumable pieces.",
         ["Request hourly temperature, humidity, rainfall and wind for 38 district points.",
          "Split each district into nine ten-year chunks, giving 342 small requests.",
          "Run only two downloads at a time to stay inside the hourly quota.",
          "Read the server's Retry-After header on HTTP 429 and wait exactly that long.",
          "Resume an interrupted download instead of starting again.",
          "Merge the nine chunks of each district into one CSV file."],
         "Open-Meteo Historical Weather API, Python, urllib."),

        ("Data Storage Module (HDFS)",
         "This module stores the collected archive using the Hadoop Distributed File "
         "System. HDFS splits a large file into blocks across many machines and keeps "
         "replicas of each block, so that storage and reading can both be shared while a "
         "machine failure does not lose data. In this single-node setup the same files are "
         "read from local disk and the code is unchanged.",
         ["Store 38 district CSV files totalling 942 MB.",
          "Organise the raw archive under one project directory.",
          "Provide the input path for MapReduce, Hive and Spark.",
          "Support replication and distributed reading on a cluster."],
         "Hadoop HDFS, Hadoop 3.3.4 client libraries."),

        ("Data Preprocessing Module (PySpark)",
         "This module cleans the hourly archive using Apache Spark before any analysis is "
         "performed. It is the stage that decides whether the later results are correct, "
         "because one badly handled missing value can spoil an entire month's total.",
         ["Read all 38 files in parallel with an explicit schema.",
          "Remove the metadata and header lines embedded in every CSV file.",
          "Convert the text NaN, which the archive writes for a gap, into a true null.",
          "Drop rows with no temperature instead of filling them with a guess.",
          "Reject readings outside the range \u221220 \u00b0C to 60 \u00b0C.",
          "Remove duplicate district and hour pairs.",
          "Derive year, month, decade, hour and the four IMD seasons.",
          "Reduce the hourly rows to 39,216 district-month rows."],
         "Apache Spark 3.5.3, PySpark, Python."),

        ("Aggregation Module (Hadoop MapReduce)",
         "This module performs the central aggregation of the project using Hadoop "
         "Streaming, in which the mapper and the reducer are ordinary Python programs that "
         "read standard input and write standard output. The mapper keeps a running total "
         "for every district-month it sees and emits only the finished partial sums, which "
         "is the in-mapper combiner pattern and is the reason the job is fast.",
         ["Cut each input file into 64 MB splits aligned to line boundaries.",
          "Run one mapper process per split in parallel.",
          "Recover the district name from the input file name supplied by Hadoop.",
          "Emit partial sums of temperature, count, rainfall, minimum and maximum.",
          "Sort the mapper output by key, which is the shuffle stage.",
          "Combine the partial sums in the reducer and emit the monthly means.",
          "Require at least 672 hourly readings before a month is emitted.",
          "Count the hours at or above 40 \u00b0C in a second MapReduce job."],
         "Hadoop Streaming MapReduce, Python."),

        ("Query Module (Apache Hive)",
         "This module expresses the same work as SQL so that the data can be queried by "
         "anyone who knows SQL rather than only by a programmer. The file contains the "
         "table definitions a real Hive cluster needs and seven analysis queries which run "
         "unchanged through Spark SQL in this setup.",
         ["Define an external table over the raw CSV files stored in HDFS.",
          "Recover the district from INPUT__FILE__NAME, a Hive virtual column.",
          "Build cleaned hourly and monthly tables stored in the ORC format.",
          "Compute statewide yearly temperature and rainfall.",
          "Compute each season's percentage share of a district's annual rain using a "
          "window function.",
          "Find the hottest month ever recorded in each district.",
          "Count how many districts set that record in each decade.",
          "Find the wettest and driest year of each district in one pass."],
         "Apache Hive, HiveQL, Spark SQL."),

        ("Analysis and Forecasting Module (Spark SQL and statsmodels)",
         "This module turns the monthly table into the figures that are actually quoted. "
         "Trends are computed as distributed sums so that no district's data has to be "
         "collected onto one machine, which is what allows the same code to scale.",
         ["Fit least-squares trends per district in degrees per century, with R-squared.",
          "Measure anomalies against the 1961\u20131990 normal used by the WMO and the IMD.",
          "Compute seasonal rainfall shares for the four IMD seasons.",
          "Count hours at or above 40 \u00b0C for every district and year.",
          "Compare daytime warming with night-time warming from the hourly layer.",
          "Build 13,870 day-by-day normals, one per district per calendar day.",
          "Fit a seasonal ARIMA model and validate it on 24 held-out months."],
         "Apache Spark SQL, PySpark, statsmodels, NumPy, pandas."),

        ("Benchmark Module",
         "This module measures whether the distributed tools actually earn their place. "
         "The identical job is executed on four engines and timed, and the result is "
         "reported as measured even though it does not support the expected conclusion.",
         ["Run the same aggregation on pandas in a single process.",
          "Run it on Spark restricted to one core.",
          "Run it on Spark using all eight cores.",
          "Run it on MapReduce with eight parallel mappers.",
          "Record the execution time and the number of result rows for each engine."],
         "pandas, Apache Spark, Hadoop Streaming, Python."),

        ("Visualization and Deployment Module",
         "This module presents every result through an interactive web dashboard and "
         "publishes it automatically. The dashboard also provides the velocity dimension "
         "of the project, because the archive ends in 2025 while weather stations continue "
         "to report every hour.",
         ["Export all result tables as one JSON file and inline it into the page.",
          "Display five views: Now, Predict, Trends, Districts and Method.",
          "Draw charts with Chart.js and show the warming stripes of 86 years.",
          "Fetch live conditions for all 38 districts in a single API request.",
          "Fetch live thermometer readings from ten airport weather stations.",
          "Label every prediction as a forecast, an observation or a long-term normal.",
          "Deploy the dashboard to GitHub Pages through GitHub Actions on every push.",
          "Produce nine analysis charts with Matplotlib for the report."],
         "HTML, CSS, JavaScript, Chart.js, Matplotlib, GitHub Actions, GitHub Pages."),
    ]

    for number, (title, desc, funcs, tools) in enumerate(mods, 1):
        sec(doc, f"4.{number} {title}")
        body(doc, desc)
        bullets(doc, funcs)
        tools_line(doc, tools)


# ============================================================== chapter 5
def requirements(doc):
    chapter(doc, 5, "System Requirements")
    body(doc,
         "This chapter consolidates the software, performance and hardware requirements "
         "for running the Tamil Nadu Climate Explorer and its data-processing pipeline.")

    sec(doc, "5.1 Software and Tools")
    body(doc,
         "Table 5.1 summarizes the principal technologies used in the project and their "
         "roles.")
    table(doc, ["Tool / Technology", "Role in Project", "Output / Function"], [
        ["Hadoop HDFS", "Distributed storage", "Stores the 942 MB hourly archive as blocks with replication"],
        ["Hadoop Streaming MapReduce", "Aggregation engine", "Reduces 28.6 M hourly rows to 39,216 monthly rows"],
        ["Apache Hive (HiveQL)", "SQL query layer", "Table definitions and seven analysis queries"],
        ["Apache Spark 3.5.3", "Processing and analysis", "Cleaning, trends, anomalies, extremes, climatology"],
        ["Spark SQL", "Query engine", "Executes the HiveQL queries in this single-node setup"],
        ["Python 3.10", "Implementation language", "All pipeline stages, mappers and reducers"],
        ["pandas, NumPy", "Tabular computation", "Result tables and the single-process benchmark"],
        ["statsmodels", "Statistical modelling", "Seasonal ARIMA forecast with holdout validation"],
        ["Matplotlib", "Static visualisation", "The nine analysis charts in this report"],
        ["Chart.js 4.4.1", "Web visualisation", "Interactive charts in the dashboard"],
        ["Open-Meteo APIs", "Data source", "ERA5 archive, live conditions and 16-day forecast"],
        ["Iowa State mesonet", "Observation source", "Live METAR readings from ten airport stations"],
        ["GitHub Actions", "Automation", "Builds and deploys the dashboard on every push"],
        ["GitHub Pages", "Hosting", "Serves the public dashboard"],
    ], widths=[1.81, 1.66, 3.03], caption="Table 5.1: Tools and Technologies Used", font=9.5)

    sec(doc, "5.2 Performance Requirements")
    body(doc,
         "The system must process the hourly archive of all 38 districts of Tamil Nadu "
         "while maintaining good processing speed and complete data accuracy.")

    subsec(doc, "System Performance")
    bullets(doc, [
        "Cleaning and reshaping 28.6 million rows must complete in a few minutes.",
        "The aggregation must produce identical results on MapReduce and on Spark.",
        "Hive queries must return within seconds over the monthly table.",
        "The dashboard must load from a single file and fetch live data in one request.",
        "The complete pipeline must finish in under ten minutes on an eight-core machine.",
    ])

    subsec(doc, "Data Processing Performance")
    bullets(doc, [
        "Input and output: HDFS must provide block-level distributed reading of the "
        "942 MB archive.",
        "Efficient processing: Spark must handle the NaN conversion, the range check and "
        "the de-duplication in one pass.",
        "Shuffle volume: the in-mapper combiner must reduce the shuffle from 28.6 million "
        "records to a few thousand partial sums.",
        "Data quality: a month must be rejected unless it holds at least 672 hourly "
        "readings, and a year unless it holds all twelve months.",
    ])

    subsec(doc, "Scalability")
    bullets(doc, [
        "The same mapper, reducer and HiveQL files run unchanged on a multi-node Hadoop "
        "cluster; only the input and output paths change.",
        "Spark scales from one core to eight within this machine and from one machine to "
        "many on a cluster.",
        "Adding more districts, more states or more years requires no code change, only "
        "more input files.",
        "The architecture allows further analysis stages and machine-learning models to "
        "be added on top of the monthly table.",
    ])

    subsec(doc, "Reliability and Fault Tolerance")
    bullets(doc, [
        "HDFS replicates every block, so the loss of a machine does not lose data.",
        "MapReduce re-executes a failed task on another node.",
        "The cleaning stage rejects impossible values rather than letting them reach the "
        "results.",
        "The 672-hour and twelve-month rules prevent partial periods from appearing as "
        "records.",
        "The dashboard falls back to a committed snapshot of station readings when the "
        "live request fails.",
    ])

    subsec(doc, "Measured Execution Time")
    body(doc,
         "Table 5.2 reports times measured on the development machine, an eight-core "
         "laptop. The four engine timings are the output of the benchmark stage and refer "
         "to the identical job: read the hourly archive, drop bad rows and compute every "
         "district-month mean.")
    table(doc, ["Operation", "Measured Time", "Remark"], [
        ["Download of the full archive", "Several hours", "342 requests, limited by the API quota, resumable"],
        ["Spark cleaning, 28.6 M rows", "About 2 minutes", "Eight cores, local mode"],
        ["pandas, single process", "94.5 s", "Fastest single-machine engine at this data size"],
        ["Spark local[1], one core", "520.3 s", "Spark overhead with no parallelism"],
        ["Spark local[*], eight cores", "125.5 s", "4.1 times faster than Spark on one core"],
        ["MapReduce, eight mappers", "59.5 s", "Fastest overall, due to in-mapper combining"],
        ["Seven HiveQL queries", "Seconds each", "Executed over the cached monthly table"],
        ["Seasonal ARIMA fit and backtest", "Under a minute", "Four candidate orders, then a 24-month holdout"],
        ["Full pipeline, all stages", "About 9 minutes", "7 minutes when the benchmark is skipped"],
    ], widths=[2.18, 1.40, 2.92], caption="Table 5.2: Measured Execution Time", font=9.5)

    subsec(doc, "Integration Performance")
    bullets(doc, [
        "The handover between HDFS, MapReduce, Hive and Spark is by file, so no stage "
        "waits on another process.",
        "The MapReduce output and the Spark output must agree row for row; the pipeline "
        "compares them and reports the difference.",
        "The export stage must collapse 23 result tables into a single JSON document "
        "small enough to inline in the page.",
        "The dashboard must obtain live conditions for all 38 districts in one API "
        "request rather than 38.",
    ])

    subsec(doc, "Performance Monitoring")
    bullets(doc, [
        "Use the NameNode and ResourceManager web interfaces to monitor HDFS and cluster "
        "performance on a cluster.",
        "Use the Spark web interface on port 4040 to inspect stages, tasks and shuffle "
        "volume.",
        "Read the data quality report written by the cleaning stage, which records the "
        "row count after every step.",
        "Read the benchmark table, which records the execution time and row count of "
        "every engine.",
    ])

    sec(doc, "5.3 Hardware Requirements")
    body(doc,
         "The configurations in Table 5.3 describe the minimum and recommended "
         "environments for Hadoop, HDFS, MapReduce, Hive and Spark.")
    table(doc, ["Component", "Minimum Requirement", "Recommended Requirement", "Purpose"], [
        ["Processor (CPU)", "Intel Core i3 or equivalent", "Intel Core i5 / i7, 8 cores or more", "Parallel map tasks and Spark executors"],
        ["RAM (Memory)", "8 GB", "16 GB or more", "The Spark driver is given 6 GB"],
        ["Hard disk (Storage)", "100 GB HDD", "500 GB SSD or higher", "942 MB archive plus results and intermediate files"],
        ["Java", "JDK 11", "JDK 17", "Spark 3.5 does not support Java 25"],
        ["Network", "Broadband", "High-speed connection", "342 archive requests and the live weather APIs"],
        ["Monitor", "15-inch display", "17-inch or above", "Dashboard charts and the district table"],
    ], widths=[1.30, 1.61, 1.76, 1.83], caption="Table 5.3: System Configuration", font=9.5)

    subsec(doc, "Cluster Setup")
    body(doc,
         "On a real cluster the project uses HDFS for storage, YARN for scheduling and "
         "Hadoop Streaming for the MapReduce jobs, with the NameNode holding the file "
         "system metadata and the DataNodes holding the blocks. In this project the "
         "pipeline was executed on a single Windows machine, where Spark runs in local "
         "mode across eight cores and a driver program reproduces the Hadoop execution "
         "flow of split, map, shuffle and reduce. The Hadoop 3.3.4 client libraries are "
         "present on the classpath and perform the file reading. Moving to a cluster "
         "requires only the path changes shown in section 7.4.")

    subsec(doc, "Peripheral Devices")
    bullets(doc, [
        "Keyboard and mouse for development and for operating the dashboard.",
        "External storage drive for backups of the 942 MB archive and the result tables.",
        "Internet connectivity for the 342 archive requests, the live weather APIs and "
        "the automatic deployment.",
    ])

    subsec(doc, "Cloud-Based Alternative")
    body(doc,
         "If the project is extended to a cloud platform such as AWS EMR, Google Dataproc "
         "or a set of cloud virtual machines, local hardware upgrades are not required. "
         "The mapper, reducer and HiveQL files run there unchanged. A recommended starting "
         "configuration is four or more vCPUs, 8 GB or more of RAM and 100 GB of SSD "
         "storage per node, with three nodes so that HDFS replication is meaningful.")


# ============================================================== chapter 6
def dataset(doc):
    chapter(doc, 6, "Dataset Description")

    sec(doc, "6.1 Dataset Overview")
    body(doc,
         "The dataset used in this project is the ERA5 reanalysis, produced by the "
         "European Centre for Medium-Range Weather Forecasts under the Copernicus "
         "programme of the European Union, and served by the Open-Meteo Historical Weather "
         "API free of charge under the CC BY 4.0 licence with no API key. One row of the "
         "dataset is one district, one hour and four measurements. The archive covers 1 "
         "January 1940 00:00 to 31 December 2025 23:00, which gives exactly 753,888 rows "
         "for every district and 28,647,554 rows in total after cleaning, stored as 38 CSV "
         "files occupying 942 MB.")
    body(doc,
         "It is important to state what reanalysis means. ERA5 is not a list of "
         "thermometer readings. It is the output of a weather model that has been "
         "constrained, hour by hour, by every observation available at the time, including "
         "weather stations, ships, balloons, aircraft and satellites. This is why it can be "
         "used here: no real thermometer in a district such as Theni has an unbroken hourly "
         "record going back to 1940, but ERA5 does. The cost is that each value is an area "
         "average for a grid cell of roughly 9 to 25 km rather than the reading at one "
         "exact point. For this reason the dashboard also shows live readings from real "
         "airport stations beside the modelled values, so that the difference is visible "
         "rather than hidden.")

    table(doc, ["Column in the file", "Unit", "Meaning and use in this project"], [
        ["time", "ISO 8601", "The hour of the reading, local time. Split into year, month, decade and hour."],
        ["temperature_2m", "\u00b0C", "Air temperature two metres above the ground, the standard height for a weather thermometer. Every trend, anomaly and record in this project comes from this column."],
        ["relative_humidity_2m", "%", "How saturated the air is. Used in the monthly table and in the live panel."],
        ["precipitation", "mm", "Rain that fell during that hour. Summed into monthly and annual totals and split into the four IMD seasons."],
        ["wind_speed_10m", "km/h", "Wind speed ten metres above the ground. Used in the live panel."],
    ], widths=[1.66, 0.83, 4.01], caption="Table 6.1: Columns of the Hourly Dataset", font=10)

    body(doc,
         "A single request for 86 years of hourly data for 38 places is refused by the "
         "archive, because the service counts the size of a request in units and a large "
         "request is counted as many. The collection program therefore splits each district "
         "into nine ten-year chunks, giving 342 small requests, runs only two downloads at "
         "a time, honours the Retry-After header that the server returns with HTTP 429, and "
         "writes each chunk to disk as it arrives so that an interrupted download resumes "
         "instead of restarting. The nine chunks of each district are then merged into one "
         "file, stripping the three metadata lines and the repeated header from every chunk "
         "after the first.")

    sec(doc, "6.2 Data Storage in HDFS")
    body(doc,
         "The raw archive is stored in HDFS for distributed access and processing. The "
         "following commands create the project directory, upload the 38 district files "
         "and verify their presence and total size:")
    code(doc, [
        "hdfs dfs -mkdir -p /climate/tn/raw",
        "hdfs dfs -put data_tn/raw/*.csv  /climate/tn/raw/",
        "hdfs dfs -ls /climate/tn/raw",
        "hdfs dfs -du -s -h /climate/tn/raw",
    ])
    tools_line(doc, "Hadoop HDFS, Hadoop 3.3.4 client libraries.")

    sec(doc, "6.3 Hive Table Design")
    body(doc,
         "The district name is not a column in the CSV files; it is the file name. Hive "
         "exposes the file name of each row as the virtual column INPUT__FILE__NAME, so "
         "the district can be recovered during table creation. The table is declared "
         "EXTERNAL, which means Hive stores only the definition: dropping the table never "
         "deletes the data. The cleaning rules are applied while the cleaned table is "
         "built, so that no later query can bypass them. The cleaned tables are stored in "
         "the ORC columnar format, which keeps only the columns a query asks for.")
    code(doc, [
        "CREATE DATABASE IF NOT EXISTS tnclimate;",
        "USE tnclimate;",
        "",
        "CREATE EXTERNAL TABLE tn_hourly_raw (",
        "  ts STRING, temp DOUBLE, humidity DOUBLE, precip DOUBLE, wind DOUBLE)",
        "ROW FORMAT DELIMITED FIELDS TERMINATED BY ','",
        "LOCATION '/climate/tn/raw';",
        "",
        "CREATE TABLE tn_hourly STORED AS ORC AS",
        "SELECT",
        "  regexp_extract(INPUT__FILE__NAME, '([^/]+)\\\\.csv$', 1) AS district,",
        "  temp, humidity, precip, wind,",
        "  CAST(substr(ts, 1, 4) AS INT)  AS year,",
        "  CAST(substr(ts, 6, 2) AS INT)  AS month,",
        "  CAST(substr(ts, 12, 2) AS INT) AS hour",
        "FROM tn_hourly_raw",
        "WHERE ts RLIKE '^[0-9]{4}-'",
        "  AND temp IS NOT NULL AND NOT isnan(temp)",
        "  AND temp BETWEEN -20 AND 60;",
        "",
        "CREATE TABLE tn_monthly STORED AS ORC AS",
        "SELECT district, year, month,",
        "       CASE WHEN month IN (12,1,2) THEN 'Winter'",
        "            WHEN month IN (3,4,5)  THEN 'Summer'",
        "            WHEN month IN (6,7,8)  THEN 'Southwest monsoon'",
        "            ELSE 'Northeast monsoon' END AS season,",
        "       AVG(temp) AS avg_temp, MIN(temp) AS min_temp, MAX(temp) AS max_temp,",
        "       SUM(precip) AS total_rain_mm, COUNT(*) AS hours",
        "FROM tn_hourly",
        "GROUP BY district, year, month",
        "HAVING COUNT(*) >= 672;",
    ])
    tools_line(doc, "Apache Hive, HiveQL, Spark SQL.")

    sec(doc, "6.4 HiveQL Analysis Queries")
    body(doc,
         "Seven queries run over the tables above, and all seven are held in "
         "hive/tn_climate_queries.hql. Three of them produce results quoted directly in "
         "this report and are reproduced here in full.")

    subsec(doc, "Statewide Yearly Temperature and Rainfall")
    code(doc, [
        "SELECT year, ROUND(AVG(avg_temp), 3) AS avg_temp,",
        "       ROUND(AVG(total_rain_mm) * 12, 1) AS avg_annual_rain_mm,",
        "       COUNT(DISTINCT district) AS districts",
        "FROM tn_monthly GROUP BY year",
        "HAVING COUNT(DISTINCT month) = 12 ORDER BY year;",
    ])

    subsec(doc, "Share of each District's Rain Falling in each Season")
    code(doc, [
        "SELECT district, season, ROUND(SUM(total_rain_mm), 0) AS season_rain_mm,",
        "       ROUND(100 * SUM(total_rain_mm)",
        "             / SUM(SUM(total_rain_mm)) OVER (PARTITION BY district), 1)",
        "         AS pct_of_annual",
        "FROM tn_monthly GROUP BY district, season",
        "ORDER BY district, season_rain_mm DESC;",
    ])

    subsec(doc, "Districts Setting their Hottest Month in each Decade")
    code(doc, [
        "SELECT decade, COUNT(*) AS districts_with_record FROM (",
        "  SELECT district, decade,",
        "         ROW_NUMBER() OVER (PARTITION BY district",
        "                            ORDER BY avg_temp DESC) AS rn",
        "  FROM tn_monthly) ranked",
        "WHERE rn = 1 GROUP BY decade ORDER BY decade;",
    ])

    subsec(doc, "The Remaining Queries")
    bullets(doc, [
        "Decadal mean temperature and rainfall of every district.",
        "The hottest month ever recorded in each district, with its year.",
        "The average of each calendar month by decade, which fills the anomaly grid.",
        "The wettest and driest year of each district, ranked in both directions inside "
        "one subquery so that both answers come from a single pass over the data.",
    ])

    sec(doc, "6.5 Data Cleaning and Validation")
    body(doc,
         "Every step in Table 6.2 was executed by the pipeline itself, and every row count "
         "was printed by it into the data quality report. The archive loses only 266 rows "
         "in total, or 0.0009 per cent, and all of the missing values fall in 1940.")
    table(doc, ["#", "Step", "Reason", "Rows remaining"], [
        ["\u2013", "Read all 38 district files", "Starting point", "28,647,820"],
        ["1", "Drop embedded header and metadata lines", "Each file begins with a coordinate block and a column header, which would be read as rows of nulls", "28,647,744"],
        ["2", "Convert the text NaN into a true null", "A NaN is not a null: Spark skips nulls when summing, but one NaN turns a whole month's rainfall into NaN", "28,647,744"],
        ["3", "Drop rows with no temperature", "Nothing can be averaged from an empty reading, and filling it would invent a measurement", "28,647,554"],
        ["4", "Range check, keep \u221220 \u00b0C to 60 \u00b0C", "Catches sensor and encoding errors. Nothing was outside the range", "28,647,554"],
        ["5", "Remove duplicate district and hour pairs", "The chunked download could overlap at a boundary. None did", "28,647,554"],
    ], widths=[0.36, 1.76, 3.18, 1.19], caption="Table 6.2: Data Cleaning Steps and Row Counts",
        font=9.5)

    subsec(doc, "Two Rules that Keep the Results Honest")
    bullets(doc, [
        "A month is counted only if it contains at least 672 hourly readings. 672 is 28 "
        "days multiplied by 24 hours, the shortest complete month. Without this rule a "
        "month assembled from a few surviving hours would be treated as a full month.",
        "A year is counted only if it contains all twelve months. The hottest months in "
        "Tamil Nadu are April and May, so a part-year ending in May would appear to be the "
        "hottest year ever recorded, and one ending in January the coldest.",
    ])

    sec(doc, "6.6 Dataset Screenshots")
    body(doc,
         "Figure 6.1 shows the hourly archive as it arrives from the API, including the "
         "NaN values that the cleaning stage converts into true nulls. Figure 6.2 shows "
         "the district-month table produced by the MapReduce job, and Figure 6.3 shows one "
         "of the result tables written by the analysis stage.")
    figure(doc, CHARTS / "ds_raw.png",
           "Figure 6.1: Raw Hourly Archive (data_tn/raw/Chennai.csv)", width=6.2)
    figure(doc, CHARTS / "ds_monthly.png",
           "Figure 6.2: District-Month Table from MapReduce "
           "(mr_tn_district_monthly.csv)", width=6.2)
    figure(doc, CHARTS / "ds_trends.png",
           "Figure 6.3: Per-District Warming Trends (tn_district_trends.csv)", width=6.2)


# ============================================================== chapter 7
def implementation(doc):
    chapter(doc, 7, "Implementation and Results")
    body(doc,
         "This chapter presents the core program excerpts of the pipeline, the setup and "
         "run procedure, the console output that confirms each stage completed, the "
         "dashboard views, the analysis charts and the measured results of the project.")

    sec(doc, "7.1 Preprocessing Program (src/clean_tn.py)")
    body(doc,
         "This excerpt shows the cleaning stage in Spark. Each step appends its surviving "
         "row count to a report, which is how Table 6.2 was produced. The comment on the "
         "NaN conversion records the one mistake that would have been hardest to notice.")
    code(doc, [
        "def load_hourly(spark, report=None):",
        "    df = (spark.read",
        "          .option(\"header\", \"false\")",
        "          .option(\"comment\", \"l\")      # skips the 'latitude,...' lines",
        "          .schema(HOURLY_SCHEMA)",
        "          .csv(csv_paths(RAW))",
        "          .withColumn(\"district\", F.regexp_extract(",
        "              F.input_file_name(), r\"([^/\\\\]+)\\.csv$\", 1)))",
        "",
        "    steps = [(\"raw hourly rows\", df)]",
        "    df = df.filter(F.col(\"time\").rlike(r\"^\\d{4}-\\d{2}-\\d{2}T\"))",
        "    steps.append((\"after removing header lines\", df))",
        "",
        "    # The archive writes gaps as the literal NaN, which parses to a float",
        "    # NaN rather than null. Left alone, one NaN hour turns a whole month's",
        "    # rainfall sum into NaN, so convert them to nulls the aggregates skip.",
        "    for c in NUMERIC:",
        "        df = df.withColumn(c, F.when(F.isnan(F.col(c)), None)",
        "                                .otherwise(F.col(c)))",
        "    df = df.dropna(subset=[\"temp\"])",
        "    df = df.filter(F.col(\"temp\").between(TEMP_MIN, TEMP_MAX))",
        "    df = df.dropDuplicates([\"district\", \"time\"])",
        "    return df",
        "",
        "",
        "def to_monthly(hourly):",
        "    return (hourly.groupBy(\"district\", \"year\", \"month\", \"decade\", \"season\")",
        "            .agg(F.round(F.avg(\"temp\"), 3).alias(\"avg_temp\"),",
        "                 F.round(F.min(\"temp\"), 3).alias(\"min_temp\"),",
        "                 F.round(F.max(\"temp\"), 3).alias(\"max_temp\"),",
        "                 F.round(F.sum(\"precip\"), 2).alias(\"total_rain_mm\"),",
        "                 F.count(\"*\").alias(\"hours\"))",
        "            # A full month must have at least 28*24 hourly readings.",
        "            .filter(F.col(\"hours\") >= 672))",
    ])

    sec(doc, "7.2 MapReduce Program (mapper and reducer)")
    body(doc,
         "The mapper keeps a dictionary of running sums for every district-month it meets "
         "and emits only the finished partial sums when the split ends. This is in-mapper "
         "combining, and it is why only a few thousand records cross the shuffle instead "
         "of 28.6 million. The district is taken from the file name, which Hadoop Streaming "
         "supplies in the environment variable mapreduce_map_input_file.")
    code(doc, [
        "# --- mapper ---------------------------------------------------------",
        "def map_lines(lines, district):",
        "    acc = defaultdict(lambda: [0.0, 0, 0.0, None, None])",
        "    for row in csv.reader(lines):",
        "        if len(row) < 2 or not row[0] or not row[0][0].isdigit():",
        "            continue                       # metadata or header line",
        "        temp = num(row[1])",
        "        if temp is None or not TEMP_MIN <= temp <= TEMP_MAX:",
        "            continue",
        "        key = (row[0][:4], row[0][5:7])    # year, month",
        "        a = acc[key]",
        "        a[0] += temp; a[1] += 1",
        "        rain = num(row[3]) if len(row) > 3 else None",
        "        if rain is not None:",
        "            a[2] += rain",
        "        a[3] = temp if a[3] is None else min(a[3], temp)",
        "        a[4] = temp if a[4] is None else max(a[4], temp)",
        "    for (year, month), (s, n, rain, lo, hi) in acc.items():",
        "        yield f\"{district}\\t{year}\\t{month}\\t{s}\\t{n}\\t{rain}\\t{lo}\\t{hi}\"",
        "",
        "name = district_from_path(os.environ.get(\"mapreduce_map_input_file\", \"\"))",
        "for out in map_lines(sys.stdin, name):",
        "    print(out)",
        "",
        "# --- reducer --------------------------------------------------------",
        "MIN_HOURS = 672",
        "",
        "def emit():",
        "    s, n, rain, lo, hi = acc",
        "    if n < MIN_HOURS:",
        "        return None            # a partial month is not a month",
        "    d, y, m = current",
        "    return f\"{d}\\t{y}\\t{m}\\t{s / n:.3f}\\t{lo:.1f}\\t{hi:.1f}\\t{rain:.1f}\\t{n}\"",
    ])

    sec(doc, "7.3 Dashboard Program (frontend/template.html)")
    body(doc,
         "This excerpt shows how the dashboard obtains live conditions for all 38 "
         "districts in a single request: the latitudes and the longitudes are joined into "
         "two comma-separated lists, and Open-Meteo answers with one object per point. "
         "Chart drawing, the station layer and the Tamil Nadu coordinate table are omitted "
         "here.")
    code(doc, [
        "function loadLive() {",
        "  var url = \"https://api.open-meteo.com/v1/forecast?latitude=\" +",
        "    TN.map(function (d) { return d[1]; }).join(\",\") + \"&longitude=\" +",
        "    TN.map(function (d) { return d[2]; }).join(\",\") +",
        "    \"&current=temperature_2m,apparent_temperature,relative_humidity_2m,\" +",
        "    \"precipitation,weather_code,wind_speed_10m,is_day\" +",
        "    \"&timezone=Asia%2FKolkata\";",
        "",
        "  fetch(url).then(function (r) {",
        "    if (!r.ok) throw new Error(\"HTTP \" + r.status);",
        "    return r.json();",
        "  }).then(function (res) {",
        "    var arr = Array.isArray(res) ? res : [res];",
        "    var by = {};",
        "    arr.forEach(function (p, i) {",
        "      var c = p.current || {};",
        "      if (typeof c.temperature_2m !== \"number\") return;",
        "      by[TN[i][0]] = { name: TN[i][0], t: c.temperature_2m,",
        "        feels: c.apparent_temperature, rh: c.relative_humidity_2m,",
        "        rain: c.precipitation, wind: c.wind_speed_10m,",
        "        code: c.weather_code, day: c.is_day, at: c.time };",
        "    });",
        "    liveBy = by;",
        "    renderLive(by);",
        "  }).catch(function (err) { showSnapshot(err); });",
        "}",
    ])

    sec(doc, "7.4 Environment Setup and Run Commands")
    body(doc,
         "The pipeline is reproducible from a clean checkout with the commands below. On "
         "a multi-node cluster only the paths change: the same mapper, reducer and HiveQL "
         "files are submitted to Hadoop Streaming and Hive.")
    code(doc, [
        "# 1. Environment",
        "python -m venv .venv && .venv\\Scripts\\activate",
        "pip install pyspark==3.5.3 pandas numpy statsmodels matplotlib",
        "set JAVA_HOME=C:\\Program Files\\Java\\jdk-17     # Spark 3.5 needs JDK 17",
        "",
        "# 2. Collect, clean, aggregate, analyse, forecast, export",
        "python run_all.py",
        "",
        "# 3. The same jobs on a real cluster",
        "hdfs dfs -mkdir -p /climate/tn/raw",
        "hdfs dfs -put data_tn/raw/*.csv /climate/tn/raw/",
        "hadoop jar $HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-*.jar \\",
        "  -files mapreduce/tn_district_monthly_mapper.py,\\",
        "         mapreduce/tn_district_monthly_reducer.py \\",
        "  -mapper  \"python3 tn_district_monthly_mapper.py\" \\",
        "  -reducer \"python3 tn_district_monthly_reducer.py\" \\",
        "  -input /climate/tn/raw -output /climate/tn/out/monthly",
        "hive -f hive/tn_climate_queries.hql",
        "spark-submit --master yarn src/trends_tn.py",
    ])

    sec(doc, "7.5 Pipeline Execution and Verification")
    body(doc,
         "The run prints the row count after every stage, so the figures quoted in this "
         "report can be checked against the console rather than taken on trust. The "
         "decisive line is the comparison of the two independent aggregations: the "
         "MapReduce job and the Spark job arrive at the same 39,216 rows by completely "
         "different routes.")
    code(doc, [
        "[clean]      raw hourly rows                    28,647,820",
        "[clean]      after removing header lines        28,647,744",
        "[clean]      after converting NaN to null       28,647,744",
        "[clean]      after dropping null temperature    28,647,554",
        "[clean]      after range check                  28,647,554",
        "[clean]      after removing duplicates          28,647,554",
        "[mapreduce]  8 mappers, 15 splits -> 39,216 district-month rows   59.5 s",
        "[hive]       7 queries executed over tn_monthly",
        "[compare]    MapReduce vs Spark monthly table   0 differing rows",
        "[trends]     38 districts, statewide +0.60 C/century since 1950",
        "[forecast]   SARIMA(2,0,2)(0,1,1,12)  holdout RMSE 0.61 C",
        "[export]     23 tables -> frontend/data.json",
    ])

    sec(doc, "7.6 Dashboard Results")
    body(doc,
         "The dashboard is published at elmerson.me/climate-trends-bigdata. It is a single "
         "self-contained HTML file: every archive figure is computed by the pipeline and "
         "inlined at build time, while the live weather is fetched when the page opens. "
         "The page is organised as five views rather than one long scroll, and every view "
         "has its own web address.")

    shots = [
        ("now.png", "Figure 7.1: Dashboard \u2013 Live Conditions for all 38 Districts",
         "The Now view shows the four key figures of the archive, live conditions for the "
         "selected district, a real thermometer reading from the nearest airport beside "
         "the modelled value, every district ordered by temperature, and the last 92 days "
         "with the 16 days ahead."),
        ("predict.png", "Figure 7.2: Dashboard \u2013 Date and District Lookup with Seasonal ARIMA",
         "The Predict view answers for any date and any district. Inside 16 days it "
         "returns a real forecast, for a recent past date it returns what was observed, "
         "and beyond that it returns the 86-year normal for that calendar day, with a "
         "badge stating which of the three it is giving."),
        ("trends.png", "Figure 7.3: Dashboard \u2013 Warming Trends and Warming Stripes",
         "The Trends view shows the annual mean with its ten-year mean, the departure of "
         "every year from the 1961\u20131990 normal, the warming stripes of 86 years, the "
         "month by decade grid, the seasonal rainfall split and the extreme-heat count."),
        ("districts.png", "Figure 7.4: Dashboard \u2013 District Ranking and District Explorer",
         "The Districts view ranks the fastest-warming districts against the median, shows "
         "the rainfall trend at both ends, and provides a searchable, sortable table of all "
         "38 districts."),
        ("method.png", "Figure 7.5: Dashboard \u2013 Engine Benchmark, Pipeline and Limitations",
         "The Method view publishes the benchmark, the five pipeline stages and the four "
         "limitations of the work, so that the basis of every other figure is visible on "
         "the site itself."),
        ("mobile.png", "Figure 7.6: Dashboard \u2013 Mobile View",
         "The same dashboard on a phone: the navigation becomes a tab strip and every card "
         "becomes a single column."),
    ]
    for i, (name, caption, note) in enumerate(shots):
        figure(doc, SHOTS / name, caption, width=6.2, break_before=True)
        body(doc, note)

    sec(doc, "7.7 Analysis Charts")
    body(doc,
         "The following charts are produced by the Matplotlib stage of the pipeline from "
         "the same result tables that feed the dashboard, so the report and the website "
         "cannot disagree.")
    charts = [
        ("01_tn_warming_curve.png", "Figure 7.7: Annual Mean Temperature of Tamil Nadu, 1940\u20132025"),
        ("02_district_warming.png", "Figure 7.8: All 38 Districts Ranked by Warming Rate"),
        ("03_seasonal_heatmap.png", "Figure 7.9: Month by Decade Temperature Anomaly Grid"),
        ("04_monsoon_split.png", "Figure 7.10: Rainfall by Season and the Wettest Districts"),
        ("05_extreme_heat.png", "Figure 7.11: Hours at or above 40 \u00b0C in each Year"),
        ("06_rainfall_trend.png", "Figure 7.12: Annual Rainfall and its Trend"),
        ("07_records_by_decade.png", "Figure 7.13: Decade in which each District set its Hottest Month"),
        ("08_sarima_forecast.png", "Figure 7.14: Seasonal ARIMA Forecast of Monthly Temperature"),
        ("09_benchmark.png", "Figure 7.15: Processing Time by Engine"),
    ]
    for name, caption in charts:
        width = 4.4 if name == "02_district_warming.png" else 5.9
        figure(doc, CHARTS / name, caption, width=width)

    sec(doc, "7.8 Output Parameters")
    body(doc,
         "Table 7.1 lists the principal outputs produced by the system. Every value was "
         "computed by the pipeline and can be reproduced by running it again.")
    table(doc, ["Parameter", "Output"], [
        ["Districts analysed", "38 (all districts of Tamil Nadu)"],
        ["Period covered", "1 January 1940 to 31 December 2025"],
        ["Hourly readings processed", "28,647,554"],
        ["Rows per district", "753,888, identical for all 38"],
        ["Missing temperature values", "190 rows, 0.00066 per cent, all in 1940"],
        ["Monthly rows produced", "39,216 (identical on MapReduce and Spark)"],
        ["Day-by-day normals produced", "13,870 (38 districts \u00d7 365 days)"],
        ["Statewide warming, 1950\u20132025", "+0.60 \u00b0C per century (R\u00b2 0.14)"],
        ["Statewide warming, 1990\u20132025", "+1.45 \u00b0C per century (R\u00b2 0.25)"],
        ["1961\u20131990 normal", "26.98 \u00b0C"],
        ["Hottest year on record", "2019, 27.95 \u00b0C (+0.96 above normal)"],
        ["Coolest year on record", "1943, 26.01 \u00b0C (\u22120.98 below normal)"],
        ["Fastest-warming district", "Theni, +2.05 \u00b0C per century"],
        ["Median district trend", "+0.47 \u00b0C per century"],
        ["Hottest district on average", "Tiruchirappalli, 28.4 \u00b0C"],
        ["Coolest district on average", "Nilgiris, 15.7 \u00b0C"],
        ["Hottest hour ever recorded", "45.5 \u00b0C, Tiruvallur, 24 May 1966, 13:00"],
        ["Coldest hour ever recorded", "1.9 \u00b0C, Nilgiris, 25 December 1941"],
        ["Day versus night warming", "+0.30 \u00b0C by day against +0.69 \u00b0C by night, per century"],
        ["Districts with record in 2010 or later", "26 of 38"],
        ["Northeast monsoon share of rain", "47.9 per cent (441 mm)"],
        ["Southwest monsoon share of rain", "24.6 per cent (226 mm)"],
        ["Wettest single day on record", "380.1 mm, Kanyakumari, 18 December 2023"],
        ["Hours at or above 40 \u00b0C in the archive", "54,347"],
        ["Temperature forecast accuracy", "SARIMA (2,0,2)(0,1,1,12), holdout RMSE 0.61 \u00b0C"],
        ["Rainfall forecast accuracy", "SARIMA (0,1,1)(0,1,1,12), holdout RMSE 55.75 mm (not usable)"],
        ["Fastest engine in the benchmark", "MapReduce, 59.5 s"],
    ], widths=[2.49, 4.01], caption="Table 7.1: Output Parameters", font=9.5)


# ============================================================== chapter 8
def conclusion(doc):
    chapter(doc, 8, "Conclusion")
    body(doc,
         "This project demonstrates the use of Big Data technologies to measure how the "
         "climate of Tamil Nadu has changed over 86 years. An hourly archive of 28,647,554 "
         "readings for all 38 districts, covering 1940 to 2025 and occupying 942 MB, was "
         "collected from the Open-Meteo Historical Weather API, stored in the Hadoop "
         "Distributed File System, cleaned with Apache Spark, aggregated with Hadoop "
         "Streaming MapReduce and with HiveQL, and analysed with Spark SQL and statsmodels. "
         "The cleaning stage lost only 266 rows out of 28.6 million, and every missing "
         "value in the archive falls in 1940.")
    body(doc,
         "The aggregation was deliberately written twice. The MapReduce job and the Spark "
         "job compute the same monthly table by completely different routes, and both "
         "produce 39,216 identical rows. Two independent implementations arriving at the "
         "same answer is the strongest evidence this project can offer that the "
         "aggregation is correct, and it is the reason the later results can be trusted.")
    body(doc,
         "The analysis shows that Tamil Nadu has warmed by +0.60 \u00b0C per century since 1950 "
         "and by +1.45 \u00b0C per century since 1990, so the warming is accelerating. Twenty-six "
         "of the 38 districts recorded their hottest month ever in 2010 or later, which "
         "would not happen if the climate were steady. Nights are warming more than twice "
         "as fast as days, at +0.69 \u00b0C per century against +0.30, and this result could not "
         "have been obtained from monthly data at all: it required the hourly layer. Nearly "
         "half of the state's rain, 47.9 per cent, arrives in the northeast monsoon between "
         "September and November, which distinguishes Tamil Nadu from most of India.")
    body(doc,
         "Three results that did not support the expected conclusion are reported rather "
         "than removed. The benchmark shows that plain pandas, at 94.5 seconds, is faster "
         "than Spark on eight cores, at 125.5 seconds, because this archive fits in the "
         "memory of one machine and Spark's per-row overhead dominates; the value of the "
         "distributed stack is that Spark scales 4.1 times from one core to eight and "
         "continues to scale across machines, which pandas cannot do. The seasonal ARIMA "
         "model forecasts monthly temperature with a holdout error of 0.61 \u00b0C but fails on "
         "monthly rainfall, where the error of 55.75 mm is most of the monthly mean. One "
         "district, the Nilgiris, shows a slight cooling that is statistically "
         "indistinguishable from no trend. Reporting these honestly is treated here as a "
         "result in itself.")
    body(doc,
         "All findings are published through an interactive dashboard which also shows "
         "live conditions for all 38 districts and real thermometer readings from ten "
         "airport stations, so that the difference between a modelled value and a measured "
         "one is visible rather than hidden. The dashboard is deployed automatically by "
         "GitHub Actions and the entire pipeline can be reproduced with a single command. "
         "The project therefore establishes a working foundation for district-level climate "
         "analysis in Tamil Nadu.")


# ============================================================== chapter 9
def future(doc):
    chapter(doc, 9, "Future Enhancement")
    items = [
        ("1. Validation against IMD Station Data",
         "The India Meteorological Department holds the official station record for Tamil "
         "Nadu. Its API is free but access is granted by application, with the requesting "
         "organisation's address registered in advance. Obtaining that access would allow "
         "the ERA5 reanalysis used here to be compared directly against official station "
         "readings, district by district, which would turn this work from the use of a "
         "dataset into a test of how well that dataset represents Tamil Nadu."),
        ("2. More than One Point per District",
         "At present each district is represented by the coordinates of its headquarters "
         "town. Taking several points per district and averaging them would represent "
         "districts with hills and plains far better, and the Nilgiris in particular."),
        ("3. Execution on a Real Multi-Node Cluster",
         "The mapper, reducer and HiveQL files already run unchanged on a cluster. "
         "Executing them on several machines would replace the single-machine scaling "
         "argument of this report with a measured multi-node result, and would allow the "
         "benchmark to be repeated at a data size where the distributed engines win."),
        ("4. Extension to the Whole of India",
         "The pipeline is not specific to Tamil Nadu. Supplying a larger list of district "
         "coordinates would extend it to every district of India, which is roughly twenty "
         "times the present volume and would move the work firmly beyond what a single "
         "machine can hold in memory."),
        ("5. Machine Learning for Seasonal Prediction",
         "The present forecast is a statistical seasonal ARIMA model, which works for "
         "temperature but fails for rainfall. Methods that can use additional predictors, "
         "such as sea surface temperature indices, may succeed where the present model "
         "cannot, and this is the natural next experiment."),
        ("6. Alerts and a Public Service",
         "Because the pipeline already counts hours above 40 \u00b0C and holds the normal for "
         "every calendar day, it could raise an alert when a district is forecast to "
         "exceed its own normal by a chosen margin, and deliver it by message to farmers "
         "and local administrators."),
        ("7. Tamil Language Interface",
         "The dashboard is in English. Providing the same information in Tamil would make "
         "it usable by the people most affected by the changes it measures."),
    ]
    for title, text in items:
        subsec(doc, title)
        body(doc, text)


# ============================================================= chapter 10
def references(doc):
    unnumbered_chapter(doc, "References")
    refs = [
        "R. Rohde, R. A. Muller, R. Jacobsen, E. Muller, S. Perlmutter, A. Rosenfeld, "
        "J. Wurtele, D. Groom and C. Wickham, \u201cA New Estimate of the Average Earth Surface "
        "Land Temperature Spanning 1753 to 2011,\u201d Geoinformatics & Geostatistics: An "
        "Overview, vol. 1, no. 1, 2013, doi: 10.4172/2327-4581.1000101.",

        "H. Hersbach, B. Bell, P. Berrisford, S. Hirahara, A. Hor\u00e1nyi et al., \u201cThe ERA5 "
        "global reanalysis,\u201d Quarterly Journal of the Royal Meteorological Society, "
        "vol. 146, no. 730, pp. 1999\u20132049, 2020, doi: 10.1002/qj.3803.",

        "J. Dean and S. Ghemawat, \u201cMapReduce: Simplified Data Processing on Large "
        "Clusters,\u201d Communications of the ACM, vol. 51, no. 1, pp. 107\u2013113, 2008, "
        "doi: 10.1145/1327452.1327492.",

        "A. Thusoo, J. S. Sarma, N. Jain, Z. Shao, P. Chakka, S. Anthony, H. Liu, P. Wyckoff "
        "and R. Murthy, \u201cHive: a warehousing solution over a map-reduce framework,\u201d "
        "Proceedings of the VLDB Endowment, vol. 2, no. 2, pp. 1626\u20131629, 2009, "
        "doi: 10.14778/1687553.1687609.",

        "M. Zaharia, R. S. Xin, P. Wendell, T. Das, M. Armbrust, A. Dave, X. Meng, J. Rosen, "
        "S. Venkataraman, M. J. Franklin, A. Ghodsi, J. Gonzalez, S. Shenker and I. Stoica, "
        "\u201cApache Spark: A Unified Engine for Big Data Processing,\u201d Communications of the "
        "ACM, vol. 59, no. 11, pp. 56\u201365, 2016, doi: 10.1145/2934664.",

        "S. Radhika, K. C. Gouda and D. Sathish Kumar, \u201cNovel Approach for Spatiotemporal "
        "Weather Data Analysis,\u201d International Journal of Advanced Computer Science and "
        "Applications, vol. 13, no. 7, 2022, doi: 10.14569/IJACSA.2022.0130735.",

        "S. Wu, \u201cDecision Analysis of the Weather Log by Hadoop,\u201d International Journal "
        "of Computer Applications, 2016.",

        "K. Shvachko, H. Kuang, S. Radia and R. Chansler, \u201cThe Hadoop Distributed File "
        "System,\u201d in Proceedings of the IEEE 26th Symposium on Mass Storage Systems and "
        "Technologies (MSST), 2010, doi: 10.1109/MSST.2010.5496972.",

        "Open-Meteo, \u201cHistorical Weather API,\u201d ERA5 reanalysis served under the CC BY 4.0 "
        "licence. [Online]. Available: https://open-meteo.com/en/docs/historical-weather-api",

        "Iowa Environmental Mesonet, Iowa State University, \u201cASOS/AWOS/METAR Data "
        "Download.\u201d [Online]. Available: https://mesonet.agron.iastate.edu/request/download.phtml",

        "World Meteorological Organization, \u201cWMO Guidelines on the Calculation of Climate "
        "Normals,\u201d WMO-No. 1203, Geneva, 2017.",

        "E. Hawkins, \u201cWarming Stripes,\u201d University of Reading, 2018. [Online]. Available: "
        "https://showyourstripes.info",
    ]
    for i, ref in enumerate(refs, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.4)
        p.paragraph_format.first_line_indent = Inches(-0.4)
        # A reference list is set single spaced with a gap between entries,
        # which also keeps the twelve of them on one page.
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.space_after = Pt(5)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = p.add_run(f"[{i}] {ref}")
        run.font.name = BODY_FONT
        run.font.size = Pt(11.5)


# ===================================================================== main
def main():
    doc = Document()
    style_document(doc)

    # Three sections, because the three parts are numbered differently: the
    # title page carries no number at all, the certificate is page i and the
    # rest of the front matter runs on from it, and the body restarts at 1.
    title_page(doc)

    doc.add_section(WD_SECTION.NEW_PAGE)
    style_document(doc)
    certificate(doc)
    abstract(doc)
    contents(doc)
    lists(doc)

    doc.add_section(WD_SECTION.NEW_PAGE)
    style_document(doc)
    # The section objects have to be read back from the document rather than
    # kept from add_section: adding the next section hands the element that
    # call returned on to the section after it.
    title_section, front_section, body_section = doc.sections[:3]
    number_format(front_section, "lowerRoman", 1)
    number_format(body_section, "decimal", 1)
    # Unlink first: a linked footer is the previous section's own footer, so
    # adding the field to a linked one would print the number on all three.
    for section in (title_section, front_section, body_section):
        section.footer.is_linked_to_previous = False
    page_number_footer(front_section)
    page_number_footer(body_section)

    introduction(doc)
    literature(doc)
    proposed_work(doc)
    modules(doc)
    requirements(doc)
    dataset(doc)
    implementation(doc)
    conclusion(doc)
    future(doc)
    references(doc)

    doc.save(OUT)
    print(f"wrote {OUT}  ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()

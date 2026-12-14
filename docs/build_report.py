"""Build the Big Data lab mini-project report in the format the department uses.

    python docs/build_report.py   ->  docs/Project_Report.docx

Word is the output format on purpose: the department's template is a Word
document, the register number and instructor details still have to be filled
in, and Word numbers the pages by itself.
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
    """Measured gap for a line of the title page, plus any correction the
    calibrator has worked out for it."""
    return points + NUDGE.get(key, 0)


_PM = HERE / "_page_numbers.json"
PAGEMAP = json.loads(_PM.read_text(encoding="utf-8")) if _PM.exists() else {}


def pg(key):
    return str(PAGEMAP.get(key, ""))

# ---- details to confirm before submitting -------------------------------
STUDENT = "ELMERSON R"
REGISTER = "2651006"
COURSE = "23CT20E"
TITLE = ("Tamil Nadu Climate Explorer: A Hadoop MapReduce, Hive and Spark "
         "Based Climate Trend Analysis and Weather Intelligence System")
INSTRUCTOR = "Mr. Vijaya Kumar, M.E"
CERT_DATE = ""        # left blank to be written in by hand
MONTH_YEAR = "DEC 2026"

BODY_FONT = "Times New Roman"


# ----------------------------------------------------------------- helpers
def style_document(doc):
    normal = doc.styles["Normal"]
    normal.font.name = BODY_FONT
    normal.font.size = Pt(12)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.15
    rpr = normal.element.get_or_add_rPr().get_or_add_rFonts()
    rpr.set(qn("w:eastAsia"), BODY_FONT)
    for section in doc.sections:
        section.page_width = Inches(8.5)        # US Letter, as the template uses
        section.page_height = Inches(11)
        section.top_margin = Inches(1.0)        # measured from the template
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        section.footer_distance = Inches(0.25)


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
    run.font.size = Pt(10)


def exact(p, points, before=0):
    """Fix the baseline-to-baseline distance, so the page matches the template."""
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    pf.line_spacing = Pt(points)
    pf.space_before = Pt(before)
    pf.space_after = Pt(0)
    return p


def number_format(section, fmt, start=1):
    """Front matter is numbered i, ii, iii and the body 1, 2, 3, which is
    what the department's template does."""
    pr = section._sectPr
    for existing in pr.findall(qn('w:pgNumType')):
        pr.remove(existing)
    el = OxmlElement('w:pgNumType')
    el.set(qn('w:fmt'), fmt)
    el.set(qn('w:start'), str(start))
    pr.append(el)


def para(doc, text="", size=12, bold=False, italic=False, align=None,
         space_after=6, space_before=0, caps=False, colour=None):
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


def heading(doc, text, new_page=True):
    p = para(doc, text, size=14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
             space_after=12, caps=True)
    if new_page:
        p.paragraph_format.page_break_before = True
    return p


def sub(doc, text):
    para(doc, text, size=12.5, bold=True, space_before=8, space_after=4)


def body(doc, text):
    p = para(doc, text, align=WD_ALIGN_PARAGRAPH.JUSTIFY)
    return p


def bullets(doc, items, marker="\u25cf", indent=0.35):
    for item in items:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(indent)
        p.paragraph_format.space_after = Pt(3)
        run = p.add_run(f"{marker}  {item}")
        run.font.name = BODY_FONT
        run.font.size = Pt(12)


def arrows(doc, items):
    bullets(doc, items, marker="\u27a2", indent=0.2)


def labelled(doc, label, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.2)
    p.paragraph_format.space_after = Pt(3)
    run = p.add_run(f"\u27a2  {label}: ")
    run.font.name = BODY_FONT
    run.font.size = Pt(12)
    run.bold = True
    run2 = p.add_run(text)
    run2.font.name = BODY_FONT
    run2.font.size = Pt(12)


def code(doc, lines):
    for line in lines:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.4)
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(line)
        run.font.name = "Consolas"
        run.font.size = Pt(10)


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


def table(doc, headers, rows, widths=None, caption=None, font=10.5):
    t = doc.add_table(rows=1, cols=len(headers))
    no_borders(t)                      # the report's tables are set without rules
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, text in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(text)
        run.bold = True
        run.font.name = BODY_FONT
        run.font.size = Pt(font)
    for row in rows:
        cells = t.add_row().cells
        for i, text in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(text))
            run.font.name = BODY_FONT
            run.font.size = Pt(font)
    if widths:
        for row in t.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Inches(width)
    if caption:
        para(doc, caption, size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
             space_before=4, space_after=10)
    return t


def figure(doc, path, caption, width=6.0, break_before=False, max_height=6.4):
    path = Path(path)
    if not path.exists():
        para(doc, f"[missing figure: {path.name}]", italic=True,
             align=WD_ALIGN_PARAGRAPH.CENTER)
        p = None
    else:
        with Image.open(path) as im:
            ratio = im.height / im.width
        if width * ratio > max_height:          # keep image, caption and note together
            width = max_height / ratio
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        if break_before:
            p.paragraph_format.page_break_before = True
        p.add_run().add_picture(str(path), width=Inches(width))
    para(doc, caption, size=11, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
         space_after=12)


# =========================================================== front matter
def front_matter(doc):
    """Title page and certificate, reproduced from the template: the crests and
    the title in one band across the top, then the same lines at the same sizes
    and the same gaps. The numbers are baseline distances measured from it."""
    band = doc.add_table(rows=1, cols=3)
    no_borders(band)
    band.autofit = False
    left, mid, right = band.rows[0].cells
    for cell, width in ((left, 1.17), (mid, 3.75), (right, 1.56)):
        cell.width = Inches(width)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.BOTTOM
    lp = left.paragraphs[0]
    lp.paragraph_format.space_after = Pt(0)
    lp.add_run().add_picture(str(LOGOS / 'nec.jpg'), height=Inches(1.44))
    rp = right.paragraphs[0]
    rp.paragraph_format.space_after = Pt(0)
    rp.add_run().add_picture(str(LOGOS / 'anna_university.jpg'), height=Inches(1.26))
    tp = mid.paragraphs[0]
    tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    tp.paragraph_format.space_after = Pt(0)
    trun = tp.add_run(TITLE)
    trun.font.name = BODY_FONT
    trun.font.size = Pt(14)
    trun.bold = True

    # (id, text, size, bold, italic, gap above this line's baseline)
    lines = [
        ('submitted_by', 'Submitted By', 13, True, False, 70),
        ('student', f'{STUDENT}  ({REGISTER})', 14, True, False, 31),
        ('course', f'{COURSE} \u2013 BIG DATA ANALYTICS AND MANAGEMENT LABORATORY',
         12, True, False, 33),
        ('mini_project', 'MINI PROJECT REPORT', 14, True, False, 60),
        ('fulfillment', 'In partial fulfillment for the award of the degree',
         14, False, True, 64),
        ('of', 'OF', 14, False, True, 59),
        ('master', 'MASTER OF ENGINEERING IN', 14, True, False, 34),
        ('cse', 'COMPUTER SCIENCE AND ENGINEERING', 14, True, False, 28),
        ('anna', 'ANNA UNIVERSITY, CHENNAI', 14, True, False, 57),
        ('nec', 'NATIONAL ENGINEERING COLLEGE, KOVILPATTI', 14, True, False, 28),
        ('autonomous', '(An Autonomous Institution)', 16, True, False, 29),
        ('month', MONTH_YEAR, 16, True, False, 30),
    ]
    for key, text, size, bold, italic, gap in lines:
        p = para(doc, text, size=size, bold=bold, italic=italic,
                 align=WD_ALIGN_PARAGRAPH.CENTER)
        exact(p, space(key, gap))

    # ---------------------------------------------------------- certificate
    h = heading(doc, 'Certificate')
    h.runs[0].font.size = Pt(16)
    h.paragraph_format.space_after = Pt(space('cert_body', 24))

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    exact(p, 21, before=0)   # body lines sit 21 pt apart
    for text, bold in ((' This report titled ', False), (f'\u201c{TITLE}\u201d', True),
                       (' is the bonafide work of ', False),
                       (f'\u201c {STUDENT.title()} ({REGISTER}) \u201d', True),
                       (', who successfully carried out the Experiential Learning '
                        'work under my supervision.', False)):
        run = p.add_run(text)
        run.font.name = BODY_FONT
        run.font.size = Pt(12)
        run.bold = bold

    def two_col(leftt, rightt, gap, left_bold=False, right_bold=False):
        row = doc.add_paragraph()
        exact(row, gap)
        row.paragraph_format.tab_stops.add_tab_stop(
            Inches(3.81), WD_TAB_ALIGNMENT.LEFT)
        a = row.add_run(leftt)
        a.font.name = BODY_FONT
        a.font.size = Pt(12)
        a.bold = left_bold
        a.add_tab()
        b = row.add_run(rightt)
        b.font.name = BODY_FONT
        b.font.size = Pt(12)
        b.bold = right_bold
        return row

    def plain(text, gap, indent=3.81):
        row = doc.add_paragraph()
        exact(row, gap)
        row.paragraph_format.left_indent = Inches(indent)
        run = row.add_run(text)
        run.font.name = BODY_FONT
        run.font.size = Pt(12)
        return row

    two_col('Place: K.R Nagar KovilPatti', 'Course Instructor',
            space('place', 42), left_bold=True, right_bold=True)
    two_col(f'Date: {CERT_DATE}', INSTRUCTOR, space('date', 32), left_bold=True)
    plain('Assistant Professor,', space('asst', 16))
    plain('Department of CSE,', space('dept', 16))
    plain('National Engineering College, Kovilpatti.', space('college', 15), indent=3.6)

    sp = doc.add_paragraph()
    exact(sp, 16, before=space('submitted_to', 72))
    srun = sp.add_run(
        f'Submitted to {COURSE} - BIG DATA ANALYTICS AND MANAGEMENT LABORATORY '
        f'viva voice examination held on')
    srun.font.name = BODY_FONT
    srun.font.size = Pt(12)

    up = doc.add_paragraph()
    exact(up, space('underscores', 31))
    urun = up.add_run('____________________________')
    urun.font.name = BODY_FONT
    urun.font.size = Pt(12)

    two_col('Internal Examiner', 'Co- Examiner', 14, left_bold=False,
            right_bold=False).paragraph_format.space_before = Pt(space('examiners', 208))

    # ------------------------------------------------------------- abstract
    heading(doc, "Abstract")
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

    # ------------------------------------------------------ list of figures
    heading(doc, "List of Figures")
    table(doc, ["Figure No", "Figure Title", "Page No"], [
        ["3.1", "Data Flow Diagram", pg("Figure 3.1")],
        ["6.1", "System Architecture", pg("Figure 6.1")],
        ["7.1", "Dashboard \u2013 Live conditions for all 38 districts", pg("Figure 7.1")],
        ["7.2", "Dashboard \u2013 Date and district lookup with seasonal ARIMA", pg("Figure 7.2")],
        ["7.3", "Dashboard \u2013 Warming trends and warming stripes", pg("Figure 7.3")],
        ["7.4", "Dashboard \u2013 District ranking and district explorer", pg("Figure 7.4")],
        ["7.5", "Dashboard \u2013 Engine benchmark, pipeline and limitations", pg("Figure 7.5")],
        ["7.6", "Dashboard \u2013 Mobile view", pg("Figure 7.6")],
        ["7.7", "Annual mean temperature of Tamil Nadu, 1940\u20132025", pg("Figure 7.7")],
        ["7.8", "All 38 districts ranked by warming rate", pg("Figure 7.8")],
        ["7.9", "Month by decade temperature anomaly grid", pg("Figure 7.9")],
        ["7.10", "Rainfall by season and the wettest districts", pg("Figure 7.10")],
        ["7.11", "Hours at or above 40 \u00b0C in each year", pg("Figure 7.11")],
        ["7.12", "Annual rainfall and its trend", pg("Figure 7.12")],
        ["7.13", "Decade in which each district set its hottest month", pg("Figure 7.13")],
        ["7.14", "Seasonal ARIMA forecast of monthly temperature", pg("Figure 7.14")],
        ["7.15", "Processing time by engine", pg("Figure 7.15")],
    ], widths=[1.0, 4.2, 1.0], font=11)

    # ------------------------------------------------------- list of tables
    heading(doc, "List of Tables")
    table(doc, ["Table No", "Table Name", "Page No"], [
        ["4.1", "Columns of the hourly dataset", pg("Table 4.1")],
        ["4.2", "Data cleaning steps and row counts", pg("Table 4.2")],
        ["6.2.1", "Tools and Technologies Used", pg("Table 6.2.1")],
        ["6.3.1", "Measured Execution Time", pg("Table 6.3.1")],
        ["6.4.1", "System Configuration", pg("Table 6.4.1")],
        ["7.1", "Output Parameters", pg("Table 7.1")],
    ], widths=[1.0, 4.2, 1.0], font=11)

    # --------------------------------------------------- table of contents
    heading(doc, "Table of Contents")
    table(doc, ["S. No", "Section Title", "Page No"], [
        ["", "Certificate", pg("CERTIFICATE")],
        ["", "Abstract", pg("ABSTRACT")],
        ["", "List of Figures", pg("LIST OF FIGURES")],
        ["", "List of Tables", pg("LIST OF TABLES")],
        ["1", "Introduction", pg("1. INTRODUCTION")],
        ["2", "Modules and Description", pg("2. MODULES AND DESCRIPTION")],
        ["3", "Data Flow Diagram", pg("3. DATA FLOW DIAGRAM")],
        ["4", "Dataset Implementation", pg("4. DATASET IMPLEMENTATION")],
        ["5", "Literature Survey", pg("5. LITERATURE SURVEY")],
        ["6", "System Architecture", pg("6. SYSTEM ARCHITECTURE")],
        ["7", "Visualization", pg("7. VISUALIZATION")],
        ["8", "Future Enhancements", pg("8. FUTURE ENHANCEMENTS")],
        ["9", "Conclusion", pg("9. CONCLUSION")],
        ["10", "References", pg("10. REFERENCES")],
    ], widths=[0.9, 4.3, 1.0], font=11)


# ============================================================== section 1
def introduction(doc):
    heading(doc, "1. Introduction", new_page=False)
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

    sub(doc, "Problem Statement")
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

    sub(doc, "Objectives")
    arrows(doc, [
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

    sub(doc, "Existing System")
    body(doc,
         "At present, climate information for Tamil Nadu is obtained either from daily "
         "weather applications or from published climate reports. Weather applications show "
         "the current temperature and a short forecast, but they do not show how the climate "
         "of a district has changed over decades. Published climate studies do measure "
         "long-term change, but they usually work with monthly data at national or global "
         "scale, so district-level questions cannot be answered from them. Analysis of "
         "large climate files using spreadsheets or single-machine programs is also limited, "
         "because a spreadsheet can hold only about one million rows while this archive "
         "contains more than 28 million, and because a single process is restricted by the "
         "memory of one computer. In addition, monthly averages hide short events: a very "
         "hot afternoon disappears inside the average of a mild month, so questions about "
         "extreme heat cannot be answered at all.")

    sub(doc, "Proposed System")
    body(doc,
         "The proposed system is a complete Big Data pipeline for climate analysis. Hourly "
         "data for 38 districts is downloaded from the Open-Meteo Historical Weather API in "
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

    sub(doc, "Goal and Vision")
    body(doc,
         "The goal of this project is to show that Big Data technologies can turn a very "
         "large and continuous weather archive into clear, trustworthy and district-level "
         "climate information. The system is designed so that every figure can be traced "
         "back to the stage that produced it, so that the same code runs unchanged on a "
         "real Hadoop cluster, and so that results which do not support the expected "
         "conclusion are reported rather than removed. The wider vision is a public climate "
         "service for Tamil Nadu in which any citizen, farmer or planner can look up what a "
         "district's climate has done over 86 years, what it is doing today, and what is "
         "normal for any date of the year.")


# ============================================================== section 2
def modules(doc):
    heading(doc, "2. Modules and Description")

    mods = [
        ("Module 1: Data Collection Module",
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

        ("Module 2: Data Storage Module (HDFS)",
         "This module stores the collected archive using the Hadoop Distributed File "
         "System. HDFS splits a large file into blocks across many machines and keeps "
         "replicas of each block, so that storage and reading can both be shared while a "
         "machine failure does not lose data. In this single-node setup the same files are "
         "read from local disk and the code is unchanged.",
         ["Store 38 district CSV files totalling 942 MB.",
          "Organise the raw archive under one project directory.",
          "Provide the input path for MapReduce, Hive and Spark.",
          "Support replication and distributed reading on a cluster."],
         "Hadoop HDFS, local file system."),

        ("Module 3: Data Preprocessing Module (PySpark)",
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

        ("Module 4: Aggregation Module (Hadoop MapReduce)",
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

        ("Module 5: Query Module (Apache Hive)",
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

        ("Module 6: Analysis and Forecasting Module (Spark SQL and statsmodels)",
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

        ("Module 7: Benchmark Module",
         "This module measures whether the distributed tools actually earn their place. "
         "The identical job is executed on four engines and timed, and the result is "
         "reported as measured even though it does not support the expected conclusion.",
         ["Run the same aggregation on pandas in a single process.",
          "Run it on Spark restricted to one core.",
          "Run it on Spark using all eight cores.",
          "Run it on MapReduce with eight parallel mappers.",
          "Record the execution time and the number of result rows for each engine."],
         "pandas, Apache Spark, Hadoop Streaming, Python."),

        ("Module 8: Visualization and Deployment Module",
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

    for title, desc, funcs, tools in mods:
        sub(doc, title)
        labelled(doc, "Description", desc)
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.2)
        p.paragraph_format.space_after = Pt(2)
        run = p.add_run("\u27a2  Functions:")
        run.font.name = BODY_FONT
        run.font.size = Pt(12)
        run.bold = True
        bullets(doc, funcs)
        labelled(doc, "Tools Used", tools)


# ============================================================== section 3
def data_flow(doc):
    heading(doc, "3. Data Flow Diagram")
    body(doc,
         "The data flow diagram shows how the weather archive moves through the system, "
         "from the open API where it is collected to the dashboard where it is read. Each "
         "stage reduces the amount of data and increases its meaning: 28.6 million hourly "
         "readings become 39,216 monthly rows, and those become a small set of trends, "
         "normals and forecasts that a browser can display instantly.")
    figure(doc, CHARTS / "dfd.png", "Figure 3.1: Data Flow", width=6.3)

    stages = [
        ("Data Source (Input Layer)",
         "The hourly archive is collected from the Open-Meteo Historical Weather API, "
         "which serves the ERA5 reanalysis of the European Centre for Medium-Range "
         "Weather Forecasts. It covers 1 January 1940 to 31 December 2025 for the "
         "headquarters point of all 38 districts, and contains temperature, relative "
         "humidity, rainfall and wind speed for every hour."),
        ("Storage Layer (HDFS)",
         "The 38 district files, 942 MB in total, are stored in HDFS under "
         "/climate/tn/raw on a cluster, and on local disk in this single-node setup. "
         "HDFS provides block-level distribution and replication so that large files can "
         "be read by many machines at once without risk of data loss."),
        ("Processing Layer (Apache Spark)",
         "Spark reads every file in parallel, applies the schema, converts NaN text into "
         "nulls, drops rows without a temperature, rejects impossible values, removes "
         "duplicates and derives the time and season columns. Of 28,647,820 raw lines, "
         "28,647,554 survive, a loss of 0.0009 per cent."),
        ("Aggregation Layer (MapReduce and Hive)",
         "Hadoop Streaming MapReduce reduces the hourly rows to 39,216 district-month "
         "rows using 64 MB input splits, parallel mappers, an in-mapper combiner, a sort "
         "that acts as the shuffle, and a reducer that enforces the 672-hour rule. The "
         "same aggregation is written in HiveQL, and both produce identical output."),
        ("Analysis Layer (Spark SQL and statsmodels)",
         "Spark SQL computes warming trends per district, anomalies against the "
         "1961\u20131990 normal, seasonal rainfall shares and extreme-heat counts. A separate "
         "stage builds 13,870 day-by-day normals, and statsmodels fits a seasonal ARIMA "
         "model that is validated on 24 held-out months."),
        ("Result Tables",
         "Twenty-three small CSV aggregates are written to the output directory and then "
         "exported as a single JSON document, which is inlined into the dashboard so that "
         "the page opens with no server and no database."),
        ("Presentation Layer (Web Dashboard)",
         "The dashboard shows the results in five views and is deployed to GitHub Pages "
         "by GitHub Actions on every push. A separate live layer bypasses the archive "
         "completely: current conditions for all 38 districts are fetched from the "
         "Open-Meteo forecast API on every page load, and real thermometer readings from "
         "ten airport stations are fetched from the Iowa State mesonet every ten minutes."),
    ]
    for title, text in stages:
        labelled(doc, title, text)


# ============================================================== section 4
def dataset(doc):
    heading(doc, "4. Dataset Implementation")

    sub(doc, "Dataset Description")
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
    ], widths=[1.6, 0.8, 3.8], caption="Table 4.1: Columns of the hourly dataset", font=10)

    sub(doc, "Data Collection")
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

    sub(doc, "Data Storage in HDFS")
    body(doc, "The archive is placed in HDFS with the following commands:")
    code(doc, [
        "hdfs dfs -mkdir -p /climate/tn/raw",
        "hdfs dfs -put data_tn/raw/*.csv  /climate/tn/raw/",
        "hdfs dfs -ls /climate/tn/raw",
        "hdfs dfs -du -s -h /climate/tn/raw",
    ])
    labelled(doc, "Tools Used", "Hadoop HDFS, Hadoop 3.3.4 client libraries.")

    sub(doc, "Hive Table Creation")
    body(doc,
         "The district name is not a column in the CSV files; it is the file name. Hive "
         "exposes the file name of each row as the virtual column INPUT__FILE__NAME, so "
         "the district can be recovered during table creation. The table is declared "
         "EXTERNAL, which means Hive stores only the definition: dropping the table never "
         "deletes the data. The cleaning rules are applied while the cleaned table is "
         "built, so that no later query can bypass them.")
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

    sub(doc, "Data Cleaning")
    body(doc,
         "Every step below was executed by the pipeline itself, and every row count was "
         "printed by it into the data quality report. The archive loses only 266 rows in "
         "total, or 0.0009 per cent, and all of the missing values fall in 1940.")
    table(doc, ["#", "Step", "Reason", "Rows remaining"], [
        ["\u2013", "Read all 38 district files", "Starting point", "28,647,820"],
        ["1", "Drop embedded header and metadata lines", "Each file begins with a coordinate block and a column header, which would be read as rows of nulls", "28,647,744"],
        ["2", "Convert the text NaN into a true null", "A NaN is not a null: Spark skips nulls when summing, but one NaN turns a whole month's rainfall into NaN", "28,647,744"],
        ["3", "Drop rows with no temperature", "Nothing can be averaged from an empty reading, and filling it would invent a measurement", "28,647,554"],
        ["4", "Range check, keep \u221220 \u00b0C to 60 \u00b0C", "Catches sensor and encoding errors. Nothing was outside the range", "28,647,554"],
        ["5", "Remove duplicate district and hour pairs", "The chunked download could overlap at a boundary. None did", "28,647,554"],
    ], widths=[0.35, 1.7, 2.9, 1.15], caption="Table 4.2: Data cleaning steps and row counts", font=9.5)

    sub(doc, "Two Rules that Keep the Results Honest")
    arrows(doc, [
        "A month is counted only if it contains at least 672 hourly readings. 672 is 28 "
        "days multiplied by 24 hours, the shortest complete month. Without this rule a "
        "month assembled from a few surviving hours would be treated as a full month.",
        "A year is counted only if it contains all twelve months. The hottest months in "
        "Tamil Nadu are April and May, so a part-year ending in May would appear to be the "
        "hottest year ever recorded, and one ending in January the coldest.",
    ])

    sub(doc, "HiveQL Analysis Queries")
    body(doc,
         "Seven queries run over the tables above. Two of them produce results quoted "
         "directly in this report. The season share query uses a window function to divide "
         "each season's rainfall by its own district's annual total in the same pass.")
    code(doc, [
        "-- 1. Statewide yearly temperature and rainfall, complete years only",
        "SELECT year, ROUND(AVG(avg_temp), 3) AS avg_temp,",
        "       ROUND(AVG(total_rain_mm) * 12, 1) AS avg_annual_rain_mm,",
        "       COUNT(DISTINCT district) AS districts",
        "FROM tn_monthly GROUP BY year",
        "HAVING COUNT(DISTINCT month) = 12 ORDER BY year;",
        "",
        "-- 2. Share of each district's rain falling in each season",
        "SELECT district, season, ROUND(SUM(total_rain_mm), 0) AS season_rain_mm,",
        "       ROUND(100 * SUM(total_rain_mm)",
        "             / SUM(SUM(total_rain_mm)) OVER (PARTITION BY district), 1)",
        "         AS pct_of_annual",
        "FROM tn_monthly GROUP BY district, season",
        "ORDER BY district, season_rain_mm DESC;",
        "",
        "-- 3. How many districts set their hottest month in each decade",
        "SELECT decade, COUNT(*) AS districts_with_record FROM (",
        "  SELECT district, decade,",
        "         ROW_NUMBER() OVER (PARTITION BY district",
        "                            ORDER BY avg_temp DESC) AS rn",
        "  FROM tn_monthly) ranked",
        "WHERE rn = 1 GROUP BY decade ORDER BY decade;",
    ])
    body(doc,
         "The remaining four queries compute the decadal mean of each district, the hottest "
         "month ever recorded in each district, the average of each calendar month by "
         "decade, and the wettest and driest year of each district. The last of these ranks "
         "the years in both directions inside a single subquery, so that both answers are "
         "obtained from one pass over the data.")


# ============================================================== section 5
def literature(doc):
    heading(doc, "5. Literature Survey")

    papers = [
        ("R. Rohde et al., \u201cA New Estimate of the Average Earth Surface Land Temperature "
         "Spanning 1753 to 2011,\u201d Geoinformatics & Geostatistics: An Overview, vol. 1, "
         "no. 1, 2013.",
         "This paper describes how scattered weather station records are combined into a "
         "single estimate of land surface temperature on a map grid. It explains why each "
         "gridded value carries an uncertainty and why nearby places can share the same "
         "estimate. This project follows that reasoning by treating every ERA5 value as an "
         "area average rather than a point reading, and by showing real station readings "
         "beside the modelled values."),

        ("H. Hersbach et al., \u201cThe ERA5 global reanalysis,\u201d Quarterly Journal of the Royal "
         "Meteorological Society, vol. 146, no. 730, pp. 1999\u20132049, 2020.",
         "This paper presents ERA5, the reanalysis used as the dataset of this project. It "
         "explains how a weather model is constrained by observations hour by hour to "
         "produce a complete and consistent record of the atmosphere. The paper establishes "
         "that reanalysis gives an unbroken hourly record where real stations have gaps, "
         "which is exactly the property this project depends on."),

        ("J. Dean and S. Ghemawat, \u201cMapReduce: Simplified Data Processing on Large "
         "Clusters,\u201d Communications of the ACM, vol. 51, no. 1, pp. 107\u2013113, 2008.",
         "This is the paper that introduced the MapReduce programming model. It describes "
         "how a large computation is expressed as a map function and a reduce function, how "
         "input is divided into splits, how intermediate results are sorted and grouped by "
         "key, and how a combiner reduces the amount of data that must be transferred. The "
         "MapReduce stage of this project follows that structure directly, including the "
         "in-mapper combiner."),

        ("A. Thusoo et al., \u201cHive: a warehousing solution over a map-reduce framework,\u201d "
         "Proceedings of the VLDB Endowment, vol. 2, no. 2, 2009.",
         "This paper introduces Hive and explains how SQL can be executed over files stored "
         "in HDFS by translating queries into MapReduce jobs. It argues that most users of "
         "a data platform know SQL rather than distributed programming. This project applies "
         "that argument by writing the same aggregation in HiveQL as well as in MapReduce."),

        ("M. Zaharia et al., \u201cApache Spark: A Unified Engine for Big Data Processing,\u201d "
         "Communications of the ACM, vol. 59, no. 11, pp. 56\u201365, 2016.",
         "This paper describes Spark and its in-memory execution model, and explains why "
         "keeping data in memory between stages is faster than writing it to disk after "
         "every step. It also notes that the advantage depends on the size of the data and "
         "the nature of the job, which is consistent with the benchmark measured in this "
         "project."),

        ("S. Radhika, K. C. Gouda and D. Sathish Kumar, \u201cNovel Approach for Spatiotemporal "
         "Weather Data Analysis,\u201d International Journal of Advanced Computer Science and "
         "Applications, vol. 13, no. 7, 2022.",
         "This paper applies a seasonal ARIMA model to Indian climate data and reports the "
         "model orders that fit the monthly series. The forecasting stage of this project "
         "follows the same method, and the model order selected independently by information "
         "criterion here, (2,0,2)(0,1,1,12), is the same order the paper reports, which is a "
         "useful confirmation."),

        ("S. Wu, \u201cDecision Analysis of the Weather Log by Hadoop,\u201d 2016.",
         "This work applies Hadoop MapReduce to weather log files and shows how daily and "
         "monthly summaries can be produced from large volumes of raw observations. It "
         "demonstrates the practical pattern of aggregating weather records by key, which "
         "this project implements for district and month."),
    ]

    for citation, note in papers:
        para(doc, citation, size=11.5, bold=True, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
             space_before=8, space_after=2)
        body(doc, note)

    sub(doc, "Summary")
    body(doc,
         "The surveyed work establishes the four foundations this project stands on: "
         "gridded temperature estimates carry uncertainty and must be treated as area "
         "averages; reanalysis provides the complete hourly record that station data "
         "cannot; MapReduce and Hive provide the distributed aggregation model, including "
         "the combiner optimisation; and seasonal ARIMA is an accepted method for monthly "
         "climate series in India. This project combines them at a scale and resolution "
         "that the surveyed work does not address, namely 28.6 million hourly readings for "
         "all 38 districts of a single Indian state over 86 years, and it adds a "
         "measurement the literature rarely reports, which is a direct comparison of "
         "pandas, Spark and MapReduce on the identical job.")


# ============================================================== section 6
def architecture(doc):
    heading(doc, "6. System Architecture")
    body(doc,
         "The system is built as six layers. Each layer uses only the layer below it, so "
         "any layer can be replaced without rewriting the others: the storage layer can "
         "move from local disk to a real HDFS cluster, and the aggregation layer can run "
         "as MapReduce or as Hive, without changing any other stage.")
    figure(doc, CHARTS / "architecture.png", "Figure 6.1: System Architecture", width=5.9)

    layers = [
        ("Data Source Layer",
         "The Open-Meteo Historical Weather API supplies the ERA5 hourly archive for 38 "
         "district points from 1940 to 2025. Two further sources feed the live layer: the "
         "Open-Meteo forecast API for current conditions and the 16-day forecast, and the "
         "Iowa State mesonet for real METAR thermometer readings from ten airports."),
        ("Storage Layer",
         "The 38 CSV files, 942 MB in total, are stored in HDFS under /climate/tn/raw on a "
         "cluster and on local disk in this setup. Hadoop 3.3.4 client libraries are on the "
         "classpath and perform the file reading in both cases."),
        ("Processing Layer",
         "Apache Spark 3.5.3 running as local[*] across eight cores reads, cleans and "
         "reshapes the archive, applying the schema, the NaN conversion, the range check "
         "and the de-duplication, and deriving the time and season columns."),
        ("Aggregation Layer",
         "Hadoop Streaming MapReduce reduces the hourly data to monthly records using 64 MB "
         "splits, parallel mappers, an in-mapper combiner, a sort that acts as the shuffle "
         "and a single reducer. HiveQL expresses the same aggregation and seven analysis "
         "queries over the tables tn_hourly and tn_monthly."),
        ("Analysis Layer",
         "Spark SQL computes least-squares trends in degrees per century with R-squared, "
         "anomalies against the 1961\u20131990 normal, seasonal rainfall shares and "
         "extreme-heat counts. statsmodels fits the seasonal ARIMA model, and a separate "
         "stage builds the 13,870 day-by-day normals."),
        ("Presentation Layer",
         "A single self-contained HTML page displays all results in five views using "
         "Chart.js, fetches the live layer directly in the browser, and is published to "
         "GitHub Pages by a GitHub Actions workflow on every push."),
    ]
    for title, text in layers:
        labelled(doc, title, text)

    sub(doc, "Algorithm")
    arrows(doc, [
        "Download the hourly archive for 38 districts in resumable ten-year chunks.",
        "Store the merged district files in HDFS.",
        "Read all files in Spark with an explicit schema.",
        "Convert NaN text to null, drop rows without temperature, apply the range check "
        "and remove duplicates.",
        "Derive year, month, decade, hour and season for every row.",
        "Cut the input into 64 MB line-aligned splits and run one mapper per split.",
        "Emit partial sums per district-month from each mapper (in-mapper combining).",
        "Sort the mapper output by key, which performs the shuffle.",
        "Combine the partial sums in the reducer and emit a month only if it has at least "
        "672 hourly readings.",
        "Register the cleaned data as Hive tables and execute the seven HiveQL queries.",
        "Compute per-district least-squares trends from distributed sums.",
        "Compute anomalies against the 1961\u20131990 baseline and the month by decade grid.",
        "Count hours at or above 40 \u00b0C and compare day and night warming.",
        "Build day-by-day normals for every district and calendar day.",
        "Select the seasonal ARIMA order by AIC, refit without the last 24 months and "
        "measure the error against them.",
        "Benchmark pandas, Spark on one core, Spark on eight cores and MapReduce.",
        "Export every result table as one JSON document and inline it into the dashboard.",
        "Publish the dashboard through GitHub Actions to GitHub Pages.",
    ])

    sub(doc, "Tools and Technologies Used")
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
    ], widths=[1.7, 1.6, 2.7], caption="Table 6.2.1: Tools and Technologies Used", font=9.5)

    sub(doc, "Performance Requirements")
    labelled(doc, "System Performance",
             "The system must process the full hourly archive of 38 districts within a "
             "reasonable time on a single machine and must scale to a cluster without code "
             "changes. The complete pipeline runs in approximately nine minutes on eight "
             "cores, and the dashboard must open and draw every chart without a server.")
    bullets(doc, [
        "Cleaning and reshaping 28.6 million rows must complete in a few minutes.",
        "The aggregation must produce identical results on MapReduce and on Spark.",
        "Hive queries must return within seconds over the monthly table.",
        "The dashboard must load from a single file and fetch live data in one request.",
    ])
    labelled(doc, "Scalability",
             "The same mapper, reducer and HiveQL files run unchanged on a multi-node "
             "Hadoop cluster; only the input and output paths change. Spark scales from one "
             "core to eight within this machine and from one machine to many on a cluster. "
             "Adding more districts, more states or more years requires no change to the "
             "code, only more input files.")
    labelled(doc, "Reliability and Fault Tolerance",
             "HDFS replicates every block so that the loss of a machine does not lose data. "
             "MapReduce re-executes a failed task on another node. The cleaning stage "
             "rejects impossible values rather than letting them reach the results, the "
             "672-hour and twelve-month rules prevent partial periods from appearing as "
             "records, and the dashboard falls back to a committed snapshot of station "
             "readings when the live request fails.")

    sub(doc, "Measured Execution Time")
    body(doc,
         "The following times were measured on the development machine, an eight-core "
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
    ], widths=[2.0, 1.3, 2.7], caption="Table 6.3.1: Measured Execution Time", font=9.5)

    sub(doc, "Hardware Requirements")
    table(doc, ["Component", "Minimum", "Recommended", "Purpose"], [
        ["Processor", "Intel Core i3 or equivalent", "Intel Core i5 / i7, 8 cores or more", "Parallel map tasks and Spark executors"],
        ["RAM", "8 GB", "16 GB or more", "Spark driver memory is set to 6 GB"],
        ["Storage", "100 GB HDD", "500 GB SSD", "942 MB archive plus results and intermediate files"],
        ["Java", "JDK 11", "JDK 17", "Spark 3.5 does not support Java 25"],
        ["Network", "Broadband", "High-speed connection", "342 archive requests and the live weather APIs"],
        ["Display", "15-inch", "17-inch or larger", "Dashboard charts and the district table"],
    ], widths=[0.95, 1.5, 1.6, 1.95], caption="Table 6.4.1: System Configuration", font=9.5)

    sub(doc, "Cluster Setup")
    body(doc,
         "On a real cluster the project uses HDFS for storage, YARN for scheduling and "
         "Hadoop Streaming for the MapReduce jobs, with the NameNode holding the file "
         "system metadata and the DataNodes holding the blocks. In this project the "
         "pipeline was executed on a single Windows machine, where Spark runs in local "
         "mode across eight cores and a driver program reproduces the Hadoop execution "
         "flow of split, map, shuffle and reduce. The Hadoop 3.3.4 client libraries are "
         "present on the classpath and perform the file reading. Moving to a cluster "
         "requires only the path changes shown below.")
    code(doc, [
        "# 1. Store the archive on HDFS",
        "hdfs dfs -mkdir -p /climate/tn/raw",
        "hdfs dfs -put data_tn/raw/*.csv /climate/tn/raw/",
        "",
        "# 2. MapReduce through Hadoop Streaming, same mapper and reducer",
        "hadoop jar $HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-*.jar \\",
        "  -files mapreduce/tn_district_monthly_mapper.py,\\",
        "         mapreduce/tn_district_monthly_reducer.py \\",
        "  -mapper  \"python3 tn_district_monthly_mapper.py\" \\",
        "  -reducer \"python3 tn_district_monthly_reducer.py\" \\",
        "  -input /climate/tn/raw -output /climate/tn/out/monthly",
        "",
        "# 3. Hive: run the DDL section, then the analysis queries",
        "hive -f hive/tn_climate_queries.hql",
        "",
        "# 4. Spark on YARN",
        "spark-submit --master yarn src/trends_tn.py",
    ])


# ============================================================== section 7
def visualization(doc):
    heading(doc, "7. Visualization")
    body(doc,
         "The dashboard is published at elmerson.me/climate-trends-bigdata. It is a single "
         "self-contained HTML file: every archive figure is computed by the pipeline and "
         "inlined at build time, while the live weather is fetched when the page opens. The "
         "page is organised as five views rather than one long scroll, and every view has "
         "its own web address.")

    shots = [
        ("now.png", "Figure 7.1: Dashboard \u2013 Live conditions for all 38 districts",
         "The Now view shows the four key figures of the archive, live conditions for the "
         "selected district, a real thermometer reading from the nearest airport beside "
         "the modelled value, every district ordered by temperature, and the last 92 days "
         "with the 16 days ahead."),
        ("predict.png", "Figure 7.2: Dashboard \u2013 Date and district lookup with seasonal ARIMA",
         "The Predict view answers for any date and any district. Inside 16 days it "
         "returns a real forecast, for a recent past date it returns what was observed, "
         "and beyond that it returns the 86-year normal for that calendar day, with a "
         "badge stating which of the three it is giving."),
        ("trends.png", "Figure 7.3: Dashboard \u2013 Warming trends and warming stripes",
         "The Trends view shows the annual mean with its ten-year mean, the departure of "
         "every year from the 1961\u20131990 normal, the warming stripes of 86 years, the "
         "month by decade grid, the seasonal rainfall split and the extreme-heat count."),
        ("districts.png", "Figure 7.4: Dashboard \u2013 District ranking and district explorer",
         "The Districts view ranks the fastest-warming districts against the median, shows "
         "the rainfall trend at both ends, and provides a searchable, sortable table of all "
         "38 districts."),
        ("method.png", "Figure 7.5: Dashboard \u2013 Engine benchmark, pipeline and limitations",
         "The Method view publishes the benchmark, the five pipeline stages and the four "
         "limitations of the work, so that the basis of every other figure is visible on "
         "the site itself."),
        ("mobile.png", "Figure 7.6: Dashboard \u2013 Mobile view",
         "The same dashboard on a phone: the navigation becomes a tab strip and every card "
         "becomes a single column."),
    ]
    for i, (name, caption, note) in enumerate(shots):
        figure(doc, SHOTS / name, caption, width=6.2, break_before=i > 0)
        body(doc, note)

    body(doc,
         "The following charts are produced by the Matplotlib stage of the pipeline from "
         "the same result tables that feed the dashboard.")
    charts = [
        ("01_tn_warming_curve.png", "Figure 7.7: Annual mean temperature of Tamil Nadu, 1940\u20132025"),
        ("02_district_warming.png", "Figure 7.8: All 38 districts ranked by warming rate"),
        ("03_seasonal_heatmap.png", "Figure 7.9: Month by decade temperature anomaly grid"),
        ("04_monsoon_split.png", "Figure 7.10: Rainfall by season and the wettest districts"),
        ("05_extreme_heat.png", "Figure 7.11: Hours at or above 40 \u00b0C in each year"),
        ("06_rainfall_trend.png", "Figure 7.12: Annual rainfall and its trend"),
        ("07_records_by_decade.png", "Figure 7.13: Decade in which each district set its hottest month"),
        ("08_sarima_forecast.png", "Figure 7.14: Seasonal ARIMA forecast of monthly temperature"),
        ("09_benchmark.png", "Figure 7.15: Processing time by engine"),
    ]
    for name, caption in charts:
        width = 4.4 if name == "02_district_warming.png" else 5.9
        figure(doc, CHARTS / name, caption, width=width)

    sub(doc, "Output Parameters")
    body(doc,
         "The table below lists the principal outputs produced by the system. Every value "
         "was computed by the pipeline and can be reproduced by running it again.")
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
    ], widths=[2.4, 3.6], caption="Table 7.1: Output Parameters", font=9.5)


# ============================================================== section 8
def future(doc):
    heading(doc, "8. Future Enhancements")
    items = [
        ("Validation against IMD station data",
         "The India Meteorological Department holds the official station record for Tamil "
         "Nadu. Its API is free but access is granted by application, with the requesting "
         "organisation's address registered in advance. Obtaining that access would allow "
         "the ERA5 reanalysis used here to be compared directly against official station "
         "readings, district by district, which would turn this work from the use of a "
         "dataset into a test of how well that dataset represents Tamil Nadu."),
        ("More than one point per district",
         "At present each district is represented by the coordinates of its headquarters "
         "town. Taking several points per district and averaging them would represent "
         "districts with hills and plains far better, and the Nilgiris in particular."),
        ("Execution on a real multi-node cluster",
         "The mapper, reducer and HiveQL files already run unchanged on a cluster. "
         "Executing them on several machines would replace the single-machine scaling "
         "argument of this report with a measured multi-node result, and would allow the "
         "benchmark to be repeated at a data size where the distributed engines win."),
        ("Extension to the whole of India",
         "The pipeline is not specific to Tamil Nadu. Supplying a larger list of district "
         "coordinates would extend it to every district of India, which is roughly twenty "
         "times the present volume and would move the work firmly beyond what a single "
         "machine can hold in memory."),
        ("Machine learning for seasonal prediction",
         "The present forecast is a statistical seasonal ARIMA model, which works for "
         "temperature but fails for rainfall. Methods that can use additional predictors, "
         "such as sea surface temperature indices, may succeed where the present model "
         "cannot, and this is the natural next experiment."),
        ("Alerts and a public service",
         "Because the pipeline already counts hours above 40 \u00b0C and holds the normal for "
         "every calendar day, it could raise an alert when a district is forecast to "
         "exceed its own normal by a chosen margin, and deliver it by message to farmers "
         "and local administrators."),
        ("Tamil language interface",
         "The dashboard is in English. Providing the same information in Tamil would make "
         "it usable by the people most affected by the changes it measures."),
    ]
    for title, text in items:
        labelled(doc, title, text)


# ============================================================== section 9
def conclusion(doc):
    heading(doc, "9. Conclusion")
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
         "analysis in Tamil Nadu, which can be extended by validating the reanalysis "
         "against IMD station data, by representing each district with several points, and "
         "by running the same unchanged code on a multi-node Hadoop cluster.")


# ============================================================= section 10
def references(doc):
    heading(doc, "10. References")
    refs = [
        "R. Rohde, R. A. Muller, R. Jacobsen, E. Muller, S. Perlmutter, A. Rosenfeld, "
        "J. Wurtele, D. Groom and C. Wickham, \u201cA New Estimate of the Average Earth Surface "
        "Land Temperature Spanning 1753 to 2011,\u201d Geoinformatics & Geostatistics: An "
        "Overview, vol. 1, no. 1, 2013.",

        "H. Hersbach, B. Bell, P. Berrisford, S. Hirahara, A. Hor\u00e1nyi et al., \u201cThe ERA5 "
        "global reanalysis,\u201d Quarterly Journal of the Royal Meteorological Society, "
        "vol. 146, no. 730, pp. 1999\u20132049, 2020, doi: 10.1002/qj.3803.",

        "J. Dean and S. Ghemawat, \u201cMapReduce: Simplified Data Processing on Large "
        "Clusters,\u201d Communications of the ACM, vol. 51, no. 1, pp. 107\u2013113, 2008, "
        "doi: 10.1145/1327452.1327492.",

        "A. Thusoo, J. S. Sarma, N. Jain, Z. Shao, P. Chakka, S. Anthony, H. Liu, P. Wyckoff "
        "and R. Murthy, \u201cHive: a warehousing solution over a map-reduce framework,\u201d "
        "Proceedings of the VLDB Endowment, vol. 2, no. 2, pp. 1626\u20131629, 2009.",

        "M. Zaharia, R. S. Xin, P. Wendell, T. Das, M. Armbrust, A. Dave, X. Meng, J. Rosen, "
        "S. Venkataraman, M. J. Franklin, A. Ghodsi, J. Gonzalez, S. Shenker and I. Stoica, "
        "\u201cApache Spark: A Unified Engine for Big Data Processing,\u201d Communications of the "
        "ACM, vol. 59, no. 11, pp. 56\u201365, 2016, doi: 10.1145/2934664.",

        "S. Radhika, K. C. Gouda and D. Sathish Kumar, \u201cNovel Approach for Spatiotemporal "
        "Weather Data Analysis,\u201d International Journal of Advanced Computer Science and "
        "Applications, vol. 13, no. 7, 2022.",

        "S. Wu, \u201cDecision Analysis of the Weather Log by Hadoop,\u201d 2016.",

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
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.35)
        p.paragraph_format.space_after = Pt(6)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        run = p.add_run(f"{i}. {ref}")
        run.font.name = BODY_FONT
        run.font.size = Pt(11.5)


# ===================================================================== main
def main():
    doc = Document()
    style_document(doc)

    front_matter(doc)

    # The body starts a new section so that it can restart at page 1.
    body_section = doc.add_section(WD_SECTION.NEW_PAGE)
    style_document(doc)
    number_format(doc.sections[0], "lowerRoman", 1)
    number_format(body_section, "decimal", 1)
    # Unlink first: a linked footer is the previous section's own footer, so
    # adding the field to both would print the page number twice.
    body_section.footer.is_linked_to_previous = False
    for section in doc.sections:
        page_number_footer(section)

    introduction(doc)
    modules(doc)
    data_flow(doc)
    dataset(doc)
    literature(doc)
    architecture(doc)
    visualization(doc)
    future(doc)
    conclusion(doc)
    references(doc)

    doc.save(OUT)
    print(f"wrote {OUT}  ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()

"""Build the final-review presentation in the format the department uses.

    python docs/build_presentation.py   ->  docs/Review_Presentation.pptx

The layout follows the reference decks exactly: 13.33 x 7.5 in, Times New
Roman throughout, 36 pt bold titles, justified body text, and the same
nineteen slides in the same order.
"""
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CHARTS = ROOT / "output" / "charts"
SHOTS = HERE / "screenshots" / "deck"   # 16:9 captures, sized for a slide
OUT = HERE / "Review_Presentation.pptx"

FONT = "Times New Roman"
INK = RGBColor(0, 0, 0)

STUDENT = "Elmerson R"
REGISTER = "2603957640521006"
GUIDE = "D. Vijaya Kumar, B.E., M.S."
DESIGNATION = "Assistant Professor (Sr. Grade)"
TITLE = ("TAMIL NADU CLIMATE EXPLORER: A HADOOP, MAPREDUCE AND SPARK "
         "BASED CLIMATE TREND ANALYSIS AND WEATHER INTELLIGENCE SYSTEM")
COURSE = "23CT20E - Big Data Analytics and Management Laboratory  (Experiential Learning )"


# ------------------------------------------------------------------ helpers
def style(run, size, bold=False, italic=False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = INK
    return run


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def add_title(slide, text, size=36, align=PP_ALIGN.CENTER,
              left=0.92, top=0.30, width=11.5, height=1.05):
    box = slide.shapes.add_textbox(Inches(left), Inches(top),
                                   Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = align
    style(p.add_run(), size, bold=True).text = text
    return box


def add_body(slide, lines, size=24, left=0.92, top=1.60, width=11.5, height=5.4,
             align=PP_ALIGN.JUSTIFY, space_after=12, bullet=False):
    """lines: str, or (bold_label, rest) pairs."""
    box = slide.shapes.add_textbox(Inches(left), Inches(top),
                                   Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, line in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_after = Pt(space_after)
        prefix = "•  " if bullet else ""
        if isinstance(line, tuple):
            label, rest = line
            style(p.add_run(), size, bold=True).text = f"{prefix}{label}"
            style(p.add_run(), size).text = rest
        else:
            style(p.add_run(), size).text = f"{prefix}{line}"
    return box


def add_table(slide, headers, rows, widths, left=0.6, top=1.45, height=5.6,
              font=14, header_font=15):
    shape = slide.shapes.add_table(len(rows) + 1, len(headers), Inches(left),
                                   Inches(top), Inches(sum(widths)), Inches(height))
    table = shape.table
    for i, width in enumerate(widths):
        table.columns[i].width = Inches(width)

    for col, text in enumerate(headers):
        cell = table.cell(0, col)
        cell.text = ""
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        style(p.add_run(), header_font, bold=True).text = text

    for r, row in enumerate(rows, start=1):
        for c, text in enumerate(row):
            cell = table.cell(r, c)
            cell.text = ""
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c == 0 else PP_ALIGN.LEFT
            style(p.add_run(), font).text = str(text)
    return table


def add_picture(slide, path, caption=None, top=1.45, max_h=5.4, max_w=11.6):
    path = Path(path)
    if not path.exists():
        add_body(slide, [f"[missing image: {path.name}]"], size=18)
        return
    from PIL import Image
    with Image.open(path) as im:
        ratio = im.height / im.width
    width = max_w
    if width * ratio > max_h:
        width = max_h / ratio
    left = (13.333 - width) / 2
    slide.shapes.add_picture(str(path), Inches(left), Inches(top), width=Inches(width))
    if caption:
        box = slide.shapes.add_textbox(Inches(0.6), Inches(top + width * ratio + 0.08),
                                       Inches(12.1), Inches(0.5))
        p = box.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.CENTER
        style(p.add_run(), 16, italic=True).text = caption


# ------------------------------------------------------------------- slides
def slide_title(prs):
    slide = blank(prs)
    box = slide.shapes.add_textbox(Inches(0.32), Inches(0.75), Inches(12.7), Inches(4.0))
    tf = box.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.space_after = Pt(26)
    style(p.add_run(), 34, bold=True).text = TITLE

    p = tf.add_paragraph()
    p.alignment = PP_ALIGN.CENTER
    p.space_after = Pt(44)
    style(p.add_run(), 22, bold=True).text = COURSE

    # Two columns, as separate boxes: space padding does not line up in a
    # proportional font.
    columns = [(0.9, [("Presented by:", True), (f"Name: {STUDENT}", False),
                      (f"Register Number: {REGISTER}", False)]),
               (7.1, [("Under the Guidance of:", True), (f"Guide Name: {GUIDE}", False),
                      (f"Designation: {DESIGNATION}", False)])]
    for x, entries in columns:
        col = slide.shapes.add_textbox(Inches(x), Inches(5.05), Inches(5.6), Inches(1.9))
        ctf = col.text_frame
        ctf.word_wrap = True
        for j, (text, bold) in enumerate(entries):
            cp = ctf.paragraphs[0] if j == 0 else ctf.add_paragraph()
            cp.alignment = PP_ALIGN.LEFT
            cp.space_after = Pt(8)
            style(cp.add_run(), 20, bold=bold).text = text


def slide_contents(prs):
    slide = blank(prs)
    add_title(slide, "Contents", align=PP_ALIGN.LEFT, top=0.35)
    add_body(slide, [
        "1. Abstract",
        "2. Tools and Justification",
        "3. Problem Description",
        "4. Related Works",
        "5. Dataset Description",
        "6. System Architecture",
        "7. Implementation and Results",
        "8. Screenshots",
        "9. Outcome",
        "10. Future Enhancement",
    ], size=24, top=1.45, space_after=10)


def slide_abstract(prs):
    slide = blank(prs)
    add_title(slide, "ABSTRACT")
    add_body(slide, [
        "This project measures how the climate of Tamil Nadu has changed over "
        "86 years using Big Data technologies. It processes 28,647,554 hourly "
        "weather readings collected for all 38 districts of the state from 1940 "
        "to 2025, which occupy 942 MB on disk. The data is stored in Hadoop HDFS "
        "and cleaned with Apache Spark, which reduces it to 39,216 district-month "
        "records. The same aggregation is written twice, once as Hadoop Streaming "
        "MapReduce with an in-mapper combiner and once as HiveQL, and both produce "
        "identical results. Spark SQL then computes warming trends for every "
        "district, anomalies against the 1961-1990 normal used by the WMO and the "
        "IMD, seasonal rainfall shares and extreme-heat counts, while a seasonal "
        "ARIMA model forecasts the statewide monthly series. The results are "
        "published through an interactive web dashboard that also shows live "
        "weather for all 38 districts and real thermometer readings from ten "
        "airport stations."
    ], size=21, top=1.55, space_after=0)


def slide_tools(prs):
    slide = blank(prs)
    add_title(slide, "TOOLS AND JUSTIFICATION", top=0.22, height=0.9)
    add_table(slide, ["S.No", "Tools Used", "Justification"], [
        ["1", "Python 3.10", "Implements every pipeline stage, including the mappers and reducers."],
        ["2", "Hadoop HDFS", "Stores the 942 MB hourly archive as distributed blocks with replication."],
        ["3", "Hadoop MapReduce", "Reduces 28.6 million hourly rows to 39,216 monthly rows."],
        ["4", "Apache Hive (HiveQL)", "Expresses the aggregation and seven analysis queries as SQL."],
        ["5", "Apache Spark 3.5.3", "Cleans the archive and computes trends across eight cores."],
        ["6", "Spark SQL", "Runs the HiveQL queries and the distributed trend calculations."],
        ["7", "statsmodels", "Fits the seasonal ARIMA forecast and validates it on held-out months."],
        ["8", "Matplotlib, Chart.js", "Produce the report charts and the interactive dashboard charts."],
        ["9", "Open-Meteo API", "Supplies the ERA5 archive, live conditions and the 16-day forecast."],
        ["10", "GitHub Actions, Pages", "Build and publish the dashboard automatically on every push."],
    ], widths=[0.9, 2.9, 8.3], top=1.20, height=5.9, font=13, header_font=15)


def slide_problem(prs):
    slide = blank(prs)
    add_title(slide, "PROBLEM DESCRIPTION")
    add_body(slide, [
        "Long-term climate records for Tamil Nadu are too large to open in a "
        "spreadsheet and too detailed to study by hand.",
        "District-level questions stay unanswered: how fast each district is "
        "warming, which season changed most and how often the heat crosses 40 C.",
        "Monthly averages hide short events, so a very hot afternoon disappears "
        "inside the average of a mild month.",
        "Weather applications show today's conditions but not the change across "
        "decades, and published studies work at national scale.",
        "Therefore a Big Data pipeline is needed to process the full hourly "
        "archive and turn it into clear district-level answers.",
    ], size=23, top=1.60, space_after=16, bullet=True)


def slide_related(prs):
    slide = blank(prs)
    add_title(slide, "RELATED WORKS", top=0.20, height=0.9)
    add_table(slide, ["S.No", "Author & Year", "Research Paper", "Contribution"], [
        ["1", "Rohde et al. (2013)",
         "A New Estimate of the Average Earth Surface Land Temperature",
         "Shows why a gridded temperature value is an area average carrying uncertainty."],
        ["2", "Dean & Ghemawat (2008)",
         "MapReduce: Simplified Data Processing on Large Clusters",
         "Defines the map, shuffle and reduce model and the combiner optimisation."],
        ["3", "Thusoo et al. (2009)",
         "Hive: A Warehousing Solution Over a Map-Reduce Framework",
         "Shows how SQL can be executed over files stored in HDFS."],
        ["4", "Hersbach et al. (2020)",
         "The ERA5 Global Reanalysis",
         "Presents the reanalysis used here and why it is complete to the hour."],
        ["5", "Radhika et al. (2022)",
         "Novel Approach for Spatiotemporal Weather Data Analysis",
         "Applies seasonal ARIMA to Indian climate data; the same order was selected here."],
    ], widths=[0.8, 2.5, 4.2, 4.6], top=1.15, height=5.9, font=12.5, header_font=14)


def slide_dataset(prs):
    slide = blank(prs)
    add_title(slide, "DATASET DESCRIPTION")
    add_body(slide, [
        ("Dataset Name: ", "ERA5 hourly reanalysis, served by the Open-Meteo Historical Weather API"),
        ("Data Source: ", "ECMWF / Copernicus, free and keyless under the CC BY 4.0 licence"),
        ("Geographical Coverage: ", "All 38 districts of Tamil Nadu, at their headquarters point"),
        ("Period Covered: ", "1 January 1940 00:00 to 31 December 2025 23:00"),
        ("Total Records: ", "28,647,554 hourly readings, 753,888 for every district"),
        ("Total Attributes: ", "5 columns - time, temperature, humidity, rainfall, wind speed"),
        ("Size on Disk: ", "942 MB across 38 CSV files"),
        ("Missing Values: ", "190 temperature readings (0.00066 %), all of them in 1940"),
        ("After Aggregation: ", "39,216 district-month rows and 13,870 day-by-day normals"),
    ], size=19, top=1.50, space_after=12)


def slide_preprocessing(prs):
    slide = blank(prs)
    add_title(slide, "DATA PREPROCESSING AND AGGREGATION", size=30, top=0.22, height=0.9)
    add_table(slide, ["S.No", "Processing Technique", "Description"], [
        ["1", "Schema application", "Explicit column types applied while reading all 38 files in parallel."],
        ["2", "Header removal", "The coordinate block and column header inside every CSV are discarded."],
        ["3", "NaN conversion", "The text NaN is turned into a true null so that it cannot poison a sum."],
        ["4", "Null filtering", "Rows without a temperature are dropped rather than filled with a guess."],
        ["5", "Range check", "Readings outside -20 C to 60 C are rejected as sensor or encoding errors."],
        ["6", "De-duplication", "Duplicate district and hour pairs are removed after the chunked download."],
        ["7", "Derived columns", "Year, month, decade, hour and the four IMD seasons are derived."],
        ["8", "MapReduce aggregation", "Hours become months with an in-mapper combiner; a month needs 672 hours."],
        ["9", "Completeness rule", "A year counts only when all twelve of its months are present."],
    ], widths=[0.9, 3.2, 8.0], top=1.20, height=5.9, font=13, header_font=15)


def slide_architecture(prs):
    slide = blank(prs)
    add_title(slide, "SYSTEM ARCHITECTURE", size=32)
    add_picture(slide, CHARTS / "architecture.png", top=1.35, max_h=5.8, max_w=8.6)


def slide_dataflow(prs):
    slide = blank(prs)
    add_title(slide, "DATA FLOW", size=32)
    add_picture(slide, CHARTS / "dfd.png", top=1.45, max_h=5.4, max_w=11.4)


def slide_implementation(prs):
    slide = blank(prs)
    add_title(slide, "IMPLEMENTATION AND RESULTS")
    box = slide.shapes.add_textbox(Inches(0.92), Inches(1.45), Inches(11.5), Inches(5.6))
    tf = box.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.LEFT
    p.space_after = Pt(12)
    style(p.add_run(), 23, bold=True).text = "IMPLEMENTATION STAGES"
    for label, rest in [
        ("Data Collection: ", "86 years of hourly data for 38 districts, fetched in 342 resumable chunks."),
        ("Data Storage: ", "The 942 MB archive placed in HDFS at /climate/tn/raw."),
        ("Data Cleaning: ", "Spark applies the schema, fixes NaN values and removes bad rows."),
        ("Aggregation: ", "MapReduce and HiveQL both reduce 28.6 M hours to 39,216 months."),
        ("Analysis: ", "Spark SQL computes trends, anomalies, monsoon shares and heat extremes."),
        ("Forecasting: ", "A seasonal ARIMA is selected by AIC and tested on 24 held-out months."),
        ("Benchmarking: ", "The same job is timed on pandas, Spark with 1 and 8 cores, and MapReduce."),
        ("Visualisation: ", "Results are exported as one JSON file and published as a web dashboard."),
    ]:
        p = tf.add_paragraph()
        p.alignment = PP_ALIGN.JUSTIFY
        p.space_after = Pt(9)
        style(p.add_run(), 18, bold=True).text = f"•  {label}"
        style(p.add_run(), 18).text = rest


def slide_results(prs):
    slide = blank(prs)
    add_title(slide, "IMPLEMENTATION RESULTS", size=32, top=0.35, height=0.9)
    add_table(slide, ["Parameter", "Result"], [
        ["Districts analysed", "38, all of Tamil Nadu"],
        ["Hourly readings processed", "28,647,554"],
        ["Monthly rows produced", "39,216, identical on MapReduce and Spark"],
        ["Statewide warming, 1950-2025", "+0.60 C per century"],
        ["Statewide warming, 1990-2025", "+1.45 C per century"],
        ["Fastest-warming district", "Theni, +2.05 C per century"],
        ["Districts with record heat in 2010 or later", "26 of 38"],
        ["Day versus night warming", "+0.30 C by day against +0.69 C by night"],
        ["Northeast monsoon share of annual rain", "47.9 %"],
        ["Temperature forecast accuracy", "Holdout RMSE 0.61 C"],
        ["Fastest engine in the benchmark", "MapReduce, 59.5 s"],
    ], widths=[6.2, 5.9], top=1.30, height=5.7, font=16, header_font=18)


def slide_screenshots(prs):
    shots = [
        ("now.png", "Live Conditions and Key Figures for All 38 Districts"),
        ("predict.png", "Date and District Lookup with the Seasonal ARIMA Forecast"),
        ("trends.png", "Warming Trends, Anomalies and the Warming Stripes"),
        ("districts.png", "District Ranking and the Searchable District Explorer"),
        ("method.png", "Engine Benchmark, Pipeline Stages and Stated Limitations"),
    ]
    for name, caption in shots:
        slide = blank(prs)
        add_title(slide, "DEMONSTRATION (LIVE DEMO OR SCREENSHOTS)", size=28,
                  top=0.18, height=0.75)
        add_picture(slide, SHOTS / name, caption=caption, top=1.05, max_h=5.4,
                    max_w=11.0)


def slide_outcome(prs):
    slide = blank(prs)
    add_title(slide, "OUTCOME")
    add_body(slide, [
        "Built a complete Big Data pipeline over 28.6 million hourly readings for "
        "all 38 districts of Tamil Nadu.",
        "Showed that the state has warmed by +0.60 C per century since 1950 and by "
        "+1.45 C per century since 1990.",
        "Found that 26 of the 38 districts recorded their hottest month ever in "
        "2010 or later.",
        "Measured that nights are warming more than twice as fast as days, a result "
        "only hourly data can produce.",
        "Confirmed the aggregation by computing it twice, on MapReduce and on Spark, "
        "with identical output.",
        "Published every result, including the ones that did not support the "
        "expected conclusion, on a live public dashboard.",
    ], size=20, top=1.55, space_after=14, bullet=True)


def slide_future(prs):
    slide = blank(prs)
    add_title(slide, "FUTURE ENHANCEMENT")
    add_body(slide, [
        "Validate the reanalysis against official IMD station data, district by district.",
        "Represent each district with several points instead of only its headquarters.",
        "Run the same unchanged code on a real multi-node Hadoop cluster.",
        "Extend the pipeline from Tamil Nadu to every district of India.",
        "Add predictors such as sea surface temperature to improve rainfall forecasting.",
        "Raise heat alerts when a district is forecast to exceed its own normal.",
        "Provide the dashboard in Tamil for the people the changes affect most.",
    ], size=21, top=1.55, space_after=16, bullet=True)


def slide_thanks(prs):
    slide = blank(prs)
    box = slide.shapes.add_textbox(Inches(0.92), Inches(2.9), Inches(11.5), Inches(1.8))
    p = box.text_frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    style(p.add_run(), 72, bold=True).text = "THANK YOU"


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    slide_title(prs)
    slide_contents(prs)
    slide_abstract(prs)
    slide_tools(prs)
    slide_problem(prs)
    slide_related(prs)
    slide_dataset(prs)
    slide_preprocessing(prs)
    slide_architecture(prs)
    slide_implementation(prs)
    slide_results(prs)
    slide_screenshots(prs)
    slide_outcome(prs)
    slide_future(prs)
    slide_thanks(prs)

    prs.save(OUT)
    print(f"wrote {OUT}  ({OUT.stat().st_size / 1024:.0f} KB, {len(prs.slides.__iter__.__self__._sldIdLst)} slides)")


if __name__ == "__main__":
    main()

"""Build the presentation preparation notes.

    python docs/build_prep_notes.py   ->  docs/Presentation_Notes.docx

These are revision notes for the viva, not a submitted document, so they are
set to be read quickly: a sans face, tight spacing, and every number the
examiner is likely to ask for in one place.
"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

HERE = Path(__file__).resolve().parent
OUT = HERE / "Presentation_Notes.docx"

FONT = "Calibri"
INK = RGBColor(0x1A, 0x1A, 0x1A)
ACCENT = RGBColor(0x0B, 0x4F, 0x6C)       # headings
WARM = RGBColor(0xA3, 0x3A, 0x00)         # the things to say out loud
GREY = RGBColor(0x55, 0x5F, 0x6A)

PAGE_W, PAGE_H = 8.27, 11.69
MARGIN = 0.62
TEXT_W = PAGE_W - 2 * MARGIN


# ------------------------------------------------------------------ helpers
def style_document(doc):
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(10)
    normal.font.color.rgb = INK
    normal.paragraph_format.space_after = Pt(4)
    normal.paragraph_format.line_spacing = 1.12
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
    for section in doc.sections:
        section.page_width = Inches(PAGE_W)
        section.page_height = Inches(PAGE_H)
        for side in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
            setattr(section, side, Inches(MARGIN))
        section.footer_distance = Inches(0.3)


def shade(cell, hex_colour):
    el = OxmlElement("w:shd")
    el.set(qn("w:val"), "clear")
    el.set(qn("w:fill"), hex_colour)
    cell._tc.get_or_add_tcPr().append(el)


def rule(paragraph, colour="C9D4DC", size=6, edge="bottom"):
    pr = paragraph._p.get_or_add_pPr()
    borders = OxmlElement("w:pBdr")
    el = OxmlElement(f"w:{edge}")
    el.set(qn("w:val"), "single")
    el.set(qn("w:sz"), str(size))
    el.set(qn("w:space"), "2")
    el.set(qn("w:color"), colour)
    borders.append(el)
    pr.append(borders)


def keep_with_next(paragraph):
    pr = paragraph._p.get_or_add_pPr()
    el = OxmlElement("w:keepNext")
    el.set(qn("w:val"), "1")
    pr.insert(0, el)
    return paragraph


def run(p, text, size=10, bold=False, italic=False, colour=None):
    r = p.add_run(text)
    r.font.name = FONT
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    r.font.color.rgb = colour or INK
    return r


def para(doc, text="", size=10, bold=False, italic=False, colour=None,
         space_after=4, space_before=0, align=None, indent=0.0):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
    if indent:
        p.paragraph_format.left_indent = Inches(indent)
    if align is not None:
        p.alignment = align
    if text:
        run(p, text, size, bold, italic, colour)
    return p


def h1(doc, text, new_page=False):
    p = para(doc, text.upper(), size=13, bold=True, colour=ACCENT,
             space_before=0 if new_page else 14, space_after=7)
    if new_page:
        p.paragraph_format.page_break_before = True
    rule(p)
    return keep_with_next(p)


def h2(doc, text):
    return keep_with_next(para(doc, text, size=11, bold=True, colour=ACCENT,
                               space_before=9, space_after=4))


def bullet(doc, text, lead=None, indent=0.17):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(indent + 0.16)
    p.paragraph_format.first_line_indent = Inches(-0.16)
    p.paragraph_format.space_after = Pt(3)
    run(p, "\u2022  ")
    if lead:
        run(p, lead, bold=True)
    run(p, text)
    return p


def say(doc, text):
    """A line to be spoken out loud, set apart so it is easy to find."""
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.17)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    rule(p, colour="A33A00", size=18, edge="left")
    pr = p._p.get_or_add_pPr()
    ind = pr.find(qn("w:ind"))
    if ind is not None:
        ind.set(qn("w:left"), str(int(0.17 * 1440)))
    run(p, text, size=10, italic=True, colour=WARM)
    return p


def table(doc, headers, rows, widths, font=9.5, head_fill="E8EEF2"):
    t = doc.add_table(rows=1, cols=len(headers))
    pr = t._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{edge}")
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), "4")
        el.set(qn("w:color"), "C9D4DC")
        borders.append(el)
    pr.append(borders)

    def fill(cell, text, bold=False):
        cell.text = ""
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.space_before = Pt(1.5)
        p.paragraph_format.line_spacing = 1.0
        run(p, str(text), size=font, bold=bold)

    for i, text in enumerate(headers):
        fill(t.rows[0].cells[i], text, bold=True)
        shade(t.rows[0].cells[i], head_fill)
    for row in rows:
        cells = t.add_row().cells
        for i, text in enumerate(row):
            fill(cells[i], text)
    for row in t.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for i, width in enumerate(widths):
            row.cells[i].width = Inches(width)
    para(doc, "", space_after=5)
    return t


def qa(doc, question, answer):
    p = para(doc, space_after=2, space_before=6)
    run(p, "Q.  ", bold=True, colour=ACCENT)
    run(p, question, bold=True)
    keep_with_next(p)
    a = doc.add_paragraph()
    a.paragraph_format.left_indent = Inches(0.22)
    a.paragraph_format.space_after = Pt(4)
    a.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    run(a, answer)
    return a


def page_numbers(section):
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run()
    for kind, text in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = text
        r._r.append(el)
    r.font.name = FONT
    r.font.size = Pt(8.5)
    r.font.color.rgb = GREY


# -------------------------------------------------------------------- pages
def cover(doc):
    para(doc, "Tamil Nadu Climate Explorer", size=20, bold=True, colour=ACCENT,
         space_before=2, space_after=2)
    p = para(doc, "A Hadoop, MapReduce and Spark Based Climate Trend Analysis "
                  "and Weather Intelligence System", size=11.5, colour=GREY,
             space_after=7)
    rule(p)
    para(doc, "Presentation and viva preparation notes   \u00b7   "
              "23CT20E Big Data Analytics and Management Laboratory   \u00b7   "
              "Elmerson R", size=9.5, colour=GREY, space_after=12)

    h2(doc, "Say this first (about thirty seconds)")
    say(doc, "I measured how the climate of Tamil Nadu has changed over 86 "
             "years, district by district, using a Hadoop and Spark pipeline "
             "over 28.6 million hourly weather readings \u2014 and published every "
             "result, including the ones that did not work, on a live public "
             "dashboard.")
    para(doc, "Then give the three facts that carry the whole project:", space_after=4)
    bullet(doc, "28,647,554 hourly readings, all 38 districts, 1940 to 2025, "
                "942 MB.", lead="The scale.  ")
    bullet(doc, "The aggregation is written twice, on MapReduce and on Spark, "
                "and both produce 39,216 identical rows.", lead="The proof.  ")
    bullet(doc, "Nights are warming more than twice as fast as days. A monthly "
                "average cannot show this. It needed the hourly layer.",
           lead="The finding.  ")

    h1(doc, "The numbers to memorise")
    table(doc, ["", "Value", "Where it comes from"], [
        ["Hourly readings", "28,647,554", "38 districts \u00d7 753,888 hours each"],
        ["Archive size", "942 MB", "38 CSV files in HDFS"],
        ["Period", "1 Jan 1940 \u2013 31 Dec 2025", "86 years"],
        ["Monthly rows produced", "39,216", "identical on MapReduce and Spark"],
        ["Day normals produced", "13,870", "38 districts \u00d7 365 days"],
        ["Rows lost in cleaning", "266 of 28.6 M", "190 missing temperatures, all in 1940"],
        ["Warming since 1950", "+0.60 \u00b0C per century", "R\u00b2 0.14"],
        ["Warming since 1990", "+1.45 \u00b0C per century", "R\u00b2 0.25 \u2014 it is accelerating"],
        ["Fastest district", "Theni, +2.05 \u00b0C per century", "median district +0.47"],
        ["Day versus night", "+0.30 by day, +0.69 by night", "per century \u2014 hourly data only"],
        ["Record heat", "26 of 38 districts", "hottest month ever in 2010 or later"],
        ["Northeast monsoon", "47.9 % of annual rain", "southwest monsoon 24.6 %"],
        ["Hours at or above 40 \u00b0C", "54,347", "across the whole archive"],
        ["Hottest hour on record", "45.5 \u00b0C", "Tiruvallur, 24 May 1966, 13:00"],
        ["Temperature forecast", "holdout RMSE 0.61 \u00b0C", "seasonal ARIMA, 24 months held back"],
        ["Rainfall forecast", "holdout RMSE 55.75 mm", "unusable, and reported as such"],
        ["Benchmark", "MapReduce 59.5 s", "pandas 94.5 s, Spark 8 cores 125.5 s"],
    ], widths=[1.72, 1.92, 3.39])


def why_bigdata(doc):
    h1(doc, "Why this is a Big Data problem", new_page=True)
    para(doc, "Do not answer \u201cbecause it is 942 MB\u201d. That invites the reply that "
              "a laptop can hold it. Answer in two parts.", space_after=6)

    h2(doc, "Part one \u2014 the four V's, honestly")
    bullet(doc, "28,647,554 rows. No spreadsheet opens it, and a single-threaded "
                "pass over it cannot grow with the data.", lead="Volume.  ")
    bullet(doc, "the live layer fetches current conditions and a sixteen-day "
                "forecast on every page load, on top of the static archive.",
           lead="Velocity.  ")
    bullet(doc, "three sources in three shapes \u2014 ERA5 reanalysis as CSV, "
                "Open-Meteo forecasts as JSON, and METAR observations as coded "
                "text from airport stations.", lead="Variety.  ")
    bullet(doc, "reanalysis is a model, not a thermometer. That is exactly why "
                "the dashboard shows a real airport reading beside every "
                "modelled value instead of hiding the difference.",
           lead="Veracity.  ")

    h2(doc, "Part two \u2014 the argument that actually wins")
    say(doc, "The architecture is the deliverable, not the file size. The same "
             "mapper, reducer and HiveQL run unchanged on a cluster. Point the "
             "pipeline at every district of India \u2014 about twenty times this "
             "data \u2014 and not one line of the aggregation changes.")

    h1(doc, "The four layers")
    table(doc, ["Layer", "Technology", "What it does here"], [
        ["Storage", "Hadoop HDFS",
         "Holds the 942 MB archive at /climate/tn/raw, one CSV per district"],
        ["Aggregation", "Hadoop Streaming MapReduce",
         "Collapses 28.6 M hourly rows to 39,216 district-months"],
        ["Query", "Apache Hive (HiveQL)",
         "Expresses the same aggregation and seven analysis queries as SQL"],
        ["Processing", "Apache Spark 3.5.3 / Spark SQL",
         "Cleans the archive, then computes trends, anomalies and extremes"],
        ["Modelling", "statsmodels (SARIMA)",
         "Fits the seasonal forecast and tests it on 24 held-out months"],
        ["Presentation", "Chart.js, GitHub Actions, Pages",
         "Publishes one self-contained dashboard automatically on every push"],
    ], widths=[1.05, 1.72, 4.26])


def hdfs_mapreduce(doc):
    h1(doc, "Layer 1 \u2014 HDFS", new_page=True)
    bullet(doc, "HDFS splits each file into blocks and spreads them across "
                "DataNodes, so many machines read different blocks of the same "
                "file at the same time.", lead="Blocks.  ")
    bullet(doc, "every block is stored more than once, so a dead DataNode "
                "loses no data and the job carries on.", lead="Replication.  ")
    bullet(doc, "the NameNode holds the metadata, which is to say which block "
                "lives on which machine. The DataNodes hold the bytes.",
           lead="NameNode and DataNodes.  ")
    bullet(doc, "Hadoop sends the computation to the machine that already "
                "holds the block, rather than moving gigabytes across the "
                "network.", lead="Data locality.  ")
    say(doc, "Be straight about this one: the project runs on a single node, so "
             "the files are read from local disk. The code path is identical \u2014 "
             "only the URI changes. Never claim a cluster you do not have.")

    h1(doc, "Layer 2 \u2014 MapReduce, in detail")
    para(doc, "This is the centre of the project and the likeliest place to be "
              "questioned. Learn the three phases in order.", space_after=6)

    h2(doc, "Map  \u2014  tn_district_monthly_mapper.py")
    bullet(doc, "Hadoop cuts the input into 64 MB splits and starts one mapper "
                "per split.", lead="Input splits.  ")
    bullet(doc, "the district is not a column in the CSV \u2014 it is the file name. "
                "Hadoop Streaming exposes the file being read through the "
                "environment variable mapreduce_map_input_file, and the mapper "
                "recovers the district from that path.",
           lead="Where the district comes from.  ")
    bullet(doc, "the literal text NaN is skipped, and any reading outside "
                "\u221220 \u00b0C to 60 \u00b0C is rejected before it can reach a sum.",
           lead="Validation.  ")
    bullet(doc, "the mapper does not emit one record per hour. It keeps a "
                "dictionary keyed on (year, month) and emits one partial record "
                "per district-month: temperature sum, count, rainfall sum, "
                "minimum and maximum.", lead="In-mapper combining.  ")

    h2(doc, "Why sums and counts, and never an average")
    say(doc, "Because you cannot average averages \u2014 the mean is not "
             "associative. A sum is, a count is, and minimum and maximum are. "
             "So every value the mapper emits can be safely combined again "
             "further down. The reducer divides the summed temperature by the "
             "summed count once, at the very end.")
    para(doc, "This is the single most likely question in the viva, and the "
              "answer shows you understand why the job is correct rather than "
              "merely that it runs.", size=9.5, italic=True, colour=GREY)

    h2(doc, "Shuffle and sort")
    bullet(doc, "Hadoop partitions by key and sorts, so every partial record "
                "for one district-month reaches the same reducer, one after "
                "another.")
    bullet(doc, "because the mapper combined first, the shuffle carries about "
                "39,000 records instead of 28.6 million. That is the network "
                "cost falling by three orders of magnitude, and it is the whole "
                "point of combining in the mapper.")

    h2(doc, "Reduce  \u2014  tn_district_monthly_reducer.py")
    bullet(doc, "the reducer streams the sorted input, accumulating while the "
                "key stays the same and emitting when it changes. It never "
                "holds more than one month in memory, which is what lets it "
                "scale to any input size.", lead="Streaming accumulation.  ")
    bullet(doc, "MIN_HOURS = 672. A month is emitted only when it has at least "
                "672 hourly readings, which is 28 days. Without that gate a "
                "half-recorded month would pass as a complete one and drag the "
                "average.", lead="The completeness rule.  ")
    bullet(doc, "district, year, month, mean temperature, minimum, maximum, "
                "rainfall total and the hour count.", lead="Output.  ")


def hive_spark(doc):
    h1(doc, "Layer 3 \u2014 Hive", new_page=True)
    bullet(doc, "Hive reads the data where it already lies and dropping a "
                "table never deletes the files.", lead="External tables.  ")
    bullet(doc, "the virtual column INPUT__FILE__NAME recovers the district "
                "from the path \u2014 the same trick as the mapper, written as SQL.",
           lead="The district again.  ")
    bullet(doc, "results are written as ORC, a columnar and compressed format, "
                "and the analysis uses window functions to rank districts and "
                "find each decade's record month.", lead="ORC and windows.  ")
    h2(doc, "If asked why both Hive and MapReduce")
    say(doc, "Hive compiles SQL into the same map and reduce stages. Writing "
             "the aggregation both ways shows I understand the low-level model "
             "and the declarative layer above it \u2014 and running both gives me a "
             "correctness check for free.")

    h1(doc, "Layer 4 \u2014 Spark")
    bullet(doc, "schema applied on read, the coordinate block and header "
                "stripped, the text NaN turned into a true null, rows with no "
                "temperature dropped, a range check, duplicate district-hour "
                "pairs removed, and year, month, decade and hour derived.",
           lead="Cleaning.  ")
    bullet(doc, "266 rows lost out of 28.6 million, and all 190 missing "
                "temperatures fall in 1940, the first year of the record and "
                "the one with least to constrain it.", lead="What it cost.  ")
    bullet(doc, "Spark SQL computes the trends, the anomalies against the "
                "1961\u20131990 normal, the monsoon shares, the heat extremes and "
                "the day against night split.", lead="Analysis.  ")
    bullet(doc, "transformations build a DAG and nothing runs until an action. "
                "Unlike MapReduce, Spark keeps intermediate data in memory "
                "instead of writing to disk between stages.",
           lead="Lazy evaluation.  ")

    h1(doc, "The verification \u2014 your strongest point")
    say(doc, "I computed the aggregation twice, with two completely different "
             "engines, and both produce 39,216 identical rows. Two independent "
             "implementations agreeing is the strongest evidence this project "
             "can offer that the numbers are right, and it is the reason every "
             "later result can be trusted.")

    h1(doc, "The three results that did not work")
    para(doc, "Lead with these. Reporting them is treated as a result in "
              "itself, and examiners reward it.", space_after=6)
    table(doc, ["What failed", "The number", "What to say"], [
        ["The rainfall forecast",
         "RMSE 55.75 mm",
         "Most of the monthly mean, so it is unusable and reported as such. "
         "Rainfall varies far more between years than temperature, so there is "
         "less signal to learn."],
        ["pandas beat Spark",
         "94.5 s against 125.5 s",
         "At this size the archive fits in one machine's memory, so Spark's "
         "per-row overhead dominates. But Spark scales 4.1 times from one core "
         "to eight and keeps scaling across machines. pandas is capped at one "
         "machine for ever."],
        ["The Nilgiris cools",
         "slightly negative",
         "It is statistically indistinguishable from no trend, so it is "
         "reported as no trend rather than as cooling."],
    ], widths=[1.17, 1.22, 4.64])


def slides_and_qa(doc):
    h1(doc, "Slide by slide", new_page=True)
    table(doc, ["#", "Slide", "What to say"], [
        ["1", "Title", "Name, register number, guide. Then the thirty-second opener."],
        ["2", "Contents", "Read it in four seconds and move on."],
        ["3", "Abstract", "Scale, stack, and the headline finding. Do not read the slide aloud."],
        ["4", "Tools and Justification", "Ten tools. Say why Hadoop and Spark, not what Python is."],
        ["5", "Problem Description", "Too large for a spreadsheet, no district answers, monthly means hide short events."],
        ["6", "Related Works", "Five papers. Rohde for gridded values, Dean for MapReduce, Thusoo for Hive, Hersbach for ERA5, Radhika for ARIMA on Indian climate."],
        ["7", "Dataset Description", "ERA5 via Open-Meteo, free and keyless, CC BY 4.0, 38 districts, 86 years."],
        ["8", "Preprocessing and Aggregation", "The nine cleaning steps, ending on the 672-hour completeness rule."],
        ["9", "System Architecture", "Walk the layers bottom to top. Each uses only the one below it, so any layer can be replaced."],
        ["10", "Implementation and Results", "The eight stages, collection through to publication."],
        ["11", "Implementation Results", "The results table. Pause on day against night."],
        ["12\u201316", "Demonstration", "Now, Predict, Trends, Districts, Method. If the network allows, show the live site instead."],
        ["17", "Outcome", "Six outcomes. End on publishing the failures too."],
        ["18", "Future Enhancement", "IMD validation, several points per district, a real cluster, all of India, better rainfall model, alerts, Tamil."],
        ["19", "Thank you", "Invite questions."],
    ], widths=[0.4, 1.56, 5.07])

    h1(doc, "Questions you will be asked")
    qa(doc, "Why is this Big Data? 942 MB is not big.",
       "The volume is 28.6 million rows, which no spreadsheet opens, and the "
       "code is what matters: the same mapper, reducer and HiveQL run "
       "unchanged on a cluster. Extend it from Tamil Nadu to every district of "
       "India, roughly twenty times the data, and it is past what one machine "
       "can hold. The architecture is the deliverable, not the file size.")
    qa(doc, "Why do you emit sums and counts from the mapper instead of averages?",
       "Because you cannot average averages. The mean is not associative, so "
       "combining partial means would give the wrong answer whenever the "
       "partials cover different numbers of hours. Sums, counts, minimums and "
       "maximums all combine safely, so the reducer divides once at the end.")
    qa(doc, "What is in-mapper combining and why does it matter?",
       "The mapper accumulates in a dictionary and emits one partial record "
       "per district-month rather than one per hour. The shuffle then carries "
       "about 39,000 records instead of 28.6 million, which cuts the network "
       "cost by three orders of magnitude. The shuffle is usually the "
       "bottleneck in a MapReduce job.")
    qa(doc, "Why is there a 672-hour rule?",
       "672 hours is 28 days. A month with fewer readings than that is "
       "incomplete, and if it were emitted it would pass as a full month and "
       "drag the average. The gate keeps every monthly figure comparable.")
    qa(doc, "How does the mapper know which district a row belongs to?",
       "It is not a column. The district is the file name, and Hadoop "
       "Streaming exposes the file being read through the environment variable "
       "mapreduce_map_input_file. Hive does the same thing with the virtual "
       "column INPUT__FILE__NAME.")
    qa(doc, "Why use both MapReduce and Hive for the same aggregation?",
       "Hive compiles SQL into the same map and reduce stages, so writing it "
       "both ways shows the low-level model and the declarative layer over it. "
       "It also gives a correctness check: both routes produce 39,216 "
       "identical rows.")
    qa(doc, "How do you know your results are correct?",
       "The aggregation is implemented twice, on Hadoop Streaming MapReduce "
       "and on Spark, by completely different routes, and both produce 39,216 "
       "identical rows. Two independent implementations agreeing is the "
       "strongest evidence available without an external reference dataset.")
    qa(doc, "What is reanalysis? Is it real data?",
       "It is a weather model run over history and corrected hour by hour "
       "against every real observation available. It gives a complete record "
       "with no gaps, which station data cannot, because stations break, move "
       "and did not exist in 1940. It is a modelled estimate, which is why the "
       "dashboard shows real airport thermometer readings beside the modelled "
       "values.")
    qa(doc, "Spark was slower than pandas. Does that not defeat the purpose?",
       "At 942 MB the archive fits in one machine's memory, so Spark's per-row "
       "and scheduling overhead dominates and there is no I/O bottleneck for "
       "it to hide. Spark scales 4.1 times from one core to eight and keeps "
       "scaling across machines; pandas is capped at one machine's memory for "
       "ever. The distributed stack buys headroom, not a faster stopwatch at "
       "this size.")
    qa(doc, "Why did the rainfall forecast fail?",
       "Rainfall varies far more between years than temperature does, so the "
       "seasonal pattern a SARIMA model can learn is small beside the "
       "variation. The holdout error is 55.75 mm, most of the monthly mean, so "
       "the model is reported as unusable rather than presented as a result.")
    qa(doc, "What can your project show that a monthly dataset cannot?",
       "Two things. The day against night split, where nights warm at +0.69 "
       "\u00b0C per century against +0.30 by day, and the count of hours at or "
       "above 40 \u00b0C, which is 54,347 across the archive. A monthly mean hides "
       "both of them completely.")
    qa(doc, "Where does the live weather come from, and what does it cost?",
       "Open-Meteo's forecast API for current conditions and the sixteen-day "
       "forecast, and the Iowa State mesonet for real METAR readings from ten "
       "airport stations. Both are free and keyless. There is no paid API "
       "anywhere in the project.")
    qa(doc, "What are the limitations?",
       "Each district is represented by one point, its headquarters, so "
       "districts with both hills and plains are poorly represented, the "
       "Nilgiris especially. Reanalysis is a model rather than a thermometer. "
       "And the benchmark was measured on a single machine, so it says nothing "
       "about multi-node behaviour.")
    qa(doc, "What would you do next?",
       "Validate the reanalysis against India Meteorological Department "
       "station readings district by district, and add predictors such as sea "
       "surface temperature indices to see whether rainfall becomes "
       "forecastable. Beyond that, run the unchanged code on a real cluster "
       "and extend it to every district of India.")

    h1(doc, "Terms worth saying out loud")
    para(doc, "Data locality   \u00b7   block replication   \u00b7   NameNode and "
              "DataNode   \u00b7   input splits   \u00b7   in-mapper combiner   \u00b7   "
              "partitioner   \u00b7   shuffle and sort   \u00b7   associative and "
              "commutative aggregation   \u00b7   external table   \u00b7   ORC "
              "columnar storage   \u00b7   lazy evaluation   \u00b7   DAG scheduling   "
              "\u00b7   horizontal scaling.", size=10.5)


def main():
    doc = Document()
    style_document(doc)
    cover(doc)
    why_bigdata(doc)
    hdfs_mapreduce(doc)
    hive_spark(doc)
    slides_and_qa(doc)
    page_numbers(doc.sections[0])
    doc.save(OUT)
    print(f"wrote {OUT}  ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()

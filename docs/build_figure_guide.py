"""Build the plain-language guide to every figure in the report.

    python docs/build_figure_guide.py  ->  docs/Figure_Guide.docx

One page per picture: the picture itself, then what it is, what it shows and
the one sentence to say if an examiner points at it. Written to be read by
someone who has never seen the project.
"""
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
CHARTS = ROOT / "output" / "charts"
SHOTS = HERE / "screenshots"
OUT = HERE / "Figure_Guide.docx"

FONT = "Calibri"
INK = RGBColor(0x1A, 0x1A, 0x1A)
ACCENT = RGBColor(0x0B, 0x4F, 0x6C)
WARM = RGBColor(0xA3, 0x3A, 0x00)
GREY = RGBColor(0x55, 0x5F, 0x6A)

PAGE_W, PAGE_H = 8.27, 11.69
MARGIN = 0.62
TEXT_W = PAGE_W - 2 * MARGIN


def style_document(doc):
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = INK
    normal.paragraph_format.space_after = Pt(5)
    normal.paragraph_format.line_spacing = 1.14
    normal.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), FONT)
    for section in doc.sections:
        section.page_width = Inches(PAGE_W)
        section.page_height = Inches(PAGE_H)
        for side in ("top_margin", "bottom_margin", "left_margin", "right_margin"):
            setattr(section, side, Inches(MARGIN))
        section.footer_distance = Inches(0.3)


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


def run(p, text, size=10.5, bold=False, italic=False, colour=None):
    r = p.add_run(text)
    r.font.name = FONT
    r.font.size = Pt(size)
    r.bold = bold
    r.italic = italic
    r.font.color.rgb = colour or INK
    return r


def para(doc, text="", size=10.5, bold=False, italic=False, colour=None,
         space_after=5, space_before=0, align=None):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.space_before = Pt(space_before)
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


def bullet(doc, text, lead=None):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.17)
    p.paragraph_format.first_line_indent = Inches(-0.17)
    p.paragraph_format.space_after = Pt(3)
    run(p, "\u2022  ")
    if lead:
        run(p, lead, bold=True)
    run(p, text)
    return p


def say(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.17)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(5)
    rule(p, colour="A33A00", size=18, edge="left")
    run(p, text, size=10.5, italic=True, colour=WARM)
    return p


def picture(doc, path, max_w=5.6, max_h=3.5):
    with Image.open(path) as im:
        ratio = im.height / im.width
    width = max_w
    if width * ratio > max_h:
        width = max_h / ratio
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(5)
    p.add_run().add_picture(str(path), width=Inches(width))
    return keep_with_next(p)


def entry(doc, number, title, path, looking, shows, line, first=False):
    """One figure: heading, picture, then the three plain-language parts."""
    h = para(doc, f"Figure {number}   \u00b7   {title}", size=12, bold=True,
             colour=ACCENT, space_before=0 if first else 16, space_after=5)
    if not first:
        h.paragraph_format.page_break_before = True
    rule(h)
    keep_with_next(h)
    picture(doc, path)
    bullet(doc, looking, lead="What it is.  ")
    for point in shows:
        bullet(doc, point)
    say(doc, line)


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


# ------------------------------------------------------------- how it works
def prediction(doc):
    para(doc, "How the prediction works", size=19, bold=True, colour=ACCENT,
         space_after=2)
    p = para(doc, "and what every picture in the report means, in plain words",
             size=11.5, colour=GREY, space_after=10)
    rule(p)

    para(doc, "Ask the dashboard about a date and it gives one of three "
              "answers. Which one you get depends only on how far away that "
              "date is, and the page always tells you which one it gave.",
         space_after=7)

    h1(doc, "The three answers")
    bullet(doc, "it reads the archive and tells you what actually happened. "
                "This is not a prediction at all, it is a record.",
           lead="A date in the past.  ")
    bullet(doc, "it asks the Open-Meteo forecast API, which runs a real "
                "weather model. This is the same forecast a weather app would "
                "give you.", lead="A date within the next 16 days.  ")
    bullet(doc, "nobody can forecast a particular day that far out, so it "
                "gives the normal for that calendar day instead: take the 15th "
                "of May in all 86 years, average them, and that is the answer.",
           lead="A date further ahead than 16 days.  ")
    say(doc, "The honest part is the label. The page never dresses an average "
             "up as a forecast. It says which of the three it is giving you.")

    h1(doc, "Why a long-range forecast is impossible")
    para(doc, "Weather is chaotic. A tiny difference today becomes a large "
              "difference in a week or two, so no model can say what 15 May "
              "next year will be like. What can be said is what May is usually "
              "like, because 86 years of Mays is a lot of evidence. That is "
              "the difference between weather and climate, and it is the whole "
              "reason this project works on 86 years rather than on next week.")

    h1(doc, "The monthly forecast \u2014 SARIMA")
    para(doc, "Separately from the day lookup, the project forecasts the "
              "monthly average for the state as a whole. The model is called "
              "SARIMA, and it is simpler than it sounds.", space_after=6)
    bullet(doc, "It is given 1,032 monthly averages \u2014 every month from "
                "January 1940 to December 2025.", lead="What it is given.  ")
    bullet(doc, "two things. The season, which is that every May is hot and "
                "every January is cool, and the drift, which is that the whole "
                "series is slowly rising. The S in SARIMA stands for seasonal, "
                "and that is the part that matters here.",
           lead="What it learns.  ")
    bullet(doc, "the last 24 months were hidden from it. The model was trained "
                "on everything before them, asked to predict them, and scored "
                "against what really happened. That is the only fair way to "
                "test a forecast \u2014 if you score a model on data it has already "
                "seen, it will always look good.",
           lead="How it was tested.  ")

    h1(doc, "The result, including the half that failed")
    bullet(doc, "the model is out by 0.61 \u00b0C on average. That is useful. "
                "Temperature follows the seasons closely, so there is a strong "
                "pattern to learn.", lead="Temperature.  ")
    bullet(doc, "the model is out by 55.75 mm, which is most of a typical "
                "month's rain. That is useless, and the report says so.",
           lead="Rainfall.  ")
    say(doc, "Rainfall fails because it is far more erratic than temperature. "
             "Two Augusts can differ by a factor of three, so there is little "
             "pattern for the model to find. Reporting that honestly is better "
             "than hiding it, and it is the thing to say before anyone asks.")


def figures(doc):
    h1(doc, "The pictures, one by one", new_page=True)
    para(doc, "Each figure in the report, what it is, and the one line to say "
              "if an examiner points at it.", colour=GREY, space_after=4)

    entry(doc, "3.1", "Data Flow Diagram", CHARTS / "dfd.png",
          "A map of the journey the data takes, drawn as boxes and arrows "
          "from left to right.",
          ["It starts with the weather archive downloaded from the internet "
           "and ends with the website anyone can open.",
           "Each box in the middle is one stage: store it, clean it, "
           "summarise it, analyse it.",
           "The data gets smaller and more meaningful at every step \u2014 28.6 "
           "million rows in, a handful of trends out."],
          "Every arrow is a real program in the project. Nothing on this "
          "diagram is aspirational.", first=True)

    entry(doc, "3.2", "System Architecture", CHARTS / "architecture.png",
          "The same system drawn as stacked layers instead of a left-to-right "
          "flow.",
          ["The bottom layer is where the files live, the top layer is what "
           "the user sees.",
           "Each layer only talks to the one directly below it.",
           "That is why the storage layer could move to a real cluster "
           "without touching anything above it."],
          "The layering is the point: any one layer can be replaced without "
          "rewriting the others.")

    entry(doc, "6.1", "Raw Hourly Archive", CHARTS / "ds_raw.png",
          "A screenshot of the actual data file as it arrives, before "
          "anything is done to it.",
          ["One row per hour, with the time, temperature, humidity, rainfall "
           "and wind.",
           "You can see the word NaN in some cells. That is how the source "
           "writes a missing value.",
           "Those NaN cells are exactly what the cleaning stage has to deal "
           "with before any sum is calculated."],
          "I am showing the real file, not a mock-up, so the cleaning problem "
          "is visible rather than described.")

    entry(doc, "6.2", "District-Month Table from MapReduce",
          CHARTS / "ds_monthly.png",
          "The same data after the MapReduce job has summarised it.",
          ["One row per district per month, instead of one row per hour.",
           "This single step takes 28.6 million rows down to 39,216.",
           "Every later chart in the report is built from this table, not "
           "from the raw hours."],
          "This is the output of the main Big Data job, and it is the file "
          "everything downstream depends on.")

    entry(doc, "6.3", "Per-District Warming Trends", CHARTS / "ds_trends.png",
          "A result table produced by the analysis stage.",
          ["One row per district, with how fast it is warming.",
           "This is what feeds the district ranking on the website."],
          "The pipeline writes plain result tables, so every number on the "
          "dashboard can be traced back to a file.")

    entry(doc, "7.1", "Dashboard \u2014 Live Conditions", SHOTS / "now.png",
          "The opening page of the website, showing the weather right now.",
          ["The four big numbers at the top are the size of the archive "
           "behind the site.",
           "It shows live conditions for whichever district you pick.",
           "Beside the modelled value it shows a real thermometer reading "
           "from the nearest airport, so you can see how close they are.",
           "At the bottom, every district ordered by temperature, and the "
           "last 92 days with the 16 days ahead."],
          "Putting the real airport reading next to the modelled one is "
          "deliberate. It shows the gap instead of hiding it.")

    entry(doc, "7.2", "Dashboard \u2014 Date and District Lookup",
          SHOTS / "predict.png",
          "The page where you ask about any date and any district.",
          ["Pick a date, pick a district, and it answers.",
           "A badge tells you which of the three kinds of answer you got: a "
           "real forecast, a past observation, or the 86-year normal.",
           "This is the page that the prediction section at the front of this "
           "guide describes."],
          "The badge is the honest part. The page never lets an average pass "
          "for a forecast.")

    entry(doc, "7.3", "Dashboard \u2014 Warming Trends", SHOTS / "trends.png",
          "The page that shows the 86-year story in several charts at once.",
          ["The annual average with a smoothed line through it.",
           "How far each year sat above or below normal.",
           "The warming stripes, which are 86 coloured bars, one per year, "
           "blue for cool and red for warm."],
          "The stripes are the fastest way to see the change. No numbers, no "
          "axis, just blue on the left and red on the right.")

    entry(doc, "7.4", "Dashboard \u2014 District Ranking", SHOTS / "districts.png",
          "The page that compares all 38 districts against each other.",
          ["The fastest-warming districts ranked against the middle of the "
           "pack.",
           "A table of all 38 that you can search and sort."],
          "This is where a visitor finds their own district, which is the "
          "point of doing the work at district level at all.")

    entry(doc, "7.5", "Annual Mean Temperature, 1940\u20132025",
          CHARTS / "01_tn_warming_curve.png",
          "One dot or point for every year, showing how warm Tamil Nadu was "
          "on average that year.",
          ["The thin jagged line is the individual years, which bounce around "
           "by about half a degree.",
           "The thick line is a ten-year average, which smooths the bouncing "
           "away so the real direction shows.",
           "The thick line climbs steadily from about the 1980s onward."],
          "A single year proves nothing. The ten-year line is what shows the "
          "warming, and it only turns upward in the last four decades.")

    entry(doc, "7.6", "All 38 Districts Ranked by Warming Rate",
          CHARTS / "02_district_warming.png",
          "A bar for each district, longest at the top, showing how fast it "
          "is warming.",
          ["Theni is at the top, warming fastest at +2.05 \u00b0C per century.",
           "The Nilgiris is at the bottom and is very slightly negative.",
           "The spread between top and bottom is much wider than the "
           "statewide average suggests."],
          "The state average hides a lot. Theni is warming four times faster "
          "than the middle district.")

    entry(doc, "7.7", "Month by Decade Temperature Grid",
          CHARTS / "03_seasonal_heatmap.png",
          "A coloured grid. Months run one way, decades the other, and the "
          "colour says how unusual that month was.",
          ["Red means warmer than normal, blue means cooler.",
           "Read down one column to see how a single month has changed over "
           "86 years.",
           "Read across one row to see which months of a decade were odd.",
           "The bottom rows, the recent decades, are red almost all the way "
           "across."],
          "The recent decades are warm in nearly every month, not only in "
          "summer. That is what makes it a climate change rather than hotter "
          "summers.")

    entry(doc, "7.8", "Rainfall by Season", CHARTS / "04_monsoon_split.png",
          "How the year's rain divides between the seasons, plus the wettest "
          "districts.",
          ["The northeast monsoon, September to November, brings 47.9 per "
           "cent of the rain.",
           "The southwest monsoon, which most of India depends on, brings "
           "only 24.6 per cent here."],
          "This is what makes Tamil Nadu different from most of India. Our "
          "main rain comes in the wrong season compared with everyone else.")

    entry(doc, "7.9", "Hours at or above 40 \u00b0C",
          CHARTS / "05_extreme_heat.png",
          "A bar for each year counting the hours when any district was at 40 "
          "\u00b0C or hotter.",
          ["The archive holds 54,347 such hours in total.",
           "The bars grow taller towards the recent years.",
           "This count simply cannot be made from monthly data \u2014 a monthly "
           "average of 30 \u00b0C hides a 42 \u00b0C afternoon completely."],
          "This chart is the clearest argument for using hourly data. The "
          "information is destroyed the moment you average a month.")

    entry(doc, "7.10", "Annual Rainfall and its Trend",
          CHARTS / "06_rainfall_trend.png",
          "Total rain for each year, with a straight line fitted through it.",
          ["The yearly values jump around enormously compared with "
           "temperature.",
           "The fitted line is weak beside that jumping."],
          "This is the same reason the rainfall forecast failed. There is far "
          "more noise than signal in rainfall.")

    entry(doc, "7.11", "Decade of each District's Hottest Month",
          CHARTS / "07_records_by_decade.png",
          "A count of how many districts set their all-time hottest month in "
          "each decade.",
          ["If the climate were steady, the records would be spread evenly "
           "across all the decades.",
           "Instead 26 of the 38 districts set their record in 2010 or "
           "later."],
          "Records clustering at the recent end is not what a stable climate "
          "looks like. This is one of the strongest single results in the "
          "project.")

    entry(doc, "7.12", "Seasonal ARIMA Forecast",
          CHARTS / "08_sarima_forecast.png",
          "The forecast line drawn against what actually happened, for the 24 "
          "months that were hidden from the model.",
          ["The model follows the seasonal up and down correctly.",
           "It is out by 0.61 \u00b0C on average, which is small.",
           "The shaded band around the line is the uncertainty."],
          "The 24 months were held back before training, so this is a fair "
          "test and not the model marking its own homework.")

    entry(doc, "7.13", "Processing Time by Engine",
          CHARTS / "09_benchmark.png",
          "A bar for each engine, showing how long it took to produce exactly "
          "the same result table.",
          ["MapReduce finished in 59.5 seconds.",
           "Plain pandas took 94.5 seconds.",
           "Spark on eight cores took 125.5 seconds, the slowest of the "
           "three."],
          "Yes, the simple tool won at this size, because the data fits in "
          "one machine's memory. But Spark gets 4.1 times faster going from "
          "one core to eight and keeps scaling across machines. pandas is "
          "stuck on one machine for ever. The distributed stack buys room to "
          "grow, not speed today.")


def main():
    doc = Document()
    style_document(doc)
    prediction(doc)
    figures(doc)
    page_numbers(doc.sections[0])
    doc.save(OUT)
    print(f"wrote {OUT}  ({OUT.stat().st_size / 1024:.0f} KB)")


if __name__ == "__main__":
    main()

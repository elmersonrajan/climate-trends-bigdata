"""Data-flow and system-architecture diagrams for the project report.

    python src/diagrams_tn.py   ->  output/charts/dfd.png, architecture.png
"""
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from common import CHARTS

INK, INK2, LINE = "#121619", "#44515a", "#c7d0d8"
WARM, COOL, RAIN, GREY = "#c2452d", "#2563a8", "#0d7a70", "#5b6b78"

plt.rcParams.update({"figure.dpi": 200, "savefig.dpi": 200, "savefig.bbox": "tight",
                     "font.family": "DejaVu Sans", "savefig.facecolor": "white"})


def box(ax, x, y, w, h, title, lines, colour, fs=8.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.012,rounding_size=0.02",
                                linewidth=1.3, edgecolor=colour, facecolor=colour + "14"))
    ax.text(x + w / 2, y + h - 0.052, title, ha="center", va="top",
            fontsize=fs + 1.3, fontweight="bold", color=INK)
    for i, line in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.125 - i * 0.055, line, ha="center", va="top",
                fontsize=fs - 0.6, color=INK2)


def arrow(ax, p1, p2, colour=GREY, style="-|>"):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=11,
                                 linewidth=1.2, color=colour,
                                 shrinkA=2, shrinkB=2))


def data_flow():
    """Serpentine layout: left to right, then right to left, then down."""
    fig, ax = plt.subplots(figsize=(9.2, 6.4))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    w, h = 0.275, 0.26
    cx = [0.045, 0.3625, 0.68]
    ry = [0.70, 0.37, 0.04]

    # row 1, left to right
    box(ax, cx[0], ry[0], w, h, "1. Data source",
        ["Open-Meteo Historical API", "ERA5 reanalysis, 1940-2025"], COOL)
    box(ax, cx[1], ry[0], w, h, "2. Storage",
        ["38 district CSV files, 942 MB", "HDFS on a cluster; disk here"], GREY)
    box(ax, cx[2], ry[0], w, h, "3. Pre-processing",
        ["Apache Spark: NaN to null,", "range check, de-duplicate"], RAIN)

    # row 2, right to left
    box(ax, cx[2], ry[1], w, h, "4. Aggregation",
        ["MapReduce and HiveQL", "28.6 M hours -> 39,216 months"], WARM)
    box(ax, cx[1], ry[1], w, h, "5. Analysis",
        ["Spark SQL trends and anomalies,", "climatology, seasonal ARIMA"], WARM)
    box(ax, cx[0], ry[1], w, h, "6. Result tables",
        ["23 CSV aggregates, exported", "as one JSON for the page"], GREY)

    # row 3
    box(ax, cx[0], ry[2], w, h, "7. Presentation",
        ["Web dashboard, 5 views", "GitHub Actions -> Pages"], COOL)
    box(ax, cx[1], ry[2], 0.595, h, "Live layer (bypasses the archive)",
        ["Open-Meteo forecast API: 38 districts on every page load",
         "Iowa State mesonet METAR: 10 airports, every 10 minutes"], RAIN, fs=7.6)

    mid1, mid2, mid3 = ry[0] + h / 2, ry[1] + h / 2, ry[2] + h / 2
    arrow(ax, (cx[0] + w, mid1), (cx[1], mid1))
    arrow(ax, (cx[1] + w, mid1), (cx[2], mid1))
    arrow(ax, (cx[2] + w / 2, ry[0]), (cx[2] + w / 2, ry[1] + h))
    arrow(ax, (cx[2], mid2), (cx[1] + w, mid2))
    arrow(ax, (cx[1], mid2), (cx[0] + w, mid2))
    arrow(ax, (cx[0] + w / 2, ry[1]), (cx[0] + w / 2, ry[2] + h))
    arrow(ax, (cx[1], mid3), (cx[0] + w, mid3))

    fig.savefig(CHARTS / "dfd.png")
    plt.close(fig)
    print("  dfd.png")


def architecture():
    fig, ax = plt.subplots(figsize=(8.8, 6.6))
    ax.set_xlim(0, 1); ax.set_ylim(0, 1); ax.axis("off")

    layers = [
        ("Presentation Layer", ["Web dashboard (HTML, CSS, Chart.js)  .  5 views",
                                "GitHub Actions CI  .  GitHub Pages hosting"], COOL),
        ("Analysis Layer", ["Spark SQL: least-squares trends, anomalies vs 1961-1990",
                            "statsmodels SARIMA  .  day-by-day climatology"], WARM),
        ("Aggregation Layer", ["Hadoop Streaming MapReduce (mapper / reducer, 64 MB splits)",
                               "HiveQL: 7 analysis queries over tn_hourly and tn_monthly"], WARM),
        ("Processing Layer", ["Apache Spark 3.5.3 (PySpark, local[*], 8 cores)",
                              "schema, NaN handling, range check, hours to months"], RAIN),
        ("Storage Layer", ["HDFS /climate/tn/raw on a cluster  .  local disk here",
                           "38 district CSV files  .  942 MB  .  28.6 million rows"], GREY),
        ("Data Source Layer", ["Open-Meteo Historical Weather API (ERA5, ECMWF)",
                               "Open-Meteo forecast API  .  Iowa State mesonet METAR"], COOL),
    ]

    x, w, h, gap = 0.06, 0.88, 0.128, 0.025
    y = 0.955 - h
    for title, lines, colour in layers:
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.008,rounding_size=0.015",
                                    linewidth=1.4, edgecolor=colour, facecolor=colour + "12"))
        ax.text(x + 0.022, y + h - 0.036, title, ha="left", va="top",
                fontsize=10.5, fontweight="bold", color=INK)
        for i, line in enumerate(lines):
            ax.text(x + 0.022, y + h - 0.072 - i * 0.034, line, ha="left", va="top",
                    fontsize=8.2, color=INK2)
        y -= h + gap

    top = 0.955
    for i in range(len(layers) - 1):
        y1 = top - (i + 1) * h - i * gap
        arrow(ax, (x + w / 2, y1 - gap), (x + w / 2, y1), colour=GREY)

    ax.text(0.5, 0.012, "Data flows upward; each layer uses only the one below it",
            ha="center", fontsize=8, color=INK2, style="italic")

    fig.savefig(CHARTS / "architecture.png")
    plt.close(fig)
    print("  architecture.png")


if __name__ == "__main__":
    print("diagrams ->", CHARTS)
    data_flow()
    architecture()

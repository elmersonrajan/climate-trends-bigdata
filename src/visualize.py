"""Stage 5: turn the aggregated tables in output/tables into charts in output/charts.

Reads only the small CSVs written by the earlier stages, so it runs in seconds
and needs no Spark:
    python src/visualize.py
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm

from common import BASELINE, CHARTS, TABLES

# Reference palette (dataviz skill, light mode).
BLUE, ORANGE, RED = "#2a78d6", "#eb6834", "#e34948"
INK, INK_2, INK_3 = "#0b0b0b", "#52514e", "#8a8984"
GRID, SURFACE, MID = "#e6e5e1", "#fcfcfb", "#f0efec"
DIVERGING = LinearSegmentedColormap.from_list(
    "bluered", ["#104281", "#3987e5", "#9ec5f4", MID, "#f4a3a2", "#e34948", "#8f1f1f"])

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "font.family": "DejaVu Sans", "font.size": 10.5,
    "axes.edgecolor": GRID, "axes.labelcolor": INK_2, "axes.titlecolor": INK,
    "axes.titlesize": 14, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 0.8,
    "xtick.color": INK_2, "ytick.color": INK_2,
    "xtick.major.size": 0, "ytick.major.size": 0,
    "legend.frameon": False, "legend.fontsize": 9.5,
})


def load(name):
    return pd.read_csv(TABLES / f"{name}.csv")


def subtitle(ax, text):
    ax.text(0, 1.02, text, transform=ax.transAxes, color=INK_2, fontsize=10, va="bottom")


def save(fig, name):
    path = CHARTS / f"{name}.png"
    fig.savefig(path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print(f"  saved {path.name}")


def chart_global_curve(g):
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.fill_between(g.year, g.avg_temp - g.avg_uncertainty, g.avg_temp + g.avg_uncertainty,
                    color=BLUE, alpha=0.15, linewidth=0, label="95% uncertainty")
    ax.plot(g.year, g.avg_temp, color=BLUE, lw=1, alpha=0.55, label="Annual mean")
    ax.plot(g.year, g.rolling_10yr, color=ORANGE, lw=2.2, label="10-year rolling mean")
    ax.set_title(f"Global land temperature, {g.year.min()}–{g.year.max()}", pad=26)
    subtitle(ax, "Annual mean of monthly land temperature (°C), Berkeley Earth")
    ax.set_ylabel("°C")
    ax.set_xlim(g.year.min(), g.year.max())
    ax.legend(loc="upper left")
    last = g.iloc[-1]
    ax.annotate(f"{last.rolling_10yr:.2f} °C", (last.year, last.rolling_10yr),
                xytext=(6, 0), textcoords="offset points", color=INK, va="center", fontsize=9.5)
    save(fig, "01_global_warming_curve")


def chart_country_comparison(c):
    top = c.nlargest(15, "slope_per_century").iloc[::-1]
    fig, ax = plt.subplots(figsize=(9, 6.5))
    ax.barh(top.Country, top.slope_per_century, color=RED, height=0.62)
    for y, v in enumerate(top.slope_per_century):
        ax.text(v + 0.03, y, f"+{v:.2f}", va="center", fontsize=9, color=INK)
    median = c.slope_per_century.median()
    ax.axvline(median, color=INK_3, lw=1, ls="--")
    ax.text(median, len(top) - 0.3, f" median of all {len(c)} countries: +{median:.2f}",
            color=INK_2, fontsize=9, va="bottom")
    ax.set_title("Fastest-warming countries, 1900–2012", pad=26)
    subtitle(ax, "Linear trend of annual mean temperature, °C per century")
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("°C per century")
    save(fig, "02_country_comparison")


def chart_seasonal_heatmap(grid):
    pivot = grid.pivot(index="month", columns="decade", values="anomaly")
    fig, ax = plt.subplots(figsize=(12, 4.8))
    lim = np.nanmax(np.abs(pivot.values))
    im = ax.imshow(pivot.values, aspect="auto", cmap=DIVERGING,
                   norm=TwoSlopeNorm(0, -lim, lim))
    ax.set_yticks(range(12), ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
                              "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    ax.set_xticks(range(len(pivot.columns)), [f"{d}s" for d in pivot.columns], rotation=45)
    ax.grid(False)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, pad=0.01, fraction=0.03)
    cb.set_label("°C vs 1951–1980", color=INK_2)
    cb.outline.set_visible(False)
    ax.set_title("Seasonal heatmap: monthly anomaly by decade", pad=26)
    subtitle(ax, f"Global land temperature minus the {BASELINE[0]}–{BASELINE[1]} mean for the same month")
    save(fig, "03_seasonal_heatmap")


def chart_anomaly(g):
    g = g[g.year >= 1850]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    colors = np.where(g.anomaly >= 0, RED, BLUE)
    ax.bar(g.year, g.anomaly, color=colors, width=0.8)
    ax.axhline(0, color=INK_2, lw=0.8)
    ax.set_title("Annual temperature anomaly, 1850–2015", pad=26)
    subtitle(ax, f"Global land annual mean minus the {BASELINE[0]}–{BASELINE[1]} baseline, °C  ·  "
                 "red = warmer than baseline, blue = cooler")
    ax.set_ylabel("°C")
    ax.grid(axis="x", visible=False)
    ax.set_xlim(1849, g.year.max() + 1)
    save(fig, "04_anomaly_chart")


def chart_city_ranking(hot, trends):
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13, 6.5))
    h = hot.head(12).iloc[::-1]
    a1.barh(h.City + ", " + h.Country, h.mean_temp_1983_2012, color=ORANGE, height=0.62)
    for y, v in enumerate(h.mean_temp_1983_2012):
        a1.text(v + 0.2, y, f"{v:.1f}", va="center", fontsize=9)
    a1.set_title("Hottest cities (mean 1983–2012, °C)", fontsize=12.5)
    a1.set_xlim(0, h.mean_temp_1983_2012.max() * 1.12)

    w = trends.nlargest(12, "slope_per_century").iloc[::-1]
    a2.barh(w.City + ", " + w.Country, w.slope_per_century, color=RED, height=0.62)
    for y, v in enumerate(w.slope_per_century):
        a2.text(v + 0.03, y, f"+{v:.2f}", va="center", fontsize=9)
    a2.set_title("Fastest-warming cities (°C per century, 1900–2012)", fontsize=12.5)
    a2.set_xlim(0, w.slope_per_century.max() * 1.15)
    for a in (a1, a2):
        a.grid(axis="y", visible=False)
    fig.suptitle("City ranking", x=0.01, ha="left", fontsize=15, fontweight="bold", color=INK)
    fig.tight_layout()
    save(fig, "05_city_ranking")


def chart_uncertainty(g):
    fig, ax = plt.subplots(figsize=(11, 4.5))
    ax.plot(g.year, g.avg_uncertainty, color=BLUE, lw=2)
    ax.fill_between(g.year, 0, g.avg_uncertainty, color=BLUE, alpha=0.12, linewidth=0)
    for yr in (1800, 1850, 1950, 2010):
        row = g.iloc[(g.year - yr).abs().argmin()]
        ax.annotate(f"{int(row.year)}: ±{row.avg_uncertainty:.2f} °C",
                    (row.year, row.avg_uncertainty), xytext=(4, 8),
                    textcoords="offset points", fontsize=9, color=INK)
        ax.plot(row.year, row.avg_uncertainty, "o", ms=6, color=BLUE, mec=SURFACE, mew=2)
    ax.set_title("Measurement uncertainty over time", pad=26)
    subtitle(ax, "Average 95% confidence interval of the global land monthly mean (°C)")
    ax.set_ylabel("± °C")
    ax.set_ylim(0, g.avg_uncertainty.max() * 1.15)
    ax.set_xlim(g.year.min(), g.year.max())
    save(fig, "06_uncertainty_band")


def chart_latitude(bands):
    bands = bands[bands.cities >= 5]
    labels = [f"{b}° to {b + 15}°" for b in bands.band]
    fig, ax = plt.subplots(figsize=(8.5, 5))
    ax.barh(labels, bands.mean_slope, color=BLUE, height=0.62)
    for y, (v, n) in enumerate(zip(bands.mean_slope, bands.cities)):
        ax.text(v + 0.02, y, f"+{v:.2f}  ({n} cities)", va="center", fontsize=9)
    ax.set_title("Warming by latitude band, 1900–2012", pad=26)
    subtitle(ax, "Mean city trend, °C per century (negative latitude = southern hemisphere)")
    ax.set_xlim(0, bands.mean_slope.max() * 1.35)
    ax.grid(axis="y", visible=False)
    save(fig, "07_latitude_bands")


def chart_records(rec):
    # Decades with no records are absent from the query result; show them as 0.
    rec = (rec.set_index("decade").reindex(range(1850, 2020, 10), fill_value=0)
              .rename_axis("decade").reset_index())
    labels = [f"{d}s" if d < 2010 else "2010–13" for d in rec.decade]
    fig, ax = plt.subplots(figsize=(10, 4.5))
    ax.bar(labels, rec.countries_with_record, color=RED, width=0.62)
    for x, v in enumerate(rec.countries_with_record):
        ax.text(x, v + 0.8, str(v), ha="center", fontsize=9)
    ax.set_title("When did each country record its hottest month?", pad=26)
    subtitle(ax, "Number of countries whose all-time hottest month (since 1850) falls in each decade "
                 "· last bar covers only 4 years")
    ax.grid(axis="x", visible=False)
    plt.setp(ax.get_xticklabels(), rotation=45)
    save(fig, "08_record_months_by_decade")


def chart_benchmark(b):
    fig, ax = plt.subplots(figsize=(8.5, 4))
    colors = [INK_3 if "pandas" in e else BLUE for e in b.engine]
    ax.barh(b.engine, b.seconds, color=colors, height=0.55)
    for y, v in enumerate(b.seconds):
        ax.text(v + b.seconds.max() * 0.01, y, f"{v:.1f} s", va="center", fontsize=9.5)
    ax.invert_yaxis()
    ax.set_title("Processing time: same aggregation, different engines", pad=26)
    subtitle(ax, "Load + clean + per-city yearly averages on the 8.6M-row city file")
    ax.set_xlim(0, b.seconds.max() * 1.18)
    ax.grid(axis="y", visible=False)
    fig.text(0.01, -0.04, "* MapReduce job computes the global yearly mean (267 output keys) rather than "
             "per-city means, so it is shown for reference, not as a like-for-like comparison.",
             fontsize=8.5, color=INK_2)
    save(fig, "09_benchmark")


def main():
    g = load("global_annual")
    chart_global_curve(g)
    chart_country_comparison(load("country_trends"))
    chart_seasonal_heatmap(load("global_month_decade_anomaly"))
    chart_anomaly(g)
    chart_city_ranking(load("hive_hottest_cities_recent"), load("city_trends"))
    chart_uncertainty(g)
    chart_latitude(load("latitude_band_trends"))
    chart_records(load("hive_records_per_decade"))
    if (TABLES / "benchmark.csv").exists():
        chart_benchmark(load("benchmark"))


if __name__ == "__main__":
    main()

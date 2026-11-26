"""Stage 5 for Tamil Nadu: turn the result tables into charts.

    python src/visualize_tn.py   ->  output/charts/*.png

Reads only the small aggregate tables, so it runs in a couple of seconds with
no Spark session. The palette matches the web dashboard, so a chart pasted into
the report and the same chart on the site look like one piece of work.
"""
import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from common import CHARTS, TABLES

WARM, COOL, RAIN, INK, INK2, LINE = "#c2452d", "#2563a8", "#0f766e", "#121619", "#5a646d", "#dde3e8"
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
SEASON_ORDER = ["Winter", "Summer", "Southwest monsoon", "Northeast monsoon"]

plt.rcParams.update({
    "figure.dpi": 150, "savefig.dpi": 150, "savefig.bbox": "tight",
    "font.family": "DejaVu Sans", "font.size": 9.5,
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.labelsize": 9.5,
    "axes.edgecolor": LINE, "axes.labelcolor": INK2, "axes.titlecolor": INK,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": LINE, "grid.linewidth": 0.7,
    "axes.axisbelow": True,                      # gridlines behind the bars
    "xtick.color": INK2, "ytick.color": INK2,
    "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
    "legend.frameon": False, "legend.fontsize": 8.5,
    "figure.facecolor": "white", "axes.facecolor": "white",
})


def load(name):
    return pd.read_csv(TABLES / f"{name}.csv")


def save(fig, name):
    path = CHARTS / name
    fig.savefig(path)
    plt.close(fig)
    print(f"  {name}")


def ols(x, y):
    """Slope per century and R-squared, the same formula the Spark stage uses."""
    x, y, n = np.asarray(x, float), np.asarray(y, float), len(x)
    num = n * (x * y).sum() - x.sum() * y.sum()
    vx = n * (x * x).sum() - x.sum() ** 2
    vy = n * (y * y).sum() - y.sum() ** 2
    return num / vx, num * num / (vx * vy)


def warming_curve():
    s = load("tn_state_annual")
    recent = s[s.year >= 1950]
    slope, r2 = ols(recent.year, recent.avg_temp)

    fig, ax = plt.subplots(figsize=(8.2, 4.0))
    ax.plot(s.year, s.avg_temp, color=INK2, lw=0.9, alpha=0.75,
            label="Yearly mean")
    ax.plot(s.year, s.rolling_10yr, color=WARM, lw=2.4, label="10-year mean")
    fit = np.poly1d(np.polyfit(recent.year, recent.avg_temp, 1))
    ax.plot(recent.year, fit(recent.year), color=COOL, lw=1.6, ls="--",
            label=f"Trend 1950-2025: {slope * 100:+.2f} °C/century")
    ax.set(xlabel="Year", ylabel="Mean temperature (°C)",
           title="Tamil Nadu is getting warmer")
    ax.legend(loc="upper left", frameon=True, facecolor="white",
              edgecolor="white", framealpha=0.85)
    ax.text(0.99, 0.03, f"38 districts · 1940–2025 · R² {r2:.2f}",
            transform=ax.transAxes, ha="right", color=INK2, fontsize=8)
    save(fig, "01_tn_warming_curve.png")


def district_warming():
    d = load("tn_district_trends").sort_values("slope_per_century")
    colors = [WARM if v > 0 else COOL for v in d.slope_per_century]

    fig, ax = plt.subplots(figsize=(7.6, 7.4))
    ax.barh(d.district, d.slope_per_century, color=colors, height=0.72)
    ax.axvline(0, color=INK2, lw=0.9)
    ax.set(xlabel="Warming (°C per century, 1950–2025)", ylabel="",
           title="Every district, ranked by how fast it is warming")
    for y, v in zip(range(len(d)), d.slope_per_century):
        ax.text(v + (0.04 if v >= 0 else -0.04), y, f"{v:+.2f}",
                va="center", ha="left" if v >= 0 else "right",
                fontsize=7.5, color=INK2)
    ax.margins(x=0.12)
    ax.grid(axis="y", visible=False)
    save(fig, "02_district_warming.png")


def seasonal_heatmap():
    g = load("tn_month_decade_anomaly")
    piv = g.pivot(index="month", columns="decade", values="anomaly").sort_index()
    cmap = LinearSegmentedColormap.from_list("tn", [COOL, "#f3f5f7", WARM])
    lim = float(np.nanmax(np.abs(piv.values)))

    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    im = ax.imshow(piv.values, cmap=cmap, vmin=-lim, vmax=lim, aspect="auto")
    ax.set_xticks(range(len(piv.columns)), [f"{c}s" for c in piv.columns])
    ax.set_yticks(range(12), MONTHS)
    ax.set(title="Which months warmed, decade by decade",
           xlabel="Decade", ylabel="")
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.values[i, j]
            if not np.isnan(v):
                ax.text(j, i, f"{v:+.1f}", ha="center", va="center", fontsize=7,
                        color="white" if abs(v) > lim * 0.6 else INK)
    ax.grid(visible=False)
    fig.colorbar(im, ax=ax, label="°C vs the 1961–1990 normal", shrink=0.85)
    save(fig, "03_seasonal_heatmap.png")


def monsoon_split():
    s = load("tn_seasonal_rainfall")
    mean = s.groupby("season").mean_seasonal_rain_mm.mean().reindex(SEASON_ORDER)
    share = 100 * mean / mean.sum()
    colors = [COOL, WARM, "#7c9fc0", RAIN]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.0, 3.8),
                                   gridspec_kw={"width_ratios": [1.2, 1],
                                                "wspace": 0.42})
    ax1.bar(range(4), mean.values, color=colors, width=0.62)
    ax1.set_xticks(range(4), ["Winter\nDec–Feb", "Summer\nMar–May",
                              "Southwest\nJun–Aug", "Northeast\nSep–Nov"])
    ax1.set(ylabel="Rainfall (mm)", title="Rain by season, district average")
    for i, (v, p) in enumerate(zip(mean.values, share.values)):
        ax1.text(i, v + 8, f"{v:.0f} mm\n{p:.0f}%", ha="center", fontsize=8.5,
                 color=INK)
    ax1.margins(y=0.18)
    ax1.grid(axis="x", visible=False)

    top = load("tn_rainfall_trends").sort_values("mean_annual_rain_mm",
                                                 ascending=False).head(8)
    ax2.barh(top.district[::-1], top.mean_annual_rain_mm[::-1], color=RAIN,
             height=0.7)
    ax2.set(xlabel="Annual rainfall (mm)", title="Wettest districts")
    ax2.grid(axis="y", visible=False)
    fig.suptitle("Tamil Nadu is watered by the northeast monsoon, not the southwest",
                 fontsize=12, fontweight="bold", color=INK, y=1.04)
    save(fig, "04_monsoon_split.png")


def extreme_heat():
    h = load("tn_extreme_heat_by_year")
    fig, ax = plt.subplots(figsize=(8.2, 3.9))
    ax.bar(h.year, h.avg_hot_hours, color=WARM, width=0.78,
           label="Hours at or above 40 °C (district average)")
    roll = h.avg_hot_hours.rolling(10, min_periods=1).mean()
    ax.plot(h.year, roll, color=INK, lw=2.0, label="10-year mean")
    ax.set(xlabel="Year", ylabel="Hours per year",
           title="Hours of serious heat, every year since 1940")
    ax.legend(loc="upper left")
    ax.grid(axis="x", visible=False)
    save(fig, "05_extreme_heat.png")


def rainfall_trend():
    y = load("hive_tn_yearly_state")
    slope, r2 = ols(y.year, y.avg_annual_rain_mm)

    fig, ax = plt.subplots(figsize=(8.2, 3.9))
    ax.bar(y.year, y.avg_annual_rain_mm, color=RAIN, width=0.78, alpha=0.85,
           label="Annual rainfall (district average)")
    fit = np.poly1d(np.polyfit(y.year, y.avg_annual_rain_mm, 1))
    ax.plot(y.year, fit(y.year), color=WARM, lw=2.0, ls="--",
            label=f"Trend: {slope * 100:+.0f} mm/century (R² {r2:.2f})")
    ax.set(xlabel="Year", ylabel="Rainfall (mm)",
           title="Rainfall is rising, but year-to-year swings dominate")
    ax.legend(loc="upper left")
    ax.grid(axis="x", visible=False)
    save(fig, "06_rainfall_trend.png")


def records_by_decade():
    r = load("hive_tn_records_per_decade")
    full = pd.DataFrame({"decade": range(1940, 2030, 10)}).merge(r, how="left")
    full["districts_with_record"] = full.districts_with_record.fillna(0)
    colors = [WARM if d >= 2010 else COOL for d in full.decade]

    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    ax.bar([f"{d}s" for d in full.decade], full.districts_with_record,
           color=colors, width=0.64)
    for i, v in enumerate(full.districts_with_record):
        if v:
            ax.text(i, v + 0.4, f"{int(v)}", ha="center", fontsize=9, color=INK)
    ax.set(ylabel="Districts", xlabel="Decade",
           title="When each district recorded its hottest month ever")
    ax.text(0.99, 0.93, "26 of 38 districts: 2010 or later", transform=ax.transAxes,
            ha="right", color=WARM, fontsize=9, fontweight="bold")
    ax.margins(y=0.16)
    ax.grid(axis="x", visible=False)
    save(fig, "07_records_by_decade.png")


def sarima_forecast():
    f = load("tn_sarima_forecast")
    m = load("tn_sarima_metrics").set_index("series")
    t = f[f.series == "temp"].sort_values("month")
    hist = load("hive_tn_yearly_state")

    fig, ax = plt.subplots(figsize=(8.2, 3.9))
    x = pd.to_datetime(t.month + "-01")
    ax.fill_between(x, t.lower95, t.upper95, color=WARM, alpha=0.18,
                    label="95% interval")
    ax.plot(x, t.forecast, color=WARM, lw=2.2, label="SARIMA forecast")
    ax.set(xlabel="Month", ylabel="Mean temperature (°C)",
           title="Two years ahead: seasonal ARIMA on the statewide monthly series")
    ax.legend(loc="upper left")
    ax.text(0.99, 0.04,
            f"SARIMA{m.loc['temp', 'order']} · holdout RMSE "
            f"{m.loc['temp', 'holdout_rmse']:.2f} °C · {len(hist)} years of history",
            transform=ax.transAxes, ha="right", color=INK2, fontsize=8)
    save(fig, "08_sarima_forecast.png")


def benchmark():
    b = load("benchmark").sort_values("seconds", ascending=False)
    fastest = b.seconds.min()
    colors = [RAIN if s == fastest else (COOL if "Spark" in e else INK2)
              for e, s in zip(b.engine, b.seconds)]

    fig, ax = plt.subplots(figsize=(8.0, 3.4))
    ax.barh(b.engine, b.seconds, color=colors, height=0.6)
    for i, v in enumerate(b.seconds):
        ax.text(v + 6, i, f"{v:.0f} s", va="center", fontsize=9, color=INK)
    ax.set(xlabel="Seconds (lower is better)",
           title="Same job, four engines: 28.6 million rows to 39,216 monthly rows")
    ax.margins(x=0.14)
    ax.grid(axis="y", visible=False)
    save(fig, "09_benchmark.png")


def main():
    print("charts ->", CHARTS)
    warming_curve()
    district_warming()
    seasonal_heatmap()
    monsoon_split()
    extreme_heat()
    rainfall_trend()
    records_by_decade()
    sarima_forecast()
    benchmark()


if __name__ == "__main__":
    main()

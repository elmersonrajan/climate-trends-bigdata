"""Render samples of the actual data files as figures for Chapter 6.

The report has to show what the data looks like at each stage: the raw hourly
archive as it arrives from the API, the monthly table the MapReduce job
produces, and one of the result tables the analysis writes. These are drawn
from the real files, so they cannot drift away from what the pipeline made.

    python docs/dataset_figures.py   ->  output/charts/ds_*.png
"""
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
TABLES = ROOT / "output" / "tables"
CHARTS = ROOT / "output" / "charts"

INK = "#13212f"
RULE = "#d4dce6"
HEADBG = "#eaf0f7"
MONO = "DejaVu Sans Mono"


def read_rows(path, limit, skip=0):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        lines = [line.rstrip("\n") for line in fh]
    lines = lines[skip:]
    return [next(csv.reader([line])) for line in lines[:limit] if line.strip()]


def draw(rows, out, title, col_width=None, font=8.0):
    header, body = rows[0], rows[1:]
    ncol = len(header)
    widths = col_width or [1.0 / ncol] * ncol
    fig_h = 0.30 * (len(body) + 1) + 0.55
    fig, ax = plt.subplots(figsize=(9.2, fig_h))
    ax.axis("off")
    table = ax.table(cellText=body, colLabels=header, colWidths=widths,
                     cellLoc="left", loc="upper center")
    table.auto_set_font_size(False)
    table.set_fontsize(font)
    table.scale(1, 1.45)
    for (r, _), cell in table.get_celld().items():
        cell.set_edgecolor(RULE)
        cell.set_linewidth(0.6)
        cell.get_text().set_color(INK)
        cell.get_text().set_fontfamily(MONO)
        if r == 0:
            cell.set_facecolor(HEADBG)
            cell.get_text().set_fontweight("bold")
        elif r % 2 == 0:
            cell.set_facecolor("#fafcfe")
    ax.set_title(title, fontsize=9.5, color=INK, loc="left", pad=10)
    fig.tight_layout()
    fig.savefig(out, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"wrote {out.name}")


def main():
    CHARTS.mkdir(parents=True, exist_ok=True)

    # 1. The raw archive, including the metadata block the cleaner removes.
    raw = ROOT / "data_tn" / "raw" / "Chennai.csv"
    with open(raw, "r", encoding="utf-8") as fh:
        head = [fh.readline().rstrip("\n") for _ in range(4)]
    body = read_rows(raw, 7, skip=3)
    rows = [body[0]] + body[1:]
    draw(rows, CHARTS / "ds_raw.png",
         "data_tn/raw/Chennai.csv  -  hourly ERA5 archive, 753,888 rows per district",
         col_width=[0.20, 0.20, 0.22, 0.19, 0.19], font=8.0)
    print("   metadata lines removed by the cleaner:", head[0][:60])

    # 2. The monthly table produced by the MapReduce job.
    draw(read_rows(TABLES / "mr_tn_district_monthly.csv", 10),
         CHARTS / "ds_monthly.png",
         "output/tables/mr_tn_district_monthly.csv  -  39,216 district-month rows",
         col_width=[0.14, 0.08, 0.08, 0.12, 0.12, 0.12, 0.17, 0.10], font=8.0)

    # 3. One result table: the per-district warming trends.
    draw(read_rows(TABLES / "tn_district_trends.csv", 10),
         CHARTS / "ds_trends.png",
         "output/tables/tn_district_trends.csv  -  least-squares trend per district",
         font=8.0)


if __name__ == "__main__":
    main()

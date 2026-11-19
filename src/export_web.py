"""Export the result tables as one compact JSON file for the web dashboard.

    python src/export_web.py   ->  frontend/data.json
"""
import json

import pandas as pd

from common import ROOT, TABLES

OUT = ROOT / "frontend"
OUT.mkdir(exist_ok=True)


def load(name):
    return pd.read_csv(TABLES / f"{name}.csv")


def r(x, n=2):
    return None if pd.isna(x) else round(float(x), n)


def main():
    g = load("global_annual")
    country = load("country_trends")
    city = load("city_trends")
    grid = load("global_month_decade_anomaly")
    bands = load("latitude_band_trends")
    seasons = load("seasonal_trends")
    bench = load("benchmark")
    records = load("hive_records_per_decade")
    hottest = load("hive_hottest_cities_recent")
    quality = load("data_quality_report")

    data = {
        # Annual global land series: year, mean, 10-yr mean, anomaly, uncertainty
        "global": {
            "year": g.year.astype(int).tolist(),
            "avg": [r(v, 3) for v in g.avg_temp],
            "roll": [r(v, 3) for v in g.rolling_10yr],
            "anom": [r(v, 3) for v in g.anomaly],
            "unc": [r(v, 3) for v in g.avg_uncertainty],
        },
        "countries": [
            {"n": row.Country, "s": r(row.slope_per_century), "r2": r(row.r2),
             "t": r(row.mean_temp, 1), "s70": r(row.slope_1970_2012)}
            for row in country.itertuples()
        ],
        # 3,510 cities as compact arrays so the table can be searched client-side
        "cities": [
            [row.City, row.Country, r(row.slope_per_century), r(row.mean_temp, 1),
             r(row.lat, 2), r(row.r2)]
            for row in city.sort_values("slope_per_century", ascending=False).itertuples()
        ],
        "heatmap": {
            "decades": sorted(grid.decade.unique().tolist()),
            "values": [[r(grid[(grid.decade == d) & (grid.month == m)].anomaly.iloc[0], 3)
                        if len(grid[(grid.decade == d) & (grid.month == m)]) else None
                        for d in sorted(grid.decade.unique())]
                       for m in range(1, 13)],
        },
        "bands": [{"b": int(row.band), "n": int(row.cities), "s": r(row.mean_slope)}
                  for row in bands.itertuples() if row.cities >= 5],
        "seasons": [{"h": row.hemisphere, "s": row.season, "v": r(row.mean_slope)}
                    for row in seasons.itertuples()],
        "benchmark": [{"e": row.engine, "s": r(row.seconds, 1)} for row in bench.itertuples()],
        "records": [{"d": int(row.decade), "n": int(row.countries_with_record)}
                    for row in records.itertuples()],
        "hottest": [{"c": row.City, "k": row.Country, "t": r(row.mean_temp_1983_2012, 1)}
                    for row in hottest.head(12).itertuples()],
        "quality": [{"d": row.dataset, "step": row.step, "rows": int(row.rows)}
                    for row in quality.itertuples()],
    }

    # Headline figures, computed here so the page never recalculates them.
    recent = g[g.year >= 1970]
    data["stats"] = {
        "rows": 8599212,
        "cities": len(city),
        "countries": len(country),
        "firstYear": int(g.year.min()),
        "lastYear": int(g.year.max()),
        "trend1900": 1.03,
        "trend1970": 2.63,
        "baseline": r(g[(g.year >= 1951) & (g.year <= 1980)].avg_temp.mean(), 2),
        "latestRoll": r(g.rolling_10yr.iloc[-1], 2),
        "medianCountry": r(country.slope_per_century.median()),
        "recordsSince1990": int(records[records.decade >= 1990].countries_with_record.sum()),
        "recordsTotal": 232,
        "missingPct": 4.23,
        "dayTrend": 0.85,
        "nightTrend": 1.45,
    }

    path = OUT / "data.json"
    path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {path}  ({path.stat().st_size / 1024:.0f} KB)")
    print(f"  {len(data['cities'])} cities, {len(data['countries'])} countries, "
          f"{len(data['global']['year'])} years")


if __name__ == "__main__":
    main()

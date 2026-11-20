"""Export the Tamil Nadu result tables as one JSON file for the web dashboard.

    python src/export_web_tn.py   ->  frontend/data.json
"""
import json

import pandas as pd

from common import ROOT, TABLES

OUT = ROOT / "frontend"
OUT.mkdir(exist_ok=True)

SEASON_ORDER = ["Winter", "Summer", "Southwest monsoon", "Northeast monsoon"]


def load(name):
    return pd.read_csv(TABLES / f"{name}.csv")


def r(x, n=2):
    return None if pd.isna(x) else round(float(x), n)


def main():
    state = load("tn_state_annual")
    dist = load("tn_district_trends")
    rain = load("tn_rainfall_trends")
    seas = load("tn_seasonal_rainfall")
    grid = load("tn_month_decade_anomaly")
    heat = load("tn_extreme_heat_by_year")
    monthly = load("tn_monthly")
    summary = load("tn_dataset_summary")
    quality = load("tn_data_quality_report")

    coords = (monthly.groupby("district")[["lat", "lon"]].first().reset_index())
    rain_by_dist = rain.set_index("district")

    # One row per district: warming, rainfall trend, mean temp, coordinates.
    districts = []
    for row in dist.itertuples():
        rr = rain_by_dist.loc[row.district] if row.district in rain_by_dist.index else None
        c = coords[coords.district == row.district]
        districts.append({
            "n": row.district,
            "s": r(row.slope_per_century),
            "r2": r(row.r2),
            "t": r(row.mean_value, 1),
            "rain": r(rr.mean_annual_rain_mm, 0) if rr is not None else None,
            "rs": r(rr.slope_per_century, 1) if rr is not None else None,
            "lat": r(c.lat.iloc[0], 2) if len(c) else None,
            "lon": r(c.lon.iloc[0], 2) if len(c) else None,
        })

    # Seasonal rainfall averaged across districts, in calendar order.
    season_state = (seas.groupby("season").mean_seasonal_rain_mm.mean()
                    .reindex(SEASON_ORDER).dropna())

    decades = sorted(grid.decade.unique().tolist())
    heat_grid = []
    for m in range(1, 13):
        row = []
        for d in decades:
            hit = grid[(grid.decade == d) & (grid.month == m)]
            row.append(r(hit.anomaly.iloc[0], 3) if len(hit) else None)
        heat_grid.append(row)

    s = summary.iloc[0]
    recent = state[state.year >= 1990]
    early = state[state.year <= 1975]

    data = {
        "state": {
            "year": state.year.astype(int).tolist(),
            "avg": [r(v, 3) for v in state.avg_temp],
            "roll": [r(v, 3) for v in state.rolling_10yr],
            "anom": [r(v, 3) for v in state.anomaly],
        },
        "districts": districts,
        "seasonRain": [{"s": k, "v": r(v, 0)} for k, v in season_state.items()],
        "heatmap": {"decades": decades, "values": heat_grid},
        "heat": {
            "year": heat.year.astype(int).tolist(),
            "hours": [r(v, 1) for v in heat.avg_hot_hours],
            "max": [r(v, 1) for v in heat.state_max],
        },
        "benchmark": [{"e": row.engine, "s": r(row.seconds, 1)}
                      for row in load("benchmark").itertuples()]
        if (TABLES / "benchmark.csv").exists() else [],
        "quality": [{"step": row.step, "rows": int(row.rows)} for row in quality.itertuples()],
    }

    warm = sorted(districts, key=lambda d: -(d["s"] or 0))
    hot = sorted(districts, key=lambda d: -(d["t"] or 0))
    wet = [d for d in districts if d["rain"]]
    data["stats"] = {
        "districts": int(s.districts),
        "hourlyRows": int(s.hourly_rows),
        "monthlyRows": len(monthly),
        "firstYear": int(s.first_year),
        "lastYear": int(s.last_year),
        "meanTemp": r(s.mean_temp, 1),
        "fastest": warm[0]["n"] if warm else None,
        "fastestVal": warm[0]["s"] if warm else None,
        "hottest": hot[0]["n"] if hot else None,
        "hottestVal": hot[0]["t"] if hot else None,
        "coolest": hot[-1]["n"] if hot else None,
        "coolestVal": hot[-1]["t"] if hot else None,
        "wettest": max(wet, key=lambda d: d["rain"])["n"] if wet else None,
        "wettestVal": max(wet, key=lambda d: d["rain"])["rain"] if wet else None,
        "medianSlope": r(pd.Series([d["s"] for d in districts]).median()),
        "recentMean": r(recent.avg_temp.mean(), 2) if len(recent) else None,
        "earlyMean": r(early.avg_temp.mean(), 2) if len(early) else None,
    }
    if data["stats"]["recentMean"] and data["stats"]["earlyMean"]:
        data["stats"]["warmedBy"] = r(data["stats"]["recentMean"] - data["stats"]["earlyMean"])

    path = OUT / "data.json"
    path.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    print(f"wrote {path}  ({path.stat().st_size / 1024:.0f} KB)")
    print(f"  {len(districts)} districts, {len(data['state']['year'])} years, "
          f"{data['stats']['hourlyRows']:,} hourly rows behind it")


if __name__ == "__main__":
    main()

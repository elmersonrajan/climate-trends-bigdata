"""Seasonal ARIMA forecast of Tamil Nadu's monthly temperature and rainfall.

Follows the approach Radhika, Gouda and Sathish Kumar used in IJACSA 13(7),
2022, who fitted a seasonal ARIMA to monthly climate data and projected forward.
Here it runs on the statewide monthly series derived from 28.6 million hourly
readings, and projects 24 months ahead with 95 percent intervals.

A seasonal ARIMA is the right family for this series because the annual cycle
dominates it: the model takes a seasonal difference at lag 12, so it predicts
each month against the same month rather than against last month.

    python src/forecast_tn.py
"""
import warnings

import numpy as np
import pandas as pd

from common import TABLES, save_table

HORIZON = 24
SEASON = 12
# (p,d,q)(P,D,Q,12) orders to try; the first is the order the paper reported.
CANDIDATES = [
    ((2, 0, 2), (0, 1, 1, SEASON)),
    ((1, 0, 1), (0, 1, 1, SEASON)),
    ((1, 1, 1), (1, 1, 1, SEASON)),
    ((0, 1, 1), (0, 1, 1, SEASON)),
]


def statewide_monthly():
    """One row per month: the mean across districts, in calendar order."""
    m = pd.read_csv(TABLES / "tn_monthly.csv")
    g = (m.groupby(["year", "month"])
           .agg(temp=("avg_temp", "mean"), rain=("total_rain_mm", "mean"))
           .reset_index())
    g["ts"] = pd.to_datetime(dict(year=g.year, month=g.month, day=1))
    g = g.sort_values("ts").set_index("ts")
    # A trailing partial month would drag the last point down.
    counts = m.groupby(["year", "month"]).district.nunique()
    full = counts[counts == counts.max()].index
    g = g[[(y, mo) in set(full) for y, mo in zip(g.year, g.month)]]
    return g.asfreq("MS")


def fit_best(series, label):
    """Pick the candidate order with the lowest AIC, holding out nothing -
    selection is by information criterion, not by peeking at the future."""
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    best = None
    for order, seasonal in CANDIDATES:
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                res = SARIMAX(series, order=order, seasonal_order=seasonal,
                              enforce_stationarity=False,
                              enforce_invertibility=False).fit(disp=False)
            if best is None or res.aic < best[0]:
                best = (res.aic, order, seasonal, res)
        except Exception as exc:
            print(f"    {label} {order}{seasonal}: {type(exc).__name__}")
    if best is None:
        raise SystemExit(f"no SARIMA order converged for {label}")
    print(f"  {label}: SARIMA{best[1]}{best[2]}  AIC {best[0]:.1f}")
    return best[3], best[1], best[2]


def backtest(series, order, seasonal, label):
    """Refit without the last 24 months and score the prediction against them."""
    from statsmodels.tsa.statespace.sarimax import SARIMAX

    train, test = series[:-HORIZON], series[-HORIZON:]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        res = SARIMAX(train, order=order, seasonal_order=seasonal,
                      enforce_stationarity=False, enforce_invertibility=False).fit(disp=False)
    pred = res.get_forecast(steps=HORIZON).predicted_mean
    err = np.asarray(test) - np.asarray(pred)
    rmse = float(np.sqrt(np.mean(err ** 2)))
    mae = float(np.mean(np.abs(err)))
    print(f"  {label} holdout ({HORIZON} months): RMSE {rmse:.2f}, MAE {mae:.2f}")
    return rmse, mae


def main():
    g = statewide_monthly()
    print(f"statewide monthly series: {len(g)} months, "
          f"{g.index[0].date()} to {g.index[-1].date()}")

    rows, metrics = [], []
    for col, label, unit in [("temp", "temperature", "C"), ("rain", "rainfall", "mm")]:
        s = g[col].dropna()
        res, order, seasonal = fit_best(s, label)
        rmse, mae = backtest(s, order, seasonal, label)
        fc = res.get_forecast(steps=HORIZON)
        mean = fc.predicted_mean
        ci = fc.conf_int(alpha=0.05)
        for ts, mu, lo, hi in zip(mean.index, mean, ci.iloc[:, 0], ci.iloc[:, 1]):
            rows.append({"series": col, "month": ts.strftime("%Y-%m"),
                         "forecast": round(float(mu), 2),
                         "lower95": round(float(lo), 2),
                         "upper95": round(float(hi), 2)})
        metrics.append({"series": col, "unit": unit,
                        "order": f"{order}{seasonal}",
                        "aic": round(float(res.aic), 1),
                        "holdout_rmse": round(rmse, 3),
                        "holdout_mae": round(mae, 3),
                        "months_used": len(s)})

    save_table(pd.DataFrame(rows), "tn_sarima_forecast")
    save_table(pd.DataFrame(metrics), "tn_sarima_metrics")
    print("\nnext 6 months:")
    print(pd.DataFrame(rows).groupby("series").head(6).to_string(index=False))


if __name__ == "__main__":
    main()

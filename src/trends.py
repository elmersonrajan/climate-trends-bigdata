"""Stage 4: Spark analytics — warming trends, anomalies, extremes, regional comparison.

    python src/trends.py
"""
from pyspark.sql import Window
from pyspark.sql import functions as F

from clean import clean_city, clean_country, complete_years, load_global
from common import BASELINE, TREND_END, TREND_START, get_spark, save_table

# A country / city needs at least this many complete years inside the trend
# window, otherwise its slope rests on too few points to compare.
MIN_TREND_YEARS = 90


def ols_trend(annual, keys, start=TREND_START, end=TREND_END, min_years=MIN_TREND_YEARS):
    """Least-squares slope of annual mean vs year, per group, computed with
    distributed aggregates:  slope = (nΣxy − ΣxΣy) / (nΣx² − (Σx)²).
    Returned in °C per century, with R² and the number of years used."""
    x, y = F.col("year").cast("double"), F.col("avg_temp")
    agg = (annual.filter(F.col("year").between(start, end))
                 .groupBy(*keys)
                 .agg(F.count("*").alias("n"),
                      F.sum(x).alias("sx"), F.sum(y).alias("sy"),
                      F.sum(x * x).alias("sxx"), F.sum(y * y).alias("syy"),
                      F.sum(x * y).alias("sxy"),
                      F.avg(y).alias("mean_temp")))
    num = F.col("n") * F.col("sxy") - F.col("sx") * F.col("sy")
    varx = F.col("n") * F.col("sxx") - F.col("sx") ** 2
    vary = F.col("n") * F.col("syy") - F.col("sy") ** 2
    return (agg.filter(F.col("n") >= min_years)
               .withColumn("slope_per_century", F.round(num / varx * 100, 3))
               .withColumn("r2", F.round(num * num / (varx * vary), 3))
               .select(*keys, F.col("n").alias("years"),
                       F.round("mean_temp", 2).alias("mean_temp"),
                       "slope_per_century", "r2"))


def monthly_anomalies(df, keys):
    """temp minus the same calendar month's 1951–1980 mean for that entity."""
    base = (df.filter(F.col("year").between(*BASELINE))
              .groupBy(*keys, "month").agg(F.avg("temp").alias("baseline")))
    return (df.join(base, [*keys, "month"])
              .withColumn("anomaly", F.col("temp") - F.col("baseline")))


def global_analysis(spark):
    print("\n== Global land series (Berkeley Earth GlobalTemperatures.csv)")
    g = load_global(spark).cache()
    annual = complete_years(g.withColumn("k", F.lit(1)), ["k"]).drop("k")

    base_mean = annual.filter(F.col("year").between(*BASELINE)).agg(F.avg("avg_temp")).first()[0]
    w10 = Window.orderBy("year").rowsBetween(-9, 0)
    annual = (annual.withColumn("anomaly", F.col("avg_temp") - F.lit(base_mean))
                    .withColumn("rolling_10yr", F.avg("avg_temp").over(w10))
                    .orderBy("year"))
    pdf = save_table(annual, "global_annual")
    print(f"  baseline {BASELINE[0]}–{BASELINE[1]} mean: {base_mean:.3f} °C")

    for label, (s, e) in {"1850–2012": (1850, 2012), "1900–2012": (1900, 2012),
                          "1970–2012": (1970, 2012)}.items():
        t = ols_trend(annual.withColumn("k", F.lit(label)), ["k"], s, e, 1).first()
        print(f"  trend {label}: {t.slope_per_century:+.2f} °C/century (R² {t.r2})")

    # Month x decade anomaly grid for the seasonal heatmap.
    anom = monthly_anomalies(g.withColumn("k", F.lit(1)), ["k"])
    grid = (anom.filter(F.col("year").between(1850, 2012))
                .groupBy("decade", "month")
                .agg(F.round(F.avg("anomaly"), 3).alias("anomaly"))
                .orderBy("decade", "month"))
    save_table(grid, "global_month_decade_anomaly")

    # Did max (daytime) or min (night-time) temperatures warm faster?
    for col in ("temp_max", "temp_min"):
        a = (g.filter(F.col(col).isNotNull())
              .select("year", "month", F.col(col).alias("temp"), F.lit(0.0).alias("uncertainty")))
        yr = complete_years(a.withColumn("k", F.lit(col)), ["k"])
        t = ols_trend(yr, ["k"], 1900, 2012, 1).first()
        print(f"  {col} trend 1900–2012: {t.slope_per_century:+.2f} °C/century")
    return pdf


def country_analysis(spark):
    print("\n== Country trends")
    country = clean_country(spark).cache()
    annual = complete_years(country, ["Country"]).cache()
    trends = ols_trend(annual, ["Country"])

    # Has warming accelerated? Compare the recent slope to the long-run slope.
    recent = (ols_trend(annual, ["Country"], 1970, TREND_END, 40)
              .select("Country", F.col("slope_per_century").alias("slope_1970_2012")))
    trends = trends.join(recent, "Country", "left").orderBy(F.desc("slope_per_century"))
    pdf = save_table(trends, "country_trends")
    print(pdf.head(10).to_string(index=False))

    decadal = (annual.filter(F.col("year").between(1900, 2012))
                     .withColumn("decade", (F.floor(F.col("year") / 10) * 10).cast("int"))
                     .groupBy("Country", "decade").agg(F.round(F.avg("avg_temp"), 3).alias("avg_temp")))
    save_table(decadal, "country_decadal")
    return pdf


def city_analysis(spark):
    print("\n== City trends")
    city = clean_city(spark).cache()
    annual = complete_years(city, ["city_id", "City", "Country", "lat", "lon"]).cache()
    trends = ols_trend(annual, ["city_id", "City", "Country", "lat", "lon"])
    pdf = save_table(trends.orderBy(F.desc("slope_per_century")), "city_trends")
    print(f"  {len(pdf):,} cities with ≥{MIN_TREND_YEARS} complete years in {TREND_START}–{TREND_END}")
    print(pdf.head(10)[["City", "Country", "slope_per_century", "r2"]].to_string(index=False))

    # Warming by latitude band — polar amplification check.
    bands = (trends.withColumn("band", (F.floor(F.col("lat") / 15) * 15).cast("int"))
                   .groupBy("band")
                   .agg(F.count("*").alias("cities"),
                        F.round(F.avg("slope_per_century"), 3).alias("mean_slope"),
                        F.round(F.expr("percentile_approx(slope_per_century, 0.5)"), 3).alias("median_slope"))
                   .orderBy("band"))
    save_table(bands, "latitude_band_trends")

    # Seasonal trends: which (local) season is warming fastest?
    seasonal = (city.filter(F.col("year").between(TREND_START, TREND_END))
                    .groupBy("city_id", "hemisphere", "season", "year")
                    .agg(F.avg("temp").alias("avg_temp"), F.count("*").alias("m"))
                    .filter(F.col("m") == 3))
    s_trend = (ols_trend(seasonal, ["city_id", "hemisphere", "season"])
               .groupBy("hemisphere", "season")
               .agg(F.count("*").alias("cities"),
                    F.round(F.avg("slope_per_century"), 3).alias("mean_slope"))
               .orderBy("hemisphere", "season"))
    save_table(s_trend, "seasonal_trends")
    print(s_trend.toPandas().to_string(index=False))
    return pdf


def main():
    spark = get_spark("ClimateTrends-Analysis")
    global_analysis(spark)
    country_analysis(spark)
    city_analysis(spark)
    spark.stop()


if __name__ == "__main__":
    main()

"""Stage 4 for Tamil Nadu: warming trends, anomalies, monsoon shifts, extremes.

    python src/trends_tn.py
"""
from pyspark.sql import Window
from pyspark.sql import functions as F

from clean_tn import BASELINE, TREND_END, TREND_START, load_hourly, to_monthly
from common import get_spark, save_table

MIN_TREND_YEARS = 60


def ols_trend(annual, keys, value="avg_temp", start=TREND_START, end=TREND_END,
              min_years=MIN_TREND_YEARS):
    """Least-squares slope per group, in units per century, with R2."""
    x, y = F.col("year").cast("double"), F.col(value)
    agg = (annual.filter(F.col("year").between(start, end))
           .groupBy(*keys)
           .agg(F.count("*").alias("n"),
                F.sum(x).alias("sx"), F.sum(y).alias("sy"),
                F.sum(x * x).alias("sxx"), F.sum(y * y).alias("syy"),
                F.sum(x * y).alias("sxy"),
                F.avg(y).alias("mean_value")))
    num = F.col("n") * F.col("sxy") - F.col("sx") * F.col("sy")
    varx = F.col("n") * F.col("sxx") - F.col("sx") ** 2
    vary = F.col("n") * F.col("syy") - F.col("sy") ** 2
    return (agg.filter(F.col("n") >= min_years)
            .withColumn("slope_per_century", F.round(num / varx * 100, 3))
            .withColumn("r2", F.round(num * num / (varx * vary), 3))
            .select(*keys, F.col("n").alias("years"),
                    F.round("mean_value", 2).alias("mean_value"),
                    "slope_per_century", "r2"))


def complete_years(monthly, keys, value="avg_temp", agg="avg"):
    """Yearly values, keeping only years with all 12 months present."""
    fn = F.avg if agg == "avg" else F.sum
    return (monthly.groupBy(*keys, "year")
            .agg(fn(F.col(value)).alias("avg_temp"),
                 F.countDistinct("month").alias("months"))
            .filter(F.col("months") == 12).drop("months"))


def main():
    spark = get_spark("TamilNadu-Trends")
    hourly = load_hourly(spark).cache()
    monthly = to_monthly(hourly).cache()

    # ---------------------------------------------------------- state level
    print("\n== Tamil Nadu, whole state")
    state_year = complete_years(monthly.withColumn("k", F.lit("TN")), ["k"]).cache()
    base = state_year.filter(F.col("year").between(*BASELINE)).agg(F.avg("avg_temp")).first()[0]
    w10 = Window.orderBy("year").rowsBetween(-9, 0)
    state_year = (state_year.withColumn("anomaly", F.round(F.col("avg_temp") - F.lit(base), 3))
                  .withColumn("rolling_10yr", F.round(F.avg("avg_temp").over(w10), 3))
                  .orderBy("year"))
    save_table(state_year.drop("k"), "tn_state_annual")
    print(f"  baseline {BASELINE[0]}-{BASELINE[1]}: {base:.2f} C")
    for label, (a, b) in {"1950-2025": (1950, 2025), "1990-2025": (1990, 2025)}.items():
        t = ols_trend(state_year, ["k"], start=a, end=b, min_years=10).first()
        print(f"  trend {label}: {t.slope_per_century:+.2f} C/century (R2 {t.r2})")

    # ---------------------------------------------------------- districts
    print("\n== District trends")
    dist_year = complete_years(monthly, ["district"]).cache()
    trends = ols_trend(dist_year, ["district"]).orderBy(F.desc("slope_per_century"))
    pdf = save_table(trends, "tn_district_trends")
    print(pdf.head(10).to_string(index=False))

    # ---------------------------------------------------------- rainfall
    print("\n== Rainfall")
    rain_year = (monthly.groupBy("district", "year")
                 .agg(F.sum("total_rain_mm").alias("avg_temp"),
                      F.countDistinct("month").alias("months"))
                 .filter(F.col("months") == 12).drop("months"))
    rain_trend = ols_trend(rain_year, ["district"]).orderBy(F.desc("slope_per_century"))
    save_table(rain_trend.withColumnRenamed("mean_value", "mean_annual_rain_mm"),
               "tn_rainfall_trends")
    save_table(monthly.groupBy("district", "season")
               .agg(F.round(F.avg("total_rain_mm") * 3, 1).alias("mean_seasonal_rain_mm"))
               .orderBy("district", "season"), "tn_seasonal_rainfall")

    # ------------------------------------------------- month x decade grid
    base_m = (monthly.filter(F.col("year").between(*BASELINE))
              .groupBy("month").agg(F.avg("avg_temp").alias("baseline")))
    grid = (monthly.join(base_m, "month")
            .withColumn("anomaly", F.col("avg_temp") - F.col("baseline"))
            .groupBy("decade", "month")
            .agg(F.round(F.avg("anomaly"), 3).alias("anomaly"))
            .orderBy("decade", "month"))
    save_table(grid, "tn_month_decade_anomaly")

    # ------------------------------------------------------------ extremes
    print("\n== Extremes (from the hourly layer)")
    hot = (hourly.groupBy("district", "year")
           .agg(F.sum(F.when(F.col("temp") >= 40, 1).otherwise(0)).alias("hot_hours"),
                F.max("temp").alias("max_temp"))
           .orderBy("district", "year"))
    save_table(hot, "tn_hot_hours_by_year")
    state_hot = (hot.groupBy("year").agg(F.round(F.avg("hot_hours"), 1).alias("avg_hot_hours"),
                                         F.round(F.max("max_temp"), 1).alias("state_max"))
                 .orderBy("year"))
    save_table(state_hot, "tn_extreme_heat_by_year")
    print(state_hot.toPandas().tail(8).to_string(index=False))

    # day vs night warming, straight from the hourly data
    for label, hrs in [("daytime 10:00-16:00", [10, 11, 12, 13, 14, 15, 16]),
                       ("night 22:00-04:00", [22, 23, 0, 1, 2, 3, 4])]:
        sub = hourly.filter(F.col("hour").isin(hrs))
        yr = (sub.groupBy("year").agg(F.avg("temp").alias("avg_temp"),
                                      F.countDistinct("month").alias("m"))
              .filter(F.col("m") == 12).withColumn("k", F.lit(label)))
        t = ols_trend(yr, ["k"], min_years=10).first()
        print(f"  {label}: {t.slope_per_century:+.2f} C/century")

    spark.stop()


if __name__ == "__main__":
    main()

"""Stage 1-2 for the Tamil Nadu dataset: load the hourly district files with
Spark, clean them, and aggregate to the monthly series the analysis uses.

Raw layer   : 38 districts x ~754k hourly rows  (~28.6 M rows)
Monthly layer: 38 districts x 12 months x 86 years (~39 k rows)

    python src/clean_tn.py
"""
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, StringType, StructField, StructType, TimestampType

from common import TABLES, csv_paths, get_spark, save_table
from fetch_tn import DISTRICTS, RAW

# Open-Meteo's CSV has 3 metadata lines before the real header, so the columns
# are read positionally against an explicit schema.
HOURLY_SCHEMA = StructType([
    StructField("time", StringType()),
    StructField("temp", DoubleType()),
    StructField("humidity", DoubleType()),
    StructField("precip", DoubleType()),
    StructField("wind", DoubleType()),
])
NUMERIC = ["temp", "humidity", "precip", "wind"]

TEMP_MIN, TEMP_MAX = -20.0, 60.0          # plausible range for Tamil Nadu
BASELINE = (1961, 1990)                   # WMO standard climate normal
TREND_START, TREND_END = 1950, 2025

COORDS = {name: (lat, lon) for name, lat, lon in DISTRICTS}


def load_hourly(spark, report=None):
    """Read every district CSV into one DataFrame, tagged with its district."""
    df = (spark.read
          .option("header", "false")
          .option("comment", "l")        # skips the 'latitude,...' metadata lines
          .schema(HOURLY_SCHEMA)
          .csv(csv_paths(RAW))
          .withColumn("district", F.regexp_extract(F.input_file_name(), r"([^/\\]+)\.csv$", 1)))

    steps = [("raw hourly rows", df)]

    # The embedded header row ("time,temperature_2m (°C),...") parses to nulls.
    df = df.filter(F.col("time").rlike(r"^\d{4}-\d{2}-\d{2}T"))
    steps.append(("after removing header lines", df))

    # The archive writes gaps as the literal NaN, which parses to a float NaN
    # rather than null. Left alone, one NaN hour turns a whole month's rainfall
    # sum into NaN, so convert them to real nulls that the aggregates skip.
    for c in NUMERIC:
        df = df.withColumn(c, F.when(F.isnan(F.col(c)), None).otherwise(F.col(c)))
    steps.append(("after converting NaN to null", df))

    df = df.dropna(subset=["temp"])
    steps.append(("after dropping null temperature", df))

    df = df.filter(F.col("temp").between(TEMP_MIN, TEMP_MAX))
    steps.append(("after range check", df))

    df = df.dropDuplicates(["district", "time"])
    steps.append(("after removing duplicates", df))

    df = (df.withColumn("ts", F.to_timestamp("time", "yyyy-MM-dd'T'HH:mm"))
            .withColumn("year", F.year("ts"))
            .withColumn("month", F.month("ts"))
            .withColumn("hour", F.hour("ts"))
            .withColumn("decade", (F.floor(F.col("year") / 10) * 10).cast("int"))
            .withColumn("season",
                        F.when(F.col("month").isin(12, 1, 2), "Winter")
                         .when(F.col("month").isin(3, 4, 5), "Summer")
                         .when(F.col("month").isin(6, 7, 8), "Southwest monsoon")
                         .otherwise("Northeast monsoon"))
            .drop("time"))

    if report is not None:
        for label, frame in steps:
            report.append(("Tamil Nadu hourly", label, frame.count()))
    return df


def to_monthly(hourly):
    """Hourly -> one row per district-month, the series the analysis uses."""
    return (hourly.groupBy("district", "year", "month", "decade", "season")
            .agg(F.round(F.avg("temp"), 3).alias("avg_temp"),
                 F.round(F.min("temp"), 3).alias("min_temp"),
                 F.round(F.max("temp"), 3).alias("max_temp"),
                 F.round(F.avg("humidity"), 2).alias("avg_humidity"),
                 F.round(F.sum("precip"), 2).alias("total_rain_mm"),
                 F.round(F.avg("wind"), 2).alias("avg_wind"),
                 F.count("*").alias("hours"))
            # A full month must have at least 28*24 hourly readings.
            .filter(F.col("hours") >= 672))


def main():
    spark = get_spark("TamilNadu-Clean")
    report = []
    hourly = load_hourly(spark, report).cache()

    print("\nData-quality report")
    for src, label, n in report:
        print(f"  {label:38s} {n:>14,}")

    monthly = to_monthly(hourly).cache()
    print(f"\nMonthly rows: {monthly.count():,}")
    monthly.orderBy("district", "year", "month").show(8, truncate=False)

    coords = spark.createDataFrame(
        [(n, float(la), float(lo)) for n, la, lo in DISTRICTS], ["district", "lat", "lon"])
    out = monthly.join(coords, "district").orderBy("district", "year", "month")
    save_table(out, "tn_monthly")

    summary = hourly.agg(
        F.countDistinct("district").alias("districts"),
        F.min("year").alias("first_year"),
        F.max("year").alias("last_year"),
        F.count("*").alias("hourly_rows"),
        F.round(F.avg("temp"), 2).alias("mean_temp"),
    )
    summary.show()
    save_table(summary, "tn_dataset_summary")

    import pandas as pd
    save_table(pd.DataFrame(report, columns=["dataset", "step", "rows"]),
               "tn_data_quality_report")
    spark.stop()


if __name__ == "__main__":
    main()

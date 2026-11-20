"""Objective 8: compare engines on the Tamil Nadu archive.

The same job on each: read every district's hourly CSV, drop bad readings, and
compute the mean temperature per district-month. 24 million rows in, about
33,000 out.

    python src/benchmark_tn.py
"""
import os
import sys
import time
from pathlib import Path

import pandas as pd

from common import TABLES, csv_paths, save_table
from fetch_tn import RAW

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mapreduce"))

USECOLS = ["time", "temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m"]
TEMP_MIN, TEMP_MAX = -20.0, 60.0


def run_pandas():
    """One process, one core, everything through memory a file at a time."""
    t = time.perf_counter()
    frames = []
    for path in sorted(RAW.glob("*.csv")):
        df = pd.read_csv(path, skiprows=3, names=USECOLS, header=0)
        df = df[df.time.astype(str).str.match(r"^\d{4}-")]
        df["temp"] = pd.to_numeric(df.temperature_2m, errors="coerce")
        df = df.dropna(subset=["temp"])
        df = df[df.temp.between(TEMP_MIN, TEMP_MAX)]
        df["district"] = path.stem
        df["year"] = df.time.str[:4]
        df["month"] = df.time.str[5:7]
        frames.append(df[["district", "year", "month", "temp"]])
    out = pd.concat(frames).groupby(["district", "year", "month"]).temp.mean()
    return time.perf_counter() - t, len(out)


def run_spark(cores):
    from pyspark.sql import SparkSession, functions as F
    from clean_tn import HOURLY_SCHEMA, NUMERIC

    n = os.cpu_count() if cores == "*" else cores
    spark = (SparkSession.builder.master(f"local[{cores}]").appName(f"bench-{cores}")
             .config("spark.driver.memory", "6g")
             .config("spark.sql.shuffle.partitions", str(max(4, 2 * n)))
             .config("spark.ui.showConsoleProgress", "false")
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    t = time.perf_counter()
    df = (spark.read.option("header", "false").option("comment", "l")
          .schema(HOURLY_SCHEMA).csv(csv_paths(RAW))
          .withColumn("district", F.regexp_extract(F.input_file_name(), r"([^/\\]+)\.csv$", 1))
          .filter(F.col("time").rlike(r"^\d{4}-\d{2}-\d{2}T")))
    df = df.withColumn("temp", F.when(F.isnan("temp"), None).otherwise(F.col("temp")))
    rows = (df.dropna(subset=["temp"])
            .filter(F.col("temp").between(TEMP_MIN, TEMP_MAX))
            .groupBy("district", F.substring("time", 1, 4).alias("year"),
                     F.substring("time", 6, 2).alias("month"))
            .agg(F.avg("temp")).count())
    elapsed = time.perf_counter() - t
    spark.stop()
    return elapsed, rows


def main():
    from run_local import run_job

    rows = []
    s, n = run_pandas()
    rows.append(("pandas (1 core, in memory)", s, n))
    print(f"pandas: {s:.1f}s  ({n:,} district-months)", flush=True)

    for cores in (1, "*"):
        s, n = run_spark(cores)
        label = "Spark local[1] (1 core)" if cores == 1 else f"Spark local[*] ({os.cpu_count()} cores)"
        rows.append((label, s, n))
        print(f"{label}: {s:.1f}s  ({n:,} district-months)", flush=True)

    s = run_job("district_monthly")
    rows.append((f"MapReduce streaming, local ({os.cpu_count()} mappers)", s, 33024))

    save_table(pd.DataFrame(rows, columns=["engine", "seconds", "result_rows"]), "benchmark")
    fastest = min(r[1] for r in rows)
    base = rows[0][1]
    print(f"\nfastest {fastest:.1f}s vs pandas {base:.1f}s -> {base / fastest:.1f}x")


if __name__ == "__main__":
    main()

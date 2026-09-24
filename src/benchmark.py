"""Objective 8: compare a single-machine pandas run with Spark on 1 core and on all
cores, for the same job — load the 8.6M-row city file, drop bad rows, and compute
per-city yearly mean temperature.

    python src/benchmark.py
"""
import os
import sys
import time
from pathlib import Path

import pandas as pd

from common import CITY_CSV, save_table

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "mapreduce"))


def run_pandas():
    t = time.perf_counter()
    df = pd.read_csv(CITY_CSV, usecols=["dt", "AverageTemperature", "City", "Country",
                                        "Latitude", "Longitude"])
    df = df.dropna(subset=["AverageTemperature"]).drop_duplicates(
        ["dt", "City", "Country", "Latitude", "Longitude"])
    df["year"] = df.dt.str[:4].astype(int)
    out = df.groupby(["City", "Country", "Latitude", "Longitude", "year"]).AverageTemperature.mean()
    return time.perf_counter() - t, len(out)


def run_spark(cores):
    from pyspark.sql import SparkSession, functions as F
    from clean import CITY_SCHEMA

    spark = (SparkSession.builder.master(f"local[{cores}]").appName(f"bench-{cores}")
             .config("spark.driver.memory", "6g")
             .config("spark.sql.shuffle.partitions", str(max(4, 2 * (os.cpu_count() if cores == '*' else cores))))
             .getOrCreate())
    spark.sparkContext.setLogLevel("ERROR")
    t = time.perf_counter()
    df = (spark.read.csv(str(CITY_CSV), header=True, schema=CITY_SCHEMA)
          .dropna(subset=["AverageTemperature"])
          .dropDuplicates(["dt", "City", "Country", "Latitude", "Longitude"])
          .withColumn("year", F.substring("dt", 1, 4).cast("int")))
    n = (df.groupBy("City", "Country", "Latitude", "Longitude", "year")
           .agg(F.avg("AverageTemperature")).count())
    elapsed = time.perf_counter() - t
    spark.stop()
    return elapsed, n


def main():
    import common  # noqa: F401  (sets JAVA_HOME for Spark)
    from run_local import run_job

    rows = []
    s, n = run_pandas()
    rows.append(("pandas (1 core, in memory)", s, n))
    print(f"pandas: {s:.1f}s  ({n:,} city-years)")
    for cores in (1, "*"):
        s, n = run_spark(cores)
        label = "Spark local[1] (1 core)" if cores == 1 else f"Spark local[*] ({os.cpu_count()} cores)"
        rows.append((label, s, n))
        print(f"{label}: {s:.1f}s  ({n:,} city-years)")
    s = run_job("yearly_avg")
    rows.append((f"MapReduce streaming, local ({os.cpu_count()} mappers)*", s, None))

    save_table(pd.DataFrame(rows, columns=["engine", "seconds", "result_rows"]), "benchmark")
    print("* MapReduce job computes the global yearly mean (fewer output keys), shown for reference.")


if __name__ == "__main__":
    main()

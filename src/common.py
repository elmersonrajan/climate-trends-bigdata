"""Shared paths and Spark session setup for the Tamil Nadu climate pipeline."""
import importlib.util
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "output"
TABLES = OUT / "tables"
CHARTS = OUT / "charts"
for d in (OUT, TABLES, CHARTS):
    d.mkdir(parents=True, exist_ok=True)

# Climate normal used by the WMO and IMD; anomalies are measured against it.
BASELINE = (1961, 1990)
TREND_START, TREND_END = 1950, 2025

# Spark 3.5 supports Java 8/11/17. JAVA_HOME on this machine points at JDK 25,
# so prefer an installed JDK 17 when one exists.
_JDK17 = Path(r"C:\Program Files\Eclipse Adoptium\jdk-17.0.20.101-hotspot")
if _JDK17.exists():
    os.environ["JAVA_HOME"] = str(_JDK17)

# PySpark's own SPARK_HOME lookup shells out and breaks on the space in
# "Big Data", so point it at the installed package directly.
_spec = importlib.util.find_spec("pyspark")
if _spec is not None:
    os.environ.setdefault("SPARK_HOME", str(Path(_spec.origin).parent))
os.environ.setdefault("PYSPARK_PYTHON", os.path.abspath(sys.executable))
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", os.path.abspath(sys.executable))


def get_spark(app_name="TamilNaduClimate"):
    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder.appName(app_name)
        .master("local[*]")
        .config("spark.driver.memory", "6g")
        .config("spark.sql.shuffle.partitions", "16")
        .config("spark.sql.session.timeZone", "Asia/Kolkata")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def csv_paths(folder, pattern="*.csv"):
    """Explicit file paths for spark.read.csv.

    Spark's own globbing calls into Hadoop's native Windows layer, which needs
    winutils.exe and hadoop.dll. Listing the files in Python and handing Spark
    concrete paths avoids that entirely.
    """
    files = sorted(str(p) for p in Path(folder).glob(pattern))
    if not files:
        raise FileNotFoundError(f"no files matching {pattern} in {folder}")
    return files


def save_table(sdf_or_pdf, name):
    """Write a (small, aggregated) result table to output/tables/<name>.csv.

    Aggregates are collected to pandas before writing: Spark's own writers need
    winutils.exe on Windows, and every result table here is at most a few
    thousand rows.
    """
    pdf = sdf_or_pdf if hasattr(sdf_or_pdf, "to_csv") else sdf_or_pdf.toPandas()
    path = TABLES / f"{name}.csv"
    pdf.to_csv(path, index=False, encoding="utf-8")
    print(f"  saved {path.relative_to(ROOT)}  ({len(pdf):,} rows)")
    return pdf

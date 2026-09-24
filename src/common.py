"""Shared paths and Spark session setup for the climate trends pipeline."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KAGGLE_DATASET = "berkeleyearth/climate-change-earth-surface-temperature-data"
CSV_NAMES = [
    "GlobalLandTemperaturesByCity.csv",
    "GlobalLandTemperaturesByCountry.csv",
    "GlobalLandTemperaturesByMajorCity.csv",
    "GlobalLandTemperaturesByState.csv",
    "GlobalTemperatures.csv",
]


def resolve_data_dir():
    """Find the CSVs: $CLIMATE_DATA_DIR, then ./data, then a Kaggle download.

    kagglehub caches the download under ~/.cache/kagglehub, so only the first
    run fetches the ~85 MB archive. The resolved path is stored in
    $CLIMATE_DATA_DIR so worker processes (MapReduce mappers) inherit it
    instead of resolving again.
    """
    for candidate in (os.environ.get("CLIMATE_DATA_DIR"), ROOT / "data"):
        if candidate and all((Path(candidate) / n).exists() for n in CSV_NAMES):
            return Path(candidate)
    import kagglehub

    print(f"CSVs not in {ROOT / 'data'}; fetching {KAGGLE_DATASET} via kagglehub "
          "(uses the local cache after the first download)")
    path = Path(kagglehub.dataset_download(KAGGLE_DATASET))
    missing = [n for n in CSV_NAMES if not (path / n).exists()]
    if missing:
        raise FileNotFoundError(f"kagglehub download at {path} is missing {missing}")
    return path


DATA = resolve_data_dir()
os.environ["CLIMATE_DATA_DIR"] = str(DATA)
OUT = ROOT / "output"
TABLES = OUT / "tables"
CHARTS = OUT / "charts"
for d in (OUT, TABLES, CHARTS):
    d.mkdir(parents=True, exist_ok=True)

CITY_CSV, COUNTRY_CSV, MAJOR_CITY_CSV, STATE_CSV, GLOBAL_CSV = (DATA / n for n in CSV_NAMES)

# Climate "normal" period used by NASA GISS; anomalies are measured against it.
BASELINE = (1951, 1980)
# Trend window for country/city comparisons: station coverage before 1900 is
# too sparse and too uncertain to compare regions fairly.
TREND_START, TREND_END = 1900, 2012

# Spark 3.5 supports Java 8/11/17. JAVA_HOME on this machine points at JDK 25,
# so prefer an installed JDK 17 when one exists.
_JDK17 = Path(r"C:\Program Files\Eclipse Adoptium\jdk-17.0.20.101-hotspot")
if _JDK17.exists():
    os.environ["JAVA_HOME"] = str(_JDK17)
# PySpark's own SPARK_HOME lookup shells out and breaks on the space in
# "Big Data", so point it at the installed package directly.
import importlib.util
_spec = importlib.util.find_spec("pyspark")
if _spec is not None:
    os.environ.setdefault("SPARK_HOME", str(Path(_spec.origin).parent))
os.environ.setdefault("PYSPARK_PYTHON", os.path.abspath(sys.executable))
os.environ.setdefault("PYSPARK_DRIVER_PYTHON", os.path.abspath(sys.executable))


def get_spark(app_name="ClimateTrends"):
    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder.appName(app_name)
        .master("local[*]")
        .config("spark.driver.memory", "6g")
        .config("spark.sql.shuffle.partitions", "16")
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.ui.showConsoleProgress", "false")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("ERROR")
    return spark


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

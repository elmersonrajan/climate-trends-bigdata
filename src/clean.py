"""Stage 1+2: ingest the raw CSVs into Spark and clean / standardise them.

Run directly to print a data-quality report and save it to output/tables:
    python src/clean.py
"""
from pyspark.sql import functions as F
from pyspark.sql.types import DoubleType, StringType, StructField, StructType

from common import CITY_CSV, COUNTRY_CSV, GLOBAL_CSV, get_spark, save_table

CITY_SCHEMA = StructType([
    StructField("dt", StringType()),
    StructField("AverageTemperature", DoubleType()),
    StructField("AverageTemperatureUncertainty", DoubleType()),
    StructField("City", StringType()),
    StructField("Country", StringType()),
    StructField("Latitude", StringType()),
    StructField("Longitude", StringType()),
])
COUNTRY_SCHEMA = StructType([
    StructField("dt", StringType()),
    StructField("AverageTemperature", DoubleType()),
    StructField("AverageTemperatureUncertainty", DoubleType()),
    StructField("Country", StringType()),
])

# The country file mixes real countries with continent-level aggregates, which
# would be double counted in any country ranking.
CONTINENTS = ["Africa", "Asia", "Europe", "North America", "South America",
              "Oceania", "Antarctica"]
# Berkeley Earth ships two series for these countries: the plain name includes
# overseas territories (e.g. Denmark + Greenland) and "(Europe)" is the
# mainland only. Keep the mainland series under the plain name.
EUROPE_VARIANTS = ["Denmark", "France", "Netherlands", "United Kingdom"]

# Physically plausible monthly mean land temperature, in °C.
TEMP_MIN, TEMP_MAX = -90.0, 60.0


def _read(spark, path, schema):
    return spark.read.csv(str(path), header=True, schema=schema, encoding="UTF-8")


def _coord(col):
    """'57.05N' -> 57.05, '3.23W' -> -3.23."""
    value = F.regexp_extract(col, r"^([0-9.]+)", 1).cast("double")
    return F.when(F.upper(F.substring(col, -1, 1)).isin("S", "W"), -value).otherwise(value)


def add_time_columns(df, latitude_col=None):
    """Parse `dt` into year / month / decade and a hemisphere-aware season."""
    df = (df.withColumn("date", F.to_date("dt"))
            .withColumn("year", F.year("date"))
            .withColumn("month", F.month("date"))
            .withColumn("decade", (F.floor(F.col("year") / 10) * 10).cast("int")))
    northern_season = (F.when(F.col("month").isin(12, 1, 2), "Winter")
                        .when(F.col("month").isin(3, 4, 5), "Spring")
                        .when(F.col("month").isin(6, 7, 8), "Summer")
                        .otherwise("Autumn"))
    if latitude_col is None:
        return df.withColumn("season", northern_season)
    # Seasons are reversed south of the equator: December is summer in Sydney.
    flip = {"Winter": "Summer", "Summer": "Winter", "Spring": "Autumn", "Autumn": "Spring"}
    southern = F.create_map(*[F.lit(x) for kv in flip.items() for x in kv])[northern_season]
    return (df.withColumn("hemisphere", F.when(F.col(latitude_col) < 0, "Southern").otherwise("Northern"))
              .withColumn("season", F.when(F.col("hemisphere") == "Southern", southern)
                                     .otherwise(northern_season)))


def clean_city(spark, report=None):
    raw = _read(spark, CITY_CSV, CITY_SCHEMA)
    df = (raw.withColumnRenamed("AverageTemperature", "temp")
             .withColumnRenamed("AverageTemperatureUncertainty", "uncertainty"))
    steps = [("raw rows", df)]

    df = df.dropna(subset=["temp"])
    steps.append(("after dropping null temperature", df))

    # Some city names repeat within a country (different coordinates), so the
    # natural key includes the coordinates.
    df = df.dropDuplicates(["dt", "City", "Country", "Latitude", "Longitude"])
    steps.append(("after removing duplicates", df))

    df = df.filter(F.col("temp").between(TEMP_MIN, TEMP_MAX))
    steps.append(("after removing out-of-range readings", df))

    df = (df.withColumn("lat", _coord(F.col("Latitude")))
            .withColumn("lon", _coord(F.col("Longitude")))
            .withColumn("City", F.trim("City"))
            .withColumn("Country", F.trim("Country"))
            .withColumn("city_id", F.concat_ws("|", "City", "Country", "Latitude", "Longitude")))
    df = add_time_columns(df, latitude_col="lat").drop("Latitude", "Longitude", "dt")

    if report is not None:
        for label, frame in steps:
            report.append(("City", label, frame.count()))
    return df


def clean_country(spark, report=None):
    raw = _read(spark, COUNTRY_CSV, COUNTRY_SCHEMA)
    df = (raw.withColumnRenamed("AverageTemperature", "temp")
             .withColumnRenamed("AverageTemperatureUncertainty", "uncertainty"))
    steps = [("raw rows", df)]

    df = df.dropna(subset=["temp"])
    steps.append(("after dropping null temperature", df))

    df = df.filter(~F.col("Country").isin(CONTINENTS + EUROPE_VARIANTS))
    df = df.withColumn("Country", F.regexp_replace("Country", r" \(Europe\)$", ""))
    steps.append(("after removing continent / duplicate series", df))

    df = df.dropDuplicates(["dt", "Country"]).filter(F.col("temp").between(TEMP_MIN, TEMP_MAX))
    steps.append(("after duplicates + range check", df))

    df = add_time_columns(df).drop("dt")
    if report is not None:
        for label, frame in steps:
            report.append(("Country", label, frame.count()))
    return df


def load_global(spark):
    """Berkeley Earth's own global land series (already station-weighted)."""
    df = spark.read.csv(str(GLOBAL_CSV), header=True, inferSchema=True)
    df = df.select(
        F.col("dt").cast("string").alias("dt"),
        F.col("LandAverageTemperature").alias("temp"),
        F.col("LandAverageTemperatureUncertainty").alias("uncertainty"),
        F.col("LandMaxTemperature").alias("temp_max"),
        F.col("LandMinTemperature").alias("temp_min"),
        F.col("LandAndOceanAverageTemperature").alias("land_ocean_temp"),
    ).dropna(subset=["temp"])
    return add_time_columns(df).drop("dt")


def complete_years(df, keys):
    """Annual means, keeping only years with all 12 monthly readings.

    Without this, a year with only summer months (e.g. 2013 ends in September)
    looks artificially hot.
    """
    return (df.groupBy(*keys, "year")
              .agg(F.avg("temp").alias("avg_temp"),
                   F.avg("uncertainty").alias("avg_uncertainty"),
                   F.countDistinct("month").alias("months"))
              .filter(F.col("months") == 12)
              .drop("months"))


def main():
    spark = get_spark("ClimateTrends-Clean")
    report = []
    city = clean_city(spark, report)
    country = clean_country(spark, report)

    print("\nData-quality report")
    for src, label, n in report:
        print(f"  {src:8s} {label:48s} {n:>12,}")
    import pandas as pd
    save_table(pd.DataFrame(report, columns=["dataset", "step", "rows"]), "data_quality_report")

    print("\nCleaned city schema:")
    city.printSchema()
    city.show(5, truncate=False)

    summary = city.agg(
        F.countDistinct("city_id").alias("cities"),
        F.countDistinct("Country").alias("countries"),
        F.min("year").alias("first_year"),
        F.max("year").alias("last_year"),
        F.round(F.avg("temp"), 2).alias("mean_temp"),
    )
    summary.show()
    save_table(summary, "city_dataset_summary")
    print("Countries after cleaning:", country.select("Country").distinct().count())
    spark.stop()


if __name__ == "__main__":
    main()

"""Stage 3a: run the HiveQL in hive/climate_queries.hql through Spark SQL.

    python src/hive_queries.py
"""
import re
import time

from clean import clean_city, clean_country
from common import ROOT, get_spark, save_table

HQL = ROOT / "hive" / "climate_queries.hql"


def parse_queries(text):
    """Return {name: sql} for every '-- name:' block in the .hql file."""
    queries = {}
    for block in re.split(r"^-- name:\s*", text, flags=re.M)[1:]:
        name, _, body = block.partition("\n")
        sql = "\n".join(l for l in body.splitlines() if not l.strip().startswith("--"))
        queries[name.strip()] = sql.strip().rstrip(";")
    return queries


def main():
    spark = get_spark("ClimateTrends-Hive")
    city = clean_city(spark).cache()
    country = clean_country(spark).cache()
    city.createOrReplaceTempView("city_clean")
    country.createOrReplaceTempView("country_clean")

    for name, sql in parse_queries(HQL.read_text(encoding="utf-8")).items():
        start = time.perf_counter()
        result = spark.sql(sql)
        print(f"\n[{name}]")
        pdf = save_table(result, name)
        print(pdf.head(8).to_string(index=False))
        print(f"  ({time.perf_counter() - start:.1f}s)")
    spark.stop()


if __name__ == "__main__":
    main()

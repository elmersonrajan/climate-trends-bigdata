"""Stage 3b: run the HiveQL in hive/tn_climate_queries.hql through Spark SQL.

    python src/hive_queries_tn.py
"""
import re
import time

from clean_tn import load_hourly, to_monthly
from common import ROOT, get_spark, save_table

HQL = ROOT / "hive" / "tn_climate_queries.hql"


def parse_queries(text):
    """Return {name: sql} for every '-- name:' block in the .hql file."""
    queries = {}
    for block in re.split(r"^-- name:\s*", text, flags=re.M)[1:]:
        name, _, body = block.partition("\n")
        sql = "\n".join(l for l in body.splitlines() if not l.strip().startswith("--"))
        queries[name.strip()] = sql.strip().rstrip(";")
    return queries


def main():
    spark = get_spark("TamilNadu-Hive")
    hourly = load_hourly(spark).cache()
    monthly = to_monthly(hourly).cache()
    hourly.createOrReplaceTempView("tn_hourly")
    monthly.createOrReplaceTempView("tn_monthly")
    print(f"registered tn_hourly ({hourly.count():,} rows) and "
          f"tn_monthly ({monthly.count():,} rows)")

    for name, sql in parse_queries(HQL.read_text(encoding="utf-8")).items():
        start = time.perf_counter()
        pdf = save_table(spark.sql(sql), name)
        print(f"[{name}]  ({time.perf_counter() - start:.1f}s)")
        print(pdf.head(6).to_string(index=False))
        print()
    spark.stop()


if __name__ == "__main__":
    main()

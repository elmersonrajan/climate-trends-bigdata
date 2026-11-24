"""Daily climatology per district: what each calendar day is normally like.

Answers "what is the weather usually like in Madurai on 15 April?" from 86 years
of hourly readings. This is not a forecast - it is the long-run normal, which is
the only defensible answer for a date beyond the forecast horizon.

For each district and each of the 366 calendar days it computes, over all years:
  - mean daily high and low
  - mean rainfall
  - the share of years that day saw measurable rain (>= 1 mm)
  - the record high and low ever recorded on that day

    python src/climatology_tn.py
"""
from pyspark.sql import functions as F

from clean_tn import load_hourly
from common import get_spark, save_table

RAIN_DAY_MM = 1.0


def main():
    spark = get_spark("TamilNadu-Climatology")
    hourly = load_hourly(spark)

    # Collapse hours to days first; a day's high and low are hourly extremes.
    daily = (hourly.groupBy("district", "year",
                            F.dayofmonth("ts").alias("day"),
                            F.month("ts").alias("month"))
             .agg(F.max("temp").alias("hi"),
                  F.min("temp").alias("lo"),
                  F.sum("precip").alias("rain"),
                  F.count("*").alias("hours"))
             .filter(F.col("hours") >= 20))        # drop part-days

    clim = (daily.groupBy("district", "month", "day")
            .agg(F.round(F.avg("hi"), 1).alias("avg_high"),
                 F.round(F.avg("lo"), 1).alias("avg_low"),
                 F.round(F.avg("rain"), 1).alias("avg_rain_mm"),
                 F.round(100 * F.avg(F.when(F.col("rain") >= RAIN_DAY_MM, 1.0)
                                     .otherwise(0.0)), 0).alias("rain_chance_pct"),
                 F.round(F.max("hi"), 1).alias("record_high"),
                 F.round(F.min("lo"), 1).alias("record_low"),
                 F.count("*").alias("years"))
            .filter(F.col("years") >= 30)
            .orderBy("district", "month", "day"))

    pdf = save_table(clim, "tn_daily_climatology")
    print(f"  {pdf.district.nunique()} districts x {len(pdf) // max(1, pdf.district.nunique())} days")
    print(pdf[(pdf.district == "Madurai") & (pdf.month == 4) & (pdf.day == 15)].to_string(index=False))
    spark.stop()


if __name__ == "__main__":
    main()

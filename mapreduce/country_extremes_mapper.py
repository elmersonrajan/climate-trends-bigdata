#!/usr/bin/env python3
"""MapReduce job 2 — mapper: per-country min / max monthly temperature.

Input : raw lines of GlobalLandTemperaturesByCity.csv
Output: "<country>\t<min>\t<min_date>\t<max>\t<max_date>\t<count>"  (one line per country per split)

Hadoop Streaming:
    hadoop jar $HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-*.jar \
        -files country_extremes_mapper.py,country_extremes_reducer.py \
        -mapper "python3 country_extremes_mapper.py" -reducer "python3 country_extremes_reducer.py" \
        -input /climate/raw/city -output /climate/out/country_extremes
"""
import csv
import sys


def map_lines(lines):
    best = {}
    for row in csv.reader(lines):
        if len(row) < 5 or row[0] == "dt" or not row[1]:
            continue
        try:
            temp = float(row[1])
        except ValueError:
            continue
        if not -90.0 <= temp <= 60.0:
            continue
        country, dt = row[4].strip(), row[0][:7]
        cur = best.get(country)
        if cur is None:
            best[country] = [temp, dt, temp, dt, 1]
            continue
        if temp < cur[0]:
            cur[0], cur[1] = temp, dt
        if temp > cur[2]:
            cur[2], cur[3] = temp, dt
        cur[4] += 1
    for country, (lo, lo_dt, hi, hi_dt, n) in best.items():
        yield f"{country}\t{lo}\t{lo_dt}\t{hi}\t{hi_dt}\t{n}"


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    for out in map_lines(sys.stdin):
        print(out)

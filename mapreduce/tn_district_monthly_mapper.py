#!/usr/bin/env python3
"""MapReduce job 1 - mapper: hourly readings to district-month partial sums.

This is the aggregation at the heart of the project: 24 million hourly rows
collapse to roughly 33,000 district-months. Emitting partial sums rather than
raw values (in-mapper combining) keeps the shuffle small.

Input : lines of data_tn/raw/<District>.csv
        time,temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m
Output: "<district>\t<year>\t<month>\t<temp_sum>\t<n>\t<rain_sum>\t<tmin>\t<tmax>"

The district is taken from the file name, which Hadoop Streaming exposes as
mapreduce_map_input_file.

Hadoop Streaming:
    hadoop jar $HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-*.jar \
        -files tn_district_monthly_mapper.py,tn_district_monthly_reducer.py \
        -mapper "python3 tn_district_monthly_mapper.py" \
        -reducer "python3 tn_district_monthly_reducer.py" \
        -input /climate/tn/raw -output /climate/tn/out/district_monthly
"""
import csv
import os
import re
import sys
from collections import defaultdict

TEMP_MIN, TEMP_MAX = -20.0, 60.0


def district_from_path(path):
    m = re.search(r"([^/\\]+)\.csv", path or "")
    return m.group(1) if m else "unknown"


def num(value):
    """ERA5 writes gaps as the literal NaN, which must not reach the sums."""
    if value in ("", "NaN", "nan"):
        return None
    try:
        f = float(value)
    except ValueError:
        return None
    return None if f != f else f


def map_lines(lines, district):
    acc = defaultdict(lambda: [0.0, 0, 0.0, None, None])
    for row in csv.reader(lines):
        if len(row) < 2 or not row[0] or not row[0][0].isdigit():
            continue                       # metadata or header line
        temp = num(row[1])
        if temp is None or not TEMP_MIN <= temp <= TEMP_MAX:
            continue
        key = (row[0][:4], row[0][5:7])    # year, month
        a = acc[key]
        a[0] += temp
        a[1] += 1
        rain = num(row[3]) if len(row) > 3 else None
        if rain is not None:
            a[2] += rain
        a[3] = temp if a[3] is None else min(a[3], temp)
        a[4] = temp if a[4] is None else max(a[4], temp)
    for (year, month), (s, n, rain, lo, hi) in acc.items():
        yield f"{district}\t{year}\t{month}\t{s}\t{n}\t{rain}\t{lo}\t{hi}"


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    name = district_from_path(os.environ.get("mapreduce_map_input_file", ""))
    for out in map_lines(sys.stdin, name):
        print(out)

#!/usr/bin/env python3
"""MapReduce job 2 - mapper: count extreme-heat hours per district-year.

Counts every hour at or above 40 C, and tracks the year's hottest hour. This is
the measurement that needs the hourly archive: a monthly mean can never show how
many hours a district actually spent above 40 C.

Input : lines of data_tn/raw/<District>.csv
Output: "<district>\t<year>\t<hot_hours>\t<max_temp>\t<hours>"

Hadoop Streaming:
    hadoop jar $HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-*.jar \
        -files tn_hot_hours_mapper.py,tn_hot_hours_reducer.py \
        -mapper "python3 tn_hot_hours_mapper.py" \
        -reducer "python3 tn_hot_hours_reducer.py" \
        -input /climate/tn/raw -output /climate/tn/out/hot_hours
"""
import csv
import os
import sys
from collections import defaultdict

from tn_district_monthly_mapper import district_from_path, num

HOT = 40.0
TEMP_MIN, TEMP_MAX = -20.0, 60.0


def map_lines(lines, district):
    acc = defaultdict(lambda: [0, None, 0])
    for row in csv.reader(lines):
        if len(row) < 2 or not row[0] or not row[0][0].isdigit():
            continue
        temp = num(row[1])
        if temp is None or not TEMP_MIN <= temp <= TEMP_MAX:
            continue
        a = acc[row[0][:4]]
        if temp >= HOT:
            a[0] += 1
        a[1] = temp if a[1] is None else max(a[1], temp)
        a[2] += 1
    for year, (hot, hi, n) in acc.items():
        yield f"{district}\t{year}\t{hot}\t{hi}\t{n}"


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
    name = district_from_path(os.environ.get("mapreduce_map_input_file", ""))
    for out in map_lines(sys.stdin, name):
        print(out)

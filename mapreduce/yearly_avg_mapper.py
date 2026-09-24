#!/usr/bin/env python3
"""MapReduce job 1 — mapper: emit (year, temperature) for every valid city reading.

Input : raw lines of GlobalLandTemperaturesByCity.csv
Output: "<year>\t<sum>\t<count>"   (in-mapper combining: one line per year per split)

Hadoop Streaming:
    hadoop jar $HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-*.jar \
        -files yearly_avg_mapper.py,yearly_avg_reducer.py \
        -mapper "python3 yearly_avg_mapper.py" -reducer "python3 yearly_avg_reducer.py" \
        -input /climate/raw/city -output /climate/out/yearly_avg
"""
import csv
import sys
from collections import defaultdict


def map_lines(lines):
    totals = defaultdict(lambda: [0.0, 0])
    for row in csv.reader(lines):
        if len(row) < 2 or row[0] == "dt" or not row[1]:
            continue  # header or missing temperature
        try:
            temp = float(row[1])
        except ValueError:
            continue
        if not -90.0 <= temp <= 60.0:
            continue
        acc = totals[row[0][:4]]
        acc[0] += temp
        acc[1] += 1
    for year, (s, n) in totals.items():
        yield f"{year}\t{s}\t{n}"


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    for out in map_lines(sys.stdin):
        print(out)

"""Run the MapReduce jobs locally with the same split -> map -> shuffle/sort -> reduce
flow Hadoop uses, so the mapper/reducer scripts can be tested without a cluster.

The input file is cut into 64 MB splits on line boundaries (Hadoop's default
HDFS block is 128 MB), one mapper process runs per split in parallel, the
mapper output is sorted by key (the shuffle), and a single reducer consumes it.

    python mapreduce/run_local.py
"""
import sys
import time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import country_extremes_mapper
import country_extremes_reducer
import yearly_avg_mapper
import yearly_avg_reducer
from common import CITY_CSV, TABLES

SPLIT_BYTES = 64 * 1024 * 1024

JOBS = {
    "yearly_avg": (yearly_avg_mapper, yearly_avg_reducer,
                   ["year", "avg_temp", "readings"]),
    "country_extremes": (country_extremes_mapper, country_extremes_reducer,
                         ["country", "min_temp", "min_month", "max_temp", "max_month",
                          "range", "readings"]),
}


def input_splits(path, size):
    """Byte ranges that start and end on line boundaries, like Hadoop's LineRecordReader."""
    total = path.stat().st_size
    bounds = [0]
    with open(path, "rb") as f:
        while bounds[-1] + size < total:
            f.seek(bounds[-1] + size)
            f.readline()
            bounds.append(f.tell())
    bounds.append(total)
    return list(zip(bounds[:-1], bounds[1:]))


def run_mapper(args):
    job, path, start, end = args
    mapper = JOBS[job][0]
    with open(path, "rb") as f:
        f.seek(start)
        text = f.read(end - start).decode("utf-8")
    return list(mapper.map_lines(text.splitlines()))


def run_job(job, path=CITY_CSV):
    _, reducer, columns = JOBS[job]
    splits = input_splits(path, SPLIT_BYTES)
    t0 = time.perf_counter()
    with Pool() as pool:
        mapped = pool.map(run_mapper, [(job, str(path), s, e) for s, e in splits])
    t_map = time.perf_counter()
    shuffled = sorted((line for part in mapped for line in part),
                      key=lambda l: l.split("\t", 1)[0])
    t_shuffle = time.perf_counter()
    reduced = list(reducer.reduce_lines(shuffled))
    t_end = time.perf_counter()

    out = TABLES / f"mr_{job}.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        import csv
        w = csv.writer(f)
        w.writerow(columns)
        w.writerows(line.split("\t") for line in reduced)

    print(f"[{job}] {len(splits)} splits -> {sum(map(len, mapped)):,} map records "
          f"-> {len(reduced):,} reduced keys")
    print(f"  map {t_map - t0:.1f}s | shuffle {t_shuffle - t_map:.2f}s | "
          f"reduce {t_end - t_shuffle:.2f}s | total {t_end - t0:.1f}s")
    print(f"  saved {out}")
    return t_end - t0


if __name__ == "__main__":
    for name in JOBS:
        run_job(name)

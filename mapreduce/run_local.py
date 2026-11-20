"""Run the Tamil Nadu MapReduce jobs with the same flow Hadoop uses, so the
mapper and reducer scripts can be exercised without a cluster.

Each district file is cut into 64 MB splits on line boundaries (Hadoop's HDFS
block is 128 MB by default), one mapper process runs per split in parallel, the
mapper output is sorted by key (the shuffle), and a single reducer consumes it.

    python mapreduce/run_local.py
    python mapreduce/run_local.py district_monthly
"""
import csv
import sys
import time
from multiprocessing import Pool
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "src"))

import tn_district_monthly_mapper as dm_map
import tn_district_monthly_reducer as dm_red
import tn_hot_hours_mapper as hh_map
import tn_hot_hours_reducer as hh_red
from common import TABLES
from fetch_tn import RAW

SPLIT_BYTES = 64 * 1024 * 1024

JOBS = {
    "district_monthly": (dm_map, dm_red,
                         ["district", "year", "month", "avg_temp", "min_temp",
                          "max_temp", "total_rain_mm", "hours"]),
    "hot_hours": (hh_map, hh_red,
                  ["district", "year", "hot_hours", "max_temp", "hours"]),
}


def input_splits(path, size):
    """Byte ranges that start and end on line boundaries, like Hadoop's
    LineRecordReader."""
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
    district = mapper.district_from_path(path)
    with open(path, "rb") as f:
        f.seek(start)
        text = f.read(end - start).decode("utf-8", errors="replace")
    return list(mapper.map_lines(text.splitlines(), district))


def sort_key(line):
    """Sort by the key fields, with year and month numeric so the reducer sees
    each group contiguously (Hadoop sorts bytewise; zero-padded values here
    make the two orders agree)."""
    return line.split("\t")[:3]


def run_job(job):
    _, reducer, columns = JOBS[job]
    files = sorted(RAW.glob("*.csv"))
    if not files:
        raise SystemExit(f"no district files in {RAW}; run src/fetch_tn.py first")

    tasks = []
    for path in files:
        for start, end in input_splits(path, SPLIT_BYTES):
            tasks.append((job, str(path), start, end))

    t0 = time.perf_counter()
    with Pool() as pool:
        mapped = pool.map(run_mapper, tasks)
    t_map = time.perf_counter()
    shuffled = sorted((line for part in mapped for line in part), key=sort_key)
    t_shuffle = time.perf_counter()
    reduced = list(reducer.reduce_lines(shuffled))
    t_end = time.perf_counter()

    out = TABLES / f"mr_tn_{job}.csv"
    with open(out, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(columns)
        w.writerows(line.split("\t") for line in reduced)

    print(f"[{job}] {len(files)} districts, {len(tasks)} splits -> "
          f"{sum(map(len, mapped)):,} map records -> {len(reduced):,} reduced keys")
    print(f"  map {t_map - t0:.1f}s | shuffle {t_shuffle - t_map:.2f}s | "
          f"reduce {t_end - t_shuffle:.2f}s | total {t_end - t0:.1f}s")
    print(f"  saved {out}")
    return t_end - t0


if __name__ == "__main__":
    wanted = sys.argv[1:] or list(JOBS)
    for name in wanted:
        if name not in JOBS:
            raise SystemExit(f"unknown job {name!r}; choose from {list(JOBS)}")
        run_job(name)

"""Run the whole pipeline end to end:  python run_all.py [--skip-benchmark]"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STAGES = [
    ("1-2  Ingest + clean (Spark)", "src/clean.py"),
    ("3a   Aggregate with MapReduce (streaming, local)", "mapreduce/run_local.py"),
    ("3b   Aggregate with HiveQL (Spark SQL)", "src/hive_queries.py"),
    ("4    Trends, anomalies, extremes (Spark)", "src/trends.py"),
    ("8    Benchmark: pandas vs Spark vs MapReduce", "src/benchmark.py"),
    ("5    Visualise", "src/visualize.py"),
]

if __name__ == "__main__":
    skip_bench = "--skip-benchmark" in sys.argv
    for title, script in STAGES:
        if skip_bench and "benchmark" in script:
            continue
        print(f"\n{'=' * 70}\n  Stage {title}\n{'=' * 70}", flush=True)
        t = time.perf_counter()
        subprocess.run([sys.executable, str(ROOT / script)], check=True, cwd=ROOT)
        print(f"  -- done in {time.perf_counter() - t:.0f}s", flush=True)

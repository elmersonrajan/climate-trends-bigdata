"""Run the whole Tamil Nadu pipeline in order:  python run_all.py

    --skip-fetch       use the district files already in data_tn/raw
    --skip-benchmark   skip the engine comparison
"""
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STAGES = [
    ("0    Fetch hourly district data (Open-Meteo)", "src/fetch_tn.py", "fetch"),
    ("1-2  Ingest + clean, hourly to monthly (Spark)", "src/clean_tn.py", None),
    ("3a   Aggregate with MapReduce (streaming, local)", "mapreduce/run_local.py", None),
    ("3b   Aggregate with HiveQL (Spark SQL)", "src/hive_queries_tn.py", None),
    ("4    Trends, rainfall, extremes (Spark)", "src/trends_tn.py", None),
    ("8    Benchmark: pandas vs Spark vs MapReduce", "src/benchmark_tn.py", "benchmark"),
    ("5    Export + build the dashboard", "src/export_web_tn.py", None),
    ("5    Inline data into frontend/index.html", "frontend/build.py", None),
]

if __name__ == "__main__":
    skip = {a[7:] for a in sys.argv[1:] if a.startswith("--skip-")}
    for title, script, tag in STAGES:
        if tag and tag in skip:
            print(f"\n-- skipping {title}")
            continue
        path = ROOT / script
        if not path.exists():
            print(f"\n-- {script} not present, skipping {title}")
            continue
        print(f"\n{'=' * 70}\n  Stage {title}\n{'=' * 70}", flush=True)
        t = time.perf_counter()
        subprocess.run([sys.executable, str(path)], check=True, cwd=ROOT)
        print(f"  -- done in {time.perf_counter() - t:.0f}s", flush=True)

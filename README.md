# Analyzing Global Climate and Weather Trends Using Big Data Technologies

Big Data Analytics and Management Laboratory — M.E. CSE · Domain: Environment

Processes 270 years (1743–2013) of Berkeley Earth land-temperature records —
**8.6 million city-month rows** — to measure warming trends, seasonal shifts and
anomalies, using Hadoop MapReduce, Hive (HiveQL) and Apache Spark.

## How to run

Requires Python 3.10+ and Java 17 (Spark 3.5 does not support Java 25).

```bash
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python run_all.py          # whole pipeline, ~9 min on 8 cores (--skip-benchmark: ~7 min)
```

**Getting the data.** The dataset isn't in the repo (~600 MB). The pipeline
looks for the five CSVs in this order:
1. the folder in the `CLIMATE_DATA_DIR` environment variable, if set
2. `data/` in the project folder
3. otherwise it downloads them from Kaggle with `kagglehub`. That's an ~85 MB
   archive, no Kaggle login needed, cached under `~/.cache/kagglehub`, so only
   the first run downloads.

Each stage can also be run on its own (`src/clean.py`, `mapreduce/run_local.py`,
`src/hive_queries.py`, `src/trends.py`, `src/benchmark.py`, `src/visualize.py`).
Results land in `output/tables/*.csv` and `output/charts/*.png`.

## Project layout

| Path | Stage | What it does |
|---|---|---|
| `src/common.py` | — | Paths, Spark session (local[*]), baseline and trend-window constants |
| `src/clean.py` | 1–2 Ingest & clean | Explicit schemas, drop nulls / duplicates / out-of-range readings, parse coordinates, derive year · month · decade · hemisphere-aware season, drop continent aggregates |
| `mapreduce/*_mapper.py`, `*_reducer.py` | 3a Aggregate | Hadoop Streaming jobs: yearly global mean; per-country coldest / hottest month |
| `mapreduce/run_local.py` | 3a | Runs those jobs locally: 64 MB input splits → parallel mappers → sort (shuffle) → reducer |
| `hive/climate_queries.hql` | 3b Aggregate | Hive DDL for a cluster + 6 HiveQL analysis queries |
| `src/hive_queries.py` | 3b | Runs the same HiveQL through Spark SQL |
| `src/trends.py` | 4 Analyse | Distributed OLS trend slopes, anomalies vs 1951–1980, regional / latitude / seasonal comparisons |
| `src/benchmark.py` | 4 Evaluate | pandas vs Spark (1 core, 8 cores) vs MapReduce timing |
| `src/visualize.py` | 5 Visualise | The 6 planned charts + 3 extra |

## Data cleaning

| Dataset | Step | Rows |
|---|---|---:|
| City | raw | 8,599,212 |
| City | after dropping null temperature | 8,235,082 |
| City | after duplicates / range check | 8,235,082 |
| Country | raw | 577,462 |
| Country | after dropping nulls | 544,811 |
| Country | after removing continent & duplicate series | 519,235 |

Result: 3,510 cities in 159 countries; 232 country series.

Two decisions that change the results:
- **Only complete years (12 months) count toward annual means.** 2013 has data
  only up to September; including it makes 2013 look like the hottest year on
  record (the raw MapReduce output shows 19.06 °C vs ~18.5 °C for 2012).
- **Continent aggregates and duplicate "(Europe)" country series are removed**,
  so no region is counted twice in country rankings.

## Key findings

| Measure | Result |
|---|---|
| Global land warming, 1900–2012 | **+1.03 °C per century** (R² 0.70) |
| Global land warming, 1970–2012 | **+2.63 °C per century**: warming has accelerated |
| 10-year mean, latest vs 1951–1980 baseline | 9.59 °C vs 8.66 °C |
| Night-time (min) vs daytime (max) warming | +1.45 vs +0.85 °C/century: nights warm faster |
| Fastest-warming countries | Mongolia +1.74, Kazakhstan +1.71, Turkmenistan +1.65, Uzbekistan +1.63 |
| Median country trend | +0.99 °C/century |
| Fastest-warming latitude band | 45°–60° N (+1.24); the tropics 15°–30° N warm least (+0.79) |
| Record hottest month by country | 191 of 232 countries set it in 1990 or later; 85 in the 2000s alone |
| Fastest-warming season | Northern hemisphere spring (+1.19) and winter (+1.08) |

## Charts (`output/charts`)

1. `01_global_warming_curve.png`: annual mean, 10-year mean and uncertainty band
2. `02_country_comparison.png`: 15 fastest-warming countries
3. `03_seasonal_heatmap.png`: month × decade anomaly grid
4. `04_anomaly_chart.png`: annual anomaly vs 1951–1980
5. `05_city_ranking.png`: hottest and fastest-warming cities
6. `06_uncertainty_band.png`: how measurement confidence improved
7. `07_latitude_bands.png`: warming by latitude (polar amplification)
8. `08_record_months_by_decade.png`: when each country hit its hottest month
9. `09_benchmark.png`: engine comparison

## Why Big Data: benchmark

Same job for every engine: load the 8.6M-row city file, clean it, and compute
per-city yearly means (693,249 city-years).

| Engine | Time |
|---|---:|
| pandas, single process | 33.1 s |
| Spark local[1], 1 core | 75.0 s |
| Spark local[*], 8 cores | **15.9 s** (2.1× faster than pandas) |
| MapReduce streaming, 8 local mappers (global yearly mean) | 6.3 s |

Times are from one run on an 8-core laptop and vary by a few seconds between
runs; rerun `src/benchmark.py` to regenerate the table and chart.

The speed-up comes from **parallelism, not from Spark itself**. On one core
Spark is slower than pandas because of JVM and scheduling overhead. Its value is
that the same code scales across cores and then across a cluster, while pandas
is capped by one process and one machine's RAM. That limit matters for the
GHCN-Daily extension (~2 billion rows), which would not fit in memory.

## Running on a real Hadoop cluster

The code is cluster-ready; only the paths change.

```bash
# 1. Store the archive on HDFS
hdfs dfs -mkdir -p /climate/raw/city /climate/raw/country
hdfs dfs -put data/GlobalLandTemperaturesByCity.csv    /climate/raw/city/
hdfs dfs -put data/GlobalLandTemperaturesByCountry.csv /climate/raw/country/

# 2. MapReduce (Hadoop Streaming) — the same mapper/reducer scripts
hadoop jar $HADOOP_HOME/share/hadoop/tools/lib/hadoop-streaming-*.jar \
  -files mapreduce/yearly_avg_mapper.py,mapreduce/yearly_avg_reducer.py \
  -mapper "python3 yearly_avg_mapper.py" -reducer "python3 yearly_avg_reducer.py" \
  -input /climate/raw/city -output /climate/out/yearly_avg

# 3. Hive: run section A (DDL) of hive/climate_queries.hql, then the queries
hive -f hive/climate_queries.hql

# 4. Spark: set the CSV paths in src/common.py to hdfs:///climate/raw/... and
spark-submit --master yarn src/trends.py
```

On this Windows machine the pipeline runs Spark in local mode. Native Windows
Hadoop needs `winutils.exe`, which isn't installed, so result tables are
written through pandas; they're small aggregates. The message
`'Data\Sem1' is not recognized` at Spark start-up is a harmless quirk of Spark's
Windows launcher with spaces in the folder path.

## Dataset

Berkeley Earth — *Climate Change: Earth Surface Temperature Data* (Kaggle).
Monthly average land temperature with 95% confidence uncertainty, 1743–2013 for
cities (1750–2015 for the global series).

"""Download hourly weather history for all 38 Tamil Nadu districts.

Source: Open-Meteo Historical Weather API (ERA5 reanalysis), free, CC-BY-4.0.
Each district ends up as one CSV of ~754k hourly rows covering 1940-2025, which
the Spark/MapReduce stages later aggregate to monthly.

The free API rate-limits by request "weight" (variables x days), so one request
for 86 years is expensive and several in parallel get HTTP 429. This fetcher is
therefore deliberately slow and polite: one request at a time, ten years per
request, a pause between requests, and long backoff on 429. It is resumable --
finished chunks are skipped, so it can be stopped and restarted freely.

    python src/fetch_tn.py            # download whatever is missing
    python src/fetch_tn.py --check    # report progress only
    python src/fetch_tn.py --combine  # merge chunks into one CSV per district
"""
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from threading import Lock

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data_tn" / "raw"
CHUNKS = ROOT / "data_tn" / "chunks"
for d in (RAW, CHUNKS):
    d.mkdir(parents=True, exist_ok=True)

START_YEAR, END_YEAR = 1940, 2025
CHUNK_YEARS = 10
VARIABLES = ["temperature_2m", "relative_humidity_2m", "precipitation", "wind_speed_10m"]
API = "https://archive-api.open-meteo.com/v1/archive"

WORKERS = 2          # parallel downloads; more than this exhausts the hourly
                     # quota in minutes and the job spends its time waiting
PAUSE = 0.5          # seconds a worker waits after a successful request
RETRIES = 12         # a long run crosses several hourly quota windows
BACKOFF_429 = 300    # fallback only; the server normally tells us the wait

# The 38 districts of Tamil Nadu, with their headquarters' coordinates.
DISTRICTS = [
    ("Ariyalur", 11.14, 79.08), ("Chengalpattu", 12.69, 79.98),
    ("Chennai", 13.08, 80.27), ("Coimbatore", 11.02, 76.96),
    ("Cuddalore", 11.75, 79.77), ("Dharmapuri", 12.13, 78.16),
    ("Dindigul", 10.37, 77.98), ("Erode", 11.34, 77.72),
    ("Kallakurichi", 11.74, 78.96), ("Kanchipuram", 12.84, 79.70),
    ("Kanyakumari", 8.18, 77.43), ("Karur", 10.96, 78.08),
    ("Krishnagiri", 12.53, 78.21), ("Madurai", 9.93, 78.12),
    ("Mayiladuthurai", 11.10, 79.65), ("Nagapattinam", 10.77, 79.84),
    ("Namakkal", 11.22, 78.17), ("Nilgiris", 11.41, 76.69),
    ("Perambalur", 11.23, 78.88), ("Pudukkottai", 10.38, 78.82),
    ("Ramanathapuram", 9.37, 78.83), ("Ranipet", 12.93, 79.33),
    ("Salem", 11.66, 78.15), ("Sivagangai", 9.85, 78.48),
    ("Tenkasi", 8.96, 77.31), ("Thanjavur", 10.79, 79.14),
    ("Theni", 10.01, 77.48), ("Thoothukudi", 8.76, 78.13),
    ("Tiruchirappalli", 10.79, 78.70), ("Tirunelveli", 8.71, 77.76),
    ("Tirupathur", 12.50, 78.57), ("Tiruppur", 11.11, 77.34),
    ("Tiruvallur", 13.14, 79.91), ("Tiruvannamalai", 12.23, 79.07),
    ("Tiruvarur", 10.77, 79.64), ("Vellore", 12.92, 79.13),
    ("Viluppuram", 11.94, 79.49), ("Virudhunagar", 9.57, 77.96),
]

COORDS = {name: (lat, lon) for name, lat, lon in DISTRICTS}


def year_chunks():
    y = START_YEAR
    while y <= END_YEAR:
        last = min(y + CHUNK_YEARS - 1, END_YEAR)
        yield y, last
        y = last + 1


CHUNK_LIST = list(year_chunks())


def chunk_path(district, y0):
    return CHUNKS / f"{district}__{y0}.csv"


def fetch_chunk(district, y0, y1):
    """Download one district-decade. Returns bytes written, or raises."""
    lat, lon = COORDS[district]
    q = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon,
        "start_date": f"{y0}-01-01", "end_date": f"{y1}-12-31",
        "hourly": ",".join(VARIABLES),
        "timezone": "Asia/Kolkata", "format": "csv",
    })
    req = urllib.request.Request(f"{API}?{q}",
                                 headers={"User-Agent": "tn-climate-student-project"})
    for attempt in range(1, RETRIES + 1):
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                body = r.read()
            if len(body) < 50_000:
                raise ValueError(f"short response ({len(body)} B): {body[:160]!r}")
            tmp = chunk_path(district, y0).with_suffix(".part")
            tmp.write_bytes(body)
            tmp.replace(chunk_path(district, y0))
            return len(body)
        except urllib.error.HTTPError as e:
            if e.code == 429:
                # Open-Meteo sends Retry-After with the exact seconds until the
                # hourly quota resets; trust it rather than guessing.
                try:
                    wait = int(float(e.headers.get("Retry-After", "")))
                except (TypeError, ValueError):
                    wait = BACKOFF_429
                wait = max(30, min(wait + 5, 3700))
                print(f"      hourly quota spent, waiting {wait // 60}m {wait % 60}s "
                      f"for reset", flush=True)
                time.sleep(wait)
                continue
            raise
        except Exception as e:
            wait = min(120, 10 * 2 ** (attempt - 1))
            print(f"      {type(e).__name__}: {e}; retry in {wait}s", flush=True)
            time.sleep(wait)
    raise RuntimeError(f"gave up on {district} {y0}-{y1}")


def combine():
    """Merge each district's decade chunks into data_tn/raw/<district>.csv."""
    made = 0
    for district, _, _ in DISTRICTS:
        parts = [chunk_path(district, y0) for y0, _ in CHUNK_LIST]
        if not all(p.exists() for p in parts):
            continue
        out = RAW / f"{district}.csv"
        with open(out, "wb") as w:
            for i, p in enumerate(parts):
                data = p.read_bytes()
                if i > 0:
                    # drop the 3 metadata lines + header of later chunks
                    for _ in range(4):
                        data = data[data.index(b"\n") + 1:]
                w.write(data)
        made += 1
    print(f"combined {made}/{len(DISTRICTS)} districts into {RAW}")


def report():
    have = sum(1 for d, _, _ in DISTRICTS for y0, _ in CHUNK_LIST if chunk_path(d, y0).exists())
    total = len(DISTRICTS) * len(CHUNK_LIST)
    size = sum(p.stat().st_size for p in CHUNKS.glob("*.csv"))
    done = [d for d, _, _ in DISTRICTS if all(chunk_path(d, y0).exists() for y0, _ in CHUNK_LIST)]
    print(f"chunks {have}/{total} ({have / total * 100:.0f}%)  {size / 1e6:.0f} MB  "
          f"| complete districts: {len(done)}/{len(DISTRICTS)}")
    return have, total


def main():
    if "--check" in sys.argv:
        report()
        return
    if "--combine" in sys.argv:
        combine()
        return

    todo = [(d, y0, y1) for d, _, _ in DISTRICTS for y0, y1 in CHUNK_LIST
            if not chunk_path(d, y0).exists()]
    print(f"{len(todo)} chunks to fetch "
          f"({len(DISTRICTS)} districts x {len(CHUNK_LIST)} decades)", flush=True)

    t0 = time.perf_counter()
    lock, done = Lock(), 0

    def work(job):
        nonlocal done
        district, y0, y1 = job
        size = fetch_chunk(district, y0, y1)
        time.sleep(PAUSE)
        with lock:
            done += 1
            rate = (time.perf_counter() - t0) / done
            left = (len(todo) - done) * rate / 60
            print(f"[{done:3d}/{len(todo)}] {district:<16} {y0}-{y1}  {size / 1e6:5.2f} MB  "
                  f"~{left:.0f} min left", flush=True)

    with ThreadPoolExecutor(max_workers=WORKERS) as pool:
        futures = [pool.submit(work, j) for j in todo]
        for f in as_completed(futures):
            f.result()      # re-raise anything a worker gave up on

    combine()
    print(f"done in {(time.perf_counter() - t0) / 60:.1f} min")


if __name__ == "__main__":
    main()

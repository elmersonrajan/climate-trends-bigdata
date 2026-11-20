"""Write direct download links for the Tamil Nadu district histories.

One URL per district covering the whole 1940-2025 period (~25 MB each). Opening
one in a browser downloads that district's CSV straight to disk.

    python src/make_links.py          # only districts still missing
    python src/make_links.py --all    # all 38
"""
import sys
import urllib.parse
from pathlib import Path

from fetch_tn import CHUNK_LIST, DISTRICTS, RAW, VARIABLES, chunk_path

OUT = Path(__file__).resolve().parent.parent / "data_tn"


def url_for(lat, lon):
    q = urllib.parse.urlencode({
        "latitude": lat, "longitude": lon,
        "start_date": "1940-01-01", "end_date": "2025-12-31",
        "hourly": ",".join(VARIABLES),
        "timezone": "Asia/Kolkata", "format": "csv",
    })
    return f"https://archive-api.open-meteo.com/v1/archive?{q}"


def complete(name):
    if (RAW / f"{name}.csv").exists():
        return True
    return all(chunk_path(name, y0).exists() for y0, _ in CHUNK_LIST)


def main():
    want_all = "--all" in sys.argv
    rows = [(n, la, lo) for n, la, lo in DISTRICTS if want_all or not complete(n)]
    if not rows:
        print("Every district is already downloaded.")
        return

    txt = OUT / "download_links.txt"
    txt.write_text(
        "Open-Meteo direct downloads - Tamil Nadu districts, hourly 1940-2025\n"
        "Save each file into data_tn/raw/ using exactly the name shown.\n\n"
        + "\n\n".join(f"{n}.csv\n{url_for(la, lo)}" for n, la, lo in rows),
        encoding="utf-8")

    links = "\n".join(
        f'<li><a href="{url_for(la, lo)}" download="{n}.csv">{n}.csv</a></li>'
        for n, la, lo in rows)
    html = OUT / "download_links.html"
    html.write_text(
        "<!doctype html><meta charset=utf-8>"
        "<title>Tamil Nadu weather downloads</title>"
        "<style>body{font:15px/1.6 system-ui;margin:40px;max-width:760px}"
        "li{margin:6px 0}code{background:#eee;padding:2px 5px;border-radius:3px}</style>"
        f"<h1>Tamil Nadu district downloads</h1>"
        f"<p>{len(rows)} district{'s' if len(rows) != 1 else ''} still needed, "
        "about 25 MB each, hourly 1940&ndash;2025.</p>"
        "<p>Save every file into <code>data_tn/raw/</code> keeping the name shown. "
        "The free API allows 5000 weighted calls an hour, so a few of these may "
        "fail if you start them all at once &mdash; wait and retry any that do.</p>"
        f"<ol>{links}</ol>", encoding="utf-8")

    print(f"{len(rows)} districts still needed")
    print(f"  {txt}")
    print(f"  {html}   <- open this and click the links")


if __name__ == "__main__":
    main()

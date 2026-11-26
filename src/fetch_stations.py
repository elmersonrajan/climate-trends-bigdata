"""Fetch real station observations (METAR) for the dashboard.

The modelled values on the page come from a reanalysis grid. These are actual
thermometer readings from airport weather stations, which is what Google and
other consumer apps blend in - and why their numbers sit a degree or two higher
on a clear afternoon.

aviationweather.gov sends no CORS header, so a browser page cannot call it. This
script runs on a schedule in GitHub Actions instead and writes a small JSON file
that the page reads from its own origin.

The page prefers a live feed of the same METAR reports from the Iowa
Environmental Mesonet, which does send a CORS header. This snapshot is the
fallback: it travels inside index.html, so the dashboard still shows real
readings when that request fails or the file is opened offline.

    python src/fetch_stations.py   ->  frontend/stations.json
"""
import json
import math
import urllib.request
from datetime import datetime, timezone

from common import ROOT
from fetch_tn import DISTRICTS

OUT = ROOT / "frontend" / "stations.json"
API = ("https://aviationweather.gov/api/data/metar"
       "?ids=VOMM,VOMD,VOCB,VOTR,VOTK,VOSM,VOPC,VOCL,VOTV&format=json")

# A reading from much further away says little about a district's weather.
MAX_KM = 120


def haversine(lat1, lon1, lat2, lon2):
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def main():
    req = urllib.request.Request(API, headers={"User-Agent": "tn-climate-student-project"})
    with urllib.request.urlopen(req, timeout=60) as r:
        raw = json.load(r)

    stations = []
    for s in raw:
        if s.get("temp") is None or s.get("lat") is None:
            continue
        name = (s.get("name") or "").split(",")[0].replace(" Arpt", "").replace(" Intl", "")
        stations.append({
            "id": s["icaoId"], "name": name.strip(),
            "lat": float(s["lat"]), "lon": float(s["lon"]),
            "temp": round(float(s["temp"]), 1),
            "dewp": None if s.get("dewp") is None else round(float(s["dewp"]), 1),
            "wind": s.get("wspd"),
            "at": s.get("reportTime"),
        })

    # Nearest reporting station for each district, when one is close enough.
    nearest = {}
    for name, lat, lon in DISTRICTS:
        best, best_km = None, None
        for st in stations:
            km = haversine(lat, lon, st["lat"], st["lon"])
            if best_km is None or km < best_km:
                best, best_km = st, km
        if best and best_km <= MAX_KM:
            nearest[name] = {"id": best["id"], "name": best["name"],
                             "km": round(best_km), "temp": best["temp"]}

    OUT.write_text(json.dumps({
        "fetched": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "stations": stations,
        "nearest": nearest,
    }, separators=(",", ":")), encoding="utf-8")

    print(f"wrote {OUT}  ({len(stations)} stations, {len(nearest)}/{len(DISTRICTS)} "
          f"districts within {MAX_KM} km)")
    for st in sorted(stations, key=lambda x: x["name"]):
        print(f"  {st['name']:<22} {st['temp']:5.1f} C   {st['at']}")


if __name__ == "__main__":
    main()

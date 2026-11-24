"""Inline data.json into template.html to produce a self-contained index.html.

Keeping the data inline means the dashboard opens straight from the filesystem
with no web server, which browsers otherwise block for a local fetch().

    python frontend/build.py
"""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

template = (HERE / "template.html").read_text(encoding="utf-8")
raw = (HERE / "data.json").read_text(encoding="utf-8")

# Validate before embedding, so a broken export fails here and not in the browser.
data = json.loads(raw)
required = {"state", "districts", "seasonRain", "heatmap", "heat", "stats"}
missing = required - set(data)
if missing:
    raise SystemExit(f"data.json is missing: {sorted(missing)}")

# </script> inside JSON would close the tag early.
safe = raw.replace("</", "<\\/")

# A snapshot of the station observations travels with the page so it works from
# the filesystem; the deployed copy refreshes itself from stations.json.
stations_path = HERE / "stations.json"
stations_raw = stations_path.read_text(encoding="utf-8") if stations_path.exists() else "null"
template = template.replace("__STATIONS__", stations_raw.replace("</", "<\/"))

if "__DATA__" not in template:
    raise SystemExit("template.html has no __DATA__ placeholder")
out = HERE / "index.html"
out.write_text(template.replace("__DATA__", safe), encoding="utf-8")
print(f"wrote {out}  ({out.stat().st_size / 1024:.0f} KB, "
      f"{len(data['districts'])} districts inlined)")

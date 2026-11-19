# Climate Trends Explorer — web dashboard

A self-contained dashboard of the project's results: warming curve, anomalies,
country and latitude trends, a month x decade heatmap, the engine benchmark, and
a searchable explorer for all 3,510 cities.

## Open it

Double-click `index.html`. No web server, no internet connection needed — the
result data is inlined into the page, so it works offline during a demo.

## Rebuild it after rerunning the pipeline

```bash
.venv\Scripts\python src/export_web.py   # result tables -> frontend/data.json
.venv\Scripts\python frontend/build.py   # data.json + template.html -> index.html
```

| File | Role |
|---|---|
| `template.html` | The page: markup, styles, charts. Edit this one. |
| `data.json` | Exported result tables (176 KB), written by `src/export_web.py`. |
| `index.html` | Generated. `template.html` with the data inlined — do not edit by hand. |
| `build.py` | Inlines `data.json` into `template.html`. |

## Notes

- Charts use Chart.js from a CDN, so they need internet the first time; everything
  else, including all the data, is in the file.
- The page follows the system light/dark theme and redraws its charts on a change.
- The city search accepts modern Indian names (Chennai, Mumbai, Kolkata, Bengaluru,
  Puducherry); the archive itself stores the historic ones.

## Live panel

The top section reads current conditions for all 38 Tamil Nadu districts from the
Open-Meteo forecast API — one request, no API key, no signup, refreshed every
10 minutes. This is the project's "velocity" demonstration: the historical archive
stops in 2013, but stations keep reporting.

It needs an internet connection, and it only works where the page is allowed to
make outside requests: opening `index.html` from the project folder works, while a
shared Claude artifact blocks it and shows a short explanation instead.

Endpoint used:

```
https://api.open-meteo.com/v1/forecast
  ?latitude=<38 comma-separated lats>&longitude=<38 lons>
  &current=temperature_2m,relative_humidity_2m,precipitation,wind_speed_10m
  &timezone=Asia/Kolkata
```

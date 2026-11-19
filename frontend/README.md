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

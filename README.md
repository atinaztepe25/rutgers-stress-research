# STRESS / FUTURE — Rutgers Student Research

IE 320 Engineering Statistics • Fall 2026. Independent student research application.

## Quick start (Windows)

1. Extract this ZIP into a folder. Install Python 3.11 or newer (check “Add Python to PATH” in the installer).
2. Open a terminal in this folder (File Explorer address bar: type `cmd`, Enter).
3. Run:

```bat
py -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python server.py
```

4. Open **http://localhost:8501** in your browser. Keep the terminal open. Press Ctrl+C to stop the server.

On macOS/Linux, substitute `python3 -m venv .venv` and `source .venv/bin/activate` for the first two commands. Everything else is identical. The included Plotly library is local; the app does not need a CDN or external AI service.

## What's included

- `server.py` — HTTP endpoints, SQLite storage, request validation, static web serving.
- `analysis_engine.py` — transparent scoring, descriptive statistics, t confidence intervals, paired t-tests, ANOVA, OLS models, aggregate chart data and percentiles.
- `reference.csv` — exactly 160 selected responses with group, academic standing and nine numerical items; email, timestamps and free-text major removed.
- `static/` — responsive HTML/CSS/JS UI and bundled Plotly library.
- `test_analysis.py` — regression/ANOVA/paired test and reference extraction reconciliation checks.
- `make_preview.py` — generates an offline demo from aggregate statistics (no raw records in the preview).
- `Dockerfile` — optional portable hosting build.

Run `python test_analysis.py` to reproduce the verification checks.

## Pages

Overview, interactive assessment, personalized results, research dashboard and methodology. The research dashboard has original/live dataset modes, academic group filtering, confidence intervals, paired comparisons, ANOVA, team-submitted regression, supplementary regression models, factor heatmaps and group regression comparisons. New responses are saved to `data/responses.sqlite3` and contribute to the live statistical analyses. The baseline CSV never changes. The app does not collect email or names. The standalone preview has no server, never saves submissions and cannot show live data; it is a demonstration of the same visual interface.

## Decisions and report reconciliation

The supplied selected-response PDF lists 160 observations: ECE 32, Finance 30, ISE 30, ME 30, SAS 38. The reference.csv extraction was checked against every printed row's calculated overall, short-term, long-term and difference columns, and against the pivot-table item means and group counts. The 206-response master is not used in statistical tests. The three schools are SOE, RBS (Finance subgroup), SAS.

The team's spreadsheet uses the mean of nine items for overall stress. This is retained in all reported analyses so the outputs match the team's supplied tests. Q9 is a comparative item, so the personal assessment instead uses the mean of the first eight items, with Q9 shown separately. Domain means use items 1–4 and 5–8; the 0–100 index is 25 × (eight-item mean − 1). The classification is provisional: eight-item mean > 3 = Under Stress, ≤ 3 = Stress-Free. The original files do not provide a validated cut-off, final questionnaire-development citations or a definitive scale anchor key. The 1–5 agreement anchors reflect the actual statement wording and should be verified by the team. The label Stress-Free means at/below the project threshold, not absence of stress. Confirm the scoring rule and questionnaire anchors with the team and professor before public deployment. Change the classification rule in `analysis_engine.py` and corresponding explanatory text in `static/app.js` if approved criteria change.

The supplied overall and group regressions use the nine-item overall mean as outcome and the first eight items as predictors. They reproduce the published numerical results but have mathematical overlap and should not be presented as independent evidence of causal drivers. The dashboard labels this clearly. Supplementary models use Q9 (comparative outcome), Q5 (job stability outcome; predictors Q6–Q8 + academic mean), and a simple regression of career mean on academic mean. The Q5/Q9 outcomes are ordinal; OLS is a course-level approximation. Group regression differences are exploratory, not formal interaction tests. The one-sample benchmark test compares the reported mean with 3; it is supplementary, not a clinical cutoff test.

## Hosting for submission

The instructor requires a working link. A local URL is not a public link. Deploy the folder to a web host supporting Python or Docker, configure the startup command `python server.py`, and use the host's assigned `PORT` variable. The Dockerfile uses a persistent `/data` location by default. Mount a persistent volume at `/data` or set `DATA_DIR` to a host-provided persistent directory so SQLite survives restarts. Use HTTPS, restrict administrative access, add appropriate request/rate limits and data retention controls, and obtain approval for collection of stress-related research responses. Do not publish the original source PDFs or identifiable data. Limit public access to aggregated dashboards; do not expose the database file or raw CSV as public downloads. This server is a lightweight course project, not a hardened production health system. The package has not been deployed to a public hosting service.

## Verification targets

- Overall (nine-item): mean 3.505555556; SD 0.770586703; 95% CI [3.38524, 3.62587].
- Academic mean 3.7375; career mean 3.3296875; paired t = 6.083356784, df 159.
- ANOVA: F = 2.796020788, df (4,155), p = .028087704.
- Team regression: R² = .978369030; intercept .111126808; group models reproduce the five supplied R² values.

These values match the analysis PDFs. Browser and local API were tested through a Python bridge because the build environment blocks direct browser navigation to local servers. The submitted form was saved in a temporary test database; no test submission is included in the packaged dataset.

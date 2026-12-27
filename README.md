# TV App Viewing Analytics

Programming and curation calls for Smart TV apps often lean on dashboards that blend reach and attention into one "engagement" number, on logs that still contain TVs left on and test units. This tool keeps reach and attention apart, runs every metric behind a quality gate, and turns the results into recommendations a person can accept or reject, each with its evidence and a confidence label.

Independent work inspired by a problem I owned on LG's webOS Smart TV platform. It runs on seeded synthetic data for one fictional app. It contains no LG data, code, or numbers.

**Live demo:** [deokhwajeong.github.io/demos/viewing-analytics](https://deokhwajeong.github.io/demos/viewing-analytics/) (every number on the page is produced by this tool)

**Tableau Public:** [four decision dashboards](https://public.tableau.com/app/profile/deokhwa.jeong/viz/TVViewingInsights/1Cleanthelogs) built from the CSV export below: clean the logs, time slots, curation, send-to-phone, each with its decision and where it can be wrong.

## What it does

1. **Generates** seeded viewing logs: sessions with start time, minutes, show, live flag, entry shelf, detail view, and send-to-phone events. It plants the patterns to find and the noise to survive.
2. **Quality gate** removes whole devices whose logs do not describe a person watching, and reports which rule removed how many devices and how much viewing time.
3. **Measures**, on gated data only:
   - reach (unique devices) and attention (average minutes per session) by weekday and hour, as separate grids
   - each show placed by reach and attention: headline, hidden gem, wide but shallow, niche
   - heavy viewers, defined by return visits across days
   - the funnel from shelf impression to entry, detail view, and a link sent to the viewer's phone
4. **Recommends** time-slot programming, curation changes, a heavy-viewer program, and a send-to-phone fix, each with evidence and confidence.
5. **Exports** `dashboard.json` (aggregates only) and `report.md`, and on request Tableau-ready CSV files.

## Quickstart

```bash
python -m tv_viewing_insights --out out
```

```bash
pip install pytest ruff && pytest -q
```

Python 3.10+, standard library only. 53 tests.

## Tableau export

```bash
python -m tv_viewing_insights --out out --tableau tableau_data
```

Writes `daily_reach.csv`, `gate.csv` (what each gate rule removed), `kpis.csv` (headline numbers), `slots.csv` (weekday x hour reach and attention, with a weekday sort order), `shows.csv` (reach, minutes, quadrant, confidence), `funnel.csv` (each step's share of impressions), and `sessions.csv`: one row per session with the gate's verdict and the viewer type. No file carries a device column, so a public dashboard keeps the same privacy rule as the tool.

## Key decisions

| Decision | Why | Ruled out |
| --- | --- | --- |
| Reach and attention stay separate metrics | The slot or show that draws the most devices is often not the one people stay with; a blended score hides exactly that | One engagement score |
| Gate before any metric, and exclude devices whole | A TV left on or a test unit distorts every average and target list it touches | Trimming individual long sessions |
| Heavy viewers defined by return days, then session count | Minutes reward a TV left on; return visits reward people | Top devices by minutes |
| Shows below k devices are dropped, and grid cells below k are suppressed (k = 10) | A small cell can point at one household | Publishing every cell |
| Device ids never leave the analysis; a keyed hash is available when a stable pseudonym is needed | The dashboard needs patterns, not people | Raw ids in exports |
| Output is a recommendation with evidence and confidence | Programming and shelf changes have owners; the tool informs them | Changing the schedule automatically |

More in [docs/decision-log.md](docs/decision-log.md).

## Where it can be wrong

Log time is not attention. A TV left on counts as viewing and a test unit logs thousands of sessions, so the gate removes them before any average or target list, and heavy viewers are defined by return visits, not minutes. The gate's thresholds are themselves a judgment: a real viewer who leaves a show running for three hours is excluded too. The exclusion report shows the cost of each rule so the thresholds can be argued with numbers.

## Layout

```
tv_viewing_insights/
  generate.py   seeded synthetic logs with planted patterns and noise
  quality.py    quality gate and exclusion report
  privacy.py    keyed pseudonyms and small-cell suppression
  metrics.py    reach and attention grids, show quadrants, heavy viewers, funnel
  recommend.py  findings to recommendations with evidence and confidence
  pipeline.py   end-to-end run and exports
  export_tableau.py  Tableau-ready CSV files (aggregates, plus sessions with no device column)
tests/          53 tests
docs/           decision log
```

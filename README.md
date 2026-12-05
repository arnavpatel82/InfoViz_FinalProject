# NYC Budget Explorer

## Run locally

Serve the project folder with a local web server (rather than opening
`index.html` directly), then open the displayed local URL in a browser. The
dashboard uses `fetch` through D3 to load its CSV.

## Data model

- `data/agency_unit_year_top9_other.csv` is the pre-cleaning source: it
  contains the top nine appropriation units plus an Other aggregate for each
  agency, fiscal year, and publication snapshot.
- `data/agency_unit_year_top9_other_latest.csv` is the dashboard data source.
  `data_prep/process_3.py` keeps only the newest revision for each normalized
  agency/fiscal-year pair, leaving at most ten unit rows per pair.
- `js/data.js` loads that file once, keeps the newest publication per fiscal
  year, and derives agency totals by summing the unit rows. That one model is
  passed to every chart module.
- `data/agency_year_totals.csv` is retained as a preparation/checking artifact;
  the dashboard does not need to fetch it separately.

## Interaction flow

1. The fiscal-year selector changes the treemap's agency snapshot.
2. Clicking an agency selects it; clicking it again or using Clear agency
   selection removes the selection.
3. The selected agency filters the trend and appropriation views. The latter
   two are deliberately scaffolded with empty states until their encodings are
   finalized.

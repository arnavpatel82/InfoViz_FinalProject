# NYC Budget Explorer

- `data/agency_unit_year_top9_other_latest.csv` is the dashboard data source.
- `js/data.js` loads that file once, keeps the newest publication per fiscal
  year, and derives agency totals by summing the unit rows. That one model is
  passed to every chart module.

## Interaction flow

1. The fiscal-year selector changes the treemap's agency snapshot.
2. Clicking an agency selects it; clicking it again or using Clear agency
   selection removes the selection.
3. The selected agency filters the trend and appropriation views. The latter
   two are deliberately scaffolded with empty states until their encodings are
   finalized.

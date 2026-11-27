# Architecture

```
app.py (Streamlit UI)  ->  dashboard/metrics.py (pure logic)  ->  dashboard/data.py (generator)
```

## Why the logic is separate from the UI
Streamlit re-runs the whole script on every click, which makes UI code awkward to test. All decisions live in `dashboard/metrics.py` as plain functions that take and return DataFrames, numbers or Plotly figures:

| Function | Purpose |
|---|---|
| `load_data` / `validate` | read a CSV or generate synthetic data; reject bad files with a clear message |
| `Filters` / `apply_filters` | date range plus optional region, channel, category, segment (empty = all) |
| `previous_window` | the period of equal length just before the selected one, for comparisons |
| `kpis` / `kpi_deltas` | revenue, orders, units, average order, discount given, and percent change |
| `fig_*` | Plotly figures; each returns a clear "No data" figure instead of failing on empty input |

`app.py` only wires widgets to these functions. It is covered by Streamlit's `AppTest`, which runs the script without a browser.

## Decisions
- **Filters are immutable** (`frozen=True`), so a filter object can safely be reused for the previous-period comparison.
- **Empty selection means "all"**, so the page starts fully open and filters only narrow it.
- **Changes are compared with the previous period of the same length** and are hidden (not shown as 0%) when there is no earlier data.
- **Uploaded files are validated** (required columns, valid dates, non-negative revenue) and errors are shown in the page instead of a stack trace.
- **Synthetic data** comes from a seeded generator; the page says so in a banner.

## Limits
- The whole table is held in memory; fine for hundreds of thousands of rows, not for millions.
- Dates are parsed leniently; day-first and month-first formats can be confused in uploaded files.
- No authentication: do not put private data on a public deployment.

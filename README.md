# Sales Dashboard

An interactive sales dashboard built with Streamlit and Plotly: filter by period, region, channel, category and segment, and watch the KPIs and charts update. Use the built-in demo data or upload your own CSV.

![CI](https://github.com/dialarblack237/sales-dashboard/actions/workflows/ci.yml/badge.svg)
![Python 3.13](https://img.shields.io/badge/python-3.13-blue)
![Streamlit 1.67](https://img.shields.io/badge/streamlit-1.67-ff4b4b)
![License: MIT](https://img.shields.io/badge/license-MIT-green)

![Dashboard screenshot](docs/screenshot.png)

> **The demo data is SYNTHETIC.** It comes from a seeded generator, not a real business, and the page says so in a banner.

## Features

- Four KPIs: revenue, orders, average order, discount given, with percent change against the previous period of the same length.
- Filters: date range, region, channel, category, segment, and day/week/month grouping.
- Five interactive Plotly charts: revenue trend, category, channel share, region, top 10 products.
- Upload your own CSV, with clear error messages for missing columns or bad dates.
- Download the filtered orders as CSV.
- Friendly "no orders match" message instead of an empty or broken page.
- 28 automated tests, including Streamlit `AppTest` runs of the real page.

## Tech Stack

Python 3.13, Streamlit 1.67.0, Plotly 7.2.0, pandas 3.1.1, numpy 2.5.5, pytest 9.2.0, GitHub Actions.

## Project Structure

```
sales-dashboard/
├── app.py                 # Streamlit page (widgets only)
├── dashboard/
│   ├── metrics.py         # loading, filters, KPIs, Plotly figures (pure, tested)
│   └── data.py            # seeded SYNTHETIC data generator
├── tests/
│   ├── test_metrics.py    # logic tests
│   └── test_app.py        # Streamlit AppTest UI tests
├── docs/                  # architecture.md, screenshot.png
├── .streamlit/config.toml
├── .github/workflows/ci.yml
└── requirements.txt
```

## Quick Start

```bash
git clone https://github.com/dialarblack237/sales-dashboard.git
cd sales-dashboard
python -m venv .venv && source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Then open http://localhost:8501.

## Using your own data

Upload a CSV in the sidebar with these columns:
`order_id, order_date, region, channel, segment, category, product, quantity, unit_price, discount, revenue`

`discount` is a fraction (0.10 = 10%) and `revenue` is the amount paid after discount.

## How it works

`app.py` only connects widgets to functions in `dashboard/metrics.py`, which take and return plain DataFrames and figures. That is why the logic can be unit-tested without a browser. See [docs/architecture.md](docs/architecture.md).

## Running tests

```bash
python -m pytest
```

Result when written: `28 passed`. The app was also started headless and answered HTTP 200, and a region filter was checked in a real browser.

## Roadmap

- [ ] Deploy a public demo (Streamlit Community Cloud)
- [ ] Date-format option for uploaded files (day-first / month-first)
- [ ] Forecast chart (see the planned Prediction Model project)
- [ ] Test on more Python versions in CI (only 3.13 verified so far)

## Author

**Alvares Arcel DIFFOUO**, Douala, Cameroon. GitHub: [@dialarblack237](https://github.com/dialarblack237)

License: MIT (2026).

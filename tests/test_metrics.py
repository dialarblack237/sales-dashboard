import io

import pandas as pd
import pytest

from dashboard import metrics as M
from dashboard.data import generate_sales


def make(rows):
    cols = ["order_date", "region", "channel", "segment", "category", "product", "quantity", "unit_price",
            "discount", "revenue"]
    df = pd.DataFrame(rows, columns=cols)
    df.insert(0, "order_id", [f"T{i}" for i in range(len(df))])
    df["order_date"] = pd.to_datetime(df["order_date"])
    return df


@pytest.fixture
def small():
    return make([
        ("2024-01-01", "Douala", "Shop", "Retail", "Food", "Rice", 2, 1000, 0.0, 2000),
        ("2024-01-02", "Douala", "Online", "Retail", "Food", "Oil", 1, 1000, 0.1, 900),
        ("2024-01-03", "Yaoundé", "Shop", "Wholesale", "Tech", "Phone", 10, 500, 0.0, 5000),
        ("2024-01-04", "Garoua", "Online", "Retail", "Tech", "Phone", 3, 1000, 0.0, 3000),
    ])


def flt(start, end, **kw):
    return M.Filters(pd.Timestamp(start), pd.Timestamp(end), **kw)


# ---- loading and validation
def test_load_synthetic_is_reproducible():
    assert M.load_data(None, 3).equals(M.load_data(None, 3))


def test_load_csv_from_file_object(small):
    buf = io.StringIO(small.to_csv(index=False))
    out = M.load_data(buf)
    assert len(out) == 4 and pd.api.types.is_datetime64_any_dtype(out["order_date"])


def test_load_rejects_missing_columns(small):
    with pytest.raises(ValueError, match="missing column"):
        M.load_data(io.StringIO(small.drop(columns=["region"]).to_csv(index=False)))


def test_load_rejects_bad_dates(small):
    bad = small.copy()
    bad["order_date"] = bad["order_date"].astype(str)
    bad.loc[0, "order_date"] = "not a date"
    with pytest.raises(ValueError, match="not dates"):
        M.load_data(io.StringIO(bad.to_csv(index=False)))


def test_load_rejects_empty_and_negative(small):
    with pytest.raises(ValueError, match="empty"):
        M.load_data(io.StringIO(small.iloc[0:0].to_csv(index=False)))
    bad = small.copy()
    bad.loc[0, "revenue"] = -5
    with pytest.raises(ValueError):
        M.load_data(io.StringIO(bad.to_csv(index=False)))


# ---- filters
def test_date_filter_is_inclusive(small):
    assert len(M.apply_filters(small, flt("2024-01-02", "2024-01-03"))) == 2


def test_empty_selection_means_all(small):
    assert len(M.apply_filters(small, flt("2024-01-01", "2024-01-31"))) == 4


def test_filters_combine_with_and(small):
    out = M.apply_filters(small, flt("2024-01-01", "2024-01-31", regions=("Douala",), channels=("Online",)))
    assert list(out["product"]) == ["Oil"]


def test_filter_with_unknown_value_gives_empty(small):
    assert M.apply_filters(small, flt("2024-01-01", "2024-01-31", regions=("Atlantis",))).empty


def test_filters_reject_reversed_dates():
    with pytest.raises(ValueError):
        flt("2024-02-01", "2024-01-01")


def test_filtering_does_not_modify_input(small):
    before = small.copy()
    M.apply_filters(small, flt("2024-01-02", "2024-01-03", regions=("Douala",)))
    pd.testing.assert_frame_equal(before, small)


def test_previous_window_has_same_length_and_is_adjacent():
    f = flt("2024-03-01", "2024-03-10", regions=("Douala",))
    p = M.previous_window(f)
    assert p.end == pd.Timestamp("2024-02-29")
    assert (p.end - p.start).days == (f.end - f.start).days == 9
    assert p.regions == ("Douala",)


# ---- KPIs
def test_kpis_values(small):
    k = M.kpis(small)
    assert k["revenue"] == 10900 and k["orders"] == 4 and k["units"] == 16
    assert k["avg_order_value"] == pytest.approx(2725)
    assert k["discount_given_pct"] == pytest.approx(100 / 11000 * 100)  # list 11000, paid 10900


def test_kpis_on_empty_table_are_zero_not_errors(small):
    k = M.kpis(small.iloc[0:0])
    assert k == {"revenue": 0.0, "orders": 0, "units": 0, "avg_order_value": 0.0, "discount_given_pct": 0.0}


def test_pct_change():
    assert M.pct_change(110, 100) == pytest.approx(10)
    assert M.pct_change(50, 100) == pytest.approx(-50)
    assert M.pct_change(5, 0) is None


def test_kpi_deltas_none_without_previous_data(small):
    d = M.kpi_deltas(M.kpis(small), M.kpis(small.iloc[0:0]))
    assert all(v is None for v in d.values())


def test_format_xaf():
    assert M.format_xaf(950) == "950 XAF"
    assert M.format_xaf(12_500) == "12 500 XAF"
    assert M.format_xaf(2_500_000) == "2.5 M XAF"


# ---- series and figures
def test_revenue_series_by_frequency(small):
    assert M.revenue_series(small, "Month").iloc[0] == 10900
    assert M.revenue_series(small, "Day").sum() == 10900
    assert len(M.revenue_series(small, "Day")) == 4


def test_revenue_series_rejects_unknown_frequency(small):
    with pytest.raises(ValueError):
        M.revenue_series(small, "Fortnight")


def test_top_n_sorted_and_limited(small):
    s = M.top_n(small, "product", 2)
    assert list(s.index) == ["Phone", "Rice"] and s["Phone"] == 8000


def test_figures_have_data_and_survive_empty_input(small):
    df = generate_sales(1, end="2024-03-31")
    for fig in (M.fig_trend(df), M.fig_bar(df, "region", "R"), M.fig_channel_share(df)):
        assert len(fig.data) == 1
    empty = df.iloc[0:0]
    for fig in (M.fig_trend(empty), M.fig_bar(empty, "region", "R"), M.fig_channel_share(empty)):
        assert len(fig.data) == 0 and fig.layout.annotations[0].text == "No data for these filters"


def test_generated_totals_are_consistent():
    df = generate_sales(9, end="2024-06-30")
    assert M.kpis(df)["revenue"] == df["revenue"].sum()
    assert M.revenue_series(df, "Week").sum() == df["revenue"].sum()

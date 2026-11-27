"""Pure, testable logic behind the dashboard: loading, filtering, KPIs and Plotly figures."""

from __future__ import annotations

import warnings
from dataclasses import dataclass, field
from typing import IO

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from .data import generate_sales

REQUIRED = ("order_id", "order_date", "region", "channel", "segment", "category", "product",
            "quantity", "unit_price", "discount", "revenue")
FREQUENCIES = {"Day": "D", "Week": "W-MON", "Month": "MS"}
PALETTE = ["#0b6fb3", "#e69f00", "#2a9d8f", "#9b5de5", "#6c757d", "#d1495b"]


def validate(df: pd.DataFrame) -> None:
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"missing column(s): {', '.join(missing)}")
    if df.empty:
        raise ValueError("the table is empty")
    if (df["revenue"] < 0).any() or (df["quantity"] <= 0).any():
        raise ValueError("revenue must be >= 0 and quantity > 0")


def load_data(source: str | IO | None = None, seed: int = 42) -> pd.DataFrame:
    """Load a CSV (path or file object) or, with no source, generate SYNTHETIC data."""
    if source is None:
        df = generate_sales(seed)
    else:
        df = pd.read_csv(source)
        if "order_date" in df.columns:
            with warnings.catch_warnings():  # mixed date formats are tolerated; bad values are rejected below
                warnings.simplefilter("ignore", UserWarning)
                df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
            if df["order_date"].isna().any():
                raise ValueError("order_date contains values that are not dates")
    validate(df)
    return df.reset_index(drop=True)


@dataclass(frozen=True)
class Filters:
    start: pd.Timestamp
    end: pd.Timestamp
    regions: tuple[str, ...] = field(default_factory=tuple)      # empty = all
    channels: tuple[str, ...] = field(default_factory=tuple)
    categories: tuple[str, ...] = field(default_factory=tuple)
    segments: tuple[str, ...] = field(default_factory=tuple)

    def __post_init__(self):
        if pd.Timestamp(self.end) < pd.Timestamp(self.start):
            raise ValueError("end date is before start date")


def apply_filters(df: pd.DataFrame, f: Filters) -> pd.DataFrame:
    mask = (df["order_date"] >= pd.Timestamp(f.start)) & (df["order_date"] <= pd.Timestamp(f.end))
    for column, values in (("region", f.regions), ("channel", f.channels),
                           ("category", f.categories), ("segment", f.segments)):
        if values:
            mask &= df[column].isin(values)
    return df[mask]


def previous_window(f: Filters) -> Filters:
    """Same filters, shifted to the window of equal length that ends the day before `start`."""
    length = pd.Timestamp(f.end) - pd.Timestamp(f.start) + pd.Timedelta(days=1)
    end = pd.Timestamp(f.start) - pd.Timedelta(days=1)
    return Filters(end - length + pd.Timedelta(days=1), end, f.regions, f.channels, f.categories, f.segments)


def kpis(df: pd.DataFrame) -> dict:
    orders = int(len(df))
    revenue = float(df["revenue"].sum())
    list_value = float((df["quantity"] * df["unit_price"]).sum())
    return {
        "revenue": revenue,
        "orders": orders,
        "units": int(df["quantity"].sum()),
        "avg_order_value": revenue / orders if orders else 0.0,
        "discount_given_pct": (1 - revenue / list_value) * 100 if list_value else 0.0,
    }


def pct_change(current: float, previous: float) -> float | None:
    """Percent change, or None when there is nothing to compare with."""
    return None if not previous else (current / previous - 1) * 100


def kpi_deltas(current: dict, previous: dict) -> dict:
    return {k: pct_change(current[k], previous[k]) for k in ("revenue", "orders", "units", "avg_order_value")}


def format_xaf(value: float) -> str:
    if abs(value) >= 1e6:
        return f"{value / 1e6:,.1f} M XAF"
    return f"{value:,.0f} XAF".replace(",", " ")


def revenue_series(df: pd.DataFrame, freq: str = "Month") -> pd.Series:
    if freq not in FREQUENCIES:
        raise ValueError(f"freq must be one of {list(FREQUENCIES)}")
    if df.empty:
        return pd.Series(dtype=float, name="revenue")
    return df.set_index("order_date")["revenue"].resample(FREQUENCIES[freq]).sum()


def top_n(df: pd.DataFrame, column: str, n: int = 10) -> pd.Series:
    return df.groupby(column)["revenue"].sum().sort_values(ascending=False).head(n)


def _empty(title: str) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(title=title, annotations=[dict(text="No data for these filters", showarrow=False,
                                                     x=0.5, y=0.5, xref="paper", yref="paper")])
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    return fig


def fig_trend(df: pd.DataFrame, freq: str = "Month") -> go.Figure:
    s = revenue_series(df, freq)
    if s.empty:
        return _empty("Revenue over time")
    fig = px.line(x=s.index, y=s.values, markers=freq == "Month", color_discrete_sequence=PALETTE,
                  labels={"x": freq, "y": "Revenue (XAF)"}, title=f"Revenue per {freq.lower()}")
    fig.update_layout(margin=dict(t=50, l=10, r=10, b=10))
    return fig


def fig_bar(df: pd.DataFrame, column: str, title: str, n: int = 10) -> go.Figure:
    s = top_n(df, column, n)
    if s.empty:
        return _empty(title)
    fig = px.bar(x=s.values, y=s.index, orientation="h", color_discrete_sequence=PALETTE,
                 labels={"x": "Revenue (XAF)", "y": ""}, title=title)
    fig.update_yaxes(autorange="reversed")
    fig.update_layout(margin=dict(t=50, l=10, r=10, b=10))
    return fig


def fig_channel_share(df: pd.DataFrame) -> go.Figure:
    s = top_n(df, "channel", 10)
    if s.empty:
        return _empty("Revenue by channel")
    fig = px.pie(values=s.values, names=s.index, hole=0.5, color_discrete_sequence=PALETTE,
                 title="Revenue by channel")
    fig.update_layout(margin=dict(t=50, l=10, r=10, b=10))
    return fig

"""Seeded generator of SYNTHETIC sales data (same generator as the sales-analysis project).

Patterns (growth, seasonality, weekday effect, regional mix, discounts, online growth)
are built in on purpose. Nothing here describes a real business.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

CATALOGUE = {  # category -> {product: base unit price in XAF}
    "Groceries": {"Rice 25kg": 14500, "Cooking oil 5L": 7500, "Sugar 1kg": 900, "Tomato paste": 500},
    "Electronics": {"Smartphone case": 2500, "Phone charger": 3500, "Bluetooth speaker": 12000, "LED bulb": 1200},
    "School supplies": {"Notebook A4": 600, "School bag": 8000, "Pens pack": 1000, "Geometry set": 1500},
    "Household": {"Plastic bucket": 2000, "Cooking pot": 9000, "Bedsheet": 6500, "Mosquito net": 5000},
}
CATEGORIES = list(CATALOGUE)
REGIONS = ["Douala", "Yaoundé", "Bafoussam", "Garoua", "Bamenda", "Other"]
REGION_WEIGHTS = np.array([0.32, 0.28, 0.10, 0.08, 0.09, 0.13])
CHANNELS = ["Shop", "WhatsApp", "Online"]
SEGMENTS = ["Retail", "Business", "Wholesale"]
DISCOUNTS = [0.0, 0.05, 0.10, 0.15]
COLUMNS = ["order_id", "order_date", "region", "channel", "segment", "category", "product",
           "quantity", "unit_price", "discount", "revenue"]
WEEKDAY_FACTOR = np.array([0.90, 0.92, 0.95, 1.00, 1.15, 1.35, 0.75])  # Mon..Sun


def _category_weights(month: int) -> np.ndarray:
    w = np.array([0.38, 0.24, 0.20, 0.18])
    if month in (8, 9):
        w[2] *= 2.6  # back to school
    if month == 12:
        w[1] *= 1.5  # year-end gifts
        w[0] *= 1.3
    return w / w.sum()


def generate_sales(seed: int = 42, start: str = "2024-01-01", end: str = "2025-12-31",
                   daily_base: float = 14.0) -> pd.DataFrame:
    """Return a table of SYNTHETIC order lines, one row per order."""
    if pd.Timestamp(end) < pd.Timestamp(start):
        raise ValueError("end must not be before start")
    if daily_base <= 0:
        raise ValueError("daily_base must be positive")
    rng = np.random.default_rng(seed)
    days = pd.date_range(start, end, freq="D")
    t = np.arange(len(days)) / 365.0
    season = np.where(days.month == 12, 1.25, np.where(np.isin(days.month, (8, 9)), 1.15, 1.0))
    lam = daily_base * (1 + 0.18 * t) * season * WEEKDAY_FACTOR[days.day_of_week]
    counts = rng.poisson(lam)
    dates = np.repeat(days.to_numpy(), counts)
    n = len(dates)
    months = pd.DatetimeIndex(dates).month.to_numpy()
    year_pos = (pd.DatetimeIndex(dates) - days[0]).days.to_numpy() / max(1, (days[-1] - days[0]).days)

    region = rng.choice(REGIONS, size=n, p=REGION_WEIGHTS / REGION_WEIGHTS.sum())
    p_online = 0.10 + 0.20 * year_pos          # online grows over time
    p_wa = 0.25
    u = rng.random(n)
    channel = np.where(u < p_online, "Online", np.where(u < p_online + p_wa, "WhatsApp", "Shop"))
    segment = rng.choice(SEGMENTS, size=n, p=[0.80, 0.15, 0.05])

    category = np.empty(n, dtype=object)
    for m in np.unique(months):
        idx = np.flatnonzero(months == m)
        category[idx] = rng.choice(CATEGORIES, size=len(idx), p=_category_weights(int(m)))
    product = np.empty(n, dtype=object)
    base = np.empty(n)
    for cat, items in CATALOGUE.items():
        idx = np.flatnonzero(category == cat)
        names = list(items)
        pick = rng.choice(len(names), size=len(idx))
        product[idx] = np.array(names, dtype=object)[pick]
        base[idx] = np.array([items[x] for x in names])[pick]

    qty = rng.geometric(0.45, size=n)
    qty = np.where(segment == "Wholesale", qty * rng.integers(5, 15, size=n), qty)
    qty = np.where(segment == "Business", qty * rng.integers(2, 5, size=n), qty)
    discount = rng.choice(DISCOUNTS, size=n, p=[0.70, 0.12, 0.12, 0.06])
    qty = qty + (discount > 0) * rng.integers(0, 3, size=n)  # discounts nudge quantity up
    unit_price = np.maximum(50, np.round(base * rng.normal(1.0, 0.04, size=n) / 50) * 50)
    revenue = np.round(qty * unit_price * (1 - discount))

    df = pd.DataFrame({
        "order_id": [f"S{i:06d}" for i in range(1, n + 1)],
        "order_date": pd.to_datetime(dates), "region": region, "channel": channel,
        "segment": segment, "category": category, "product": product,
        "quantity": qty.astype(int), "unit_price": unit_price.astype(int),
        "discount": discount, "revenue": revenue.astype(int),
    })
    return df[COLUMNS]

"""Interactive sales dashboard (Streamlit). Run: streamlit run app.py"""

import pandas as pd
import streamlit as st

from dashboard import metrics as M

st.set_page_config(page_title="Sales Dashboard", page_icon="📊", layout="wide")


@st.cache_data(show_spinner=False)
def synthetic(seed: int) -> pd.DataFrame:
    return M.load_data(None, seed)


st.title("Sales Dashboard")

with st.sidebar:
    st.header("Data")
    upload = st.file_uploader("Your CSV (optional)", type="csv",
                              help="Columns: " + ", ".join(M.REQUIRED))
    seed = st.number_input("Synthetic data seed", min_value=0, value=42, step=1, disabled=upload is not None)

try:
    df = M.load_data(upload) if upload is not None else synthetic(int(seed))
except (ValueError, pd.errors.ParserError, UnicodeDecodeError) as exc:
    st.error(f"Could not read this file: {exc}")
    st.stop()

if upload is None:
    st.info("Showing SYNTHETIC demo data from a seeded generator, not a real business.")

lo, hi = df["order_date"].min().date(), df["order_date"].max().date()
with st.sidebar:
    st.header("Filters")
    picked = st.date_input("Period", value=(lo, hi), min_value=lo, max_value=hi)
    if not (isinstance(picked, tuple) and len(picked) == 2):
        st.warning("Pick a start and an end date.")
        st.stop()
    regions = st.multiselect("Region", sorted(df["region"].unique()))
    channels = st.multiselect("Channel", sorted(df["channel"].unique()))
    categories = st.multiselect("Category", sorted(df["category"].unique()))
    segments = st.multiselect("Segment", sorted(df["segment"].unique()))
    freq = st.radio("Time grouping", list(M.FREQUENCIES), index=2, horizontal=True)

flt = M.Filters(pd.Timestamp(picked[0]), pd.Timestamp(picked[1]),
                tuple(regions), tuple(channels), tuple(categories), tuple(segments))
view = M.apply_filters(df, flt)
prev = M.apply_filters(df, M.previous_window(flt))

if view.empty:
    st.warning("No orders match these filters. Widen the period or clear some filters.")
    st.stop()

cur, old = M.kpis(view), M.kpis(prev)
delta = M.kpi_deltas(cur, old)


def d(key):
    return None if delta[key] is None else f"{delta[key]:+.1f}%"


c1, c2, c3, c4 = st.columns(4)
c1.metric("Revenue", M.format_xaf(cur["revenue"]), d("revenue"))
c2.metric("Orders", f"{cur['orders']:,}", d("orders"))
c3.metric("Average order", M.format_xaf(cur["avg_order_value"]), d("avg_order_value"))
c4.metric("Discount given", f"{cur['discount_given_pct']:.1f}%")
st.caption("Changes compare with the previous period of the same length (same filters).")

st.plotly_chart(M.fig_trend(view, freq), use_container_width=True)
left, right = st.columns(2)
left.plotly_chart(M.fig_bar(view, "category", "Revenue by category"), use_container_width=True)
right.plotly_chart(M.fig_channel_share(view), use_container_width=True)
left, right = st.columns(2)
left.plotly_chart(M.fig_bar(view, "region", "Revenue by region"), use_container_width=True)
right.plotly_chart(M.fig_bar(view, "product", "Top 10 products", 10), use_container_width=True)

with st.expander(f"Orders ({len(view):,} rows)"):
    st.dataframe(view.sort_values("order_date", ascending=False).head(500), use_container_width=True)
    st.download_button("Download filtered data (CSV)", view.to_csv(index=False).encode("utf-8"),
                       file_name="filtered_sales.csv", mime="text/csv")

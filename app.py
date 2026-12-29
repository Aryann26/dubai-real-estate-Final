import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Dubai Real Estate Yield Engine", layout="wide")

st.title("🏙️ Dubai Real Estate & Net Rental Yield Analyzer")
st.markdown("Built with official **Dubai Land Department (DLD)** open transaction data. Showing ready flat and villa sales only.")

@st.cache_data
def load_data():
    df = pd.read_csv("data/dld_transactions.csv")
    df.columns = [c.strip().lower() for c in df.columns]

    # Keep only ready residential sales (flats and villas)
    df = df[
        (df["group_en"] == "Sales")
        & (df["is_offplan_en"] == "Ready")
        & (df["prop_sb_type_en"].isin(["Flat", "Villa"]))
    ]

    # Auto-detect price, area size, and community columns across DLD formats
    price_candidates = ["actual_worth", "trans_value", "amount", "worth", "sale_value", "price"]
    size_candidates = ["procedure_area", "actual_area", "area_sqm", "size", "built_up_area"]
    area_candidates = ["area_name_en", "area_en", "area", "community", "master_project_en"]

    price_col = next((c for c in price_candidates if c in df.columns), None)
    size_col = next((c for c in size_candidates if c in df.columns), None)
    area_col = next((c for c in area_candidates if c in df.columns), None)

    if not (price_col and size_col and area_col):
        return df, list(df.columns)

    df = df.rename(columns={
        price_col: "price_aed",
        size_col: "area_sqm",
        area_col: "area"
    })

    df["price_aed"] = pd.to_numeric(df["price_aed"], errors="coerce")
    df["area_sqm"] = pd.to_numeric(df["area_sqm"], errors="coerce")
    df = df.dropna(subset=["price_aed", "area_sqm", "area"])
    df = df[(df["price_aed"] > 100000) & (df["area_sqm"] > 20)]

    df["area_sqft"] = df["area_sqm"] * 10.7639
    df["price_per_sqft"] = df["price_aed"] / df["area_sqft"]

    low, high = df["price_per_sqft"].quantile([0.01, 0.99])
    df = df[(df["price_per_sqft"] >= low) & (df["price_per_sqft"] <= high)]
    return df, None

try:
    df, missing_cols = load_data()
except FileNotFoundError:
    st.warning("⚠️ CSV not found at `data/dld_transactions.csv`.")
    st.stop()

if missing_cols:
    st.error("Found your CSV, but need to map its column names! Paste this list in chat:")
    st.write(missing_cols)
    st.stop()

st.sidebar.header("Investment & Yield Parameters")
top_areas = df["area"].value_counts().head(20).index.tolist()
selected_areas = st.sidebar.multiselect("Select Communities", top_areas, default=top_areas[:5])

gross_yield_est = st.sidebar.slider("Assumed Gross Rental Yield (%)", 4.0, 10.0, 7.0, 0.25)
service_charge_sqft = st.sidebar.number_input("Annual Service Charge (AED / sq.ft)", value=16.0, step=1.0)
dld_transfer_fee = 0.04

if not selected_areas:
    st.info("Select at least one community in the sidebar to see results.")
    st.stop()

filtered = df[df["area"].isin(selected_areas)].copy()

filtered["total_acquisition_cost"] = filtered["price_aed"] * (1 + dld_transfer_fee)
filtered["est_annual_rent"] = filtered["price_aed"] * (gross_yield_est / 100)
filtered["annual_service_cost"] = filtered["area_sqft"] * service_charge_sqft
filtered["net_annual_income"] = filtered["est_annual_rent"] - filtered["annual_service_cost"]
filtered["net_yield_pct"] = (filtered["net_annual_income"] / filtered["total_acquisition_cost"]) * 100

col1, col2, col3, col4 = st.columns(4)
col1.metric("Total Transactions", f"{len(filtered):,}")
col2.metric("Median Sale Price", f"AED {filtered['price_aed'].median() / 1e6:,.2f}M")
col3.metric("Median Price / sq.ft", f"AED {filtered['price_per_sqft'].median():,.0f}")
col4.metric("Median Net Yield", f"{filtered['net_yield_pct'].median():.2f}%")

st.subheader("Median Price per sq.ft vs. Net Rental Yield by Community")
summary = (
    filtered.groupby("area", as_index=False)
    .agg(
        transactions=("price_aed", "count"),
        median_psf=("price_per_sqft", "median"),
        median_net_yield=("net_yield_pct", "median"),
    )
    .sort_values("median_psf", ascending=False)
)

c1, c2 = st.columns(2)
with c1:
    fig_psf = px.bar(summary, x="area", y="median_psf", title="Median Price / sq.ft (AED)", color="median_psf")
    st.plotly_chart(fig_psf, use_container_width=True)

with c2:
    fig_yield = px.bar(summary, x="area", y="median_net_yield", title="Estimated Net Yield (%)", color="median_net_yield")
    st.plotly_chart(fig_yield, use_container_width=True)

st.subheader("Community Comparison Table")
st.dataframe(summary, use_container_width=True)

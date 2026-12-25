"""Local interactive view of the exported retail analysis."""
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
EXPORTS = ROOT / "powerbi/exports"
TABLES = ROOT / "reports/tables"

st.set_page_config(page_title="Retail performance", layout="wide")
st.title("Retail performance")

if not (EXPORTS / "sales_invoice.csv").exists():
    st.info("Generate the exports with run_pipeline.py before opening this dashboard.")
    st.stop()

@st.cache_data
def read_table(path, modified):
    return pd.read_csv(path)


def load(path):
    return read_table(str(path), path.stat().st_mtime_ns)


sales = load(EXPORTS / "sales_invoice.csv")
sales["Month"] = pd.to_datetime(sales["Month"])
page = st.sidebar.radio("Report page", ["Executive overview", "Commercial performance",
                                        "Transaction integrity", "Data quality"])

if page in ["Executive overview", "Commercial performance"]:
    months = sorted(sales["Month"].dt.strftime("%Y-%m-%d").unique())
    countries = sorted(sales["Country"].unique())
    selected_months = st.sidebar.multiselect("Months", months, default=months,
                                              format_func=lambda x: pd.Timestamp(x).strftime("%b %Y"))
    selected_countries = st.sidebar.multiselect("Countries", countries, default=countries)
    filtered = sales[sales["Month"].dt.strftime("%Y-%m-%d").isin(selected_months) & sales["Country"].isin(selected_countries)]
    if filtered.empty:
        st.info("Select at least one month and country with sales.")
        st.stop()
    revenue = filtered["ValidRevenue"].sum()
    invoices = filtered["InvoiceNo"].nunique()
    units = filtered["Units"].sum()
    merchandise = filtered.loc[filtered["TransactionCategory"] == "Merchandise - Provisional", "ValidRevenue"].sum()

    if page == "Executive overview":
        st.header("Executive overview")
        a, b, c, d = st.columns(4)
        a.metric("Valid transaction revenue", f"£{revenue:,.0f}")
        b.metric("Provisional merchandise", f"£{merchandise:,.0f}")
        c.metric("Unique invoices", f"{invoices:,}")
        d.metric("Average order value", f"£{revenue / invoices:,.2f}" if invoices else "Unavailable")
        st.caption("Valid revenue includes operational categories. December 2011 ends on the 9th.")
        st.subheader("Revenue by month")
        trend = filtered.groupby("Month")["ValidRevenue"].sum().sort_index()
        st.line_chart(trend)
        st.subheader("Revenue by country")
        st.bar_chart(filtered.groupby("Country")["ValidRevenue"].sum().nlargest(10))
    else:
        st.header("Commercial performance")
        a, b = st.columns(2)
        a.metric("Units", f"{units:,.0f}")
        b.metric("Weighted unit price", f"£{revenue / units:,.2f}" if units else "Unavailable")
        st.subheader("Revenue by transaction category")
        st.bar_chart(filtered.groupby("TransactionCategory")["ValidRevenue"].sum().sort_values(ascending=False))
        st.subheader("Country contribution")
        st.bar_chart(filtered.groupby("Country")["ValidRevenue"].sum().nlargest(10)
                     .sort_values(ascending=False))
        st.subheader("Historical product ranking")
        st.caption("Full dataset, including operational categories. This table does not use the sidebar filters.")
        st.dataframe(load(TABLES / "product_performance.csv").head(20), hide_index=True)
elif page == "Transaction integrity":
    st.header("Transaction integrity")
    st.caption("Full historical dataset. Matches are candidate relationships requiring independent confirmation.")
    matches = load(TABLES / "reversal_matching_summary.csv")
    st.subheader("Candidate pairs by review status")
    st.bar_chart(matches.groupby("MatchStatus")["MatchedPairs"].sum())
    st.dataframe(matches, hide_index=True)
    st.subheader("Candidate replacement lines")
    st.dataframe(load(TABLES / "probable_reissue_summary.csv"), hide_index=True)
    st.subheader("Manually reviewed relationships")
    st.dataframe(load(TABLES / "reissue_evidence_register.csv"), hide_index=True)
else:
    st.header("Data quality")
    st.caption("Full historical dataset. Quality flags can overlap.")
    quality = load(ROOT / "reports/data_quality_summary.csv")
    st.dataframe(quality, hide_index=True)
    st.subheader("Transaction classification")
    st.dataframe(load(TABLES / "transaction_category_summary.csv"), hide_index=True)

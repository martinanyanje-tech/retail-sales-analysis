"""Export Power BI fact tables from classified transaction lines."""
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent
MERCH = "Merchandise - Provisional"


def build_facts(df):
    valid = df["IsValidSale"].astype(str).str.lower().isin(["true", "1", "yes"])
    sales = df.loc[valid].copy()
    sales["InvoiceDate"] = pd.to_datetime(sales["InvoiceDate"], errors="raise")
    sales["Revenue"] = pd.to_numeric(sales["Revenue"], errors="raise")
    sales["Quantity"] = pd.to_numeric(sales["Quantity"], errors="raise")
    sales["Month"] = sales["InvoiceDate"].dt.to_period("M").dt.to_timestamp()
    sales["Country"] = sales["Country"].fillna("Unknown")
    sales["TransactionCategory"] = sales["TransactionCategory"].fillna("Unclassified")
    keys = ["Month", "Country", "TransactionCategory"]
    fact = sales.groupby(keys, dropna=False).agg(
        ValidRevenue=("Revenue", "sum"), Units=("Quantity", "sum"),
        LineCount=("InvoiceNo", "size")).reset_index()
    # Distinct invoice counts cannot be summed across categories. Keep invoice grain.
    invoices = sales.groupby(["InvoiceNo"] + keys, dropna=False).agg(
        ValidRevenue=("Revenue", "sum"), Units=("Quantity", "sum")).reset_index()
    if abs(fact["ValidRevenue"].sum() - sales["Revenue"].sum()) > 0.01:
        raise ValueError("Dashboard revenue does not reconcile")
    return fact, invoices


def main():
    df = pd.read_csv(ROOT / "data/classified_transactions.csv", dtype={"InvoiceNo": "string"})
    fact, invoices = build_facts(df)
    out = ROOT / "powerbi/exports"
    out.mkdir(parents=True, exist_ok=True)
    fact.to_csv(out / "sales_month_country_category.csv", index=False)
    invoices.to_csv(out / "sales_invoice.csv", index=False)
    for name in ["reversal_matching_summary", "transaction_category_summary",
                 "probable_reissue_summary", "reissue_evidence_register",
                 "country_performance", "product_performance", "monthly_performance"]:
        source = ROOT / "reports/tables" / f"{name}.csv"
        if source.exists():
            (out / source.name).write_bytes(source.read_bytes())


if __name__ == "__main__":
    main()

"""Executive metrics and matching sensitivity for the UCI retail data."""
from collections import defaultdict, deque
from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parent


def candidate_matches(df, window_days):
    """One-to-one FIFO matches, identified customers, strictly earlier sales."""
    work = df.loc[df.CustomerID.notna()].copy()
    work["AbsQuantity"] = work.Quantity.abs()
    keys = ["StockCode", "Description", "CustomerID", "AbsQuantity", "UnitPrice", "TransactionCategory"]
    for key in keys:
        work[key] = work[key].fillna("") if key in ("StockCode", "Description", "TransactionCategory") else work[key]
    sales = work.loc[work.IsValidSale & (work.Quantity > 0)].sort_values("InvoiceDate", kind="stable")
    cancels = work.loc[work.IsCancelled & (work.Quantity < 0) & (work.UnitPrice > 0)].sort_values("InvoiceDate", kind="stable")
    queues = defaultdict(deque)
    events = []
    for row in sales[keys + ["InvoiceDate", "Revenue"]].itertuples(index=False, name=None):
        events.append((pd.Timestamp(row[-2]), 0, row[:-2], row[-1]))
    for row in cancels[keys + ["InvoiceDate"]].itertuples(index=False, name=None):
        events.append((pd.Timestamp(row[-1]), 1, row[:-1], 0))
    events.sort(key=lambda event: (event[0], event[1]))
    count, value = 0, 0.0
    for date, kind, key, revenue in events:
        queue = queues[key]
        if kind == 0:
            queue.append((date, revenue))
            continue
        while queue and window_days is not None and date.value - queue[0][0].value > window_days * 86400 * 1_000_000_000:
            queue.popleft()
        if queue and queue[0][0] < date:
            _, amount = queue.popleft()
            count += 1
            value += amount
    return {"window_days": window_days, "pairs": count, "value_gbp": round(value, 2)}


def main():
    df = pd.read_csv(ROOT / "data/classified_transactions.csv", low_memory=False)
    df["InvoiceDate"] = pd.to_datetime(df.InvoiceDate)
    for flag in ["IsValidSale", "IsCancelled"]:
        df[flag] = df[flag].astype(str).str.lower().isin(["true", "1", "yes"])
    sales = df.loc[df.IsValidSale].copy()
    merch = sales.loc[sales.TransactionCategory == "Merchandise - Provisional"]
    known = sales.CustomerID.notna()
    order_values = sales.groupby("InvoiceNo").Revenue.sum()
    monthly = sales.groupby(sales.InvoiceDate.dt.to_period("M")).agg(
        revenue=("Revenue", "sum"), invoices=("InvoiceNo", "nunique"))
    prior, current = monthly.loc[pd.Period("2011-10")], monthly.loc[pd.Period("2011-11")]
    prior_aov, current_aov = prior.revenue / prior.invoices, current.revenue / current.invoices
    original = pd.read_csv(ROOT / "data/online_retail_original.csv", low_memory=False)
    # Duplicate sensitivity uses the same cleaning rules before duplicate removal.
    original["InvoiceNo"] = original.InvoiceNo.astype("string").str.strip()
    original["InvoiceDate"] = pd.to_datetime(original.InvoiceDate, errors="coerce")
    valid_original = (~original.InvoiceNo.str.startswith("C", na=False) & (original.Quantity > 0)
                      & (original.UnitPrice > 0) & original.InvoiceDate.notna())
    raw_revenue = (original.loc[valid_original, "Quantity"] * original.loc[valid_original, "UnitPrice"]).sum()
    results = {
        "valid_revenue_gbp": round(sales.Revenue.sum(), 2),
        "merchandise_revenue_gbp": round(merch.Revenue.sum(), 2),
        "operational_revenue_gbp": round(sales.Revenue.sum() - merch.Revenue.sum(), 2),
        "known_customer_revenue_gbp": round(sales.loc[known, "Revenue"].sum(), 2),
        "unknown_customer_revenue_gbp": round(sales.loc[~known, "Revenue"].sum(), 2),
        "known_customer_revenue_share_pct": round(100 * sales.loc[known, "Revenue"].sum() / sales.Revenue.sum(), 2),
        "median_invoice_gbp": round(order_values.median(), 2),
        "invoice_p90_gbp": round(order_values.quantile(.9), 2),
        "weighted_unit_price_gbp": round(sales.Revenue.sum() / sales.Quantity.sum(), 2),
        "revenue_before_dedup_gbp": round(raw_revenue, 2),
        "duplicate_revenue_difference_gbp": round(raw_revenue - sales.Revenue.sum(), 2),
        "october_november_2011": {
            "october_revenue_gbp": round(prior.revenue, 2),
            "november_revenue_gbp": round(current.revenue, 2),
            "october_invoices": int(prior.invoices),
            "november_invoices": int(current.invoices),
            "october_aov_gbp": round(prior_aov, 2),
            "november_aov_gbp": round(current_aov, 2),
            "volume_effect_gbp": round((current.invoices - prior.invoices) * prior_aov, 2),
            "aov_effect_gbp": round(current.invoices * (current_aov - prior_aov), 2),
        },
        "matching_sensitivity": [candidate_matches(df, days) for days in [1, 7, 30, None]],
    }
    output = ROOT / "reports/tables/executive_sensitivity.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()


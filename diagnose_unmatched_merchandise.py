from pathlib import Path
from bisect import bisect_left, bisect_right
import pandas as pd

ROOT = Path(__file__).resolve().parent

DATA_FILE = ROOT / "data" / "classified_transactions.csv"
UNMATCHED_FILE = ROOT / "data" / "unmatched_merchandise_cancellations.csv"

OUTPUT_FILE = ROOT / "data" / "unmatched_merchandise_diagnostics.csv"
SUMMARY_FILE = ROOT / "reports" / "tables" / "unmatched_merchandise_diagnostic_summary.csv"

print("Loading transaction data...")

df = pd.read_csv(DATA_FILE)
unmatched = pd.read_csv(UNMATCHED_FILE)

df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
unmatched["InvoiceDate"] = pd.to_datetime(unmatched["InvoiceDate"])

sales = df[
    (~df["InvoiceNo"].astype(str).str.startswith("C"))
    & (df["Quantity"] > 0)
    & (df["TransactionCategory"] == "Merchandise - Provisional")
].copy()

sales["AbsQuantity"] = sales["Quantity"].abs()
unmatched["AbsQuantity"] = unmatched["Quantity"].abs()

levels = {
    "Exact product, customer, quantity and price": [
        "StockCode", "Description", "CustomerID",
        "AbsQuantity", "UnitPrice"
    ],
    "Same product, customer and price; quantity differs": [
        "StockCode", "Description", "CustomerID", "UnitPrice"
    ],
    "Same product and customer; price may differ": [
        "StockCode", "Description", "CustomerID"
    ],
    "Same product; customer may differ": [
        "StockCode", "Description"
    ]
}

def prepare_keys(data, columns):
    for column in columns:
        data[column] = (
            data[column]
            .astype("object")
            .where(data[column].notna(), "__MISSING__")
        )

print("Building indexed sale lookups...")

indexes = {}

all_key_columns = set(
    column
    for columns in levels.values()
    for column in columns
)

prepare_keys(sales, all_key_columns)
prepare_keys(unmatched, all_key_columns)

for label, columns in levels.items():
    index = {}

    grouped = sales.groupby(columns, sort=False, dropna=False)

    for key, group in grouped:
        if not isinstance(key, tuple):
            key = (key,)

        dates = sorted(group["InvoiceDate"].tolist())
        index[key] = dates

    indexes[label] = index

print("Investigating unmatched cancellations...")

results = []

for row in unmatched.itertuples(index=False):
    diagnosis = "No matching product found in positive sales"
    timing = "No candidate found"

    for label, columns in levels.items():
        key = tuple(getattr(row, column) for column in columns)

        dates = indexes[label].get(key)

        if dates is None:
            continue

        cancellation_date = row.InvoiceDate

        earlier_count = bisect_left(dates, cancellation_date)
        through_same_time = bisect_right(dates, cancellation_date)

        has_earlier = earlier_count > 0
        has_same = through_same_time > earlier_count
        has_later = through_same_time < len(dates)

        diagnosis = label

        if has_earlier and has_later:
            timing = "Candidates before and after cancellation"
        elif has_earlier and has_same:
            timing = "Earlier and same-time candidates"
        elif has_earlier:
            timing = "Earlier sale candidate exists"
        elif has_same:
            timing = "Same-time sale candidate exists"
        elif has_later:
            timing = "Only later sale candidates exist"

        break

    results.append({
        "CancellationInvoice": row.InvoiceNo,
        "StockCode": row.StockCode,
        "Description": row.Description,
        "CustomerID": row.CustomerID,
        "Quantity": row.Quantity,
        "UnitPrice": row.UnitPrice,
        "CancellationDate": row.InvoiceDate,
        "CancellationValue": abs(row.Revenue),
        "Diagnosis": diagnosis,
        "CandidateTiming": timing
    })

diagnostics = pd.DataFrame(results)

summary = (
    diagnostics.groupby(["Diagnosis", "CandidateTiming"])
    .agg(
        Records=("CancellationInvoice", "size"),
        Value=("CancellationValue", "sum")
    )
    .reset_index()
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)

diagnostics.to_csv(OUTPUT_FILE, index=False)
summary.to_csv(SUMMARY_FILE, index=False)

print("\nUNMATCHED MERCHANDISE DIAGNOSTICS")
print("=" * 48)
print(f"Investigated records: {len(diagnostics):,}")
print(
    "Total value: £{:,.2f}".format(
        diagnostics["CancellationValue"].sum()
    )
)

print("\nDIAGNOSTIC SUMMARY")
print(summary.to_string(index=False))

print("\nOUTPUT FILES")
print(OUTPUT_FILE)
print(SUMMARY_FILE)
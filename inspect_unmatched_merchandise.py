from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent

DATA_FILE = ROOT / "data" / "classified_transactions.csv"
MATCH_FILE = ROOT / "data" / "reversal_matching_results.csv"
OUTPUT_FILE = ROOT / "data" / "unmatched_merchandise_cancellations.csv"

print("Loading transaction data...")

df = pd.read_csv(DATA_FILE)
matches = pd.read_csv(MATCH_FILE)

print("Preparing cancellation records...")

cancellations = df[
    df["InvoiceNo"].astype(str).str.startswith("C")
    & (df["Quantity"] < 0)
    & (df["TransactionCategory"] == "Merchandise - Provisional")
].copy()

cancellations["InvoiceNo"] = cancellations["InvoiceNo"].astype(str)
cancellations["AbsQuantity"] = cancellations["Quantity"].abs()

# Prepare matched cancellation records.
matched = matches.copy()
matched["InvoiceNo"] = matched["CancellationInvoice"].astype(str)
matched["CustomerID"] = matched["CancellationCustomerID"]
matched["AbsQuantity"] = matched["Quantity"].abs()

# Exact cancellation-line matching keys.
keys = [
    "InvoiceNo",
    "StockCode",
    "Description",
    "CustomerID",
    "AbsQuantity",
    "UnitPrice",
    "TransactionCategory"
]

# Normalize missing values consistently.
for column in keys:
    cancellations[column] = (
        cancellations[column]
        .astype("object")
        .where(cancellations[column].notna(), "__MISSING__")
    )

    matched[column] = (
        matched[column]
        .astype("object")
        .where(matched[column].notna(), "__MISSING__")
    )

# Give duplicate identical lines a unique occurrence number.
cancellations["_Occurrence"] = (
    cancellations.groupby(keys, dropna=False).cumcount()
)

matched["_Occurrence"] = (
    matched.groupby(keys, dropna=False).cumcount()
)

print("Identifying unmatched lines...")

matched_keys = matched[keys + ["_Occurrence"]].drop_duplicates()

result = cancellations.merge(
    matched_keys.assign(_Matched=True),
    on=keys + ["_Occurrence"],
    how="left",
    validate="one_to_one"
)

unmatched = result[result["_Matched"].isna()].copy()

unmatched["CancellationValue"] = unmatched["Revenue"].abs()

unmatched = unmatched.sort_values(
    "CancellationValue",
    ascending=False
)

# Remove temporary technical columns.
unmatched = unmatched.drop(
    columns=["_Occurrence", "_Matched"]
)

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
unmatched.to_csv(OUTPUT_FILE, index=False)

print("\nUNMATCHED MERCHANDISE CANCELLATIONS")
print("=" * 48)

print(f"Total merchandise cancellations: {len(cancellations):,}")
print(f"Matched cancellation lines: {len(cancellations) - len(unmatched):,}")
print(f"Unmatched cancellation lines: {len(unmatched):,}")

print(
    "Unmatched value: £{:,.2f}".format(
        unmatched["CancellationValue"].sum()
    )
)

print("\nTOP 15 UNMATCHED RECORDS")

columns = [
    "InvoiceNo",
    "StockCode",
    "Description",
    "Quantity",
    "UnitPrice",
    "CustomerID",
    "CancellationValue"
]

print(unmatched[columns].head(15).to_string(index=False))

print("\nSaved inspection file:")
print(OUTPUT_FILE)
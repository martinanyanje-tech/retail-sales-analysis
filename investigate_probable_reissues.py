
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent

TRANSACTIONS_FILE = ROOT / "data" / "classified_transactions.csv"
CANCELLATIONS_FILE = ROOT / "data" / "unmatched_merchandise_cancellations.csv"

OUTPUT_FILE = ROOT / "data" / "probable_reissue_candidates.csv"
SUMMARY_FILE = ROOT / "reports" / "tables" / "probable_reissue_summary.csv"
REVIEW_FILE = ROOT / "reports" / "probable_reissue_review.csv"

print("Loading transaction data...")

transactions = pd.read_csv(TRANSACTIONS_FILE)
cancellations = pd.read_csv(CANCELLATIONS_FILE)

for df in [transactions, cancellations]:
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["CustomerID"] = pd.to_numeric(
        df["CustomerID"], errors="coerce"
    )
    df["AbsQuantity"] = df["Quantity"].abs()

# Only positive merchandise sales are considered as possible replacements.
sales = transactions[
    (~transactions["InvoiceNo"].astype(str).str.startswith("C"))
    & (transactions["Quantity"] > 0)
].copy()

# Only cancellations with an identified customer can be investigated
# reliably using this matching approach.
cancellations = cancellations[
    cancellations["CustomerID"].notna()
    & (cancellations["Quantity"] < 0)
].copy()

print(f"Positive sales available: {len(sales):,}")
print(f"Identified-customer cancellations: {len(cancellations):,}")

# Preserve the original cancellation row number for traceability.
cancellations = cancellations.reset_index(drop=True)
cancellations["CancellationLineID"] = cancellations.index + 1

# Prepare sale records.
sale_columns = [
    "InvoiceNo",
    "InvoiceDate",
    "StockCode",
    "Description",
    "CustomerID",
    "Quantity",
    "UnitPrice",
    "Revenue"
]

sales = sales[sale_columns].copy()

sales = sales.rename(columns={
    "InvoiceNo": "CandidateSaleInvoice",
    "InvoiceDate": "CandidateSaleDate",
    "Quantity": "SaleQuantity",
    "UnitPrice": "SaleUnitPrice",
    "Revenue": "SaleRevenue"
})

# Match on product, customer and absolute quantity.
# Price is deliberately excluded to identify possible repricing.
match_keys = [
    "StockCode",
    "Description",
    "CustomerID",
    "AbsQuantity"
]

sales["AbsQuantity"] = sales["SaleQuantity"].abs()

print("\nSearching for later replacement-sale candidates...")

candidates = cancellations.merge(
    sales,
    on=match_keys,
    how="inner"
)

# A candidate must occur strictly after the cancellation.
candidates = candidates[
    candidates["CandidateSaleDate"] > candidates["InvoiceDate"]
].copy()

candidates["TimeGapHours"] = (
    candidates["CandidateSaleDate"] - candidates["InvoiceDate"]
).dt.total_seconds() / 3600

candidates["CancellationValue"] = (
    candidates["AbsQuantity"] * candidates["UnitPrice"]
)

candidates["ReplacementValue"] = (
    candidates["AbsQuantity"] * candidates["SaleUnitPrice"]
)

candidates["ValueDifference"] = (
    candidates["ReplacementValue"] - candidates["CancellationValue"]
)

candidates["PriceDifference"] = (
    candidates["SaleUnitPrice"] - candidates["UnitPrice"]
)

candidates["PriceMatch"] = (
    candidates["UnitPrice"] == candidates["SaleUnitPrice"]
)

candidates["CandidateEvidence"] = candidates["PriceMatch"].map({
    True: "Exact Product, Customer, Quantity & Price",
    False: "Same Product, Customer & Quantity; Price Changed"
})

# Count how many candidate sales were found for each cancellation line.
candidate_counts = (
    candidates.groupby("CancellationLineID")
    .size()
    .rename("CandidateCount")
)

candidates = candidates.merge(
    candidate_counts,
    on="CancellationLineID",
    how="left"
)

candidates["CandidateCount"] = (
    candidates["CandidateCount"].fillna(0).astype(int)
)

candidates["ReviewPriority"] = candidates.apply(
    lambda row:
        "High - Exact price, within 5 minutes"
        if row["PriceMatch"] and row["TimeGapHours"] <= 5 / 60
        else "High - Repriced, within 5 minutes"
        if not row["PriceMatch"] and row["TimeGapHours"] <= 5 / 60
        else "Review - Multiple candidates"
        if row["CandidateCount"] > 1
        else "Review - Single candidate",
    axis=1
)

# Sort the closest candidate first for each cancellation line.
candidates = candidates.sort_values(
    ["CancellationLineID", "TimeGapHours", "CandidateSaleDate"]
)

# Select the most useful fields for review.
output_columns = [
    "CancellationLineID",
    "InvoiceNo",
    "InvoiceDate",
    "StockCode",
    "Description",
    "CustomerID",
    "Quantity",
    "UnitPrice",
    "CancellationValue",
    "CandidateSaleInvoice",
    "CandidateSaleDate",
    "SaleQuantity",
    "SaleUnitPrice",
    "ReplacementValue",
    "PriceDifference",
    "ValueDifference",
    "TimeGapHours",
    "PriceMatch",
    "CandidateEvidence",
    "CandidateCount",
    "ReviewPriority"
]

results = candidates[output_columns].copy()

# Summary by candidate evidence type.
if not results.empty:
    summary = (
        results.groupby("CandidateEvidence")
        .agg(
            CandidateSaleLines=("CandidateSaleInvoice", "size"),
            UniqueCancellationLines=("CancellationLineID", "nunique"),
            CancellationValue=("CancellationValue", "sum"),
            ReplacementValue=("ReplacementValue", "sum"),
            ValueDifference=("ValueDifference", "sum")
        )
        .reset_index()
    )
else:
    summary = pd.DataFrame(columns=[
        "CandidateEvidence",
        "CandidateSaleLines",
        "UniqueCancellationLines",
        "CancellationValue",
        "ReplacementValue",
        "ValueDifference"
    ])

# Identify cancellation lines with no later candidate under these criteria.
matched_cancellation_ids = set(results["CancellationLineID"])

unmatched_review = cancellations[
    ~cancellations["CancellationLineID"].isin(matched_cancellation_ids)
].copy()

unmatched_review["ReviewFinding"] = (
    "No later sale found with same product, customer and quantity"
)

review_columns = [
    "CancellationLineID",
    "InvoiceNo",
    "InvoiceDate",
    "StockCode",
    "Description",
    "CustomerID",
    "Quantity",
    "UnitPrice",
    "ReviewFinding"
]

unmatched_review = unmatched_review[review_columns]

# Save outputs.
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)

results.to_csv(OUTPUT_FILE, index=False)
summary.to_csv(SUMMARY_FILE, index=False)
unmatched_review.to_csv(REVIEW_FILE, index=False)

print("\nPROBABLE REISSUE INVESTIGATION")
print("=" * 50)

print(f"Cancellation lines investigated: {len(cancellations):,}")
print(f"Candidate replacement-sale lines: {len(results):,}")
print(
    f"Unique cancellation lines with candidates: "
    f"{results['CancellationLineID'].nunique():,}"
)
print(
    f"Cancellation lines without candidates: "
    f"{len(unmatched_review):,}"
)

print("\nCANDIDATE SUMMARY")
if not summary.empty:
    print(summary.to_string(index=False))
else:
    print("No later replacement-sale candidates found.")

print("\nOUTPUT FILES")
print(OUTPUT_FILE)
print(SUMMARY_FILE)
print(REVIEW_FILE)

print(
    "\nIMPORTANT: These are investigation candidates, "
    "not confirmed accounting reversals."
)

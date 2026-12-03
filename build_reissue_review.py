from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent

TRANSACTIONS_FILE = ROOT / "data" / "classified_transactions.csv"
CANDIDATES_FILE = ROOT / "data" / "probable_reissue_candidates.csv"

OUTPUT_FILE = ROOT / "data" / "reissue_invoice_pair_review.csv"
SUMMARY_FILE = ROOT / "reports" / "tables" / "reissue_invoice_review_summary.csv"

print("Loading transaction data...")

transactions = pd.read_csv(TRANSACTIONS_FILE)
candidates = pd.read_csv(CANDIDATES_FILE)

transactions["InvoiceNo"] = transactions["InvoiceNo"].astype(str)
transactions["InvoiceDate"] = pd.to_datetime(transactions["InvoiceDate"])
transactions["LineValue"] = (
    transactions["Quantity"] * transactions["UnitPrice"]
)

candidates["InvoiceNo"] = candidates["InvoiceNo"].astype(str)
candidates["CandidateSaleInvoice"] = (
    candidates["CandidateSaleInvoice"].astype(str)
)

print("Preparing invoice-level information...")

# Identify cancellation and replacement invoices.
cancellation_invoices = set(candidates["InvoiceNo"])
replacement_invoices = set(candidates["CandidateSaleInvoice"])

# Aggregate complete cancellation invoices.
cancellation_totals = (
    transactions[
        transactions["InvoiceNo"].isin(cancellation_invoices)
    ]
    .groupby("InvoiceNo")
    .agg(
        CancellationDate=("InvoiceDate", "first"),
        CustomerID=("CustomerID", "first"),
        CancellationInvoiceLines=("StockCode", "size"),
        CancellationInvoiceValue=("LineValue", "sum")
    )
    .reset_index()
)

# Aggregate complete replacement invoices.
replacement_totals = (
    transactions[
        transactions["InvoiceNo"].isin(replacement_invoices)
    ]
    .groupby("InvoiceNo")
    .agg(
        ReplacementDate=("InvoiceDate", "first"),
        ReplacementCustomerID=("CustomerID", "first"),
        ReplacementInvoiceLines=("StockCode", "size"),
        ReplacementInvoiceValue=("LineValue", "sum")
    )
    .reset_index()
)

# Aggregate candidate relationships at invoice-pair level.
pairs = (
    candidates.groupby(
        ["InvoiceNo", "CandidateSaleInvoice"]
    )
    .agg(
        CandidateLines=("CancellationLineID", "nunique"),
        CandidateProducts=("Description", "nunique"),
        CandidateCancellationValue=("CancellationValue", "sum"),
        CandidateReplacementValue=("ReplacementValue", "sum"),
        ValueDifference=("ValueDifference", "sum"),
        TimeGapHours=("TimeGapHours", "min"),
        ExactPriceLines=("PriceMatch", "sum"),
        RepricedLines=("PriceMatch", lambda x: (~x).sum()),
        Products=("Description", lambda x: "; ".join(
            sorted(set(x.astype(str)))
        ))
    )
    .reset_index()
)

# Attach full invoice totals.
pairs = pairs.merge(
    cancellation_totals,
    on="InvoiceNo",
    how="left"
)

pairs = pairs.merge(
    replacement_totals,
    left_on="CandidateSaleInvoice",
    right_on="InvoiceNo",
    how="left",
    suffixes=("", "_Replacement")
)

pairs = pairs.drop(columns=["InvoiceNo_Replacement"])

# Calculate candidate coverage.
pairs["CancellationLineCoverage"] = (
    pairs["CandidateLines"]
    / pairs["CancellationInvoiceLines"]
)

pairs["ReplacementLineCoverage"] = (
    pairs["CandidateLines"]
    / pairs["ReplacementInvoiceLines"]
)

# Identify replacement invoices linked to multiple cancellations.
shared_replacements = (
    pairs.groupby("CandidateSaleInvoice")["InvoiceNo"]
    .nunique()
)

pairs["CancellationInvoicesLinked"] = (
    pairs["CandidateSaleInvoice"]
    .map(shared_replacements)
)

pairs["SharedReplacementInvoice"] = (
    pairs["CancellationInvoicesLinked"] > 1
)

# Compare the full invoice values.
pairs["FullInvoiceValueDifference"] = (
    pairs["ReplacementInvoiceValue"]
    + pairs["CancellationInvoiceValue"]
)

# Evidence classification.
def classify_pair(row):

    if row["SharedReplacementInvoice"]:
        return "Ambiguous - Replacement Shared Across Cancellations"

    if row["TimeGapHours"] > 24:
        return "Weak - Replacement More Than 24 Hours Later"

    if row["CandidateLines"] >= 2:

        if row["RepricedLines"] > 0:
            return "Strong Candidate - Multiple Products, Repriced"

        return "Strong Candidate - Multiple Exact Product Matches"

    if row["CandidateLines"] == 1:

        if row["RepricedLines"] > 0:
            return "Review - Single Product, Repriced"

        if row["TimeGapHours"] <= 1:
            return "Strong Candidate - Single Exact Product Match"

        return "Review - Single Exact Product Match"

    return "Insufficient Evidence"


pairs["EvidenceClassification"] = pairs.apply(
    classify_pair,
    axis=1
)

# Sort strongest and closest candidates first.
pairs = pairs.sort_values(
    ["TimeGapHours", "InvoiceNo"]
)

# Arrange output columns.
output_columns = [
    "InvoiceNo",
    "CandidateSaleInvoice",
    "CancellationDate",
    "ReplacementDate",
    "CustomerID",
    "ReplacementCustomerID",
    "TimeGapHours",
    "CancellationInvoiceLines",
    "ReplacementInvoiceLines",
    "CandidateLines",
    "CandidateProducts",
    "CancellationLineCoverage",
    "ReplacementLineCoverage",
    "ExactPriceLines",
    "RepricedLines",
    "CandidateCancellationValue",
    "CandidateReplacementValue",
    "ValueDifference",
    "CancellationInvoiceValue",
    "ReplacementInvoiceValue",
    "FullInvoiceValueDifference",
    "CancellationInvoicesLinked",
    "SharedReplacementInvoice",
    "EvidenceClassification",
    "Products"
]

pairs = pairs[output_columns]

# Create a summary by evidence classification.
summary = (
    pairs.groupby("EvidenceClassification")
    .agg(
        InvoicePairs=("InvoiceNo", "size"),
        UniqueCancellationInvoices=("InvoiceNo", "nunique"),
        UniqueReplacementInvoices=("CandidateSaleInvoice", "nunique"),
        CandidateLines=("CandidateLines", "sum"),
        MeanTimeGapHours=("TimeGapHours", "mean")
    )
    .reset_index()
)

# Save outputs.
OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)

pairs.to_csv(OUTPUT_FILE, index=False)
summary.to_csv(SUMMARY_FILE, index=False)

print("\nINVOICE-LEVEL REISSUE INVESTIGATION")
print("=" * 55)

print(f"Invoice relationships investigated: {len(pairs):,}")
print(
    f"Unique cancellation invoices: "
    f"{pairs['InvoiceNo'].nunique():,}"
)
print(
    f"Unique replacement invoices: "
    f"{pairs['CandidateSaleInvoice'].nunique():,}"
)
print(
    f"Relationships involving shared replacement invoices: "
    f"{pairs['SharedReplacementInvoice'].sum():,}"
)

print("\nEVIDENCE SUMMARY")
print(summary.to_string(index=False))

print("\nOUTPUT FILES")
print(OUTPUT_FILE)
print(SUMMARY_FILE)

print(
    "\nIMPORTANT: Evidence classifications are investigative "
    "assessments, not confirmed accounting reversals."
)
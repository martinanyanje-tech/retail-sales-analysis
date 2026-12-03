from pathlib import Path
import pandas as pd
import re

BASE_DIR = Path(__file__).resolve().parent
INPUT_FILE = BASE_DIR / "data" / "classified_transactions.csv"
OUTPUT_DIR = BASE_DIR / "reports" / "tables"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

REGISTER_FILE = OUTPUT_DIR / "reissue_evidence_register.csv"
DETAIL_FILE = OUTPUT_DIR / "reissue_line_level_audit.csv"

MERCHANDISE_CATEGORY = "Merchandise - Provisional"
MANUAL_CATEGORY = "Manual Transactions"

RELATIONSHIPS = [
    ("C537402", "537407", "Strong probable reissue"),
    ("C537406", "537407", "Overlapping cancellation"),
    ("C538643", "538644", "Strong probable reissue"),
    ("C538642", "538644", "Overlapping cancellation"),
    ("C539945", "551200", "Exclude from probable reissues"),
    ("C551196", "551200", "Strong probable reissue"),
    ("C541245", "541246", "Strong probable reissue"),
    ("C542693", "542694", "Strong probable reissue"),
    ("C545677", "548568", "Exclude from probable reissues"),
    ("C548469", "548568", "Strong probable reissue"),
    ("C554983", "554984", "Strong probable reissue"),
    ("C555529", "555530", "Strong probable reissue"),
    ("C566205", "566208", "Strong probable partial reissue"),
    ("C572554", "572555", "Strong probable reissue"),
]

OVERLAPPING = {
    ("C537406", "537407"),
    ("C538642", "538644"),
}

EXCLUDED = {
    ("C539945", "551200"),
    ("C545677", "548568"),
}


def normalize_customer(value):
    if pd.isna(value):
        return None

    try:
        number = float(value)
        if number.is_integer():
            return str(int(number))
    except (ValueError, TypeError):
        pass

    return str(value).strip()


def normalize_text(value):
    if pd.isna(value):
        return ""

    return re.sub(r"\s+", " ", str(value).strip().upper())


def product_key(row):
    return (
        str(row["StockCode"]).strip().upper(),
        normalize_text(row["Description"]),
        normalize_customer(row["CustomerID"]),
        round(abs(float(row["Quantity"])), 6),
    )


def category_totals(category_df):
    if category_df.empty:
        return 0.0, 0.0

    return (
        float(category_df["CancellationLineValue_GBP"].sum()),
        float(category_df["ReplacementLineValue_GBP"].sum()),
    )


print("Loading classified transactions...")

df = pd.read_csv(INPUT_FILE, low_memory=False)

required = [
    "InvoiceNo",
    "InvoiceDate",
    "StockCode",
    "Description",
    "CustomerID",
    "Quantity",
    "UnitPrice",
    "TransactionCategory",
]

missing = [column for column in required if column not in df.columns]

if missing:
    raise ValueError(f"Missing required columns: {missing}")

df["InvoiceNo"] = df["InvoiceNo"].astype(str).str.strip()
df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"], errors="coerce")
df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")

df["TransactionCategory"] = (
    df["TransactionCategory"]
    .fillna("Unclassified - Review")
    .astype(str)
    .str.strip()
)

df = df.dropna(
    subset=["InvoiceNo", "InvoiceDate", "Quantity", "UnitPrice"]
).copy()

# Preserve the actual source classification.
df["LineType"] = df["TransactionCategory"]
df["ProductKey"] = df.apply(product_key, axis=1)

sales = df[df["Quantity"] > 0].copy()

cancellations = df[
    df["InvoiceNo"].str.startswith("C") &
    (df["Quantity"] < 0)
].copy()

print(f"Positive transaction lines: {len(sales):,}")
print(f"Cancellation transaction lines: {len(cancellations):,}")

used_sale_indices = set()
detail_records = []
register_records = []

print("\nMatching prioritized transaction relationships...")

for cancel_invoice, sale_invoice, classification in RELATIONSHIPS:

    relationship_key = (cancel_invoice, sale_invoice)

    cancel_rows = cancellations[
        cancellations["InvoiceNo"] == cancel_invoice
    ].copy()

    sale_rows = sales[
        sales["InvoiceNo"] == sale_invoice
    ].copy()

    if cancel_rows.empty or sale_rows.empty:
        print(
            f"WARNING: Missing invoice: "
            f"{cancel_invoice} -> {sale_invoice}"
        )
        continue

    cancel_date = cancel_rows["InvoiceDate"].min()
    sale_date = sale_rows["InvoiceDate"].min()

    gap_hours = (
        sale_date - cancel_date
    ).total_seconds() / 3600

    allocated_cancel_indices = set()

    if (
        relationship_key not in OVERLAPPING
        and relationship_key not in EXCLUDED
    ):

        for cancel_index, cancel_row in cancel_rows.iterrows():

            candidates = sale_rows[
                sale_rows["ProductKey"] == cancel_row["ProductKey"]
            ].copy()

            # Replacement must occur after cancellation.
            candidates = candidates[
                candidates["InvoiceDate"] > cancel_row["InvoiceDate"]
            ]

            # Prevent duplicate allocation of replacement lines.
            candidates = candidates[
                ~candidates.index.isin(used_sale_indices)
            ]

            # Only compare lines with the same source category.
            candidates = candidates[
                candidates["TransactionCategory"]
                == cancel_row["TransactionCategory"]
            ]

            if candidates.empty:
                continue

            # Prefer exact price matches.
            exact_price = candidates[
                (
                    candidates["UnitPrice"]
                    - cancel_row["UnitPrice"]
                ).abs() < 0.000001
            ]

            if not exact_price.empty:
                candidates = exact_price

            candidates = candidates.sort_values(
                "InvoiceDate",
                kind="stable"
            )

            sale_index = candidates.index[0]
            sale_row = sales.loc[sale_index]

            used_sale_indices.add(sale_index)
            allocated_cancel_indices.add(cancel_index)

            cancel_value = abs(
                float(cancel_row["Quantity"] * cancel_row["UnitPrice"])
            )

            sale_value = abs(
                float(sale_row["Quantity"] * sale_row["UnitPrice"])
            )

            price_changed = (
                abs(
                    float(cancel_row["UnitPrice"])
                    - float(sale_row["UnitPrice"])
                ) >= 0.000001
            )

            detail_records.append({
                "CancellationInvoice": cancel_invoice,
                "ReplacementInvoice": sale_invoice,
                "CancellationDate": cancel_row["InvoiceDate"],
                "ReplacementDate": sale_row["InvoiceDate"],
                "StockCode": cancel_row["StockCode"],
                "Description": cancel_row["Description"],
                "CustomerID": cancel_row["CustomerID"],
                "LineType": cancel_row["TransactionCategory"],
                "CancellationTransactionCategory":
                    cancel_row["TransactionCategory"],
                "ReplacementTransactionCategory":
                    sale_row["TransactionCategory"],
                "CancelledQuantity": cancel_row["Quantity"],
                "ReplacementQuantity": sale_row["Quantity"],
                "CancellationUnitPrice_GBP": cancel_row["UnitPrice"],
                "ReplacementUnitPrice_GBP": sale_row["UnitPrice"],
                "CancellationLineValue_GBP": cancel_value,
                "ReplacementLineValue_GBP": sale_value,
                "ValueDifference_GBP": round(
                    sale_value - cancel_value, 2
                ),
                "PriceChanged": price_changed,
                "MatchType": (
                    "Repriced match"
                    if price_changed
                    else "Exact product, quantity and price match"
                ),
            })

    matched = [
        row for row in detail_records
        if (
            row["CancellationInvoice"] == cancel_invoice
            and row["ReplacementInvoice"] == sale_invoice
        )
    ]

    matched_df = pd.DataFrame(matched)

    if not matched_df.empty:

        merchandise = matched_df[
            matched_df["LineType"] == MERCHANDISE_CATEGORY
        ]

        manual = matched_df[
            matched_df["LineType"] == MANUAL_CATEGORY
        ]

        other = matched_df[
            ~matched_df["LineType"].isin([
                MERCHANDISE_CATEGORY,
                MANUAL_CATEGORY,
            ])
        ]

    else:
        merchandise = pd.DataFrame()
        manual = pd.DataFrame()
        other = pd.DataFrame()

    merchandise_cancel_value, merchandise_sale_value = (
        category_totals(merchandise)
    )

    manual_cancel_value, manual_sale_value = category_totals(manual)
    other_cancel_value, other_sale_value = category_totals(other)

    total_cancel_value = abs(
        (cancel_rows["Quantity"] * cancel_rows["UnitPrice"]).sum()
    )

    allocated_cancel_value = (
        matched_df["CancellationLineValue_GBP"].sum()
        if not matched_df.empty
        else 0.0
    )

    if (
        relationship_key in OVERLAPPING
        or relationship_key in EXCLUDED
    ):
        unmatched_cancel_value = None
    else:
        unmatched_cancel_value = round(
            max(0, total_cancel_value - allocated_cancel_value),
            2
        )

    if relationship_key in OVERLAPPING:
        allocation_status = "Overlapping - not separately allocated"

    elif relationship_key in EXCLUDED:
        allocation_status = "Excluded - not allocated"

    elif len(allocated_cancel_indices) == 0:
        allocation_status = "No replacement lines allocated"

    elif len(allocated_cancel_indices) == len(cancel_rows):
        allocation_status = "All cancellation lines allocated"

    else:
        allocation_status = "Partial line allocation"

    register_records.append({
        "CancellationInvoice": cancel_invoice,
        "ReplacementInvoice": sale_invoice,
        "TimeGapHours": round(gap_hours, 4),
        "Classification": classification,
        "AllocationStatus": allocation_status,
        "CancellationLines": len(cancel_rows),
        "AllocatedLines": len(matched_df),
        "MerchandiseMatchedLines": len(merchandise),
        "ManualMatchedLines": len(manual),
        "OtherCategoryMatchedLines": len(other),

        "MerchandiseCancellationValue_GBP": round(
            merchandise_cancel_value, 2
        ),
        "MerchandiseReplacementValue_GBP": round(
            merchandise_sale_value, 2
        ),
        "MerchandiseValueDifference_GBP": round(
            merchandise_sale_value - merchandise_cancel_value, 2
        ),

        "ManualCancellationValue_GBP": round(manual_cancel_value, 2),
        "ManualReplacementValue_GBP": round(manual_sale_value, 2),
        "ManualValueDifference_GBP": round(
            manual_sale_value - manual_cancel_value, 2
        ),

        "OtherCategoryCancellationValue_GBP": round(
            other_cancel_value, 2
        ),
        "OtherCategoryReplacementValue_GBP": round(
            other_sale_value, 2
        ),
        "OtherCategoryValueDifference_GBP": round(
            other_sale_value - other_cancel_value, 2
        ),

        "UnmatchedCancellationValue_GBP": unmatched_cancel_value,

        "RepricedLines": (
            int(matched_df["PriceChanged"].sum())
            if not matched_df.empty
            else 0
        ),
    })


details = pd.DataFrame(detail_records)
register = pd.DataFrame(register_records)

details.to_csv(DETAIL_FILE, index=False)
register.to_csv(REGISTER_FILE, index=False)

print("\n" + "=" * 65)
print("REVISED LINE-LEVEL REISSUE EVIDENCE REGISTER")
print("=" * 65)

print(f"Investigated relationships: {len(register)}")
print(f"Allocated replacement lines: {len(details)}")

if not details.empty:
    print("\nSource transaction categories:")
    print(details["LineType"].value_counts().to_string())

if not register.empty:
    print("\nClassification summary:")
    print(register["Classification"].value_counts().to_string())

    print("\nAllocation summary:")
    print(register["AllocationStatus"].value_counts().to_string())

    print("\nMerchandise reconciliation:")
    merchandise_columns = [
        "MerchandiseCancellationValue_GBP",
        "MerchandiseReplacementValue_GBP",
        "MerchandiseValueDifference_GBP",
    ]
    print(register[merchandise_columns].sum().round(2).to_string())

    print("\nManual transaction reconciliation:")
    manual_columns = [
        "ManualCancellationValue_GBP",
        "ManualReplacementValue_GBP",
        "ManualValueDifference_GBP",
    ]
    print(register[manual_columns].sum().round(2).to_string())

    print("\nOther category reconciliation:")
    other_columns = [
        "OtherCategoryCancellationValue_GBP",
        "OtherCategoryReplacementValue_GBP",
        "OtherCategoryValueDifference_GBP",
    ]
    print(register[other_columns].sum().round(2).to_string())

print("\nLimitations:")
print("- Matches are investigative evidence, not confirmed accounting reversals.")
print("- Shared replacement lines are allocated at most once.")
print("- Overlapping cancellation candidates are not separately allocated.")
print("- Source transaction categories are preserved.")
print("- Merchandise classification remains provisional.")
print("- Repriced matches do not prove commercial reissue.")
print("- Excluded and overlapping values are not reported as unmatched.")
print("- Unmatched cancellation values are not automatically losses.")
print("- Original transaction records remain unchanged.")

print("\nFiles saved:")
print(REGISTER_FILE)
print(DETAIL_FILE)

print("=" * 65)
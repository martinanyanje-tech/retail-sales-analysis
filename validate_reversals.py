"""Run this stage explicitly with python the script name. """


def main():
    from pathlib import Path
    from collections import defaultdict, deque
    import pandas as pd

    ROOT = Path(__file__).resolve().parent

    INPUT_FILE = ROOT / "data" / "classified_transactions.csv"
    OUTPUT_FILE = ROOT / "data" / "reversal_matching_results.csv"
    SUMMARY_FILE = ROOT / "reports" / "tables" / "reversal_matching_summary.csv"

    print("Loading transaction data...")

    df = pd.read_csv(INPUT_FILE)
    df["InvoiceDate"] = pd.to_datetime(df["InvoiceDate"])
    df["IsCancellation"] = df["InvoiceNo"].astype(str).str.startswith("C")
    df["AbsQuantity"] = df["Quantity"].abs()

    keys = [
        "StockCode",
        "Description",
        "CustomerID",
        "AbsQuantity",
        "UnitPrice",
        "TransactionCategory"
    ]

    # Create separate matching keys without changing original data.
    key_columns = []

    for column in keys:
        key_column = "_key_" + column
        df[key_column] = (
            df[column]
            .astype("object")
            .where(df[column].notna(), "__MISSING__")
        )
        key_columns.append(key_column)

    sales = df[
        (~df["IsCancellation"]) & (df["Quantity"] > 0)
    ].sort_values("InvoiceDate")

    cancellations = df[
        df["IsCancellation"] & (df["Quantity"] < 0)
    ].sort_values("InvoiceDate")

    print("Preparing sale groups...")

    sales_by_key = {}

    for key, group in sales.groupby(key_columns, sort=False):
        if not isinstance(key, tuple):
            key = (key,)

        sales_by_key[key] = list(
            zip(group.index, group["InvoiceDate"])
        )

    available = defaultdict(deque)
    pointers = defaultdict(int)

    matched_rows = []

    print("Matching cancellations...")

    cancellation_keys = cancellations[key_columns].itertuples(
        index=False, name=None
    )

    for cancellation_index, key in zip(
        cancellations.index, cancellation_keys
    ):

        cancellation = df.loc[cancellation_index]

        candidates = sales_by_key.get(key, [])
        pointer = pointers[key]

        while pointer < len(candidates):
            sale_index, sale_date = candidates[pointer]

            if sale_date > cancellation["InvoiceDate"]:
                break

            available[key].append(sale_index)
            pointer += 1

        pointers[key] = pointer

        if not available[key]:
            continue

        sale_index = available[key].popleft()
        sale = df.loc[sale_index]

        same_timestamp = (
            sale["InvoiceDate"] == cancellation["InvoiceDate"]
        )

        missing_customer = (
            pd.isna(sale["CustomerID"])
            or pd.isna(cancellation["CustomerID"])
        )

        if same_timestamp and missing_customer:
            status = "Review - Same Timestamp & Missing CustomerID"
        elif same_timestamp:
            status = "Review - Same Timestamp"
        elif missing_customer:
            status = "Review - Missing CustomerID"
        else:
            status = "Eligible - Identified Customer & Earlier Sale"

        matched_rows.append({
            "SaleInvoice": sale["InvoiceNo"],
            "CancellationInvoice": cancellation["InvoiceNo"],
            "StockCode": sale["StockCode"],
            "Description": sale["Description"],
            "SaleCustomerID": sale["CustomerID"],
            "CancellationCustomerID": cancellation["CustomerID"],
            "Quantity": sale["Quantity"],
            "UnitPrice": sale["UnitPrice"],
            "SaleDate": sale["InvoiceDate"],
            "CancellationDate": cancellation["InvoiceDate"],
            "MatchedRevenue": abs(sale["Revenue"]),
            "TransactionCategory": sale["TransactionCategory"],
            "MatchStatus": status
        })

    columns = [
        "SaleInvoice",
        "CancellationInvoice",
        "StockCode",
        "Description",
        "SaleCustomerID",
        "CancellationCustomerID",
        "Quantity",
        "UnitPrice",
        "SaleDate",
        "CancellationDate",
        "MatchedRevenue",
        "TransactionCategory",
        "MatchStatus"
    ]

    matches = pd.DataFrame(matched_rows, columns=columns)

    summary = (
        matches.groupby(["TransactionCategory", "MatchStatus"])
        .agg(
            MatchedPairs=("SaleInvoice", "size"),
            MatchedRevenue=("MatchedRevenue", "sum")
        )
        .reset_index()
    )

    eligible = matches[
        matches["MatchStatus"]
        == "Eligible - Identified Customer & Earlier Sale"
    ]

    review = matches[
        matches["MatchStatus"].str.startswith("Review")
    ]

    OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    SUMMARY_FILE.parent.mkdir(parents=True, exist_ok=True)

    matches.to_csv(OUTPUT_FILE, index=False)
    summary.to_csv(SUMMARY_FILE, index=False)

    print("\nREVERSAL MATCHING VALIDATION")
    print("=" * 48)

    print(f"Positive sales: {len(sales):,}")
    print(f"Cancellation records: {len(cancellations):,}")
    print(f"Total matched pairs: {len(matches):,}")
    print(f"Eligible identified-customer pairs: {len(eligible):,}")
    print(f"Pairs requiring review: {len(review):,}")
    print(f"Unmatched cancellations: {len(cancellations) - len(matches):,}")

    print(
        f"\nEligible matched value: "
        f"£{eligible['MatchedRevenue'].sum():,.2f}"
    )

    print(
        f"Value requiring review: "
        f"£{review['MatchedRevenue'].sum():,.2f}"
    )

    print("\nMATCHING SUMMARY")
    print(summary.to_string(index=False))

    print("\nOUTPUT FILES")
    print(OUTPUT_FILE)
    print(SUMMARY_FILE)


if __name__ == "__main__":
    main()

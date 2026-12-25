"""Run this stage explicitly with python the script name. """


def main():
    from pathlib import Path
    import pandas as pd

    # ============================================================
    # RETAIL SALES ANALYSIS
    # Transaction Classification and Anomaly Detection
    # ============================================================

    ROOT = Path(__file__).resolve().parent

    INPUT_FILE = ROOT / "data" / "online_retail_cleaned.csv"
    OUTPUT_FILE = ROOT / "data" / "classified_transactions.csv"

    TABLES_DIR = ROOT / "reports" / "tables"
    SUMMARY_FILE = TABLES_DIR / "transaction_category_summary.csv"
    REVIEW_FILE = TABLES_DIR / "classification_review.csv"

    REPORT_FILE = ROOT / "reports" / "transaction_classification_report.txt"


    # ------------------------------------------------------------
    # 1. LOAD DATA
    # ------------------------------------------------------------

    if not INPUT_FILE.exists():
        raise FileNotFoundError(f"Input dataset not found: {INPUT_FILE}")

    df = pd.read_csv(INPUT_FILE, dtype={"StockCode": "string"})

    df["StockCode"] = df["StockCode"].fillna("").str.strip()
    df["Description"] = df["Description"].fillna("").str.strip()

    df["StockCode_Normalized"] = df["StockCode"].str.upper()
    df["Description_Normalized"] = df["Description"].str.upper()

    df["Revenue"] = pd.to_numeric(df["Revenue"], errors="coerce")
    df["Quantity"] = pd.to_numeric(df["Quantity"], errors="coerce")
    df["UnitPrice"] = pd.to_numeric(df["UnitPrice"], errors="coerce")

    df["IsValidSale"] = (
        df["IsValidSale"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])
    )


    # ------------------------------------------------------------
    # 2. TRANSACTION CLASSIFICATION
    # ------------------------------------------------------------

    def classify_transaction(row):

        code = row["StockCode_Normalized"]
        description = row["Description_Normalized"]

        # Postage
        if code in {"DOT", "POST"}:
            return "Postage", "Stock code identification"

        # Delivery and carriage
        if code == "C2" or description == "NEXT DAY CARRIAGE":
            return "Delivery Charges", "Stock code or description identification"

        # Marketplace fees
        if code == "AMAZONFEE":
            return "Marketplace Fees", "Stock code identification"

        # Financial charges
        if code == "BANK CHARGES":
            return "Financial Charges", "Stock code identification"

        # Commission
        if code == "CRUK":
            return "Commission", "Stock code identification"

        # Accounting adjustments
        if code == "B":
            return "Bad Debt Adjustments", "Stock code identification"

        # Discounts
        if code == "D":
            return "Discounts", "Stock code identification"

        # Manual transactions
        if code == "M":
            return "Manual Transactions", "Stock code identification"

        # Samples
        if code == "S":
            return "Samples", "Stock code identification"

        # Packing charges
        if code == "23574" and description == "PACKING CHARGE":
            return "Packing Charges", "Stock code and description identification"

        # Gift vouchers
        if code.startswith("GIFT_") or "GIFT VOUCHER" in description:
            return "Gift Vouchers", "Stock code or description identification"

        # Inventory write-offs
        if description == "UNSALEABLE, DESTROYED.":
            return "Inventory Write-offs", "Description identification"

        # Unusual eBay-related descriptions
        if description == "EBAY":
            return "Unclassified - Review", "Unusual description"

        # Everything else remains provisionally merchandise
        return "Merchandise - Provisional", "Default classification"


    classification = df.apply(classify_transaction, axis=1)

    df["TransactionCategory"] = classification.apply(lambda x: x[0])
    df["ClassificationBasis"] = classification.apply(lambda x: x[1])

    df["IsMerchandise"] = (
        df["TransactionCategory"] == "Merchandise - Provisional"
    )

    df["IsOperationalTransaction"] = (
        ~df["IsMerchandise"]
        & (df["TransactionCategory"] != "Unclassified - Review")
    )


    # ------------------------------------------------------------
    # 3. ANOMALY DETECTION
    # ------------------------------------------------------------

    df["AnomalyFlags"] = ""

    # Extremely high quantities
    df.loc[
        df["IsMerchandise"] & (df["Quantity"] > 10000),
        "AnomalyFlags"
    ] += "Extreme quantity; "

    # Unusually high merchandise unit prices
    df.loc[
        df["IsMerchandise"] & (df["UnitPrice"] > 100),
        "AnomalyFlags"
    ] += "High unit price; "

    # Known unusual product records
    df.loc[
        (df["StockCode_Normalized"] == "23843")
        & (df["Description_Normalized"] == "PAPER CRAFT , LITTLE BIRDIE"),
        "AnomalyFlags"
    ] += "Extreme bulk transaction requiring review; "

    df.loc[
        (df["StockCode_Normalized"] == "22502")
        & (df["Description_Normalized"] == "PICNIC BASKET WICKER 60 PIECES"),
        "AnomalyFlags"
    ] += "Unusually high unit price requiring review; "

    # Non-merchandise transactions requiring investigation
    df.loc[
        df["TransactionCategory"] == "Manual Transactions",
        "AnomalyFlags"
    ] += "Manual transaction requiring review; "

    df.loc[
        df["TransactionCategory"] == "Unclassified - Review",
        "AnomalyFlags"
    ] += "Unclassified transaction; "


    df["RequiresReview"] = df["AnomalyFlags"].str.len() > 0


    # ------------------------------------------------------------
    # 4. CATEGORY SUMMARY
    # ------------------------------------------------------------

    summary = (
        df.groupby("TransactionCategory", dropna=False)
        .agg(
            TotalRecords=("InvoiceNo", "size"),
            ValidRecords=("IsValidSale", "sum"),
            TotalQuantity=("Quantity", "sum"),
            TotalRevenue=("Revenue", "sum"),
            ValidRevenue=(
                "Revenue",
                lambda values: values[df.loc[values.index, "IsValidSale"]].sum()
            ),
            NegativeRevenue=(
                "Revenue",
                lambda values: values[values < 0].sum()
            ),
            RecordsRequiringReview=("RequiresReview", "sum")
        )
        .reset_index()
        .sort_values("ValidRevenue", ascending=False)
    )


    # ------------------------------------------------------------
    # 5. CLASSIFICATION REVIEW TABLE
    # ------------------------------------------------------------

    review = df[df["RequiresReview"]].copy()

    review_columns = [
        "InvoiceNo",
        "InvoiceDate",
        "StockCode",
        "Description",
        "Quantity",
        "UnitPrice",
        "Revenue",
        "CustomerID",
        "Country",
        "IsValidSale",
        "TransactionCategory",
        "AnomalyFlags"
    ]

    review = review[review_columns]


    # ------------------------------------------------------------
    # 6. MERCHANDISE KPI
    # ------------------------------------------------------------

    valid_sales = df[df["IsValidSale"]]

    merchandise = valid_sales[
        valid_sales["IsMerchandise"]
    ]

    overall_valid_revenue = valid_sales["Revenue"].sum()

    merchandise_revenue = merchandise["Revenue"].sum()

    operational_revenue = valid_sales[
        valid_sales["IsOperationalTransaction"]
    ]["Revenue"].sum()


    # ------------------------------------------------------------
    # 7. OUTPUT FILES
    # ------------------------------------------------------------

    TABLES_DIR.mkdir(parents=True, exist_ok=True)

    df.to_csv(OUTPUT_FILE, index=False)
    summary.to_csv(SUMMARY_FILE, index=False)
    review.to_csv(REVIEW_FILE, index=False)


    # ------------------------------------------------------------
    # 8. CLASSIFICATION REPORT
    # ------------------------------------------------------------

    report = []

    report.append("=" * 65)
    report.append("RETAIL SALES TRANSACTION CLASSIFICATION REPORT")
    report.append("=" * 65)

    report.append("")
    report.append("DATASET OVERVIEW")
    report.append("-" * 40)

    report.append(f"Total records: {len(df):,}")
    report.append(f"Valid sales records: {int(df['IsValidSale'].sum()):,}")
    report.append(f"Records requiring review: {int(df['RequiresReview'].sum()):,}")

    report.append("")
    report.append("REVENUE ANALYSIS")
    report.append("-" * 40)

    report.append(f"Overall valid transaction revenue: £{overall_valid_revenue:,.2f}")
    report.append(f"Provisional merchandise revenue: £{merchandise_revenue:,.2f}")
    report.append(f"Operational transaction revenue: £{operational_revenue:,.2f}")

    report.append("")
    report.append("TRANSACTION CATEGORY SUMMARY")
    report.append("-" * 40)

    report.append(summary.to_string(index=False))

    report.append("")
    report.append("ANALYTICAL NOTES")
    report.append("-" * 40)

    report.append(
        "Merchandise classification is provisional. "
        "Unrecognised records are not automatically treated as verified products."
    )

    report.append(
        "Returns, cancellations and negative transactions are retained "
        "in the classified dataset."
    )

    report.append(
        "ValidRevenue uses the existing IsValidSale flag. "
        "It is not equivalent to net accounting revenue."
    )

    report.append(
        "Anomaly flags identify records for investigation; "
        "they do not automatically remove transactions."
    )

    report.append(
        "Overall valid transaction revenue and provisional merchandise "
        "revenue are separate measures."
    )

    report.append("")
    report.append("=" * 65)

    REPORT_FILE.write_text("\n".join(report), encoding="utf-8")


    # ------------------------------------------------------------
    # 9. EXECUTION SUMMARY
    # ------------------------------------------------------------

    print("\nTRANSACTION CLASSIFICATION COMPLETED")
    print("=" * 50)

    print(f"Total records: {len(df):,}")
    print(f"Valid sales records: {int(df['IsValidSale'].sum()):,}")
    print(f"Records requiring review: {int(df['RequiresReview'].sum()):,}")

    print(f"\nOverall valid revenue: £{overall_valid_revenue:,.2f}")
    print(f"Provisional merchandise revenue: £{merchandise_revenue:,.2f}")
    print(f"Operational transaction revenue: £{operational_revenue:,.2f}")

    print("\nOUTPUT FILES")
    print("-" * 50)

    print(OUTPUT_FILE)
    print(SUMMARY_FILE)
    print(REVIEW_FILE)
    print(REPORT_FILE)

    print("\nCLASSIFICATION SUMMARY")
    print(summary.to_string(index=False))

    print("\nNext step: validate the classification outputs.")


if __name__ == "__main__":
    main()

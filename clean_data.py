"""
RETAIL SALES ANALYSIS
Data Cleaning and Quality Assessment

Dataset: UCI Online Retail
Purpose: Prepare a reliable dataset for exploratory analysis,
SQL analysis, statistical analysis and Power BI.
"""

from pathlib import Path
import pandas as pd


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

PROJECT_DIR = Path(__file__).resolve().parent

INPUT_FILE = PROJECT_DIR / "data" / "online_retail_original.csv"
OUTPUT_FILE = PROJECT_DIR / "data" / "online_retail_cleaned.csv"
QUALITY_REPORT = PROJECT_DIR / "reports" / "data_quality_report.txt"
QUALITY_SUMMARY = PROJECT_DIR / "reports" / "data_quality_summary.csv"


# ============================================================
# 2. LOAD DATA
# ============================================================

def load_data(file_path):
    if not file_path.exists():
        raise FileNotFoundError(
            f"Dataset not found: {file_path}"
        )

    print("Loading retail dataset...")

    df = pd.read_csv(
        file_path,
        dtype={
            "InvoiceNo": "string",
            "StockCode": "string",
            "Description": "string",
            "Country": "string",
        },
        low_memory=False
    )

    print(f"Original dataset: {df.shape[0]:,} rows, "
          f"{df.shape[1]} columns")

    return df


# ============================================================
# 3. CLEAN AND STANDARDISE
# ============================================================

def clean_data(df):

    print("\nStarting data cleaning...")

    df = df.copy()

    original_rows = len(df)

    # Standardise text fields
    text_columns = [
        "InvoiceNo",
        "StockCode",
        "Description",
        "Country"
    ]

    for column in text_columns:
        df[column] = df[column].astype("string").str.strip()

    # Remove exact duplicate records
    duplicate_count = int(df.duplicated().sum())

    df = df.drop_duplicates().copy()

    print(f"Exact duplicates removed: {duplicate_count:,}")

    # Convert numeric fields
    df["Quantity"] = pd.to_numeric(
        df["Quantity"], errors="coerce"
    )

    df["UnitPrice"] = pd.to_numeric(
        df["UnitPrice"], errors="coerce"
    )

    df["CustomerID"] = pd.to_numeric(
        df["CustomerID"], errors="coerce"
    )

    # Convert invoice date
    df["InvoiceDate"] = pd.to_datetime(
        df["InvoiceDate"],
        errors="coerce"
    )

    # Customer IDs should be whole numbers.
    # Invalid or missing IDs remain missing.
    valid_customer_ids = (
        df["CustomerID"].notna()
        & (df["CustomerID"] % 1 == 0)
    )

    df.loc[~valid_customer_ids, "CustomerID"] = pd.NA

    df["CustomerID"] = df["CustomerID"].astype("Int64")

    # Identify transaction characteristics
    df["IsCancelled"] = (
        df["InvoiceNo"].str.startswith("C", na=False)
    )

    df["IsReturn"] = df["Quantity"] < 0

    df["HasInvalidQuantity"] = (
        df["Quantity"].isna() | (df["Quantity"] <= 0)
    )

    df["HasInvalidUnitPrice"] = (
        df["UnitPrice"].isna() | (df["UnitPrice"] <= 0)
    )

    df["HasMissingDescription"] = (
        df["Description"].isna()
        | (df["Description"] == "")
    )

    # Calculate revenue.
    # Negative quantities retain their negative revenue.
    df["Revenue"] = df["Quantity"] * df["UnitPrice"]

    # Define transactions suitable for standard sales analysis.
    df["IsValidSale"] = (
        ~df["IsCancelled"]
        & (df["Quantity"] > 0)
        & (df["UnitPrice"] > 0)
        & df["Quantity"].notna()
        & df["UnitPrice"].notna()
        & df["InvoiceDate"].notna()
    )

    # Retain all non-duplicate records.
    # Exclusions can be applied later depending on the analysis.

    print(f"Rows remaining: {len(df):,}")
    print("Cleaning and standardisation completed.")

    return df, original_rows, duplicate_count


# ============================================================
# 4. DATA QUALITY ASSESSMENT
# ============================================================

def generate_quality_report(df, original_rows, duplicates):

    print("\nAssessing data quality...")

    metrics = {
        "Original rows": original_rows,
        "Rows after duplicate removal": len(df),
        "Exact duplicates removed": duplicates,
        "Missing descriptions": int(
            df["Description"].isna().sum()
        ),
        "Missing customer IDs": int(
            df["CustomerID"].isna().sum()
        ),
        "Missing invoice dates": int(
            df["InvoiceDate"].isna().sum()
        ),
        "Cancelled invoices": int(
            df["IsCancelled"].sum()
        ),
        "Negative quantity records": int(
            df["IsReturn"].sum()
        ),
        "Non-positive quantity records": int(
            df["HasInvalidQuantity"].sum()
        ),
        "Non-positive unit price records": int(
            df["HasInvalidUnitPrice"].sum()
        ),
        "Valid sales transactions": int(
            df["IsValidSale"].sum()
        ),
        "Countries represented": int(
            df["Country"].nunique()
        ),
    }

    # Missing values by column
    missing_values = df.isna().sum()

    missing_percentages = (
        df.isna().mean() * 100
    ).round(2)

    missing_summary = pd.DataFrame({
        "Column": missing_values.index,
        "Missing Values": missing_values.values,
        "Missing Percentage": missing_percentages.values
    })

    # Save machine-readable summary
    summary = pd.DataFrame(
        list(metrics.items()),
        columns=["Metric", "Value"]
    )

    QUALITY_SUMMARY.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    summary.to_csv(
        QUALITY_SUMMARY,
        index=False
    )

    # Generate readable report
    with open(
        QUALITY_REPORT,
        "w",
        encoding="utf-8"
    ) as report:

        report.write("RETAIL SALES ANALYSIS\n")
        report.write("DATA QUALITY ASSESSMENT\n")
        report.write("=" * 55 + "\n\n")

        for metric, value in metrics.items():
            report.write(f"{metric}: {value:,}\n")

        report.write("\n")
        report.write("MISSING VALUES BY COLUMN\n")
        report.write("-" * 55 + "\n")

        report.write(
            missing_summary.to_string(index=False)
        )

        report.write("\n\n")
        report.write("TRANSACTION VALIDATION\n")
        report.write("-" * 55 + "\n")

        report.write(
            f"Valid sales records: "
            f"{df['IsValidSale'].sum():,}\n"
        )

        report.write(
            f"Cancelled records: "
            f"{df['IsCancelled'].sum():,}\n"
        )

        report.write(
            f"Return records: "
            f"{df['IsReturn'].sum():,}\n"
        )

        report.write("\n")
        report.write(
            "Note: All non-duplicate records are retained. "
            "Transaction flags allow different analyses "
            "to apply appropriate inclusion criteria.\n"
        )

    print("Data quality assessment completed.")


# ============================================================
# 5. SAVE CLEANED DATA
# ============================================================

def save_data(df):

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    df.to_csv(
        OUTPUT_FILE,
        index=False
    )

    print(f"\nCleaned dataset saved to:\n{OUTPUT_FILE}")


# ============================================================
# 6. MAIN EXECUTION
# ============================================================

def main():

    print("=" * 55)
    print("RETAIL SALES DATA PREPARATION")
    print("=" * 55)

    df = load_data(INPUT_FILE)

    df, original_rows, duplicates = clean_data(df)

    generate_quality_report(
        df,
        original_rows,
        duplicates
    )

    save_data(df)

    print("\n" + "=" * 55)
    print("DATA PREPARATION COMPLETED SUCCESSFULLY")
    print("=" * 55)

    print("\nGenerated files:")
    print(f"1. {OUTPUT_FILE}")
    print(f"2. {QUALITY_REPORT}")
    print(f"3. {QUALITY_SUMMARY}")


if __name__ == "__main__":
    main()
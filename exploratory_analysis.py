"""
RETAIL SALES ANALYSIS
Exploratory Data Analysis (EDA)

Purpose:
Analyse sales performance, products, markets,
customer behaviour and purchasing patterns.

Outputs:
- Executive KPI summary
- Analytical CSV tables
- High-resolution visualisations
- EDA findings report
"""

from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns


# ============================================================
# 1. PROJECT CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent

INPUT = ROOT / "data" / "online_retail_cleaned.csv"

REPORTS = ROOT / "reports"
FIGURES = REPORTS / "figures"
TABLES = REPORTS / "tables"

for folder in [REPORTS, FIGURES, TABLES]:
    folder.mkdir(parents=True, exist_ok=True)


# ============================================================
# 2. VISUAL DESIGN CONFIGURATION
# ============================================================

sns.set_theme(
    style="whitegrid",
    context="notebook",
    font_scale=1.05
)

plt.rcParams.update({
    "figure.figsize": (13, 7),
    "figure.dpi": 120,
    "savefig.dpi": 300,
    "axes.titleweight": "bold",
    "axes.titlesize": 17,
    "axes.labelsize": 11,
    "font.family": "DejaVu Sans",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "grid.alpha": 0.20,
})


# ============================================================
# 3. LOAD AND VALIDATE DATA
# ============================================================

def load_data():

    print("\nLoading cleaned dataset...")

    if not INPUT.exists():
        raise FileNotFoundError(
            f"Cannot find dataset: {INPUT}"
        )

    df = pd.read_csv(
        INPUT,
        parse_dates=["InvoiceDate"],
        low_memory=False
    )

    required_columns = [
        "InvoiceNo",
        "StockCode",
        "Description",
        "Quantity",
        "InvoiceDate",
        "UnitPrice",
        "CustomerID",
        "Country",
        "Revenue",
        "IsValidSale"
    ]

    missing = [
        column for column in required_columns
        if column not in df.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns: {missing}"
        )

    df["IsValidSale"] = (
        df["IsValidSale"]
        .astype(str)
        .str.lower()
        .eq("true")
    )

    sales = df.loc[df["IsValidSale"]].copy()

    if sales.empty:
        raise ValueError("No valid sales records found.")

    sales["Revenue"] = pd.to_numeric(
        sales["Revenue"],
        errors="coerce"
    )

    sales["Quantity"] = pd.to_numeric(
        sales["Quantity"],
        errors="coerce"
    )

    sales["UnitPrice"] = pd.to_numeric(
        sales["UnitPrice"],
        errors="coerce"
    )

    sales = sales.dropna(
        subset=["InvoiceDate", "Revenue", "Quantity"]
    )

    print(f"All cleaned records: {len(df):,}")
    print(f"Valid sales records: {len(sales):,}")

    return sales


# ============================================================
# 4. FEATURE ENGINEERING
# ============================================================

def engineer_features(df):

    df = df.copy()

    df["Year"] = df["InvoiceDate"].dt.year

    df["Month"] = df["InvoiceDate"].dt.month

    df["MonthName"] = df["InvoiceDate"].dt.strftime("%b")

    df["YearMonth"] = (
        df["InvoiceDate"].dt.to_period("M")
    )

    df["Day"] = df["InvoiceDate"].dt.day

    df["DayOfWeek"] = (
        df["InvoiceDate"].dt.day_name()
    )

    df["Hour"] = df["InvoiceDate"].dt.hour

    print("Analytical features created.")

    return df


# ============================================================
# 5. EXECUTIVE PERFORMANCE METRICS
# ============================================================

def calculate_kpis(df):

    total_revenue = df["Revenue"].sum()

    total_units = df["Quantity"].sum()

    total_invoices = df["InvoiceNo"].nunique()

    identified_customers = df["CustomerID"].nunique()

    average_order_value = (
        total_revenue / total_invoices
        if total_invoices else 0
    )

    average_unit_price = df["UnitPrice"].mean()

    metrics = {
        "Total Revenue (£)": round(total_revenue, 2),
        "Units Sold": int(total_units),
        "Unique Invoices": int(total_invoices),
        "Identified Customers": int(identified_customers),
        "Average Order Value (£)": round(
            average_order_value, 2
        ),
        "Average Unit Price (£)": round(
            average_unit_price, 2
        ),
        "Countries Served": int(df["Country"].nunique()),
        "Products Sold": int(df["StockCode"].nunique()),
        "First Transaction": str(df["InvoiceDate"].min()),
        "Last Transaction": str(df["InvoiceDate"].max()),
    }

    summary = pd.DataFrame(
        list(metrics.items()),
        columns=["Metric", "Value"]
    )

    summary.to_csv(
        TABLES / "executive_kpis.csv",
        index=False
    )

    return metrics


# ============================================================
# 6. MONTHLY REVENUE ANALYSIS
# ============================================================

def monthly_analysis(df):

    monthly = (
        df.groupby("YearMonth")
        .agg(
            Revenue=("Revenue", "sum"),
            Units_Sold=("Quantity", "sum"),
            Invoices=("InvoiceNo", "nunique")
        )
        .reset_index()
    )

    monthly["Month"] = (
        monthly["YearMonth"].dt.to_timestamp()
    )

    monthly["Revenue_Growth_%"] = (
        monthly["Revenue"].pct_change() * 100
    )

    monthly.to_csv(
        TABLES / "monthly_performance.csv",
        index=False
    )

    fig, ax = plt.subplots(figsize=(14, 7))

    sns.lineplot(
        data=monthly,
        x="Month",
        y="Revenue",
        marker="o",
        linewidth=2.8,
        markersize=8,
        ax=ax
    )

    ax.set_title(
        "Monthly Revenue Performance",
        loc="left",
        pad=18
    )

    ax.set_xlabel("Month")
    ax.set_ylabel("Revenue (£)")

    ax.tick_params(axis="x", rotation=35)

    ax.yaxis.set_major_formatter(
        plt.FuncFormatter(
            lambda x, _: f"£{x:,.0f}"
        )
    )

    fig.tight_layout()

    fig.savefig(
        FIGURES / "monthly_revenue.png",
        bbox_inches="tight"
    )

    plt.close(fig)

    return monthly


# ============================================================
# 7. PRODUCT PERFORMANCE
# ============================================================

def product_analysis(df):

    products = (
        df.groupby(["StockCode", "Description"])
        .agg(
            Revenue=("Revenue", "sum"),
            Units_Sold=("Quantity", "sum"),
            Invoices=("InvoiceNo", "nunique")
        )
        .reset_index()
        .sort_values("Revenue", ascending=False)
    )

    products.to_csv(
        TABLES / "product_performance.csv",
        index=False
    )

    top = products.head(10).sort_values("Revenue")

    fig, ax = plt.subplots(figsize=(13, 8))

    sns.barplot(
        data=top,
        x="Revenue",
        y="Description",
        ax=ax
    )

    ax.set_title(
        "Top 10 Products by Revenue",
        loc="left",
        pad=18
    )

    ax.set_xlabel("Revenue (£)")
    ax.set_ylabel("Product")

    ax.xaxis.set_major_formatter(
        plt.FuncFormatter(
            lambda x, _: f"£{x:,.0f}"
        )
    )

    fig.tight_layout()

    fig.savefig(
        FIGURES / "top_products.png",
        bbox_inches="tight"
    )

    plt.close(fig)

    return products


# ============================================================
# 8. COUNTRY PERFORMANCE
# ============================================================

def country_analysis(df):

    countries = (
        df.groupby("Country")
        .agg(
            Revenue=("Revenue", "sum"),
            Units_Sold=("Quantity", "sum"),
            Invoices=("InvoiceNo", "nunique"),
            Customers=("CustomerID", "nunique")
        )
        .reset_index()
        .sort_values("Revenue", ascending=False)
    )

    countries["Revenue_Share_%"] = (
        countries["Revenue"]
        / countries["Revenue"].sum()
        * 100
    )

    countries.to_csv(
        TABLES / "country_performance.csv",
        index=False
    )

    top = countries.head(10).sort_values("Revenue")

    fig, ax = plt.subplots(figsize=(13, 8))

    sns.barplot(
        data=top,
        x="Revenue",
        y="Country",
        ax=ax
    )

    ax.set_title(
        "Top 10 Countries by Revenue",
        loc="left",
        pad=18
    )

    ax.set_xlabel("Revenue (£)")
    ax.set_ylabel("Country")

    ax.xaxis.set_major_formatter(
        plt.FuncFormatter(
            lambda x, _: f"£{x:,.0f}"
        )
    )

    fig.tight_layout()

    fig.savefig(
        FIGURES / "country_performance.png",
        bbox_inches="tight"
    )

    plt.close(fig)

    return countries


# ============================================================
# 9. CUSTOMER ANALYSIS
# ============================================================

def customer_analysis(df):

    identified = df.dropna(
        subset=["CustomerID"]
    ).copy()

    customers = (
        identified.groupby("CustomerID")
        .agg(
            Revenue=("Revenue", "sum"),
            Orders=("InvoiceNo", "nunique"),
            Units_Purchased=("Quantity", "sum"),
            Last_Purchase=("InvoiceDate", "max")
        )
        .reset_index()
        .sort_values("Revenue", ascending=False)
    )

    customers.to_csv(
        TABLES / "customer_performance.csv",
        index=False
    )

    top = customers.head(10).copy()

    top["CustomerID"] = (
        top["CustomerID"].astype(str)
    )

    top = top.sort_values("Revenue")

    fig, ax = plt.subplots(figsize=(12, 7))

    sns.barplot(
        data=top,
        x="Revenue",
        y="CustomerID",
        ax=ax
    )

    ax.set_title(
        "Top 10 Customers by Revenue",
        loc="left",
        pad=18
    )

    ax.set_xlabel("Revenue (£)")
    ax.set_ylabel("Customer ID")

    ax.xaxis.set_major_formatter(
        plt.FuncFormatter(
            lambda x, _: f"£{x:,.0f}"
        )
    )

    fig.tight_layout()

    fig.savefig(
        FIGURES / "top_customers.png",
        bbox_inches="tight"
    )

    plt.close(fig)

    return customers


# ============================================================
# 10. PURCHASING PATTERNS
# ============================================================

def purchasing_patterns(df):

    weekday_order = [
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday"
    ]

    weekday = (
        df.groupby("DayOfWeek")
        .agg(
            Revenue=("Revenue", "sum"),
            Invoices=("InvoiceNo", "nunique")
        )
        .reindex(weekday_order)
        .reset_index()
    )

    weekday.to_csv(
        TABLES / "weekday_performance.csv",
        index=False
    )

    fig, ax = plt.subplots(figsize=(13, 6))

    sns.barplot(
        data=weekday,
        x="DayOfWeek",
        y="Revenue",
        ax=ax
    )

    ax.set_title(
        "Revenue by Day of the Week",
        loc="left",
        pad=18
    )

    ax.set_xlabel("Day")
    ax.set_ylabel("Revenue (£)")

    ax.tick_params(axis="x", rotation=25)

    ax.yaxis.set_major_formatter(
        plt.FuncFormatter(
            lambda x, _: f"£{x:,.0f}"
        )
    )

    fig.tight_layout()

    fig.savefig(
        FIGURES / "weekday_revenue.png",
        bbox_inches="tight"
    )

    plt.close(fig)

    # Hourly purchasing patterns

    hourly = (
        df.groupby("Hour")
        .agg(
            Revenue=("Revenue", "sum"),
            Invoices=("InvoiceNo", "nunique")
        )
        .reset_index()
    )

    hourly.to_csv(
        TABLES / "hourly_performance.csv",
        index=False
    )

    fig, ax = plt.subplots(figsize=(13, 6))

    sns.lineplot(
        data=hourly,
        x="Hour",
        y="Invoices",
        marker="o",
        linewidth=2.5,
        ax=ax
    )

    ax.set_title(
        "Invoice Activity by Hour",
        loc="left",
        pad=18
    )

    ax.set_xlabel("Hour of Day")
    ax.set_ylabel("Unique Invoices")

    ax.set_xticks(range(7, 21))

    fig.tight_layout()

    fig.savefig(
        FIGURES / "hourly_invoice_activity.png",
        bbox_inches="tight"
    )

    plt.close(fig)

    return weekday, hourly


# ============================================================
# 11. GENERATE BUSINESS FINDINGS
# ============================================================

def generate_findings(
    metrics,
    monthly,
    products,
    countries,
    customers,
    weekday,
    hourly
):

    findings = []

    findings.append(
        "RETAIL SALES ANALYSIS - BUSINESS FINDINGS"
    )

    findings.append("=" * 65)

    findings.append("\n1. OVERALL PERFORMANCE")

    findings.append(
        f"Total valid sales revenue: "
        f"£{metrics['Total Revenue (£)']:,.2f}"
    )

    findings.append(
        f"Unique invoices: "
        f"{metrics['Unique Invoices']:,}"
    )

    findings.append(
        f"Units sold: {metrics['Units Sold']:,}"
    )

    findings.append("\n2. MONTHLY PERFORMANCE")

    best_month = monthly.loc[
        monthly["Revenue"].idxmax()
    ]

    findings.append(
        f"Highest revenue month: "
        f"{best_month['Month'].strftime('%B %Y')}"
    )

    findings.append(
        f"Revenue: £{best_month['Revenue']:,.2f}"
    )

    findings.append("\n3. PRODUCT PERFORMANCE")

    best_product = products.iloc[0]

    findings.append(
        f"Highest revenue product: "
        f"{best_product['Description']}"
    )

    findings.append(
        f"Revenue: £{best_product['Revenue']:,.2f}"
    )

    findings.append("\n4. COUNTRY PERFORMANCE")

    best_country = countries.iloc[0]

    findings.append(
        f"Leading country: {best_country['Country']}"
    )

    findings.append(
        f"Revenue: £{best_country['Revenue']:,.2f}"
    )

    findings.append(
        f"Revenue contribution: "
        f"{best_country['Revenue_Share_%']:.2f}%"
    )

    findings.append("\n5. CUSTOMER PERFORMANCE")

    findings.append(
        f"Identified customers analysed: "
        f"{len(customers):,}"
    )

    if not customers.empty:

        best_customer = customers.iloc[0]

        findings.append(
            f"Highest revenue customer ID: "
            f"{int(best_customer['CustomerID'])}"
        )

        findings.append(
            f"Customer revenue: "
            f"£{best_customer['Revenue']:,.2f}"
        )

    findings.append("\n6. PURCHASING PATTERNS")

    best_day = weekday.loc[
        weekday["Revenue"].idxmax()
    ]

    findings.append(
        f"Highest revenue weekday: "
        f"{best_day['DayOfWeek']}"
    )

    best_hour = hourly.loc[
        hourly["Invoices"].idxmax()
    ]

    findings.append(
        f"Peak invoice activity hour: "
        f"{int(best_hour['Hour'])}:00"
    )

    findings.append("\n" + "=" * 65)

    findings.append(
        "Interpretation: These are descriptive findings. "
        "They identify observed patterns, not necessarily "
        "causal relationships."
    )

    report = "\n".join(findings)

    with open(
        REPORTS / "eda_business_findings.txt",
        "w",
        encoding="utf-8"
    ) as file:

        file.write(report)

    print("\n" + report)


# ============================================================
# 12. MAIN EXECUTION
# ============================================================

def main():

    print("=" * 65)
    print("RETAIL SALES ANALYSIS")
    print("EXPLORATORY DATA ANALYSIS")
    print("=" * 65)

    df = load_data()

    df = engineer_features(df)

    metrics = calculate_kpis(df)

    monthly = monthly_analysis(df)

    products = product_analysis(df)

    countries = country_analysis(df)

    customers = customer_analysis(df)

    weekday, hourly = purchasing_patterns(df)

    generate_findings(
        metrics,
        monthly,
        products,
        countries,
        customers,
        weekday,
        hourly
    )

    print("\n" + "=" * 65)
    print("EXPLORATORY ANALYSIS COMPLETED")
    print("=" * 65)

    print(f"\nCharts saved in: {FIGURES}")
    print(f"Tables saved in: {TABLES}")
    print(f"Findings saved in: {REPORTS}")


if __name__ == "__main__":
    main()
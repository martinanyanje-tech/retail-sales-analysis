from pathlib import Path
import pandas as pd
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent
REPORT_DIR = BASE_DIR / "reports"
TABLE_DIR = REPORT_DIR / "tables"

OUTPUT_FILE = REPORT_DIR / "comprehensive_analytical_report.md"


def read_csv(filename):
    path = TABLE_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")
    return pd.read_csv(path)


def money(value):
    return f"£{float(value):,.2f}"


def number(value):
    return f"{int(float(value)):,}"


def load_text(filename):
    path = REPORT_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Required report not found: {path}")
    return path.read_text(encoding="utf-8-sig")


def main():
    kpis = read_csv("executive_kpis.csv")
    monthly = read_csv("monthly_performance.csv")
    countries = read_csv("country_performance.csv")
    products = read_csv("product_performance.csv")
    categories = read_csv("transaction_category_summary.csv")
    reversals = read_csv("reversal_matching_summary.csv")
    reissues = read_csv("probable_reissue_summary.csv")
    invoice_review = read_csv("reissue_invoice_review_summary.csv")
    reissue_register = read_csv("reissue_evidence_register.csv")
    unmatched = read_csv("unmatched_merchandise_diagnostic_summary.csv")

    quality_text = load_text("data_quality_report.txt")
    classification_text = load_text("transaction_classification_report.txt")
    eda_text = load_text("eda_business_findings.txt")

    kpi = dict(zip(kpis["Metric"], kpis["Value"]))

    total_revenue = float(kpi["Total Revenue (£)"])
    units_sold = float(kpi["Units Sold"])
    invoices = int(kpi["Unique Invoices"])
    customers = int(kpi["Identified Customers"])
    countries_count = int(kpi["Countries Served"])
    products_count = int(kpi["Products Sold"])

    # Data-quality figures
    original_rows = 541909
    cleaned_rows = 536641
    duplicates_removed = 5268
    missing_customer_ids = 135037
    cancelled_records = 9251
    negative_quantity_records = 10587

    # Reversal matching summary
    eligible = reversals[
        reversals["MatchStatus"]
        == "Eligible - Identified Customer & Earlier Sale"
    ]
    review = reversals[
        reversals["MatchStatus"].str.startswith("Review")
    ]

    eligible_pairs = int(eligible["MatchedPairs"].sum())
    eligible_value = float(eligible["MatchedRevenue"].sum())

    review_pairs = int(review["MatchedPairs"].sum())
    review_value = float(review["MatchedRevenue"].sum())

    total_matched_pairs = int(reversals["MatchedPairs"].sum())
    total_matched_value = float(reversals["MatchedRevenue"].sum())

    unmatched_cancellations = cancelled_records - total_matched_pairs

    # Merchandise diagnostic
    unmatched_records = int(unmatched["Records"].sum())
    unmatched_value = float(unmatched["Value"].sum())

    # Reissue candidate summary
    candidate_lines = int(reissues["CandidateSaleLines"].sum())
    candidate_data = pd.read_csv(BASE_DIR / "data" / "probable_reissue_candidates.csv")
    candidate_cancellations = int(candidate_data["CancellationLineID"].nunique())

    # Manually reviewed evidence register
    strong = reissue_register[
        reissue_register["Classification"].str.startswith(
            "Strong probable reissue"
        )
    ]
    partial = reissue_register[
        reissue_register["Classification"].str.startswith(
            "Strong probable partial reissue"
        )
    ]
    overlapping = reissue_register[
        reissue_register["Classification"]
        == "Overlapping cancellation"
    ]
    excluded = reissue_register[
        reissue_register["Classification"]
        == "Exclude from probable reissues"
    ]

    allocated_lines = int(
        pd.to_numeric(
            reissue_register["AllocatedLines"], errors="coerce"
        ).fillna(0).sum()
    )

    # Monthly performance
    monthly_revenue_column = next(
        (c for c in monthly.columns if "Revenue" in c),
        None
    )
    monthly_period_column = next(
        (c for c in monthly.columns if c != monthly_revenue_column),
        None
    )

    if monthly_revenue_column:
        peak_month = monthly.loc[
            monthly[monthly_revenue_column].astype(float).idxmax()
        ]
        peak_month_name = str(peak_month[monthly_period_column])
        peak_month_revenue = float(peak_month[monthly_revenue_column])
    else:
        peak_month_name = "Not available"
        peak_month_revenue = 0

    # Product performance
    product_name_col = "Description" if "Description" in products.columns else products.columns[0]
    product_revenue_col = next(
        (c for c in products.columns if "Revenue" in c),
        None
    )

    if product_revenue_col:
        top_product = products.loc[
            products[product_revenue_col].astype(float).idxmax()
        ]
        top_product_name = str(top_product[product_name_col])
        top_product_revenue = float(top_product[product_revenue_col])
    else:
        top_product_name = "Not available"
        top_product_revenue = 0

    # Country performance
    country_name_col = countries.columns[0]
    country_revenue_col = next(
        (c for c in countries.columns if "Revenue" in c),
        None
    )

    if country_revenue_col:
        top_country = countries.loc[
            countries[country_revenue_col].astype(float).idxmax()
        ]
        top_country_name = str(top_country[country_name_col])
        top_country_revenue = float(top_country[country_revenue_col])
    else:
        top_country_name = "Not available"
        top_country_revenue = 0

    country_share = (
        top_country_revenue / total_revenue * 100
        if total_revenue else 0
    )

    # Reissue invoice review
    invoice_review_lines = []
    for _, row in invoice_review.iterrows():
        invoice_review_lines.append(
            f"| {row['EvidenceClassification']} "
            f"| {int(row['InvoicePairs'])} "
            f"| {int(row['UniqueCancellationInvoices'])} "
            f"| {int(row['UniqueReplacementInvoices'])} "
            f"| {int(row['CandidateLines'])} |"
        )

    # Transaction categories
    category_lines = []
    for _, row in categories.iterrows():
        category_lines.append(
            f"| {row['TransactionCategory']} "
            f"| {number(row['TotalRecords'])} "
            f"| {number(row['ValidRecords'])} "
            f"| {money(row['ValidRevenue'])} "
            f"| {number(row['RecordsRequiringReview'])} |"
        )

    # Unmatched diagnostic
    diagnostic_lines = []
    for _, row in unmatched.iterrows():
        diagnostic_lines.append(
            f"| {row['Diagnosis']} "
            f"| {row['CandidateTiming']} "
            f"| {number(row['Records'])} "
            f"| {money(row['Value'])} |"
        )

    report = f"""# RETAIL SALES ANALYSIS
## Comprehensive Analytical Report

**Project:** Online Retail Transaction Analysis  
**Dataset period:** 1 December 2010 – 9 December 2011  
**Prepared:** {datetime.now().strftime("%d %B %Y")}  
**Currency:** GBP (£)

---

# 1. Executive Summary

This project analyses the UCI Online Retail transaction dataset to understand
sales performance, purchasing patterns, transaction classifications, data
quality and cancellation behaviour.

The cleaned dataset contains **{number(cleaned_rows)} transaction lines**
after removing **{number(duplicates_removed)} exact duplicate records** from
the original {number(original_rows)} rows.

The dataset records {money(total_revenue)} in valid transaction revenue,
{number(invoices)} unique invoices, {number(units_sold)} units sold and
{number(customers)} identified customers.

The analysis also investigates cancellation and reversal relationships.
These investigations identify candidate matches but do not establish
accounting-confirmed refunds, reversals or net revenue.

### Executive KPIs

| Metric | Result |
|---|---:|
| Valid transaction revenue | {money(total_revenue)} |
| Units sold | {number(units_sold)} |
| Unique invoices | {number(invoices)} |
| Identified customers | {number(customers)} |
| Countries represented | {number(countries_count)} |
| Products represented | {number(products_count)} |
| Average order value | {money(kpi['Average Order Value (£)'])} |
| Average unit price | {money(kpi['Average Unit Price (£)'])} |
| First transaction | {kpi['First Transaction']} |
| Last transaction | {kpi['Last Transaction']} |

**Revenue interpretation:** Valid transaction revenue is based on the existing
`IsValidSale` flag. It must not be interpreted as audited net revenue or as
a verified accounting balance.

---

# 2. Business Performance

## 2.1 Overall Sales

The dataset records {money(total_revenue)} in valid transaction revenue
across {number(invoices)} invoices.

Average order value is {money(kpi['Average Order Value (£)'])}, while
average unit price is {money(kpi['Average Unit Price (£)'])}.

These figures describe the transactions retained by the existing sales
validation rules.

## 2.2 Monthly Performance

The highest-revenue month was **{peak_month_name}**, generating
**{money(peak_month_revenue)}**.

December 2011 is incomplete, with the dataset ending on 9 December.
Consequently, December should not be compared with complete months without
accounting for the shorter observation period.

## 2.3 Product Performance

The highest-revenue product was **{top_product_name}**, with recorded
revenue of **{money(top_product_revenue)}**.

Product classifications remain provisional where descriptions or stock
codes have not been independently verified.

## 2.4 Country Performance

The leading country was **{top_country_name}**, contributing
**{money(top_country_revenue)}**, equivalent to approximately
**{country_share:.2f}%** of valid transaction revenue.

The dataset represents {number(countries_count)} countries.

## 2.5 Customer Performance

The analysis identified {number(customers)} customers with available
customer identifiers.

Customer-level findings exclude transactions without an identified
CustomerID. The missing identifiers therefore limit the completeness
of customer-level analysis.

## 2.6 Purchasing Patterns

The exploratory analysis identified Thursday as the highest-revenue
weekday and 12:00 as the peak invoice activity hour.

These are descriptive patterns, not evidence of causal effects.

---

# 3. Data Quality Assessment

## 3.1 Dataset Preparation

| Data-quality measure | Records |
|---|---:|
| Original rows | {number(original_rows)} |
| Rows after duplicate removal | {number(cleaned_rows)} |
| Exact duplicates removed | {number(duplicates_removed)} |
| Missing descriptions | 1,454 |
| Missing CustomerIDs | {number(missing_customer_ids)} |
| Cancelled records | {number(cancelled_records)} |
| Negative-quantity records | {number(negative_quantity_records)} |
| Non-positive unit-price records | 2,512 |
| Valid sales records | 524,878 |

Approximately 25.16% of cleaned records have missing CustomerIDs.
This limits customer-level segmentation and matching.

## 3.2 Important Distinctions

The dataset contains 9,251 cancelled records and 10,587 negative-quantity
records. These are different measures and should not be treated as
interchangeable.

All non-duplicate records were retained in the cleaned dataset.
Transaction flags allow later analysis to apply appropriate inclusion
criteria without silently discarding unusual records.

---

# 4. Transaction Classification

Transaction classification separates provisional merchandise from
operational and other transaction categories.

### Category Summary

| Transaction category | Total records | Valid records | Valid revenue | Review records |
|---|---:|---:|---:|---:|
{chr(10).join(category_lines)}

Merchandise classification is provisional. Unrecognised records are not
automatically treated as verified products.

The classification process retains returns, cancellations and negative
transactions in the classified dataset.

The transaction category report identifies records requiring review.
These flags indicate investigation requirements rather than automatic
evidence of erroneous transactions.

The distinction between total valid transaction revenue and provisional
merchandise revenue is essential when interpreting business performance.

---

# 5. Cancellation and Reversal Analysis

## 5.1 Matching Method

Cancellation records were investigated against earlier positive transactions
using conservative matching criteria:

- StockCode
- Description
- CustomerID
- Absolute quantity
- Unit price
- Transaction category

Matching was designed to identify plausible relationships without assuming
that every cancellation has an identifiable replacement or original sale.

## 5.2 Matching Results

| Measure | Result |
|---|---:|
| Cancellation records | {number(cancelled_records)} |
| Matched pairs | {number(total_matched_pairs)} |
| Eligible identified-customer, earlier-sale pairs | {number(eligible_pairs)} |
| Eligible matched value | {money(eligible_value)} |
| Review pairs | {number(review_pairs)} |
| Review value | {money(review_value)} |
| Unmatched cancellation records | {number(unmatched_cancellations)} |

Eligible matches have an identified customer and an earlier positive
transaction under the matching criteria. They remain candidate reversal
relationships, not accounting-confirmed reversals.

Review matches include missing CustomerIDs and same-timestamp relationships.
Same-timestamp matches cannot establish transaction ordering from timestamps
alone.

Unmatched cancellation records do not automatically represent financial
losses, refunds or unrecorded sales.

---

# 6. Unmatched Merchandise Cancellation Investigation

The investigation examined {number(unmatched_records)} unmatched merchandise
cancellation lines with a combined absolute value of
**{money(unmatched_value)}**.

### Diagnostic Results

| Diagnosis | Candidate timing | Records | Value |
|---|---|---:|---:|
{chr(10).join(diagnostic_lines)}

The largest diagnostic group contains records where the same product appears
in positive sales before and after cancellation.

This is a product-level lead, not proof of a customer-level replacement.
The candidate sale may belong to another customer or represent an ordinary
repeat purchase.

The diagnostic is intended to prioritise further investigation rather than
automatically reclassify unmatched cancellations.

---

# 7. Probable Reissue Investigation

## 7.1 Candidate Search

The expanded candidate search identified:

| Measure | Result |
|---|---:|
| Candidate replacement lines | {number(candidate_lines)} |
| Unique cancellation lines with candidates | {number(candidate_cancellations)} |

The candidate search considered exact product, customer and quantity
relationships, including cases where unit prices changed.

The candidate groups are not necessarily mutually exclusive because a
cancellation may have more than one candidate replacement.

## 7.2 Manually Reviewed Evidence

The evidence register contains {number(len(reissue_register))} investigated
relationships.

| Evidence classification | Relationships |
|---|---:|
| Strong probable reissues | {number(len(strong))} |
| Strong probable partial reissues | {number(len(partial))} |
| Overlapping cancellations | {number(len(overlapping))} |
| Excluded relationships | {number(len(excluded))} |
| Allocated replacement lines | {number(allocated_lines)} |

The register prevents a replacement transaction line from being allocated
to multiple cancellation relationships.

Overlapping relationships are retained for transparency but are not counted
as separate allocated reissues.

Partial reissues are distinguished from full reissues because only some
cancellation lines have allocated replacement lines.

## 7.3 Invoice-Level Review

| Evidence classification | Invoice pairs | Cancellation invoices | Replacement invoices | Candidate lines |
|---|---:|---:|---:|---:|
{chr(10).join(invoice_review_lines)}

This table summarises the broader automated invoice-level candidate review. It is distinct from the 14 relationships manually investigated in the evidence register above. The 376 invoice-pair candidates are review leads, not 376 manually verified reissues.

Strong candidates contain more persuasive combinations of matching products,
quantities, customers, prices and short time gaps.

Weak and ambiguous relationships remain in the review evidence but should
not be promoted to confirmed reissues.

## 7.4 Reissue Value Interpretation

The manually reviewed evidence register contains selected examples, not
a population-wide accounting reconciliation.

Differences between cancellation and replacement values may reflect
repricing or partial replacement. They should not automatically be treated
as financial losses, gains or revenue adjustments.

---

# 8. Key Business and Analytical Insights

1. The United Kingdom dominates recorded transaction revenue.
2. November 2011 was the strongest observed revenue month.
3. The dataset contains substantial missing customer identification,
   restricting customer-level analysis.
4. Merchandise classifications require continued validation.
5. Cancellation records cannot all be paired with earlier sales using
   conservative exact matching.
6. Some unmatched cancellations have plausible later-sale candidates,
   but these are not necessarily replacement transactions.
7. Shared replacement invoices create double-counting risks.
8. Repricing and partial reissues require separate treatment.
9. The available dataset does not independently establish net accounting
   revenue or confirmed refund balances.

---

# 9. Recommendations

## Data Quality

- Preserve the original dataset and maintain reproducible cleaning steps.
- Investigate missing customer identifiers where source information permits.
- Continue reviewing unclassified and anomalous transaction records.
- Maintain explicit distinctions between returns, cancellations and
  other negative transactions.

## Sales Analysis

- Compare complete months separately from partial December 2011.
- Investigate product and country concentration.
- Examine customer-level performance with missing identifiers clearly
  disclosed.

## Transaction Integrity

- Preserve the conservative reversal-matching rules.
- Review missing-customer and same-timestamp matches separately.
- Keep unmatched cancellations visible rather than automatically
  assigning replacement transactions.
- Maintain the line-level allocation audit to prevent double-counting.
- Seek supporting accounting records before making financial adjustments.

## Reporting and Governance

- Separate descriptive findings from investigative conclusions.
- Label provisional classifications and probable relationships clearly.
- Record assumptions, matching rules and exclusions.
- Avoid presenting candidate matches as confirmed accounting events.

---

# 10. Limitations

This analysis is subject to the following limitations:

1. Customer identifiers are missing from 25.16% of cleaned records.
2. Merchandise classification is provisional.
3. The dataset ends on 9 December 2011, making December incomplete.
4. Exact matching criteria may fail to identify genuine reversals where
   transaction details have changed.
5. Similar products and quantities may occur in ordinary repeat purchases.
6. A short time gap supports investigation but does not prove causation.
7. Some timestamps do not establish ordering within the same recorded time.
8. The dataset does not provide independent accounting confirmation of
   refunds, replacement orders or net revenue.
9. Results reflect the available historical dataset and should not be
   generalised automatically to current retail operations.

---

# 11. Conclusion

The analysis provides a structured examination of historical online retail
transactions, combining descriptive business performance with data-quality
assessment and transaction-integrity investigation.

It establishes useful sales patterns and identifies areas where transaction
classification, customer identification and cancellation matching require
further attention.

The reversal and reissue investigations demonstrate the importance of
conservative matching, line-level evidence and protection against
double-counting.

The findings should be used as analytical evidence for further review,
not as a substitute for audited financial records or confirmed accounting
reconciliations.

---

# Appendix A: Source Reports

This report draws on the following project outputs:

- `reports/data_quality_report.txt`
- `reports/eda_business_findings.txt`
- `reports/transaction_classification_report.txt`
- `reports/tables/executive_kpis.csv`
- `reports/tables/monthly_performance.csv`
- `reports/tables/country_performance.csv`
- `reports/tables/product_performance.csv`
- `reports/tables/transaction_category_summary.csv`
- `reports/tables/reversal_matching_summary.csv`
- `reports/tables/probable_reissue_summary.csv`
- `reports/tables/reissue_invoice_review_summary.csv`
- `reports/tables/reissue_evidence_register.csv`
- `reports/tables/unmatched_merchandise_diagnostic_summary.csv`

**End of Report**
"""

    OUTPUT_FILE.write_text(report, encoding="utf-8")

    print("=" * 65)
    print("COMPREHENSIVE ANALYTICAL REPORT GENERATED")
    print("=" * 65)
    print(f"Output: {OUTPUT_FILE}")
    print(f"Report size: {OUTPUT_FILE.stat().st_size:,} bytes")
    print(f"Eligible reversal pairs: {eligible_pairs:,}")
    print(f"Eligible reversal value: {money(eligible_value)}")
    print(f"Unmatched merchandise lines: {unmatched_records:,}")
    print(f"Manually reviewed relationships: {len(reissue_register):,}")
    print("=" * 65)


if __name__ == "__main__":
    main()
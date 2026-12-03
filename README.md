# Retail Sales Analysis
### End-to-End Business Intelligence and Transaction Integrity Analysis

An end-to-end analysis of historical online retail transactions using Python, Pandas and Power BI. The project examines sales performance, customer and product patterns, transaction classification, data quality, cancellations and potential reissue relationships.

The analysis combines business intelligence reporting with a deeper investigation into transaction integrity, using conservative matching criteria and manually reviewed evidence.

---

## Project Overview

The project uses the UCI Online Retail dataset, covering transactions from **1 December 2010 to 9 December 2011**.

It was designed to answer two broad questions:

1. What do the historical transactions reveal about retail sales performance?
2. What can transaction-level evidence tell us about cancellations, reversals and potential replacement transactions?

Rather than treating every transaction as a straightforward sale, the analysis distinguishes valid sales, operational transactions, cancellations, returns and records requiring further investigation.

## Key Performance Indicators

| Metric | Result |
|---|---:|
| Valid transaction revenue | £10,642,110.80 |
| Unique invoices | 19,960 |
| Units sold | 5,572,420 |
| Identified customers | 4,338 |
| Countries represented | 38 |
| Products represented | 3,922 |
| Average order value | £533.17 |
| Average unit price | £3.92 |

*Revenue represents transactions retained under the project's existing IsValidSale validation rules. It is not an audited net revenue figure.*

## Business Insights

### Sales Performance
- November 2011 recorded the highest monthly revenue: £1,503,866.78.
- The United Kingdom generated £9,001,744.09, approximately 84.59% of valid transaction revenue.
- Thursday was the highest-revenue weekday.
- Peak invoice activity occurred at 12:00.

### Customer Analysis
- The analysis identified 4,338 customers with available customer identifiers.
- Customer-level analysis is limited by missing CustomerIDs in approximately 25.16% of cleaned records.

### Transaction Classification
Transactions were separated into provisional merchandise, postage, manual transactions, marketplace fees and other operational categories.

The classification process also identifies records requiring further review rather than automatically treating uncertain records as verified merchandise.

## Data Quality Assessment

The original dataset contained 541,909 transaction rows.

| Measure | Records |
|---|---:|
| Original records | 541,909 |
| Records after duplicate removal | 536,641 |
| Exact duplicates removed | 5,268 |
| Missing descriptions | 1,454 |
| Missing CustomerIDs | 135,037 |
| Cancelled records | 9,251 |
| Negative-quantity records | 10,587 |
| Non-positive unit-price records | 2,512 |
| Valid sales records | 524,878 |

The cleaning process preserves non-duplicate transaction records and uses explicit flags to support subsequent analysis.

## Transaction Integrity Investigation

An additional analytical component investigates cancellation and potential reversal relationships.

### Cancellation Matching

Conservative matching criteria considered:
- StockCode
- Description
- CustomerID
- Absolute quantity
- Unit price
- Transaction category

Results:

| Measure | Result |
|---|---:|
| Cancellation records | 9,251 |
| Matched pairs | 2,870 |
| Eligible identified-customer, earlier-sale pairs | 2,742 |
| Eligible matched value | £399,846.78 |
| Review pairs | 128 |
| Unmatched cancellation records | 6,381 |

These are candidate relationships, not accounting-confirmed reversals.

### Probable Reissue Investigation

The expanded candidate search identified:
- 460 candidate replacement lines.
- 342 unique cancellation lines with candidates.

A manual evidence register examined 14 relationships:

| Evidence classification | Relationships |
|---|---:|
| Strong probable reissues | 9 |
| Strong probable partial reissues | 1 |
| Overlapping cancellations | 2 |
| Excluded relationships | 2 |
| Allocated replacement lines | 31 |

The investigation distinguishes strong candidates from weak or ambiguous relationships and uses line-level allocation controls to reduce double-counting.

Importantly, automated candidate matches are treated as investigation leads, not confirmed reissues.

## Tools and Technologies

- Python
- Pandas
- NumPy
- SciPy
- Matplotlib
- Power BI
- DAX
- Excel / CSV
- Git and GitHub

## Project Structure

```text
retail-sales-analysis/
│
├── raw/
│   └── Original source dataset
│
├── data/
│   └── Cleaned and classified transaction datasets
│
├── notebooks/
│
├── sql/
│
├── powerbi/
│   └── Power BI report
│
├── reports/
│   ├── comprehensive_analytical_report.md
│   ├── data_quality_report.txt
│   ├── eda_business_findings.txt
│   ├── transaction_classification_report.txt
│   │
│   ├── figures/
│   │
│   └── tables/
│       ├── executive_kpis.csv
│       ├── monthly_performance.csv
│       ├── country_performance.csv
│       ├── product_performance.csv
│       ├── customer_performance.csv
│       ├── transaction_category_summary.csv
│       ├── reversal_matching_summary.csv
│       ├── probable_reissue_summary.csv
│       └── reissue_evidence_register.csv
│
├── clean_data.py
├── classify_transactions.py
├── exploratory_analysis.py
├── validate_reversals.py
├── investigate_probable_reissues.py
├── build_reissue_review.py
├── build_reissue_evidence_register.py
├── diagnose_unmatched_merchandise.py
├── inspect_unmatched_merchandise.py
├── build_analytical_report.py
│
└── README.md
```

## Analytical Limitations

The findings should be interpreted with the following limitations:

1. Customer identifiers are missing from approximately 25.16% of cleaned records.
2. Merchandise classification remains provisional.
3. December 2011 is incomplete because the dataset ends on 9 December.
4. Matching criteria may fail to identify genuine reversals when transaction details differ.
5. Similar products and quantities can occur in ordinary repeat purchases.
6. Candidate replacement relationships are not proof of causation.
7. The dataset does not independently establish audited refunds, replacement orders or net accounting revenue.

## Detailed Analytical Report

The comprehensive report provides further information on:

- Business performance
- Data quality
- Transaction classification
- Cancellation and reversal matching
- Unmatched merchandise cancellation investigation
- Probable reissue investigation
- Evidence classification and allocation
- Business recommendations and limitations

See `reports/comprehensive_analytical_report.md`.

## Project Status

Analytical processing and investigation completed. Power BI reporting developed. Final repository packaging and presentation are in progress.

## Author

**Martin Mwashi Anyanje**

BSc Applied Statistics with IT  
Maseno University
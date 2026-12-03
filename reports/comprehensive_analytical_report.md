# RETAIL SALES ANALYSIS
## Comprehensive Analytical Report

**Project:** Online Retail Transaction Analysis  
**Dataset period:** 1 December 2010 – 9 December 2011  
**Prepared:** 01 December 2026  
**Currency:** GBP (£)

---

# 1. Executive Summary

This project analyses the UCI Online Retail transaction dataset to understand
sales performance, purchasing patterns, transaction classifications, data
quality and cancellation behaviour.

The cleaned dataset contains **536,641 transaction lines**
after removing **5,268 exact duplicate records** from
the original 541,909 rows.

The dataset records £10,642,110.80 in valid transaction revenue,
19,960 unique invoices, 5,572,420 units sold and
4,338 identified customers.

The analysis also investigates cancellation and reversal relationships.
These investigations identify candidate matches but do not establish
accounting-confirmed refunds, reversals or net revenue.

### Executive KPIs

| Metric | Result |
|---|---:|
| Valid transaction revenue | £10,642,110.80 |
| Units sold | 5,572,420 |
| Unique invoices | 19,960 |
| Identified customers | 4,338 |
| Countries represented | 38 |
| Products represented | 3,922 |
| Average order value | £533.17 |
| Average unit price | £3.92 |
| First transaction | 2010-12-01 08:26:00 |
| Last transaction | 2011-12-09 12:50:00 |

**Revenue interpretation:** Valid transaction revenue is based on the existing
`IsValidSale` flag. It must not be interpreted as audited net revenue or as
a verified accounting balance.

---

# 2. Business Performance

## 2.1 Overall Sales

The dataset records £10,642,110.80 in valid transaction revenue
across 19,960 invoices.

Average order value is £533.17, while
average unit price is £3.92.

These figures describe the transactions retained by the existing sales
validation rules.

## 2.2 Monthly Performance

The highest-revenue month was **2011-11**, generating
**£1,503,866.78**.

December 2011 is incomplete, with the dataset ending on 9 December.
Consequently, December should not be compared with complete months without
accounting for the shorter observation period.

## 2.3 Product Performance

The highest-revenue product was **DOTCOM POSTAGE**, with recorded
revenue of **£206,248.77**.

Product classifications remain provisional where descriptions or stock
codes have not been independently verified.

## 2.4 Country Performance

The leading country was **United Kingdom**, contributing
**£9,001,744.09**, equivalent to approximately
**84.59%** of valid transaction revenue.

The dataset represents 38 countries.

## 2.5 Customer Performance

The analysis identified 4,338 customers with available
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
| Original rows | 541,909 |
| Rows after duplicate removal | 536,641 |
| Exact duplicates removed | 5,268 |
| Missing descriptions | 1,454 |
| Missing CustomerIDs | 135,037 |
| Cancelled records | 9,251 |
| Negative-quantity records | 10,587 |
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
| Merchandise - Provisional | 533,590 | 522,446 | £10,245,830.99 | 136 |
| Postage | 1,966 | 1,832 | £284,350.65 | 0 |
| Manual Transactions | 567 | 317 | £77,752.82 | 567 |
| Marketplace Fees | 34 | 2 | £13,761.09 | 0 |
| Bad Debt Adjustments | 3 | 1 | £11,062.06 | 0 |
| Delivery Charges | 224 | 220 | £8,251.00 | 0 |
| Gift Vouchers | 35 | 32 | £769.14 | 0 |
| Financial Charges | 37 | 12 | £165.00 | 0 |
| Packing Charges | 16 | 14 | £105.00 | 0 |
| Samples | 62 | 2 | £63.05 | 0 |
| Discounts | 77 | 0 | £0.00 | 0 |
| Commission | 16 | 0 | £0.00 | 0 |
| Inventory Write-offs | 9 | 0 | £0.00 | 0 |
| Unclassified - Review | 5 | 0 | £0.00 | 5 |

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
| Cancellation records | 9,251 |
| Matched pairs | 2,870 |
| Eligible identified-customer, earlier-sale pairs | 2,742 |
| Eligible matched value | £399,846.78 |
| Review pairs | 128 |
| Review value | £21,219.56 |
| Unmatched cancellation records | 6,381 |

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

The investigation examined 5,850 unmatched merchandise
cancellation lines with a combined absolute value of
**£86,874.51**.

### Diagnostic Results

| Diagnosis | Candidate timing | Records | Value |
|---|---|---:|---:|
| Exact product, customer, quantity and price | Candidates before and after cancellation | 1 | £15.00 |
| Exact product, customer, quantity and price | Only later sale candidates exist | 13 | £101.82 |
| No matching product found in positive sales | No candidate found | 16 | £210.47 |
| Same product and customer; price may differ | Candidates before and after cancellation | 7 | £91.73 |
| Same product, customer and price; quantity differs | Candidates before and after cancellation | 8 | £189.10 |
| Same product, customer and price; quantity differs | Earlier sale candidate exists | 3 | £18.35 |
| Same product, customer and price; quantity differs | Only later sale candidates exist | 13 | £117.54 |
| Same product; customer may differ | Candidates before and after cancellation | 5,670 | £84,317.14 |
| Same product; customer may differ | Earlier sale candidate exists | 73 | £764.45 |
| Same product; customer may differ | Only later sale candidates exist | 46 | £1,048.91 |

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
| Candidate replacement lines | 460 |
| Unique cancellation lines with candidates | 342 |

The candidate search considered exact product, customer and quantity
relationships, including cases where unit prices changed.

The candidate groups are not necessarily mutually exclusive because a
cancellation may have more than one candidate replacement.

## 7.2 Manually Reviewed Evidence

The evidence register contains 14 investigated
relationships.

| Evidence classification | Relationships |
|---|---:|
| Strong probable reissues | 9 |
| Strong probable partial reissues | 1 |
| Overlapping cancellations | 2 |
| Excluded relationships | 2 |
| Allocated replacement lines | 31 |

The register prevents a replacement transaction line from being allocated
to multiple cancellation relationships.

Overlapping relationships are retained for transparency but are not counted
as separate allocated reissues.

Partial reissues are distinguished from full reissues because only some
cancellation lines have allocated replacement lines.

## 7.3 Invoice-Level Review

| Evidence classification | Invoice pairs | Cancellation invoices | Replacement invoices | Candidate lines |
|---|---:|---:|---:|---:|
| Ambiguous - Replacement Shared Across Cancellations | 94 | 67 | 43 | 140 |
| Review - Single Exact Product Match | 12 | 12 | 12 | 12 |
| Review - Single Product, Repriced | 3 | 3 | 3 | 3 |
| Strong Candidate - Multiple Exact Product Matches | 11 | 11 | 11 | 24 |
| Strong Candidate - Multiple Products, Repriced | 1 | 1 | 1 | 2 |
| Strong Candidate - Single Exact Product Match | 33 | 33 | 33 | 33 |
| Weak - Replacement More Than 24 Hours Later | 222 | 142 | 222 | 246 |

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

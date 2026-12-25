# Retail performance and decision report

UCI Online Retail · 1 December 2010 to 9 December 2011 · GBP

## Executive summary

Valid transaction value was **£10.64m**, including **£10.25m** of provisional merchandise and **£0.40m** of operational categories. The UK generated **84.59%** of valid value. Protect UK service capacity while investigating the economics of diversification before committing expansion spend.

November 2011 exceeded October by **£352,603 (30.63%)**. The accounting decomposition attributes **£411,407** to higher invoice volume and **−£58,804** to lower average invoice value. Prepare capacity against observed order counts and investigate the change in basket mix. One year of history cannot establish a recurring seasonal effect.

Customer identity is available for **83.51% of value**. Candidate reversals vary from **657 pairs** within one day to **2,742** without a time limit. Improve identity capture and reconcile candidates against accounting evidence before using them for customer targeting or financial adjustments.

## What business questions can this analysis answer?

### Where is the business concentrated?

The UK contributed £9.00m of £10.64m. The Netherlands and EIRE contributed about £285k and £283k respectively. The concentration supports prioritizing UK continuity. Country totals alone cannot establish which market is most profitable because costs, acquisition spend and margins are unavailable.

### What drove the November increase?

| Metric | October 2011 | November 2011 |
|---|---:|---:|
| Valid transaction value | £1,151,263.73 | £1,503,866.78 |
| Distinct invoices | 2,040 | 2,769 |
| Value per invoice | £564.34 | £543.11 |

Holding October value per invoice constant gives the volume contribution of £411,407.48. Applying the change in value per invoice to November volume gives −£58,804.43. Together they reconcile to £352,603.05. This is an arithmetic decomposition, not proof of a causal driver. December 2011 ends on the 9th and should be excluded from full-month comparisons. December 2010 is the only complete December in the sample.

### How representative is the average order?

The mean valid invoice value was £533.17, versus a median of £303.30 and a 90th percentile of £938.39. Larger invoices raise the mean. Use the median and upper percentile for capacity scenarios, and the mean for aggregate value planning. Invoice value includes operational categories and is not merchandise-only basket value.

### How much customer value can be attributed?

Identified records account for £8,887,208.89 and records without an ID for £1,754,901.91. Approximately 25.16% of cleaned rows lack a customer ID. Row missingness and value missingness have different denominators. Customer rankings cover identified customers only and may be biased. Do not assign missing records to a customer without evidence.

### Can cancellations be treated as confirmed returns?

No. Exact candidate matching uses stock code, description, customer ID, absolute quantity, unit price and transaction category. It consumes earlier sales once in chronological FIFO order. The original investigation identifies 2,742 eligible pairs and 128 further pairs for review. A candidate is not a confirmed refund, and unmatched cancellations are not evidence of fraud. The source lacks a definitive accounting linkage.

## Sensitivity and decision risk

| Assumption | Candidate pairs | Matched sale value |
|---|---:|---:|
| Maximum lag 1 day | 657 | £305,413.48 |
| Maximum lag 7 days | 1,245 | £332,695.32 |
| Maximum lag 30 days | 2,119 | £358,573.88 |
| No maximum lag | 2,742 | £399,846.78 |

Each scenario reruns one-to-one matching on identified customers with strictly earlier sales. A shorter window changes which sales remain available, so the results are scenarios rather than a confirmed return rate. Use the wider scenario to size the review queue and validate against credit notes before booking adjustments. [Calculation output](tables/executive_sensitivity.json) and [implementation](../executive_analysis.py) provide the evidence.

| Measurement choice | Result | Implication |
|---|---:|---|
| Include operational categories | £10,642,110.80 | Use for the published valid transaction measure |
| Provisional merchandise only | £10,245,830.99 | £396,279.81 lower, about 3.72% of the total |
| Retain exact duplicates before cleaning | £10,666,684.54 | £24,573.74 higher, about 0.23% of the cleaned total |
| Quantity-weighted unit price | £1.91 | Sensitive to high-quantity lines and category mix |
| Unweighted mean line unit price | £3.92 | Each line has equal weight |

Exact duplicates may include legitimate repeated lines. The difference measures exposure to the cleaning rule and does not prove every removed line was erroneous. The two unit-price measures answer different questions.

## Recommended decisions

These are proposed operating rules for a future refresh. Thresholds and owners are illustrative and require business approval. The historical dataset does not establish current performance or financial returns.

| Priority and decision | Proposed trigger and action | Owner and timing | Success measure |
|---|---|---|---|
| 1. Protect UK service | If UK share exceeds 80%, review capacity and contingency plans before reallocating resources. Compare service levels and contribution margin across markets before expansion. | Operations lead, quarterly | Track on-time dispatch and contribution margin by country once available |
| 2. Plan peak capacity | If forecast invoices exceed staffed capacity by 10%, compare temporary staffing with delayed fulfillment. Use invoice counts and a range of basket values. | Planning lead, weekly before peak | Track backlog, on-time dispatch and incremental labor cost |
| 3. Improve customer attribution | If unidentified value exceeds 10%, investigate capture channels and pilot an ID-capture fix. Preserve anonymous transactions in totals. | Data owner, within 30 days | Measure identified value share and capture completeness before and after the pilot |
| 4. Reconcile cancellation candidates | Review high-value candidates and missing-ID cases against credit notes. Escalate unresolved differences before financial close. | Finance analyst, monthly | Track reviewed value, confirmed matches and unresolved balance |
| 5. Govern revenue definitions | If operational value exceeds 3% of valid value, publish both total and merchandise measures. Review classification changes and duplicate exceptions. | BI and finance owners, each refresh | Reconcile category totals and log approved classification changes |

No profit, inventory availability, marketing cost or service-level data is present. Collect these measures before making investment, staffing or pricing commitments. Evaluate a pilot against a comparable period and monitor service and cost guardrails.

## Metric definitions

| Metric | Definition and scope |
|---|---|
| Valid transaction value | Sum of Quantity × UnitPrice for rows flagged IsValidSale after cleaning. Includes operational categories. This is not audited net revenue. |
| Provisional merchandise value | Valid transaction value where TransactionCategory is Merchandise - Provisional. Classification is rule-based and subject to review. |
| Operational value | Valid transaction value less provisional merchandise value. Includes non-merchandise categories. |
| Invoice count | Distinct InvoiceNo among valid sale rows in the selected period. |
| Average invoice value | Valid transaction value divided by distinct valid invoices. Median and p90 use invoice-level totals. |
| Country share | Country valid transaction value divided by total valid transaction value in the same period. |
| Identified value share | Valid value on rows with CustomerID divided by all valid value. Missing IDs remain in the denominator. |
| Weighted unit price | Valid transaction value divided by valid quantity. Includes operational quantities. |
| Candidate match | One cancellation line paired to one earlier sale with matching key fields. A candidate needs independent confirmation. |
| Volume effect | Change in invoice count multiplied by prior-period average invoice value. |
| Average-value effect | Current invoice count multiplied by the change in average invoice value. |

## Evidence and limitations

- [Published KPI table](tables/executive_kpis.csv), [monthly performance](tables/monthly_performance.csv), [country performance](tables/country_performance.csv) and [category summary](tables/transaction_category_summary.csv).
- [Reversal matching summary](tables/reversal_matching_summary.csv) and [sensitivity calculations](tables/executive_sensitivity.json).
- [Comprehensive technical report](comprehensive_analytical_report.md) documents cleaning, classifications and investigation evidence.
- The UCI Online Retail sample covers a single historical period. Results describe this dataset and cannot establish current trading conditions or causal effects.
- To regenerate the sensitivity output after preparing the source data, run `python executive_analysis.py` from the project root. The full pipeline also runs this stage.

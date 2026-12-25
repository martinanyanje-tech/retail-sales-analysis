# Power BI report guide

The existing project.pbix is preserved. Import powerbi/exports/sales_invoice.csv as Sales after running the pipeline. This table has one row per invoice, month, country and transaction category. Use distinct invoice counts because an invoice can contain multiple categories. Month is the first day of the month. Use the separate summary exports for integrity and quality views. Create the measures in measures.dax individually.

## Executive overview
Use the full observation period by default. Place valid transaction revenue, provisional merchandise revenue, unique invoices and average order value across the top. Show monthly revenue and country contribution below. Add month and country slicers. Label December 2011 as incomplete. Show the source period in the page header.

## Commercial performance
Show revenue by country and category, units and weighted unit price. Use a ranked product table from product_performance.csv as a separate historical view. Its figures include all valid categories. Label its scope and avoid implying the Sales slicers filter this separate table. Customer analysis requires identified customers and has incomplete coverage.

## Transaction integrity
Import reversal_matching_summary.csv and probable_reissue_summary.csv as separate tables. Show matched pairs by status and category, eligible candidate value and review value. Show candidate replacement counts alongside the evidence register. Label all matches as candidates and distinguish manual relationships from automated lines. These values are not audited refunds.

## Data quality
Import reports/data_quality_summary.csv. Show original and retained rows, duplicates, missing identifiers and invalid quantities. Explain that quality flags can overlap. Use the register and the analytical report for exception details. Summary tables represent the full historical dataset and require independent slicers.

## Validation
Compare the unfiltered revenue and invoice count with reports/tables/executive_kpis.csv. Confirm category totals reconcile with revenue. Check a multi-category invoice is counted once. Verify each visual's filter scope. The existing PBIX was not modified by this text guide.

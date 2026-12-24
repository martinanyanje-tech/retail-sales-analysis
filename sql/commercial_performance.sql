-- Run against the classified transaction view created by run_sql.py.
SELECT
    date_trunc('month', CAST(InvoiceDate AS TIMESTAMP)) AS month,
    Country,
    TransactionCategory,
    SUM(Revenue) AS valid_revenue,
    SUM(Quantity) AS units,
    COUNT(DISTINCT InvoiceNo) AS invoices
FROM transactions
WHERE lower(CAST(IsValidSale AS VARCHAR)) IN ('true', '1', 'yes')
GROUP BY 1, 2, 3
ORDER BY 1, valid_revenue DESC;

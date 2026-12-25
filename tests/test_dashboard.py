import unittest
import pandas as pd
from export_dashboard import build_facts


class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.rows = pd.DataFrame([
            ["1", "2011-01-02", "UK", "Merchandise - Provisional", True, 2, 10],
            ["1", "2011-01-02", "UK", "Postage", True, 1, 3],
            ["2", "2011-02-01", "France", "Merchandise - Provisional", True, 4, 20],
            ["C3", "2011-02-02", "UK", "Postage", False, -1, -3],
        ], columns=["InvoiceNo", "InvoiceDate", "Country", "TransactionCategory",
                    "IsValidSale", "Quantity", "Revenue"])

    def test_reconciles_and_excludes_invalid(self):
        fact, invoices = build_facts(self.rows)
        self.assertEqual(fact.ValidRevenue.sum(), 33)
        self.assertEqual(invoices.ValidRevenue.sum(), 33)
        self.assertEqual(invoices.InvoiceNo.nunique(), 2)
        self.assertEqual(len(invoices), 3)

    def test_missing_dimension_is_preserved(self):
        self.rows.loc[0, "Country"] = None
        fact, _ = build_facts(self.rows)
        self.assertIn("Unknown", fact.Country.values)
        self.assertEqual(fact.ValidRevenue.sum(), 33)


if __name__ == "__main__":
    unittest.main()

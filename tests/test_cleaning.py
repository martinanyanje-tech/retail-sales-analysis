import unittest
import pandas as pd
from clean_data import clean_data


class CleaningTests(unittest.TestCase):
    def test_duplicate_and_cancelled_records(self):
        row = dict(InvoiceNo="100", StockCode="123", Description=" Item ",
                   Quantity=2, UnitPrice=3.5, InvoiceDate="2011-01-01",
                   CustomerID=12345, Country="United Kingdom")
        cancel = dict(row, InvoiceNo="C100", Quantity=-2)
        cleaned, original, duplicates = clean_data(pd.DataFrame([row, row, cancel]))
        self.assertEqual((original, duplicates, len(cleaned)), (3, 1, 2))
        self.assertEqual(int(cleaned.IsValidSale.sum()), 1)
        self.assertEqual(cleaned.Revenue.sum(), 0)
        self.assertEqual(cleaned.iloc[0].Description, "Item")

    def test_missing_customer_is_preserved(self):
        row = dict(InvoiceNo="101", StockCode="123", Description="Item",
                   Quantity=1, UnitPrice=2, InvoiceDate="2011-01-01",
                   CustomerID=None, Country="UK")
        cleaned, _, _ = clean_data(pd.DataFrame([row]))
        self.assertTrue(pd.isna(cleaned.iloc[0].CustomerID))
        self.assertTrue(cleaned.iloc[0].IsValidSale)


if __name__ == "__main__":
    unittest.main()

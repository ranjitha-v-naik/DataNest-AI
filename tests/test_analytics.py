import tempfile
import unittest
from pathlib import Path

import pandas as pd

from backend.services.analytics import analyze_sales


class DataNestAnalyticsTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = Path(self.temp_dir.name) / "sales.csv"

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_csv(self, data):
        pd.DataFrame(data).to_csv(self.csv_path, index=False)

    def test_correct_sales_calculations(self):
        self.write_csv({
            "Date": ["2026-01-01", "2026-01-02"],
            "Product": ["Laptop", "Mouse"],
            "Category": ["Electronics", "Accessories"],
            "Quantity": [10, 5],
            "UnitPrice": [10, 12],
            "Cost": [6, 8]
        })

        result = analyze_sales(self.csv_path)

        self.assertEqual(result["total_revenue"], 160.0)
        self.assertEqual(result["total_profit"], 60.0)
        self.assertEqual(result["total_orders"], 2)
        self.assertEqual(result["total_units"], 15)
        self.assertEqual(result["average_order_value"], 80.0)
        self.assertEqual(result["top_product"], "Laptop")
        self.assertEqual(result["data_quality"]["valid_rows"], 2)

    def test_invalid_and_duplicate_rows(self):
        self.write_csv({
            "Date": ["2026-01-01", "2026-01-02", "2026-01-01"],
            "Product": ["Laptop", "Mouse", "Laptop"],
            "Category": ["Electronics", "Accessories", "Electronics"],
            "Quantity": [10, 0, 10],
            "UnitPrice": [10, 12, 10],
            "Cost": [6, 8, 6]
        })

        result = analyze_sales(self.csv_path)
        quality = result["data_quality"]

        self.assertEqual(quality["total_rows"], 3)
        self.assertEqual(quality["valid_rows"], 1)
        self.assertEqual(quality["invalid_rows"], 1)
        self.assertEqual(quality["duplicate_rows"], 1)
        self.assertEqual(quality["skipped_rows"], 2)
        self.assertEqual(quality["status"], "warning")

    def test_missing_required_column(self):
        self.write_csv({
            "Date": ["2026-01-01"],
            "Product": ["Laptop"]
        })

        with self.assertRaisesRegex(ValueError, "Missing required columns"):
            analyze_sales(self.csv_path)

    def test_empty_dataset(self):
        self.write_csv({
            "Date": [],
            "Product": [],
            "Category": [],
            "Quantity": [],
            "UnitPrice": [],
            "Cost": []
        })

        with self.assertRaisesRegex(ValueError, "empty"):
            analyze_sales(self.csv_path)

    def test_unsupported_file_format(self):
        unsupported_path = Path(self.temp_dir.name) / "sales.txt"
        unsupported_path.write_text("test", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "Only CSV and XLSX"):
            analyze_sales(unsupported_path)

    def test_no_valid_sales_records(self):
        self.write_csv({
            "Date": ["2026-01-01"],
            "Product": ["Laptop"],
            "Category": ["Electronics"],
            "Quantity": [0],
            "UnitPrice": [10],
            "Cost": [6]
        })

        with self.assertRaisesRegex(ValueError, "No valid sales records"):
            analyze_sales(self.csv_path)


if __name__ == "__main__":
    unittest.main(verbosity=2)

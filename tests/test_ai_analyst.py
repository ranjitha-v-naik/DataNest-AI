import tempfile
import unittest
from pathlib import Path

import pandas as pd

from backend.services.ai_analyst import analyze_question


class DataNestAIAnalystTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = Path(self.temp_dir.name) / "sales.csv"

        pd.DataFrame({
            "Date": [
                "2026-01-01", "2026-01-02",
                "2026-01-03"
            ],
            "Product": ["Laptop", "Mouse", "Phone"],
            "Quantity": [10, 10, 10],
            "UnitPrice": [100, 30, 60],
            "Cost": [80, 20, 30]
        }).to_csv(self.csv_path, index=False)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_highest_revenue_product(self):
        result = analyze_question(
            self.csv_path, "Which product generates highest revenue?"
        )
        self.assertIn("Laptop", result["answer"])

    def test_lowest_revenue_product(self):
        result = analyze_question(
            self.csv_path, "Which product generates lowest revenue?"
        )
        self.assertIn("Mouse", result["answer"])

    def test_highest_profit_product(self):
        result = analyze_question(
            self.csv_path, "Which product generates highest profit?"
        )
        self.assertIn("Phone", result["answer"])

    def test_lowest_profit_product(self):
        result = analyze_question(
            self.csv_path, "Which product generates lowest profit?"
        )
        self.assertIn("Mouse", result["answer"])

    def test_total_revenue_question(self):
        result = analyze_question(
            self.csv_path, "What is the total revenue?"
        )
        self.assertIn("1,900.00", result["answer"])

    def test_total_profit_question(self):
        result = analyze_question(
            self.csv_path, "What is the total profit?"
        )
        self.assertIn("600.00", result["answer"])

    def test_empty_question_rejected(self):
        with self.assertRaisesRegex(ValueError, "business question"):
            analyze_question(self.csv_path, "")

    def test_unsupported_file_format(self):
        path = Path(self.temp_dir.name) / "sales.txt"
        path.write_text("test", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "Only CSV and XLSX"):
            analyze_question(path, "Show revenue")


if __name__ == "__main__":
    unittest.main(verbosity=2)

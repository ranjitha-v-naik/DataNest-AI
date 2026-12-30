import tempfile
import unittest
from pathlib import Path

import pandas as pd

from backend.services.anomaly import detect_anomalies


class DataNestAnomalyTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = Path(self.temp_dir.name) / "sales.csv"

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_sales(self, revenues):
        pd.DataFrame({
            "Date": pd.date_range("2026-01-01", periods=len(revenues)),
            "Quantity": [1] * len(revenues),
            "UnitPrice": revenues
        }).to_csv(self.csv_path, index=False)

    def test_normal_sales_have_no_anomalies(self):
        self.write_sales([100, 105, 98, 102, 101, 99, 103])

        result = detect_anomalies(self.csv_path)

        self.assertEqual(result["anomalies_found"], 0)
        self.assertEqual(result["normal_days"], 7)
        self.assertEqual(result["days_analyzed"], 7)

    def test_unusually_high_revenue_is_detected(self):
        self.write_sales([100, 105, 98, 102, 101, 99, 1000])

        result = detect_anomalies(self.csv_path)

        self.assertEqual(result["anomalies_found"], 1)
        self.assertEqual(
            result["anomalies"][0]["observation"],
            "Unusually high revenue"
        )
        self.assertEqual(result["anomalies"][0]["revenue"], 1000.0)

    def test_unusually_low_revenue_is_detected(self):
        self.write_sales([100, 105, 98, 102, 101, 99, 1])

        result = detect_anomalies(self.csv_path)

        self.assertEqual(result["anomalies_found"], 1)
        self.assertEqual(
            result["anomalies"][0]["observation"],
            "Unusually low revenue"
        )

    def test_zero_mad_handling(self):
        self.write_sales([100, 100, 100, 100, 100, 100, 1000])

        result = detect_anomalies(self.csv_path)

        self.assertEqual(result["anomalies_found"], 1)
        self.assertEqual(
            result["anomalies"][0]["anomaly_score"],
            "infinite"
        )

    def test_daily_revenue_output(self):
        self.write_sales([100, 200, 300, 400, 500])

        result = detect_anomalies(self.csv_path)

        self.assertEqual(len(result["daily_revenue"]), 5)
        self.assertEqual(result["daily_revenue"][0]["revenue"], 100.0)

    def test_less_than_five_days_rejected(self):
        self.write_sales([100, 200, 300, 400])

        with self.assertRaisesRegex(ValueError, "At least 5 days"):
            detect_anomalies(self.csv_path)

    def test_missing_required_columns(self):
        pd.DataFrame({
            "Date": ["2026-01-01"],
            "Quantity": [10]
        }).to_csv(self.csv_path, index=False)

        with self.assertRaisesRegex(ValueError, "missing required columns"):
            detect_anomalies(self.csv_path)

    def test_no_valid_sales_data(self):
        pd.DataFrame({
            "Date": ["invalid"],
            "Quantity": [10],
            "UnitPrice": [100]
        }).to_csv(self.csv_path, index=False)

        with self.assertRaisesRegex(ValueError, "No valid sales data"):
            detect_anomalies(self.csv_path)

    def test_unsupported_file_format(self):
        path = Path(self.temp_dir.name) / "sales.txt"
        path.write_text("test", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "Only CSV and XLSX"):
            detect_anomalies(path)


if __name__ == "__main__":
    unittest.main(verbosity=2)

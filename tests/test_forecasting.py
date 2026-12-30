import tempfile
import unittest
from pathlib import Path

import pandas as pd

from backend.services.forecasting import forecast_sales


class DataNestForecastTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.csv_path = Path(self.temp_dir.name) / "sales.csv"

    def tearDown(self):
        self.temp_dir.cleanup()

    def write_history(self, count=30):
        dates = pd.date_range("2026-01-01", periods=count, freq="D")
        pd.DataFrame({
            "Date": dates,
            "Quantity": [10] * count,
            "UnitPrice": [100] * count
        }).to_csv(self.csv_path, index=False)

    def test_seven_day_forecast(self):
        self.write_history()

        result = forecast_sales(self.csv_path)

        self.assertEqual(result["forecast_days"], 7)
        self.assertEqual(len(result["forecast"]), 7)
        self.assertEqual(
            result["method"],
            "7-day moving average with linear trend"
        )

    def test_forecast_dates_start_after_history(self):
        self.write_history()

        result = forecast_sales(self.csv_path, days=3)

        self.assertEqual(
            result["forecast"][0]["date"],
            "2026-01-31"
        )
        self.assertEqual(
            result["forecast"][-1]["date"],
            "2026-02-02"
        )

    def test_constant_sales_prediction(self):
        self.write_history()

        result = forecast_sales(self.csv_path, days=3)

        for item in result["forecast"]:
            self.assertEqual(item["predicted_revenue"], 1000.0)

    def test_custom_forecast_period(self):
        self.write_history()

        result = forecast_sales(self.csv_path, days=14)

        self.assertEqual(result["forecast_days"], 14)
        self.assertEqual(len(result["forecast"]), 14)

    def test_less_than_30_days_rejected(self):
        self.write_history(count=20)

        with self.assertRaisesRegex(ValueError, "At least 30 days"):
            forecast_sales(self.csv_path)

    def test_missing_required_columns(self):
        pd.DataFrame({
            "Date": ["2026-01-01"],
            "Quantity": [10]
        }).to_csv(self.csv_path, index=False)

        with self.assertRaisesRegex(ValueError, "missing required columns"):
            forecast_sales(self.csv_path)

    def test_no_valid_sales_data(self):
        pd.DataFrame({
            "Date": ["invalid"],
            "Quantity": [10],
            "UnitPrice": [100]
        }).to_csv(self.csv_path, index=False)

        with self.assertRaisesRegex(ValueError, "No valid sales data"):
            forecast_sales(self.csv_path)

    def test_unsupported_file_format(self):
        path = Path(self.temp_dir.name) / "sales.txt"
        path.write_text("test", encoding="utf-8")

        with self.assertRaisesRegex(ValueError, "Only CSV and XLSX"):
            forecast_sales(path)

    def test_zero_forecast_days_rejected(self):
        with self.assertRaises(ValueError):
            forecast_sales(self.csv_path, days=0)

    def test_negative_forecast_days_rejected(self):
        with self.assertRaises(ValueError):
            forecast_sales(self.csv_path, days=-7)

    def test_non_integer_forecast_days_rejected(self):
        with self.assertRaises(ValueError):
            forecast_sales(self.csv_path, days=7.5)

    def test_forecast_days_above_90_rejected(self):
        with self.assertRaises(ValueError):
            forecast_sales(self.csv_path, days=91)


if __name__ == "__main__":
    unittest.main(verbosity=2)

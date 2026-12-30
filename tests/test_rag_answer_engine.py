import unittest

from backend.services.rag.answer_engine import RAGAnswerEngine


class RAGAnswerEngineOverviewTests(unittest.TestCase):

    def test_csv_document_overview_question(self):
        engine = object.__new__(RAGAnswerEngine)
        engine._get_csv_data = lambda: {
            "source": {"source": "forecast_test.csv", "chunk_id": "test-1"},
            "headers": [
                "Date", "Product", "Category",
                "Quantity", "UnitPrice", "Cost"
            ],
            "records": [
                ["2026-01-01", "Laptop", "Electronics", "5", "50000", "40000"],
                ["2026-01-02", "Mouse", "Accessories", "6", "500", "250"],
                ["2026-01-03", "Keyboard", "Accessories", "7", "1200", "700"],
                ["2026-01-04", "Laptop", "Electronics", "8", "50000", "40000"],
                ["2026-01-05", "Mouse", "Accessories", "9", "500", "250"],
            ],
        }

        result = engine._answer_csv_question(
            "what is this document about"
        )

        self.assertIsNotNone(result)
        self.assertIn("5 data records", result["answer"])
        self.assertIn("6 columns", result["answer"])
        self.assertIn("Date", result["answer"])
        self.assertNotIn("Sample records:", result["answer"])


if __name__ == "__main__":
    unittest.main()

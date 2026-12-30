import unittest

from backend.services.rag.retriever import DocumentRetriever


class DataNestRAGRetrieverTests(unittest.TestCase):

    def setUp(self):
        self.retriever = DocumentRetriever()
        self.documents = [
            {"text": "Laptop sales revenue increased significantly."},
            {"text": "Mouse sales revenue remained low."},
            {"text": "Phone sales and profit increased."}
        ]

    def test_index_documents(self):
        count = self.retriever.index_documents(self.documents)
        self.assertEqual(count, 3)
        self.assertEqual(len(self.retriever.documents), 3)

    def test_blank_documents_are_ignored(self):
        documents = [
            {"text": "Laptop sales"},
            {"text": "   "},
            {"text": ""},
            {"text": "Phone sales"}
        ]
        count = self.retriever.index_documents(documents)
        self.assertEqual(count, 2)

    def test_search_returns_matching_documents(self):
        self.retriever.index_documents(self.documents)
        results = self.retriever.search("Laptop sales")
        self.assertTrue(results)
        self.assertIn("Laptop", results[0]["text"])

    def test_search_ranks_relevant_documents(self):
        self.retriever.index_documents(self.documents)
        results = self.retriever.search("Laptop sales revenue")
        self.assertEqual(
            results[0]["text"],
            "Laptop sales revenue increased significantly."
        )

    def test_top_k_limits_results(self):
        self.retriever.index_documents(self.documents)
        results = self.retriever.search("sales revenue", top_k=2)
        self.assertLessEqual(len(results), 2)

    def test_results_include_score_and_matched_terms(self):
        self.retriever.index_documents(self.documents)
        results = self.retriever.search("Laptop sales")
        self.assertIn("score", results[0])
        self.assertIn("matched_terms", results[0])
        self.assertGreater(results[0]["score"], 0)

    def test_empty_question_is_rejected(self):
        self.retriever.index_documents(self.documents)
        with self.assertRaises(ValueError):
            self.retriever.search("")

    def test_whitespace_question_is_rejected(self):
        self.retriever.index_documents(self.documents)
        with self.assertRaises(ValueError):
            self.retriever.search("   ")

    def test_search_before_indexing_is_rejected(self):
        with self.assertRaises(ValueError):
            self.retriever.search("Laptop")

    def test_invalid_top_k_is_rejected(self):
        self.retriever.index_documents(self.documents)
        with self.assertRaises(ValueError):
            self.retriever.search("Laptop", top_k=0)

    def test_stop_words_only_return_no_results(self):
        self.retriever.index_documents(self.documents)
        results = self.retriever.search("what is this")
        self.assertEqual(results, [])

    def test_empty_index_is_rejected(self):
        with self.assertRaises(ValueError):
            self.retriever.index_documents([
                {"text": ""},
                {"text": "   "}
            ])

    def test_tokenization_removes_punctuation(self):
        tokens = self.retriever.tokenize("Laptop, SALES! 2026.")
        self.assertEqual(tokens, ["laptop", "sales", "2026"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

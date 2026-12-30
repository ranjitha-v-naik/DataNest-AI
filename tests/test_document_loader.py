import tempfile
import unittest
from pathlib import Path

from backend.services.rag.document_loader import (
    extract_document,
    split_into_chunks,
    process_document,
)


class DocumentLoaderTests(unittest.TestCase):

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)

    def tearDown(self):
        self.temp.cleanup()

    def test_txt_extraction(self):
        path = self.root / "sample.txt"
        path.write_text("Document AI test content.", encoding="utf-8")
        pages = extract_document(path)
        self.assertIn("Document AI test content.", pages[0]["text"])

    def test_empty_txt_rejected(self):
        path = self.root / "empty.txt"
        path.write_text("", encoding="utf-8")
        with self.assertRaises(ValueError):
            extract_document(path)

    def test_csv_preserves_quoted_pipe(self):
        path = self.root / "sample.csv"
        path.write_text(
            'Product,Description\nLaptop,"Fast | portable"\n',
            encoding="utf-8"
        )
        rows = extract_document(path)
        self.assertEqual(len(rows), 2)
        self.assertIn("Fast | portable", rows[1]["text"])

    def test_empty_csv_rejected(self):
        path = self.root / "empty.csv"
        path.write_text("", encoding="utf-8")
        with self.assertRaises(ValueError):
            extract_document(path)

    def test_unsupported_extension_rejected(self):
        path = self.root / "sample.exe"
        path.write_text("test", encoding="utf-8")
        with self.assertRaises(ValueError):
            extract_document(path)

    def test_missing_file_rejected(self):
        with self.assertRaises(ValueError):
            extract_document(self.root / "missing.txt")

    def test_chunking(self):
        chunks = split_into_chunks("A" * 2500, 1000, 150)
        self.assertEqual(len(chunks), 3)
        self.assertTrue(all(chunks))

    def test_invalid_chunk_settings_rejected(self):
        for size, overlap in ((0, 0), (100, 100), (100, -1)):
            with self.subTest(size=size, overlap=overlap):
                with self.assertRaises(ValueError):
                    split_into_chunks("sample", size, overlap)

    def test_process_document_metadata(self):
        path = self.root / "notes.txt"
        path.write_text("Important document content.", encoding="utf-8")
        chunks = process_document(path)
        self.assertEqual(chunks[0]["source"], "notes.txt")
        self.assertEqual(chunks[0]["chunk_id"], 1)
        self.assertIsNone(chunks[0]["page"])


if __name__ == "__main__":
    unittest.main(verbosity=2)

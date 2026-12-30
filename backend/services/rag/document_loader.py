import csv
from pathlib import Path
from pypdf import PdfReader
from pypdf.errors import PdfReadError


SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".csv"}
MAX_DOCUMENT_SIZE = 20 * 1024 * 1024
MAX_PDF_PAGES = 5000
MAX_CSV_ROWS = 100000

CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150


def extract_document(file_path):
    path = Path(file_path)

    if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
        raise ValueError("Unsupported document format.")

    if not path.is_file():
        raise ValueError("Document file does not exist.")

    if path.stat().st_size > MAX_DOCUMENT_SIZE:
        raise ValueError("Document exceeds the 20 MB limit.")

    if path.stat().st_size == 0:
        raise ValueError("Document is empty.")

    extension = path.suffix.lower()

    if extension == ".pdf":
        try:
            reader = PdfReader(str(path), strict=False)

            if reader.is_encrypted:
                try:
                    if not reader.decrypt(""):
                        raise ValueError("Password-protected PDFs are not supported.")
                except Exception as exc:
                    raise ValueError(
                        "Password-protected PDFs are not supported."
                    ) from exc

            if len(reader.pages) > MAX_PDF_PAGES:
                raise ValueError("PDF contains too many pages.")

            pages = []
            for page_number, page in enumerate(reader.pages, start=1):
                try:
                    text = page.extract_text() or ""
                except Exception:
                    continue

                if text.strip():
                    pages.append({"text": text, "page": page_number})

            if not pages:
                raise ValueError(
                    "No readable text found. Scanned PDFs may require OCR."
                )

            return pages

        except ValueError:
            raise
        except (PdfReadError, OSError, Exception) as exc:
            raise ValueError("Unable to read this PDF document.") from exc

    if extension == ".txt":
        try:
            text = path.read_text(encoding="utf-8-sig", errors="replace")
        except OSError as exc:
            raise ValueError("Unable to read this text document.") from exc

        if not text.strip():
            raise ValueError("Text document contains no readable content.")

        return [{"text": text, "page": None}]

    if extension == ".csv":
        rows = []

        try:
            with path.open(
                "r", encoding="utf-8-sig", newline="", errors="replace"
            ) as file:
                reader = csv.reader(file, strict=True)

                for row_number, row in enumerate(reader, start=1):
                    if row_number > MAX_CSV_ROWS:
                        raise ValueError("CSV contains too many rows.")

                    if row:
                        rows.append({
                            "text": " | ".join(
                                value.replace("\r", " ").replace("\n", " ")
                                for value in row
                            ),
                            "csv_row": row,
                            "page": None
                        })
        except csv.Error as exc:
            raise ValueError("CSV file has an invalid format.") from exc
        except OSError as exc:
            raise ValueError("Unable to read this CSV document.") from exc

        if not rows:
            raise ValueError("CSV document contains no readable rows.")

        return rows

    raise ValueError("Unsupported document format.")


def split_into_chunks(text, chunk_size=CHUNK_SIZE,
                      overlap=CHUNK_OVERLAP):
    if (
        isinstance(chunk_size, bool)
        or not isinstance(chunk_size, int)
        or isinstance(overlap, bool)
        or not isinstance(overlap, int)
        or chunk_size <= 0
        or overlap < 0
        or overlap >= chunk_size
    ):
        raise ValueError("Invalid chunk size or overlap.")

    text = " ".join(str(text).split())
    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))
        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end == len(text):
            break

        start = end - overlap

    return chunks


def process_document(file_path):
    path = Path(file_path)
    extracted_pages = extract_document(path)
    results = []

    for page_data in extracted_pages:
        # Preserve CSV rows as structured data; never split quoted values.
        if path.suffix.lower() == ".csv":
            results.append({
                "source": path.name,
                "page": None,
                "chunk_id": len(results) + 1,
                "text": page_data["text"],
                "csv_row": page_data.get("csv_row")
            })
            continue

        chunks = split_into_chunks(page_data["text"])

        for index, chunk in enumerate(chunks, start=1):
            results.append({
                "source": path.name,
                "page": page_data["page"],
                "chunk_id": index,
                "text": chunk
            })

    if not results:
        raise ValueError("No readable document content was extracted.")

    return results

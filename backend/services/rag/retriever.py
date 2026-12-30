
import re
import math
from collections import Counter


class DocumentRetriever:

    STOP_WORDS = {
        "a", "an", "the", "is", "are", "was", "were",
        "what", "why", "how", "when", "where", "who",
        "which", "does", "do", "did", "it", "its",
        "to", "of", "in", "on", "for", "and", "or",
        "with", "by", "be", "as", "at", "from", "this",
        "that", "these", "those", "used", "use"
    }

    def __init__(self):
        self.documents = []
        self.doc_tokens = []
        self.doc_frequencies = Counter()
        self.idf = {}
        self.avg_doc_length = 0

        self.k1 = 1.5
        self.b = 0.75

    def tokenize(self, text):
        tokens = re.findall(
            r"\b[a-zA-Z0-9_]+\b",
            text.lower()
        )

        return [
            token for token in tokens
            if token not in self.STOP_WORDS
        ]

    def index_documents(self, documents):

        self.documents = [
            doc for doc in documents
            if doc.get("text", "").strip()
        ]

        if not self.documents:
            raise ValueError("No valid document text found.")

        self.doc_tokens = [
            self.tokenize(doc["text"])
            for doc in self.documents
        ]

        self.doc_frequencies = Counter()

        for tokens in self.doc_tokens:
            self.doc_frequencies.update(set(tokens))

        total_docs = len(self.documents)

        self.idf = {
            word: math.log(
                1 + (
                    total_docs - frequency + 0.5
                ) / (
                    frequency + 0.5
                )
            )
            for word, frequency in self.doc_frequencies.items()
        }

        self.avg_doc_length = (
            sum(len(tokens) for tokens in self.doc_tokens)
            / max(total_docs, 1)
        )

        return total_docs

    def search(self, question, top_k=3):

        if not self.documents:
            raise ValueError("Index documents before searching.")

        if not question or not question.strip():
            raise ValueError("Question cannot be empty.")

        if top_k < 1:
            raise ValueError("top_k must be positive.")

        query_tokens = self.tokenize(question)

        if not query_tokens:
            return []

        query_terms = set(query_tokens)
        results = []

        for index, tokens in enumerate(self.doc_tokens):

            frequencies = Counter(tokens)
            doc_length = len(tokens)

            score = 0.0

            for term in query_terms:

                frequency = frequencies.get(term, 0)

                if frequency == 0:
                    continue

                numerator = (
                    frequency * (self.k1 + 1)
                )

                denominator = frequency + self.k1 * (
                    1 - self.b
                    + self.b * (
                        doc_length /
                        max(self.avg_doc_length, 1)
                    )
                )

                score += (
                    self.idf.get(term, 0)
                    * numerator
                    / denominator
                )

            matched_terms = query_terms.intersection(
                frequencies.keys()
            )

            coverage = (
                len(matched_terms) /
                len(query_terms)
            )

            # Reward documents matching more query terms.
            score *= 1 + coverage

            # Small bonus for exact phrase matches.
            normalized_text = " ".join(
                self.tokenize(self.documents[index]["text"])
            )

            normalized_query = " ".join(query_tokens)

            if (
                len(query_tokens) >= 2
                and normalized_query in normalized_text
            ):
                score *= 1.5

            if score > 0:
                results.append({
                    **self.documents[index],
                    "score": round(score, 4),
                    "matched_terms": sorted(matched_terms)
                })

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return results[:top_k]

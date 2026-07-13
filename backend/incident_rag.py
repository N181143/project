"""
Incident Pattern Intelligence Agent.

A lightweight retrieval-augmented layer over historical near-miss reports,
incident records, and OISD / Factory Act / DGMS regulatory extracts.
Uses TF-IDF + cosine similarity for retrieval (no external LLM call
required for the demo, so it runs fully offline / air-gapped — a
meaningful property for a plant environment). The retrieved passages are
returned with source IDs so every answer is citable, which the problem
statement calls out as required for OISD/Factory Act compliance coverage.

Swap-in path to a full LLM-backed RAG (e.g. Claude via the Anthropic API)
is noted in ARCHITECTURE.md — this module already returns cleanly
chunked, cited passages that a generation step could summarize.
"""
import os
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

CORPUS_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "incident_corpus.txt")


def _load_chunks():
    with open(CORPUS_PATH, "r") as f:
        raw = f.read()
    blocks = [b.strip() for b in raw.split("\n\n") if b.strip()]
    chunks = []
    for b in blocks:
        header_match = re.match(r"^(\S+)\s*\|\s*(.+?)\s*\|\s*(.+?)\n", b)
        if header_match:
            source_id, location, category = header_match.groups()
        else:
            source_id, location, category = "UNKNOWN", "", ""
        chunks.append({
            "source_id": source_id,
            "location": location,
            "category": category,
            "text": b,
        })
    return chunks


class IncidentRAG:
    def __init__(self):
        self.chunks = _load_chunks()
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.matrix = self.vectorizer.fit_transform([c["text"] for c in self.chunks])

    def search(self, query, top_k=3):
        q_vec = self.vectorizer.transform([query])
        sims = cosine_similarity(q_vec, self.matrix)[0]
        ranked = sorted(zip(self.chunks, sims), key=lambda x: -x[1])
        results = []
        for chunk, score in ranked[:top_k]:
            if score <= 0:
                continue
            results.append({
                "source_id": chunk["source_id"],
                "location": chunk["location"],
                "category": chunk["category"],
                "excerpt": chunk["text"],
                "relevance": round(float(score), 3),
            })
        return results


_engine = None


def get_engine():
    global _engine
    if _engine is None:
        _engine = IncidentRAG()
    return _engine

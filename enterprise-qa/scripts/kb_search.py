#!/usr/bin/env python3
"""
Knowledge Base Search Module - BM25 keyword retrieval over Markdown documents.

Pure Python implementation, no external dependencies.
"""

import math
import os
import re
from pathlib import Path
from typing import Any, Optional

DEFAULT_KB_PATH = Path(__file__).parent.parent / "assets" / "knowledge"


def _get_kb_path() -> Path:
    """Resolve knowledge base root from environment or default."""
    env_path = os.environ.get("ENTERPRISE_QA_KB_PATH")
    if env_path:
        return Path(env_path)
    return DEFAULT_KB_PATH


def _tokenize(text: str) -> list[str]:
    """Simple Chinese-aware tokenization: split by non-word chars, keep CJK chars."""
    # Replace punctuation and whitespace with space
    text = re.sub(r"[^\w一-鿿]", " ", text)
    tokens = []
    for token in text.split():
        token = token.lower().strip()
        if not token:
            continue
        if re.match(r"^[一-鿿]+$", token):
            # Pure Chinese: treat each char as a token for simplicity
            tokens.extend(list(token))
        else:
            tokens.append(token)
    return tokens


def _load_documents() -> dict[str, list[dict[str, Any]]]:
    """Load all .md files under knowledge base, split into sections."""
    kb_path = _get_kb_path()
    docs = {}
    for md_file in sorted(kb_path.rglob("*.md")):
        rel_path = str(md_file.relative_to(kb_path))
        content = md_file.read_text(encoding="utf-8")
        sections = _split_sections(rel_path, content)
        docs[rel_path] = sections
    return docs


def _split_sections(doc_name: str, content: str) -> list[dict[str, Any]]:
    """Split markdown content into sections by ## headers."""
    sections = []
    lines = content.splitlines()
    current_title = doc_name
    current_lines = []

    for line in lines:
        if line.startswith("## "):
            if current_lines:
                sections.append({
                    "doc": doc_name,
                    "section": current_title,
                    "content": "\n".join(current_lines).strip(),
                })
            current_title = line.replace("## ", "").strip()
            current_lines = []
        else:
            current_lines.append(line)

    if current_lines:
        sections.append({
            "doc": doc_name,
            "section": current_title,
            "content": "\n".join(current_lines).strip(),
        })

    # Also add the whole document as a fallback section
    sections.append({
        "doc": doc_name,
        "section": "全文",
        "content": content.strip(),
    })
    return sections


class BM25Index:
    """Simple BM25 indexer for document sections."""

    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self.sections: list[dict[str, Any]] = []
        self.df: dict[str, int] = {}
        self.idf: dict[str, float] = {}
        self.doc_freqs: list[dict[str, int]] = []
        self.doc_lengths: list[int] = []
        self.avgdl: float = 0.0
        self.N: int = 0

    def build(self, docs: dict[str, list[dict[str, Any]]]) -> None:
        """Build index from loaded documents."""
        for doc_sections in docs.values():
            for sec in doc_sections:
                tokens = _tokenize(sec["content"])
                freq: dict[str, int] = {}
                for t in tokens:
                    freq[t] = freq.get(t, 0) + 1
                self.sections.append(sec)
                self.doc_freqs.append(freq)
                self.doc_lengths.append(len(tokens))

        self.N = len(self.sections)
        if self.N == 0:
            return

        self.avgdl = sum(self.doc_lengths) / self.N

        # Document frequency
        for freq in self.doc_freqs:
            for term in freq:
                self.df[term] = self.df.get(term, 0) + 1

        # IDF calculation
        for term, df in self.df.items():
            self.idf[term] = math.log((self.N - df + 0.5) / (df + 0.5) + 1)

    def search(self, query: str, top_k: int = 3) -> list[dict[str, Any]]:
        """Search sections by BM25 score."""
        q_tokens = _tokenize(query)
        if not q_tokens or self.N == 0:
            return []

        scores = [0.0] * self.N
        for i, freq in enumerate(self.doc_freqs):
            dl = self.doc_lengths[i]
            score = 0.0
            for term in q_tokens:
                if term not in freq:
                    continue
                idf = self.idf.get(term, 0)
                tf = freq[term]
                denom = tf + self.k1 * (1 - self.b + self.b * dl / self.avgdl)
                score += idf * (tf * (self.k1 + 1)) / denom
            scores[i] = score

        # Get top-k indices
        indexed = list(enumerate(scores))
        indexed.sort(key=lambda x: x[1], reverse=True)
        results = []
        for idx, score in indexed[:top_k]:
            if score <= 0:
                continue
            sec = self.sections[idx].copy()
            sec["score"] = round(score, 4)
            results.append(sec)
        return results


# Global lazy-loaded index
_index: Optional[BM25Index] = None


def _get_index() -> BM25Index:
    """Lazy build BM25 index."""
    global _index
    if _index is None:
        _index = BM25Index()
        docs = _load_documents()
        _index.build(docs)
    return _index


def search_kb(query: str, top_k: int = 3) -> list[dict[str, Any]]:
    """Search knowledge base for relevant sections.

    Returns list of dicts with keys: doc, section, content, score
    """
    idx = _get_index()
    return idx.search(query, top_k)


def get_doc_content(doc_name: str) -> Optional[str]:
    """Get full content of a specific knowledge base document."""
    kb_path = _get_kb_path()
    target = kb_path / doc_name
    try:
        return target.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None

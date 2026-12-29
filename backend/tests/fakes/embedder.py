"""Deterministic stand-in for the embedding service.

Vectors come from a hash of the text, so the same text always gives the
same unit-length vector and no model is loaded. It subclasses the real
service, so similarity_search is the real ranking code.
"""

import hashlib
from typing import Any, Dict, List

import numpy as np

from app.services.embedding_service import EmbeddingService

DIMENSIONS = 384  # matches all-MiniLM-L6-v2


class FakeEmbedder(EmbeddingService):
    def __init__(self, dimensions: int = DIMENSIONS) -> None:
        # The real __init__ loads the model, so it is not called.
        self.dimensions = dimensions
        self.embedding_dim = dimensions
        self.calls: List[str] = []

    def embed_text(self, text: str) -> List[float]:
        self.calls.append(text)
        seed = int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")
        vector = np.random.default_rng(seed).standard_normal(self.dimensions)
        vector /= np.linalg.norm(vector)
        return vector.astype(np.float32).tolist()

    def embed_chunks(self, chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Match EmbeddingService: add an 'embedding' to each chunk dict in place."""
        for chunk in chunks:
            chunk["embedding"] = self.embed_text(chunk["content"])
        return chunks

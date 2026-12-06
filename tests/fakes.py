"""Shared test doubles."""
from __future__ import annotations


class FakeEmbeddings:
    """Deterministic one-hot embeddings keyed on marker words (chromadb 1.5 interface)."""

    @classmethod
    def name(cls) -> str:
        return "fake"

    def get_config(self) -> dict:
        return {}

    @staticmethod
    def build_from_config(config):
        return FakeEmbeddings()

    def supported_spaces(self) -> list[str]:
        return ["cosine"]

    def is_legacy(self) -> bool:
        return False

    def _embed_one(self, text: str):
        lowered = text.lower()
        if "alpha" in lowered:
            return [1.0, 0.0, 0.0]
        if "beta" in lowered:
            return [0.0, 1.0, 0.0]
        return [0.0, 0.0, 1.0]

    def __call__(self, input):
        return [self._embed_one(t) for t in input]

    def embed_query(self, input):
        return [self._embed_one(t) for t in input]

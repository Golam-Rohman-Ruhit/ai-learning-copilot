"""Chroma-backed vector store with metadata filtering and cosine similarity."""
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.types import Documents, EmbeddingFunction, Embeddings

from app.config import PROJECT_ROOT, Settings

DEFAULT_COLLECTION = "knowledge_base"


class BgeM3EmbeddingFunction(EmbeddingFunction):
    """BGE-M3 multilingual embeddings via sentence-transformers (lazy, GPU auto)."""

    def __init__(self, device: str = "auto"):
        self._device = device
        self._model = None

    @classmethod
    def name(cls) -> str:
        return "bge-m3"

    def get_config(self) -> dict:
        return {"device": self._device}

    @staticmethod
    def build_from_config(config: dict) -> "BgeM3EmbeddingFunction":
        return BgeM3EmbeddingFunction(device=config.get("device", "auto"))

    def supported_spaces(self) -> list[str]:
        return ["cosine"]

    def _resolve_device(self) -> str | None:
        """Translate the config value to what torch accepts: 'auto' → None."""
        if self._device == "auto":
            return None
        return self._device

    def _load(self):
        if self._model is None:
            import os

            # hf-mirror.com is the reliable route when huggingface.co is blocked
            os.environ.setdefault("HF_ENDPOINT", "https://hf-mirror.com")
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer("BAAI/bge-m3", device=self._resolve_device())
        return self._model

    def __call__(self, input: Documents) -> Embeddings:
        model = self._load()
        return model.encode(list(input), normalize_embeddings=True).tolist()

    def embed_query(self, input: Documents) -> Embeddings:
        """chromadb 1.5+ query path: batch in, batch out."""
        return self.__call__(input)


@dataclass
class ChunkHit:
    """One retrieved chunk with its similarity score and metadata."""

    chunk_id: str
    text: str
    score: float
    metadata: dict[str, Any]


class VectorStore:
    """Persistent Chroma collection for course-material chunks."""

    def __init__(
        self,
        settings: Settings | None = None,
        embedding_fn: EmbeddingFunction | None = None,
        collection: str = DEFAULT_COLLECTION,
    ):
        settings = settings or Settings()
        chroma_path = Path(settings.chroma_path)
        if not chroma_path.is_absolute():
            chroma_path = PROJECT_ROOT / chroma_path
        self._client = chromadb.PersistentClient(path=str(chroma_path))
        self._embedding_fn = embedding_fn or BgeM3EmbeddingFunction(device=settings.embedding_device)
        self._collection = self._client.get_or_create_collection(
            name=collection,
            embedding_function=self._embedding_fn,
            metadata={"hnsw:space": "cosine"},
        )

    def add_chunks(
        self,
        resource_id: int,
        title: str,
        discipline: str,
        level: str,
        kps: list[str],
        status: str,
        chunks: list[str],
        pages: list[int | None] | None = None,
    ) -> int:
        """Index a resource's chunks. Returns the number of chunks added."""
        if not chunks:
            return 0
        if not kps:
            raise ValueError("kps must contain at least one knowledge point")
        if pages is not None and len(pages) != len(chunks):
            raise ValueError("pages must match chunks length")
        page_list = list(pages) if pages is not None else [None] * len(chunks)
        batch_size = 5000  # chromadb caps a single add at 5461 embeddings
        for start in range(0, len(chunks), batch_size):
            batch = chunks[start:start + batch_size]
            ids = [f"r{resource_id}-c{start + i}" for i in range(len(batch))]
            metadatas = [
                {
                    "resource_id": resource_id,
                    "title": title,
                    "discipline": discipline,
                    "level": level,
                    "kps": list(kps),
                    "status": status,
                    "chunk_index": start + i,
                    "page": page_list[start + i] or 0,
                }
                for i in range(len(batch))
            ]
            self._collection.add(ids=ids, documents=batch, metadatas=metadatas)
        return len(chunks)

    def search(
        self,
        query: str,
        discipline: str | None = None,
        level: str | None = None,
        kps: list[str] | None = None,
        k: int = 5,
        approved_only: bool = True,
    ) -> list[ChunkHit]:
        """Vector search with optional metadata filters; scores are cosine similarity."""
        clauses: list[dict] = []
        if discipline:
            clauses.append({"discipline": discipline})
        if level:
            clauses.append({"level": level})
        if approved_only:
            clauses.append({"status": "approved"})
        if kps:
            if len(kps) == 1:
                clauses.append({"kps": {"$contains": kps[0]}})
            else:
                clauses.append({"$or": [{"kps": {"$contains": kp}} for kp in kps]})
        where = self._build_where(clauses)

        result = self._collection.query(
            query_texts=[query],
            n_results=k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        hits = []
        for chunk_id, text, meta, distance in zip(
            result["ids"][0],
            result["documents"][0],
            result["metadatas"][0],
            result["distances"][0],
        ):
            hits.append(
                ChunkHit(
                    chunk_id=chunk_id,
                    text=text,
                    score=1.0 - distance,  # cosine distance → similarity
                    metadata=dict(meta),
                )
            )
        return hits

    @staticmethod
    def _build_where(clauses: list[dict]) -> dict | None:
        """Build a chroma where filter: single clause bare, multiple under $and."""
        if not clauses:
            return None
        if len(clauses) == 1:
            return clauses[0]
        return {"$and": clauses}

    def delete_resource(self, resource_id: int) -> None:
        """Remove all chunks belonging to a resource."""
        self._collection.delete(where={"resource_id": resource_id})

    def count(self) -> int:
        return self._collection.count()

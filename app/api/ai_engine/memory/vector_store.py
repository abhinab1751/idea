import os
import json
import importlib
from typing import Optional, List
from llm.embedding_engine import EmbeddingEngine

class VectorStore:
    def __init__(self):
        self.embedding_engine = EmbeddingEngine()
        self.pinecone_api_key = os.getenv("PINECONE_API_KEY", "")
        self.pinecone_index = os.getenv("PINECONE_INDEX", "garuda-threats")
        self.pinecone_host = os.getenv("PINECONE_HOST", "")
        self._local_store: list = []
        self._use_pinecone = bool(self.pinecone_api_key and self.pinecone_host)

    async def upsertThreat(self, event_id: str, text: str, metadata: dict):
        embedding = await self.embedding_engine.generateEmbedding(text)
        if self._use_pinecone:
            await self._pineconeUpsert(event_id, embedding, metadata)
        else:
            self._localUpsert(event_id, embedding, metadata)

    async def querySimilarThreats(self, text: str, top_k: int = 5) -> List[dict]:
        embedding = await self.embedding_engine.generateEmbedding(text)
        if self._use_pinecone:
            return await self._pineconeQuery(embedding, top_k)
        return self._localQuery(embedding, top_k)

    async def _pineconeUpsert(self, event_id: str, embedding: list, metadata: dict):
        try:
            httpx = importlib.import_module("httpx")
        except Exception:
            self._localUpsert(event_id, embedding, metadata)
            return

        headers = {"Api-Key": self.pinecone_api_key, "Content-Type": "application/json"}
        payload = {"vectors": [{"id": event_id, "values": embedding, "metadata": metadata}]}
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.post(f"{self.pinecone_host}/vectors/upsert", headers=headers, json=payload)
        except Exception:
            self._use_pinecone = False
            self._localUpsert(event_id, embedding, metadata)

    async def _pineconeQuery(self, embedding: list, top_k: int) -> List[dict]:
        try:
            httpx = importlib.import_module("httpx")
        except Exception:
            return self._localQuery(embedding, top_k)

        headers = {"Api-Key": self.pinecone_api_key, "Content-Type": "application/json"}
        payload = {"vector": embedding, "topK": top_k, "includeMetadata": True}
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.post(f"{self.pinecone_host}/query", headers=headers, json=payload)
                data = response.json()
                return [match.get("metadata", {}) for match in data.get("matches", [])]
        except Exception:
            self._use_pinecone = False
            return self._localQuery(embedding, top_k)

    def _localUpsert(self, event_id: str, embedding: list, metadata: dict):
        self._local_store = [e for e in self._local_store if e["id"] != event_id]
        self._local_store.append({"id": event_id, "embedding": embedding, "metadata": metadata})

    def _localQuery(self, embedding: list, top_k: int) -> List[dict]:
        if not self._local_store:
            return []
        scored = []
        for entry in self._local_store:
            score = self._cosineSimilarity(embedding, entry["embedding"])
            scored.append((score, entry["metadata"]))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [meta for _, meta in scored[:top_k]]

    def _cosineSimilarity(self, a: list, b: list) -> float:
        if not a or not b or len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = sum(x ** 2 for x in a) ** 0.5
        mag_b = sum(x ** 2 for x in b) ** 0.5
        if mag_a == 0 or mag_b == 0:
            return 0.0
        return dot / (mag_a * mag_b)
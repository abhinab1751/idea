import os
import httpx
import asyncio
from typing import List, Optional

GROQ_EMBED_URL = "https://api.groq.com/openai/v1/embeddings"
EMBED_MODEL = "nomic-embed-text-v1_5"

class EmbeddingEngine:
    def __init__(self):
        self.groq_api_key = os.getenv("GROQ_API_KEY", "")
        self.timeout = 20.0

    async def generateEmbedding(self, text: str) -> Optional[List[float]]:
        if not self.groq_api_key:
            return self._generateFallbackEmbedding(text)

        try:
            headers = {
                "Authorization": f"Bearer {self.groq_api_key}",
                "Content-Type": "application/json",
            }
            payload = {"model": EMBED_MODEL, "input": text}

            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(GROQ_EMBED_URL, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                return data["data"][0]["embedding"]
        except Exception:
            return self._generateFallbackEmbedding(text)

    async def generateBatchEmbeddings(self, texts: List[str]) -> List[Optional[List[float]]]:
        tasks = [self.generateEmbedding(text) for text in texts]
        return await asyncio.gather(*tasks)

    def _generateFallbackEmbedding(self, text: str) -> List[float]:
        import hashlib
        hash_val = int(hashlib.md5(text.encode()).hexdigest(), 16)
        seed = hash_val % (2**32)
        import random
        rng = random.Random(seed)
        return [rng.uniform(-1, 1) for _ in range(768)]
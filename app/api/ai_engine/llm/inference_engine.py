import os
import httpx
import asyncio
from typing import Optional

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.3-70b-versatile"
GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"

class InferenceEngine:
    def __init__(self):
        self.groq_api_key = os.getenv("GROQ_API_KEY", "")
        self.gemini_api_key = os.getenv("GEMINI_API_KEY", "")
        self.timeout = 30.0
        self.max_retries = 3

    async def generate(self, prompt: str, max_tokens: int = 1024) -> str:
        for attempt in range(self.max_retries):
            try:
                result = await self._callGroq(prompt, max_tokens)
                if result:
                    return result
            except Exception:
                pass

            try:
                result = await self._callGemini(prompt, max_tokens)
                if result:
                    return result
            except Exception:
                pass

            if attempt < self.max_retries - 1:
                await asyncio.sleep(2 ** attempt)

        return "{}"

    async def _callGroq(self, prompt: str, max_tokens: int) -> Optional[str]:
        if not self.groq_api_key:
            return None

        headers = {
            "Authorization": f"Bearer {self.groq_api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": GROQ_MODEL,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": 0.2,
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(GROQ_API_URL, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            return data["choices"][0]["message"]["content"]

    async def _callGemini(self, prompt: str, max_tokens: int) -> Optional[str]:
        if not self.gemini_api_key:
            return None

        url = f"{GEMINI_API_URL}?key={self.gemini_api_key}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.2},
        }

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.post(url, json=payload)
            response.raise_for_status()
            data = response.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
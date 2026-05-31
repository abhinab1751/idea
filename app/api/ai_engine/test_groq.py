import asyncio
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(dotenv_path=Path(__file__).parent / ".env")

import os

print("GROQ KEY:", os.getenv("GROQ_API_KEY"))

async def test():
    import httpx
    key = os.getenv("GROQ_API_KEY", "")
    headers = {
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": "llama3-70b-8192",
        "messages": [{"role": "user", "content": "respond only in JSON: {message: HELLO}"}],
        "max_tokens": 50,
        "temperature": 0.2,
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload
        )
        print("STATUS:", response.status_code)
        print("RESPONSE:", response.text)

asyncio.run(test())

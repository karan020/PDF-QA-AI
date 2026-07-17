"""
modules/llm.py
Wraps calls to the Groq API - the final step that
turns retrieved context + a question into a grounded answer.
"""
import os

from dotenv import load_dotenv
from groq import Groq

load_dotenv()

MODEL_NAME = os.environ.get("LLM_MODEL", "llama-3.3-70b-versatile")
MAX_TOKENS = 1000

_client = None


def get_client() -> Groq:
    global _client
    if _client is None:
        _client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
    return _client


def generate_answer(system_prompt: str, messages: list[dict]) -> str:
    client = get_client()
    response = client.chat.completions.create(
        model=MODEL_NAME,
        max_tokens=MAX_TOKENS,
        messages=[{"role": "system", "content": system_prompt}] + messages,
    )
    return response.choices[0].message.content

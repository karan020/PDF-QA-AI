"""
modules/chunker.py
Splits cleaned text into overlapping chunks so each embedded
piece is small enough for accurate retrieval but still has
enough surrounding context.
"""
import os

from dotenv import load_dotenv

load_dotenv()

DEFAULT_CHUNK_SIZE = int(os.environ.get("CHUNK_SIZE", 700))
DEFAULT_CHUNK_OVERLAP = int(os.environ.get("CHUNK_OVERLAP", 150))


def chunk_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    if overlap >= chunk_size:
        raise ValueError("overlap must be smaller than chunk_size")

    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        start += chunk_size - overlap
    return chunks

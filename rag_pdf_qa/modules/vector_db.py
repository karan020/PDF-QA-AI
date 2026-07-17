"""
modules/vector_db.py
Per-session FAISS vector store: build, persist, load, search,
and delete the index that backs one PDF's chunks.

Each session gets its own folder under vector_store/<session_id>/
so different PDFs never mix context.
"""
import os
import pickle
from pathlib import Path

import faiss
import numpy as np
from dotenv import load_dotenv

from modules.embeddings import embed_texts

load_dotenv()


def _paths(vector_store_dir: str, session_id: str):
    d = Path(vector_store_dir) / session_id
    d.mkdir(parents=True, exist_ok=True)
    return d / "index.faiss", d / "chunks.pkl"


def build_index(vector_store_dir: str, session_id: str, chunks: list[str]) -> int:
    """Embeds chunks, builds a FAISS index, and persists both to disk."""
    if not chunks:
        raise ValueError("No chunks to index.")

    vectors = embed_texts(chunks)
    index = faiss.IndexFlatL2(vectors.shape[1])
    index.add(vectors)

    index_path, chunks_path = _paths(vector_store_dir, session_id)
    faiss.write_index(index, str(index_path))
    with open(chunks_path, "wb") as f:
        pickle.dump(chunks, f)

    return len(chunks)


def load_index(vector_store_dir: str, session_id: str):
    index_path, chunks_path = _paths(vector_store_dir, session_id)
    if not index_path.exists() or not chunks_path.exists():
        return None, None
    index = faiss.read_index(str(index_path))
    with open(chunks_path, "rb") as f:
        chunks = pickle.load(f)
    return index, chunks


def search(vector_store_dir: str, session_id: str, query_vector: np.ndarray, top_k: int = 4) -> list[str]:
    index, chunks = load_index(vector_store_dir, session_id)
    if index is None:
        return []
    _, indices = index.search(query_vector, min(top_k, len(chunks)))
    return [chunks[i] for i in indices[0] if i != -1]


def delete_index(vector_store_dir: str, session_id: str) -> None:
    index_path, chunks_path = _paths(vector_store_dir, session_id)
    index_path.unlink(missing_ok=True)
    chunks_path.unlink(missing_ok=True)
    try:
        (Path(vector_store_dir) / session_id).rmdir()
    except OSError:
        pass  # directory not empty or already gone - fine to leave it

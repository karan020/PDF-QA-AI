"""
modules/embeddings.py
Local embedding model wrapper (sentence-transformers). Loaded
once per process and reused across requests.
"""
import os

import numpy as np
from dotenv import load_dotenv
from sentence_transformers import SentenceTransformer

load_dotenv()

MODEL_NAME = os.environ.get("EMBEDDING_MODEL", "all-MiniLM-L6-v2")

_model = None


def get_model() -> SentenceTransformer:
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def embed_texts(texts: list[str]) -> np.ndarray:
    model = get_model()
    vectors = model.encode(texts, show_progress_bar=False)
    return np.array(vectors, dtype="float32")


def embed_query(query: str) -> np.ndarray:
    return embed_texts([query])

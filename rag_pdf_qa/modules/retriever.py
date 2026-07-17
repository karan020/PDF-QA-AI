"""
modules/retriever.py
Combines embeddings + vector_db to retrieve the most relevant
PDF chunks for a given question.
"""
import os

from dotenv import load_dotenv

from modules import vector_db
from modules.embeddings import embed_query

load_dotenv()

DEFAULT_TOP_K = int(os.environ.get("TOP_K", 4))


def retrieve_context(
    vector_store_dir: str,
    session_id: str,
    question: str,
    top_k: int = DEFAULT_TOP_K,
) -> list[str]:
    query_vector = embed_query(question)
    return vector_db.search(vector_store_dir, session_id, query_vector, top_k=top_k)

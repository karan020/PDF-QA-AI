"""
modules/mongodb.py
The persistence layer, backed by MongoDB instead of a SQL database.

Two collections:
  sessions -> one document per "New Chat" (== one PDF conversation thread)
  messages -> one document per user/assistant message, linked by session_id

Connection settings come from environment variables (see .env):
  MONGO_URI  - e.g. mongodb://localhost:27017 or an Atlas connection string
  MONGO_DB   - database name, defaults to "rag_chat_db"
"""
import os
from datetime import datetime, timezone
from typing import Optional

from dotenv import load_dotenv
from pymongo import MongoClient, DESCENDING

from modules.utils import new_id

load_dotenv()

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://localhost:27017")
MONGO_DB = os.environ.get("MONGO_DB", "rag_chat_db")

_client: Optional[MongoClient] = None


def get_db():
    """Lazily creates (and reuses) a single MongoClient for the process."""
    global _client
    if _client is None:
        _client = MongoClient(MONGO_URI)
    return _client[MONGO_DB]


def sessions_collection():
    return get_db()["sessions"]


def messages_collection():
    return get_db()["messages"]


# ---------------- Sessions ----------------

def create_session(title: str = "New Chat") -> dict:
    """Equivalent of clicking "+ New Chat"."""
    doc = {
        "_id": new_id(),
        "title": title,
        "pdf_filename": None,
        "created_at": datetime.now(timezone.utc),
    }
    sessions_collection().insert_one(doc)
    return doc


def list_sessions() -> list[dict]:
    """Chat history for the sidebar, most recent first."""
    return list(sessions_collection().find().sort("created_at", DESCENDING))


def get_session(session_id: str) -> Optional[dict]:
    return sessions_collection().find_one({"_id": session_id})


def set_session_pdf(session_id: str, filename: str, title: str) -> None:
    sessions_collection().update_one(
        {"_id": session_id},
        {"$set": {"pdf_filename": filename, "title": title}},
    )


def delete_session(session_id: str) -> None:
    sessions_collection().delete_one({"_id": session_id})
    messages_collection().delete_many({"session_id": session_id})


# ---------------- Messages ----------------

def add_message(session_id: str, role: str, content: str) -> dict:
    doc = {
        "_id": new_id(),
        "session_id": session_id,
        "role": role,
        "content": content,
        "created_at": datetime.now(timezone.utc),
    }
    messages_collection().insert_one(doc)
    return doc


def get_messages(session_id: str) -> list[dict]:
    return list(
        messages_collection()
        .find({"session_id": session_id})
        .sort("created_at", 1)
    )

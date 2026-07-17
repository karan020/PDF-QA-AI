"""
modules/sqlite_db.py
The persistence layer, backed by SQLite instead of MongoDB.

Two tables:
  sessions -> one row per "New Chat" (== one PDF conversation thread)
  messages -> one row per user/assistant message, linked by session_id

This provides the same interface as mongodb.py but uses SQLite for
local storage without requiring MongoDB installation.
"""
import sqlite3
from datetime import datetime, timezone
from typing import Optional

from modules.utils import new_id

DB_PATH = "rag_chat.db"


def get_db():
    """Creates or returns the SQLite database connection."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    _init_db(conn)
    return conn


def _init_db(conn):
    """Creates tables if they don't exist."""
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL,
            pdf_filename TEXT,
            created_at TEXT NOT NULL
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at TEXT NOT NULL,
            FOREIGN KEY (session_id) REFERENCES sessions(id)
        )
    """)
    conn.commit()


# ---------------- Sessions ----------------

def create_session(title: str = "New Chat") -> dict:
    """Equivalent of clicking "+ New Chat"."""
    conn = get_db()
    cursor = conn.cursor()
    session_id = new_id()
    created_at = datetime.now(timezone.utc).isoformat()
    
    cursor.execute(
        "INSERT INTO sessions (id, title, pdf_filename, created_at) VALUES (?, ?, ?, ?)",
        (session_id, title, None, created_at)
    )
    conn.commit()
    
    return {
        "_id": session_id,
        "title": title,
        "pdf_filename": None,
        "created_at": datetime.now(timezone.utc),
    }


def list_sessions() -> list[dict]:
    """Chat history for the sidebar, most recent first."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sessions ORDER BY created_at DESC")
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {
            "_id": row["id"],
            "title": row["title"],
            "pdf_filename": row["pdf_filename"],
            "created_at": datetime.fromisoformat(row["created_at"]),
        }
        for row in rows
    ]


def get_session(session_id: str) -> Optional[dict]:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM sessions WHERE id = ?", (session_id,))
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return {
            "_id": row["id"],
            "title": row["title"],
            "pdf_filename": row["pdf_filename"],
            "created_at": datetime.fromisoformat(row["created_at"]),
        }
    return None


def set_session_pdf(session_id: str, filename: str, title: str) -> None:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE sessions SET pdf_filename = ?, title = ? WHERE id = ?",
        (filename, title, session_id)
    )
    conn.commit()
    conn.close()


def delete_session(session_id: str) -> None:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute("DELETE FROM messages WHERE session_id = ?", (session_id,))
    cursor.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
    conn.commit()
    conn.close()


# ---------------- Messages ----------------

def add_message(session_id: str, role: str, content: str) -> dict:
    conn = get_db()
    cursor = conn.cursor()
    message_id = new_id()
    created_at = datetime.now(timezone.utc).isoformat()
    
    cursor.execute(
        "INSERT INTO messages (id, session_id, role, content, created_at) VALUES (?, ?, ?, ?, ?)",
        (message_id, session_id, role, content, created_at)
    )
    conn.commit()
    conn.close()
    
    return {
        "_id": message_id,
        "session_id": session_id,
        "role": role,
        "content": content,
        "created_at": datetime.now(timezone.utc),
    }


def get_messages(session_id: str) -> list[dict]:
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM messages WHERE session_id = ? ORDER BY created_at ASC",
        (session_id,)
    )
    rows = cursor.fetchall()
    conn.close()
    
    return [
        {
            "_id": row["id"],
            "session_id": row["session_id"],
            "role": row["role"],
            "content": row["content"],
            "created_at": datetime.fromisoformat(row["created_at"]),
        }
        for row in rows
    ]

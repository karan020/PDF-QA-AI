"""
modules/utils.py
Small shared helpers used across the other modules.
"""
import uuid


def new_id() -> str:
    """Generates a string ID used as both Mongo _id and FAISS folder name."""
    return str(uuid.uuid4())


def safe_filename(filename: str) -> str:
    """Strips characters that aren't safe for a filesystem path."""
    return "".join(c for c in filename if c.isalnum() or c in ("-", "_", ".", " ")).strip()

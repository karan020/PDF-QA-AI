"""
modules/pdf_loader.py
Loads a PDF from disk and extracts its raw text, page by page.
"""
from pathlib import Path

from pypdf import PdfReader


def load_pdf(pdf_path: str) -> str:
    """Extracts and returns the raw text from a PDF file."""
    reader = PdfReader(pdf_path)
    pages_text = [page.extract_text() or "" for page in reader.pages]
    return "\n".join(pages_text)


def save_uploaded_file(file_bytes: bytes, filename: str, upload_dir: str) -> str:
    """Saves uploaded PDF bytes to disk and returns the saved path."""
    Path(upload_dir).mkdir(parents=True, exist_ok=True)
    save_path = Path(upload_dir) / filename
    with open(save_path, "wb") as f:
        f.write(file_bytes)
    return str(save_path)

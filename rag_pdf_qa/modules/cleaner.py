"""
modules/cleaner.py
Cleans raw PDF text before it gets chunked and embedded:
collapses whitespace, rejoins hyphenated line breaks, and
drops empty lines.
"""
import re


def clean_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)                 # collapse repeated spaces/tabs
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)         # rejoin hyphenated line breaks
    text = re.sub(r"\n{3,}", "\n\n", text)               # collapse excessive blank lines
    lines = [line.strip() for line in text.split("\n")]
    return "\n".join(line for line in lines if line)

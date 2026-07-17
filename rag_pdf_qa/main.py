"""
main.py - FastAPI backend for the Custom PDF QA app.

Pipeline per request:
  upload  -> pdf_loader -> cleaner -> chunker -> vector_db.build_index
  chat    -> retriever  -> prompt  -> llm.generate_answer
  history -> modules/mongodb.py (MongoDB)

Run with:
    uvicorn main:app --reload --port 8000
"""
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from modules import pdf_loader, cleaner, chunker, vector_db, retriever, prompt, llm, sqlite_db as mongodb

load_dotenv()

BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / os.environ.get("UPLOAD_FOLDER", "uploads")
VECTOR_STORE_DIR = BASE_DIR / "vector_store"
UPLOAD_DIR.mkdir(exist_ok=True)
VECTOR_STORE_DIR.mkdir(exist_ok=True)

app = FastAPI(title="Custom PDF QA API")

# Allow the Streamlit frontend (different port) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ChatRequest(BaseModel):
    question: str


def _serialize_session(doc: dict) -> dict:
    return {
        "id": doc["_id"],
        "title": doc["title"],
        "pdf_filename": doc.get("pdf_filename"),
        "created_at": doc["created_at"].isoformat(),
    }


def _serialize_message(doc: dict) -> dict:
    return {
        "id": doc["_id"],
        "role": doc["role"],
        "content": doc["content"],
        "created_at": doc["created_at"].isoformat(),
    }


@app.post("/sessions")
def create_session():
    """Equivalent of clicking "+ New Chat"."""
    session = mongodb.create_session()
    return _serialize_session(session)


@app.get("/sessions")
def list_sessions():
    """Chat history shown in the sidebar, most recent first."""
    return [_serialize_session(s) for s in mongodb.list_sessions()]


@app.get("/sessions/{session_id}/messages")
def get_messages(session_id: str):
    if not mongodb.get_session(session_id):
        raise HTTPException(404, "Session not found")
    return [_serialize_message(m) for m in mongodb.get_messages(session_id)]


@app.post("/sessions/{session_id}/upload")
def upload_pdf(session_id: str, file: UploadFile = File(...)):
    session = mongodb.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Only PDF files are supported")

    saved_name = f"{session_id}_{file.filename}"
    pdf_path = pdf_loader.save_uploaded_file(file.file.read(), saved_name, str(UPLOAD_DIR))

    raw_text = pdf_loader.load_pdf(pdf_path)
    cleaned = cleaner.clean_text(raw_text)
    chunks = chunker.chunk_text(cleaned)
    if not chunks:
        raise HTTPException(400, "No extractable text found in this PDF.")

    num_chunks = vector_db.build_index(str(VECTOR_STORE_DIR), session_id, chunks)

    title = file.filename.rsplit(".", 1)[0][:40]  # nice sidebar label
    mongodb.set_session_pdf(session_id, file.filename, title)

    return {"filename": file.filename, "chunks_indexed": num_chunks}


@app.post("/sessions/{session_id}/chat")
def chat(session_id: str, req: ChatRequest):
    session = mongodb.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    if not session.get("pdf_filename"):
        raise HTTPException(400, "Upload a PDF to this chat before asking questions")

    # Save the user's message first.
    mongodb.add_message(session_id, "user", req.question)

    # Retrieve relevant chunks from the PDF's vector index.
    context_chunks = retriever.retrieve_context(str(VECTOR_STORE_DIR), session_id, req.question)

    # Build recent history (last 10 messages) for conversational context.
    past_msgs = mongodb.get_messages(session_id)
    history = [{"role": m["role"], "content": m["content"]} for m in past_msgs[:-1]][-10:]

    system_prompt = prompt.build_system_prompt(context_chunks)
    messages = prompt.build_messages(history, req.question)
    answer = llm.generate_answer(system_prompt, messages)

    mongodb.add_message(session_id, "assistant", answer)

    return {"answer": answer, "sources": context_chunks}


@app.delete("/sessions/{session_id}")
def delete_session(session_id: str):
    session = mongodb.get_session(session_id)
    if not session:
        raise HTTPException(404, "Session not found")
    vector_db.delete_index(str(VECTOR_STORE_DIR), session_id)
    mongodb.delete_session(session_id)
    return {"deleted": session_id}

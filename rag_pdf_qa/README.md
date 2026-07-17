# rag_pdf_qa

A ChatGPT-style app for asking questions about your own PDFs — "New Chat"
button, persistent chat history, and grounded answers via retrieval-augmented
generation (RAG).

## Structure

```
rag_pdf_qa/
├── app.py                 ← Streamlit frontend (New Chat + history + chat UI)
├── main.py                ← FastAPI backend (Uvicorn serves this)
├── requirements.txt
├── .env                   ← API keys + MongoDB connection string
│
├── uploads/               ← raw uploaded PDFs land here
├── vector_store/          ← one FAISS index per chat session
│
├── modules/
│   ├── pdf_loader.py      ← extract text from PDF, save uploads
│   ├── cleaner.py         ← normalize/clean extracted text
│   ├── chunker.py         ← split text into overlapping chunks
│   ├── embeddings.py      ← local sentence-transformers embedding model
│   ├── vector_db.py       ← build/load/search/delete FAISS index per session
│   ├── retriever.py       ← embeddings + vector_db -> top-k relevant chunks
│   ├── prompt.py          ← builds the system prompt + message list
│   ├── llm.py             ← calls Claude with grounded context
│   ├── mongodb.py         ← chat session + message persistence (MongoDB)
│   └── utils.py           ← shared helpers (IDs, filename sanitizing)
│
└── README.md
```

## Pipeline

**Upload:** `pdf_loader` → `cleaner` → `chunker` → `vector_db.build_index`
(embeds chunks with `embeddings.py`, persists a FAISS index under
`vector_store/<session_id>/`)

**Ask a question:** `retriever` (embed question, search that session's FAISS
index) → `prompt` (build system prompt + message history) → `llm.generate_answer`
(calls Claude) → answer saved to MongoDB and returned.

**Chat history:** every session and message is a document in MongoDB
(`modules/mongodb.py`), so switching chats in the sidebar or restarting the
server doesn't lose anything.

## Setup

1. **MongoDB** — have an instance reachable (local `mongod`, Docker, or
   Atlas). No manual schema setup needed; collections are created on first
   write.

2. **Environment variables** — edit `.env`:
   ```
   ANTHROPIC_API_KEY=your-anthropic-api-key
   MONGODB_URI=mongodb://localhost:27017
   MONGODB_DB=rag_pdf_qa
   API_URL=http://localhost:8000
   ```

3. **Install dependencies**
   ```bash
   python -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
   ```

4. **Run the backend**
   ```bash
   uvicorn main:app --reload --port 8000
   ```

5. **Run the frontend** (separate terminal)
   ```bash
   streamlit run app.py
   ```

Open the URL Streamlit prints (usually `http://localhost:8501`).

## How it maps to "ChatGPT-like" behavior

| Feature              | Implementation                                                  |
|----------------------|-------------------------------------------------------------------|
| "+ New Chat"         | `POST /sessions` → `mongodb.create_session()`                      |
| Sidebar history      | `GET /sessions` → `mongodb.list_sessions()`, newest first          |
| Switching chats       | Frontend re-fetches `GET /sessions/{id}/messages`                  |
| Persistent memory     | MongoDB `sessions` + `messages` collections                        |
| Per-chat "knowledge"  | Each session has its own FAISS index under `vector_store/<id>/`    |
| Deleting a chat       | `DELETE /sessions/{id}` removes the session, its messages, and index |

## Notes for production

- **CORS** is wide open (`allow_origins=["*"]`) — restrict this before deploying.
- **Auth**: there's no login here — anyone hitting the API sees every session.
  Add auth (JWT, OAuth) if this needs to be multi-user/private.
- **Mongo indexes**: for larger datasets, add an index on
  `messages.session_id` and `sessions.created_at` for faster lookups.
- **Vector store at scale**: FAISS-on-disk is fine for a single machine.
  For multi-instance deployments, move to a managed vector DB (Pinecone,
  Qdrant, Milvus, or pgvector) instead of local files.
- **File storage**: uploaded PDFs currently sit in `uploads/` on local disk —
  move to object storage (S3, GCS) for a real deployment.

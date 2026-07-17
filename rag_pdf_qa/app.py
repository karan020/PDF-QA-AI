"""
app.py - Streamlit frontend for the Custom PDF QA app.

Run with:
    streamlit run app.py

Talks to the FastAPI backend in main.py (must be running separately,
e.g. via `uvicorn main:app --reload --port 8000`).
"""
import os

import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

API_URL = os.environ.get("API_URL", "http://localhost:8000")

st.set_page_config(page_title="PDF QA Chat", page_icon="📄", layout="wide")

if "active_session_id" not in st.session_state:
    st.session_state.active_session_id = None


def api_get(path):
    r = requests.get(f"{API_URL}{path}")
    r.raise_for_status()
    return r.json()


def api_post(path, **kwargs):
    r = requests.post(f"{API_URL}{path}", **kwargs)
    r.raise_for_status()
    return r.json()


def api_delete(path):
    r = requests.delete(f"{API_URL}{path}")
    r.raise_for_status()
    return r.json()


# ---------------- Sidebar: New Chat + History ----------------
with st.sidebar:
    st.title("📄 PDF QA Chat")

    if st.button("➕ New Chat", use_container_width=True, type="primary"):
        new_session = api_post("/sessions")
        st.session_state.active_session_id = new_session["id"]
        st.rerun()

    st.divider()
    st.caption("Chat History")

    try:
        sessions = api_get("/sessions")
    except requests.exceptions.ConnectionError:
        st.error("Backend not reachable. Start it with:\n\nuvicorn main:app --reload")
        sessions = []

    for s in sessions:
        col1, col2 = st.columns([5, 1])
        label = s["title"] or "New Chat"
        is_active = s["id"] == st.session_state.active_session_id
        with col1:
            if st.button(
                ("👉 " if is_active else "💬 ") + label,
                key=f"select_{s['id']}",
                use_container_width=True,
            ):
                st.session_state.active_session_id = s["id"]
                st.rerun()
        with col2:
            if st.button("🗑️", key=f"del_{s['id']}"):
                api_delete(f"/sessions/{s['id']}")
                if st.session_state.active_session_id == s["id"]:
                    st.session_state.active_session_id = None
                st.rerun()

# ---------------- Main panel ----------------
if st.session_state.active_session_id is None:
    st.info("Click **New Chat** in the sidebar to start a PDF conversation.")
    st.stop()

session_id = st.session_state.active_session_id
current_session = next((s for s in sessions if s["id"] == session_id), None)

st.subheader(current_session["title"] if current_session else "New Chat")

# --- PDF upload (only needed once per session) ---
if not current_session or not current_session.get("pdf_filename"):
    uploaded_file = st.file_uploader("Upload a PDF to start asking questions", type=["pdf"])
    if uploaded_file is not None:
        with st.spinner("Indexing PDF... this can take a moment for large files."):
            files = {"file": (uploaded_file.name, uploaded_file.getvalue(), "application/pdf")}
            result = api_post(f"/sessions/{session_id}/upload", files=files)
        st.success(f"Indexed {result['chunks_indexed']} chunks from {result['filename']}")
        st.rerun()
else:
    st.caption(f"📎 {current_session['pdf_filename']}")

# --- Render existing messages ---
messages = api_get(f"/sessions/{session_id}/messages")
for m in messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])

# --- Chat input ---
if current_session and current_session.get("pdf_filename"):
    question = st.chat_input("Ask something about the PDF...")
    if question:
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                resp = api_post(f"/sessions/{session_id}/chat", json={"question": question})
            st.markdown(resp["answer"])
        st.rerun()

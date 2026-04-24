import streamlit as st
import requests
from pathlib import Path

# ── Config ────────────────────────────────────────────────────────────────────

API_URL = "http://localhost:8000"

st.set_page_config(
    page_title="InsightRAG",
    page_icon="🔍",
    layout="wide",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────

st.markdown("""
<style>
    /* Chat bubbles */
    .user-bubble {
        background: #1e1e3f;
        border: 1px solid #4c4c9f;
        border-radius: 12px 12px 2px 12px;
        padding: 12px 16px;
        margin: 4px 0;
        color: #e2e2f0;
        font-size: 0.9rem;
    }
    .assistant-bubble {
        background: #0f1117;
        border: 1px solid #2a2a3e;
        border-radius: 12px 12px 12px 2px;
        padding: 12px 16px;
        margin: 4px 0;
        color: #e2e2f0;
        font-size: 0.9rem;
        line-height: 1.7;
    }
    .source-card {
        background: #1a1a2e;
        border: 1px solid #2a2a4e;
        border-radius: 8px;
        padding: 8px 12px;
        font-size: 0.78rem;
        color: #6272a4;
        margin-top: 4px;
    }
    .chunk-count {
        background: #2a2a4e;
        color: #7c6af7;
        border-radius: 12px;
        padding: 2px 8px;
        font-size: 0.72rem;
        font-weight: 600;
    }
</style>
""", unsafe_allow_html=True)

# ── Session State ─────────────────────────────────────────────────────────────

if "messages" not in st.session_state:
    st.session_state.messages = []  # list of {"role": "user"|"assistant", "content": str, "sources": [...]}

# ── Helpers ───────────────────────────────────────────────────────────────────

def get_file_icon(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    return {"pdf": "📕", "txt": "📄", "docx": "📝", "md": "📋"}.get(ext, "📄")


def fetch_documents():
    try:
        res = requests.get(f"{API_URL}/documents", timeout=5)
        res.raise_for_status()
        return res.json()
    except Exception:
        return None


def ingest_file(uploaded_file):
    try:
        # Detect mime type from extension since Streamlit may return None
        ext = Path(uploaded_file.name).suffix.lower()
        mime_map = {
            ".pdf":  "application/pdf",
            ".txt":  "text/plain",
            ".md":   "text/plain",
            ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        }
        mime_type = mime_map.get(ext, "application/octet-stream")
        file_bytes = uploaded_file.read()

        res = requests.post(
            f"{API_URL}/ingest",
            files={"file": (uploaded_file.name, file_bytes, mime_type)},
            timeout=60,
        )
        res.raise_for_status()
        return res.json(), None
    except requests.HTTPError as e:
        return None, e.response.json().get("detail", str(e))
    except Exception as e:
        return None, str(e)


def query_api(question: str):
    try:
        res = requests.post(
            f"{API_URL}/query",
            json={"question": question},
            timeout=120,  # Ollama can be slow on first run
        )
        res.raise_for_status()
        return res.json(), None
    except requests.ConnectionError:
        return None, "Cannot connect to API. Is `uvicorn app.main:app --reload` running?"
    except requests.Timeout:
        return None, "Request timed out. The model may be loading — try again in a moment."
    except requests.HTTPError as e:
        return None, e.response.json().get("detail", str(e))
    except Exception as e:
        return None, str(e)


def delete_document(source: str):
    try:
        res = requests.delete(f"{API_URL}/documents/{requests.utils.quote(source)}", timeout=10)
        res.raise_for_status()
        return True, None
    except requests.HTTPError as e:
        return False, e.response.json().get("detail", str(e))
    except Exception as e:
        return False, str(e)


# ── Layout ────────────────────────────────────────────────────────────────────

st.title("🔍 InsightRAG")
st.caption("Query your personal knowledge base with natural language.")

sidebar, chat_col = st.columns([1, 2.2], gap="large")

# ── Sidebar ───────────────────────────────────────────────────────────────────

with sidebar:
    st.subheader("📁 Upload Document")

    uploaded = st.file_uploader(
        "Choose a file",
        type=["pdf", "txt", "docx", "md"],
        label_visibility="collapsed",
    )

    if uploaded:
        if st.button("⬆️ Ingest Document", use_container_width=True, type="primary"):
            with st.spinner(f"Ingesting **{uploaded.name}**…"):
                data, err = ingest_file(uploaded)

            if err:
                st.error(f"❌ {err}")
            else:
                st.success(f"✅ {data['chunks_added']} chunks added from **{data['filename']}**")
                st.rerun()

    st.divider()
    st.subheader("📚 Knowledge Base")

    docs_data = fetch_documents()

    if docs_data is None:
        st.warning("⚠️ Cannot reach API. Is the server running?")
    elif docs_data["total_chunks"] == 0:
        st.info("No documents yet. Upload one above.")
    else:
        # Group by source
        grouped: dict[str, int] = {}
        for d in docs_data["documents"]:
            grouped[d["source"]] = grouped.get(d["source"], 0) + 1

        st.caption(f"{len(grouped)} document(s) · {docs_data['total_chunks']} total chunks")

        for source, count in grouped.items():
            col1, col2 = st.columns([4, 1])
            with col1:
                st.markdown(
                    f"{get_file_icon(source)} **{source}** "
                    f"<span class='chunk-count'>{count} chunks</span>",
                    unsafe_allow_html=True,
                )
            with col2:
                if st.button("✕", key=f"del_{source}", help=f"Delete {source}"):
                    ok, err = delete_document(source)
                    if ok:
                        st.success(f"Deleted **{source}**")
                        st.rerun()
                    else:
                        st.error(err)

# ── Chat Area ─────────────────────────────────────────────────────────────────

with chat_col:

    # Render conversation history
    chat_container = st.container()

    with chat_container:
        if not st.session_state.messages:
            st.markdown("#### Ask anything about your documents")
            st.markdown(
                "Upload documents on the left, then type a question below. "
                "InsightRAG will retrieve the most relevant context and generate a grounded answer."
            )
            st.markdown("")
            # Suggestion chips
            suggestions = [
                "Summarize the main topics",
                "What are the key conclusions?",
                "What does the document say about…",
            ]
            cols = st.columns(len(suggestions))
            for col, suggestion in zip(cols, suggestions):
                with col:
                    if st.button(suggestion, use_container_width=True):
                        st.session_state.pending_question = suggestion
                        st.rerun()

        for msg in st.session_state.messages:
            if msg["role"] == "user":
                st.markdown(
                    f"<div class='user-bubble'>👤 &nbsp;<strong>You</strong><br/>{msg['content']}</div>",
                    unsafe_allow_html=True,
                )
            else:
                st.markdown(
                    f"<div class='assistant-bubble'>🤖 &nbsp;<strong>InsightRAG</strong><br/>{msg['content']}</div>",
                    unsafe_allow_html=True,
                )
                # Sources expander
                if msg.get("sources"):
                    with st.expander(f"📎 {len(msg['sources'])} source(s) retrieved"):
                        for src in msg["sources"]:
                            st.markdown(
                                f"<div class='source-card'>"
                                f"<strong>{get_file_icon(src['source'])} {src['source']}</strong>"
                                f" · chunk {src['chunk_index']}<br/>{src['preview']}…"
                                f"</div>",
                                unsafe_allow_html=True,
                            )

    st.divider()

    # Input row
    input_col, btn_col = st.columns([5, 1])

    with input_col:
        # Pre-fill if a suggestion was clicked
        default_q = st.session_state.pop("pending_question", "")
        question = st.text_input(
            "Your question",
            value=default_q,
            placeholder="e.g. What are the main conclusions of the document?",
            label_visibility="collapsed",
        )

    with btn_col:
        ask = st.button("Ask ➤", type="primary", use_container_width=True)

    if ask and question.strip():
        q = question.strip()
        st.session_state.messages.append({"role": "user", "content": q})
        st.session_state.pending_answer = q
        st.rerun()

    if "pending_answer" in st.session_state:
        q = st.session_state.pop("pending_answer")
        with st.spinner("Thinking…"):
            data, err = query_api(q)
        if err:
            st.session_state.messages.append({
                "role": "assistant",
                "content": f"⚠️ Error: {err}",
                "sources": [],
            })
        else:
            answer = data.get("answer", "")
            if not answer:
                answer = "⚠️ The API returned an empty answer. Check the uvicorn terminal for errors."
            st.session_state.messages.append({
                "role": "assistant",
                "content": answer,
                "sources": data.get("sources", []),
            })
        st.rerun()

    # Clear chat button
    if st.session_state.messages:
        if st.button("🗑️ Clear chat", use_container_width=True):
            st.session_state.messages = []
            st.rerun()
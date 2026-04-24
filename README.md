# 🔍 InsightRAG

A **Retrieval-Augmented Generation (RAG)** chatbot that lets you query your personal knowledge base using semantic search and GPT.

Built with **Python · FastAPI · LangChain · ChromaDB · OpenAI**

---

## Features

- 📄 Upload PDF, TXT, DOCX, or Markdown files
- ✂️ Automatic document chunking with configurable size & overlap
- 🧠 Semantic embedding via OpenAI `text-embedding-3-small`
- 🗄️ Persistent vector storage with ChromaDB
- 💬 Natural language Q&A grounded in your documents
- 🌐 Clean chat UI with source attribution
- 🔌 RESTful API — use with any frontend or tool

---

## Project Structure

```
InsightRAG/
├── app/
│   ├── main.py              # FastAPI app entry point
│   ├── routes/
│   │   ├── ingest.py        # POST /ingest
│   │   ├── query.py         # POST /query
│   │   └── documents.py     # GET /documents, DELETE /documents/{source}
│   ├── services/
│   │   ├── ingestion.py     # Load → chunk → embed pipeline
│   │   ├── vectorstore.py   # ChromaDB singleton
│   │   ├── retrieval.py     # Semantic search + list/delete
│   │   └── rag_chain.py     # LangChain RAG chain (LCEL)
│   ├── models/
│   │   └── schemas.py       # Pydantic request/response models
│   └── core/
│       └── config.py        # Settings from .env
├── streamlit_app.py         # Streamlit chat UI
├── data/                    # (optional) store raw uploads
├── chroma_store/            # ChromaDB persistent storage
├── .env.example
├── requirements.txt
└── README.md
```

---

## Setup

### 1. Clone the repo
```bash
git clone <your-repo-url>
cd InsightRAG
```

### 2. Create virtual environment
```bash
python -m venv venv
source venv/bin/activate        # Mac/Linux
venv\Scripts\activate           # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure environment variables
```bash
cp .env.example .env
```
Edit `.env` and add your OpenAI API key:
```
OPENAI_API_KEY=sk-your-key-here
```

### 5. Run the API
```bash
uvicorn app.main:app --reload
```

API is now running at `http://localhost:8000`

### 6. Run the Streamlit UI (in a second terminal)
```bash
streamlit run streamlit_app.py
```
UI opens at `http://localhost:8501`

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET`  | `/` | Health check |
| `POST` | `/ingest` | Upload & ingest a document |
| `POST` | `/query` | Ask a question |
| `GET`  | `/documents` | List all stored chunks |
| `DELETE` | `/documents/{source}` | Delete a document by filename |

Interactive docs: `http://localhost:8000/docs`

---

## Example Usage (curl)

**Ingest a document:**
```bash
curl -X POST http://localhost:8000/ingest \
  -F "file=@my_notes.pdf"
```

**Ask a question:**
```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What are the main conclusions?"}'
```

**List documents:**
```bash
curl http://localhost:8000/documents
```

**Delete a document:**
```bash
curl -X DELETE http://localhost:8000/documents/my_notes.pdf
```

---

## Configuration

All settings are in `.env`:

| Variable | Default | Description |
|----------|---------|-------------|
| `OPENAI_API_KEY` | required | Your OpenAI API key |
| `CHROMA_PERSIST_DIR` | `./chroma_store` | Where ChromaDB stores data |
| `COLLECTION_NAME` | `insightrag` | ChromaDB collection name |
| `CHUNK_SIZE` | `1000` | Max characters per chunk |
| `CHUNK_OVERLAP` | `200` | Overlap between chunks |
| `TOP_K_RESULTS` | `5` | Number of chunks retrieved per query |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Language | Python 3.11+ |
| API Framework | FastAPI + Uvicorn |
| RAG Orchestration | LangChain (LCEL) |
| Vector Store | ChromaDB |
| Embeddings | OpenAI text-embedding-3-small |
| LLM | OpenAI GPT-4o-mini |
| Validation | Pydantic v2 |
| Frontend | Streamlit |

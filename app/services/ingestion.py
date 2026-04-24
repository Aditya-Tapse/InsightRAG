import os
import uuid
from pathlib import Path
from typing import List, Tuple

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import TextLoader
from langchain_community.document_loaders import Docx2txtLoader
from langchain_core.documents import Document

from app.core.config import settings
from app.services.vectorstore import get_vectorstore


SUPPORTED_EXTENSIONS = {".pdf", ".txt", ".docx", ".md"}


def load_pdf(file_path: str) -> List[Document]:
    """
    Load PDF using pdfplumber — handles both text-based and
    printed-to-PDF (browser print) documents much better than PyPDFLoader.
    """
    import pdfplumber

    documents = []
    with pdfplumber.open(file_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text()
            if text and text.strip():
                documents.append(Document(
                    page_content=text.strip(),
                    metadata={"page": i + 1},
                ))

    return documents


def load_document(file_path: str) -> List[Document]:
    """Load a document based on its file extension."""
    ext = Path(file_path).suffix.lower()

    if ext == ".pdf":
        return load_pdf(file_path)
    elif ext in {".txt", ".md"}:
        loader = TextLoader(file_path, encoding="utf-8")
        return loader.load()
    elif ext == ".docx":
        loader = Docx2txtLoader(file_path)
        return loader.load()
    else:
        raise ValueError(f"Unsupported file type: {ext}. Supported: {SUPPORTED_EXTENSIONS}")


def chunk_documents(documents: List[Document]) -> List[Document]:
    """Split documents into overlapping chunks."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return splitter.split_documents(documents)


def ingest_file(file_path: str, original_filename: str) -> Tuple[int, str]:
    """
    Full ingestion pipeline:
      1. Load document
      2. Chunk it
      3. Attach metadata
      4. Embed + store in Chroma

    Returns (number_of_chunks_added, source_name)
    """
    # 1. Load
    documents = load_document(file_path)
    print(f"[INFO] Loaded {len(documents)} pages from '{original_filename}'")

    if not documents:
        raise ValueError("Could not extract any text from the document. It may be a scanned image PDF.")

    # 2. Chunk
    chunks = chunk_documents(documents)
    print(f"[INFO] Produced {len(chunks)} chunks")

    if not chunks:
        raise ValueError("Document was loaded but produced no chunks. It may be empty.")

    # 3. Attach metadata + generate explicit IDs
    ids = []
    for i, chunk in enumerate(chunks):
        chunk_id = str(uuid.uuid4())
        chunk.metadata["source"] = original_filename
        chunk.metadata["chunk_index"] = i
        chunk.metadata["doc_id"] = chunk_id
        ids.append(chunk_id)

    # 4. Store in Chroma with explicit IDs
    vectorstore = get_vectorstore()
    vectorstore.add_documents(documents=chunks, ids=ids)

    return len(chunks), original_filename
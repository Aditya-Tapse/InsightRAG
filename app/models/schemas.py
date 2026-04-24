from pydantic import BaseModel
from typing import List, Optional


# ── Ingest ────────────────────────────────────────────────────────────────────

class IngestResponse(BaseModel):
    message: str
    filename: str
    chunks_added: int


# ── Documents ─────────────────────────────────────────────────────────────────

class DocumentInfo(BaseModel):
    id: str
    source: str
    chunk_index: int
    preview: str  # first 120 chars of the chunk


class ListDocumentsResponse(BaseModel):
    total_chunks: int
    documents: List[DocumentInfo]


class DeleteResponse(BaseModel):
    message: str
    source: str
    chunks_deleted: int


# ── Query ─────────────────────────────────────────────────────────────────────

class QueryRequest(BaseModel):
    question: str
    top_k: Optional[int] = None  # override default if provided


class SourceChunk(BaseModel):
    source: str
    chunk_index: int
    preview: str


class QueryResponse(BaseModel):
    question: str
    answer: str
    sources: List[SourceChunk]

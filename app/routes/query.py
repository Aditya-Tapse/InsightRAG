from fastapi import APIRouter, HTTPException

from app.models.schemas import QueryRequest, QueryResponse, SourceChunk
from app.services.rag_chain import run_rag_query

router = APIRouter(prefix="/query", tags=["Query"])


@router.post("", response_model=QueryResponse)
async def query_knowledge_base(request: QueryRequest):
    """
    Ask a question against the ingested knowledge base.
    Returns an LLM-generated answer grounded in retrieved document chunks.
    """
    if not request.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    try:
        answer, source_docs = run_rag_query(
            question=request.question,
            top_k=request.top_k,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")

    # Build source references for the response
    sources = [
        SourceChunk(
            source=doc.metadata.get("source", "unknown"),
            chunk_index=doc.metadata.get("chunk_index", 0),
            preview=doc.page_content[:120],
        )
        for doc in source_docs
    ]

    return QueryResponse(
        question=request.question,
        answer=answer,
        sources=sources,
    )

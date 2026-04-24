from fastapi import APIRouter, HTTPException

from app.models.schemas import ListDocumentsResponse, DocumentInfo, DeleteResponse
from app.services.retrieval import list_all_documents, delete_by_source

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.get("", response_model=ListDocumentsResponse)
async def list_documents():
    """
    List all document chunks currently stored in the vector database,
    including their source filename and a short preview.
    """
    try:
        chunks = list_all_documents()
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to list documents: {str(e)}")

    doc_infos = [
        DocumentInfo(
            id=c["id"],
            source=c["source"],
            chunk_index=c["chunk_index"],
            preview=c["preview"],
        )
        for c in chunks
    ]

    return ListDocumentsResponse(
        total_chunks=len(doc_infos),
        documents=doc_infos,
    )


@router.delete("/{source_name}", response_model=DeleteResponse)
async def delete_document(source_name: str):
    """
    Delete all chunks associated with a given source filename.
    Example: DELETE /documents/my_notes.pdf
    """
    try:
        deleted_count = delete_by_source(source_name)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Delete failed: {str(e)}")

    if deleted_count == 0:
        raise HTTPException(
            status_code=404,
            detail=f"No document found with source '{source_name}'.",
        )

    return DeleteResponse(
        message=f"Successfully deleted '{source_name}' from the knowledge base.",
        source=source_name,
        chunks_deleted=deleted_count,
    )

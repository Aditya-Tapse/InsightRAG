from typing import List
from langchain_core.documents import Document

from app.core.config import settings
from app.services.vectorstore import get_vectorstore


def retrieve_relevant_chunks(query: str, top_k: int = None) -> List[Document]:
    """
    Embed the query and return the top-k most semantically similar chunks
    from ChromaDB.
    """
    k = top_k or settings.top_k_results
    vectorstore = get_vectorstore()

    results = vectorstore.similarity_search(query, k=k)
    return results


def list_all_documents():
    """
    Return all stored chunks with their metadata.
    Used by the GET /documents endpoint.
    """
    vectorstore = get_vectorstore()
    collection = vectorstore._collection
    result = collection.get(include=["documents", "metadatas"])

    chunks = []
    for i, (doc_id, text, meta) in enumerate(
        zip(result["ids"], result["documents"], result["metadatas"])
    ):
        chunks.append({
            "id": doc_id,
            "source": meta.get("source", "unknown"),
            "chunk_index": meta.get("chunk_index", i),
            "preview": text[:120],
        })

    return chunks


def delete_by_source(source_name: str) -> int:
    """
    Delete all chunks that belong to a given source filename.
    Returns the number of chunks deleted.
    """
    vectorstore = get_vectorstore()
    collection = vectorstore._collection

    # Find all IDs with matching source metadata
    result = collection.get(where={"source": source_name})
    ids_to_delete = result["ids"]

    if ids_to_delete:
        collection.delete(ids=ids_to_delete)

    return len(ids_to_delete)

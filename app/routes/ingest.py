import os
import shutil
import tempfile

from fastapi import APIRouter, UploadFile, File, HTTPException

from app.models.schemas import IngestResponse
from app.services.ingestion import ingest_file, SUPPORTED_EXTENSIONS
from pathlib import Path

router = APIRouter(prefix="/ingest", tags=["Ingestion"])


@router.post("", response_model=IngestResponse)
async def ingest_document(file: UploadFile = File(...)):
    """
    Upload a document (PDF, TXT, DOCX, MD) to be chunked,
    embedded, and stored in the vector database.
    """
    # Validate file extension
    ext = Path(file.filename).suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Allowed: {', '.join(SUPPORTED_EXTENSIONS)}",
        )

    # Save upload to a temp file (LangChain loaders need a real file path)
    with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
        shutil.copyfileobj(file.file, tmp)
        tmp_path = tmp.name

    try:
        chunks_added, source = ingest_file(tmp_path, file.filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")
    finally:
        os.unlink(tmp_path)  # Always clean up temp file

    return IngestResponse(
        message="Document ingested successfully.",
        filename=file.filename,
        chunks_added=chunks_added,
    )

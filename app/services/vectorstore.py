from functools import lru_cache

from langchain_chroma import Chroma
from app.core.config import settings


@lru_cache(maxsize=1)
def get_vectorstore() -> Chroma:
    """
    Returns a singleton Chroma vectorstore.
    Embedding model is chosen based on LLM_PROVIDER in .env:
    - "openai"  → OpenAI text-embedding-3-small
    - "ollama"  → nomic-embed-text (local)
    """
    provider = settings.llm_provider.lower()

    if provider == "ollama":
        from langchain_ollama import OllamaEmbeddings
        embeddings = OllamaEmbeddings(model="nomic-embed-text")
    else:
        from langchain_openai import OpenAIEmbeddings
        embeddings = OpenAIEmbeddings(
            model="text-embedding-3-small",
            openai_api_key=settings.openai_api_key,
        )

    return Chroma(
        collection_name=settings.collection_name,
        embedding_function=embeddings,
        persist_directory=settings.chroma_persist_dir,
    )
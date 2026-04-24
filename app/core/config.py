from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    openai_api_key: str = "not-set"
    chroma_persist_dir: str = "./chroma_store"
    collection_name: str = "insightrag"
    chunk_size: int = 1000
    chunk_overlap: int = 200
    top_k_results: int = 5

    # "openai" or "ollama"
    llm_provider: str = "openai"
    ollama_model: str = "llama3.2"

    class Config:
        env_file = ".env"


settings = Settings()
from typing import List, Tuple

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser

from app.core.config import settings
from app.services.retrieval import retrieve_relevant_chunks


# ── Prompt Template ───────────────────────────────────────────────────────────

RAG_PROMPT = ChatPromptTemplate.from_messages([
    (
        "system",
        """You are InsightRAG, a helpful assistant that answers questions \
strictly based on the provided context from the user's knowledge base.

Rules:
- Answer ONLY using the context below. Do not use outside knowledge.
- If the context does not contain enough information, say: \
  "I couldn't find relevant information in your knowledge base."
- Be concise, accurate, and cite which document the answer comes from \
  when possible.
- Format your response clearly.

Context:
{context}
""",
    ),
    ("human", "{question}"),
])


# ── LLM — auto-selects OpenAI or Ollama ──────────────────────────────────────

def get_llm():
    """
    Returns the LLM based on LLM_PROVIDER in .env
    - "openai"  → GPT-4o-mini via OpenAI API (requires credits)
    - "ollama"  → Llama 3.2 running locally via Ollama (free)
    """
    provider = settings.llm_provider.lower()

    if provider == "ollama":
        from langchain_ollama import ChatOllama
        return ChatOllama(
            model=settings.ollama_model,
            temperature=0,
        )
    else:
        # Default: OpenAI
        from langchain_openai import ChatOpenAI
        return ChatOpenAI(
            model="gpt-4o-mini",
            temperature=0,
            openai_api_key=settings.openai_api_key,
        )


# ── Helpers ───────────────────────────────────────────────────────────────────

def format_context(docs: List[Document]) -> str:
    """Concatenate retrieved chunks into a single context string."""
    parts = []
    for doc in docs:
        source = doc.metadata.get("source", "unknown")
        parts.append(f"[Source: {source}]\n{doc.page_content}")
    return "\n\n---\n\n".join(parts)


# ── Main RAG Function ─────────────────────────────────────────────────────────

def run_rag_query(question: str, top_k: int = None) -> Tuple[str, List[Document]]:
    """
    Full RAG pipeline:
      1. Retrieve relevant chunks from ChromaDB
      2. Format them as context
      3. Pass question + context to LLM
      4. Return answer and source documents

    Returns (answer_string, source_documents)
    """
    # Step 1 — Retrieve
    source_docs = retrieve_relevant_chunks(question, top_k=top_k)

    if not source_docs:
        return (
            "I couldn't find relevant information in your knowledge base.",
            [],
        )

    # Step 2 — Build LCEL chain
    llm = get_llm()
    chain = RAG_PROMPT | llm | StrOutputParser()

    # Step 3 — Run
    context_text = format_context(source_docs)
    answer = chain.invoke({"context": context_text, "question": question})

    return answer, source_docs
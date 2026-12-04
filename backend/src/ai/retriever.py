
import os
from pathlib import Path

from dotenv import load_dotenv
from langchain_community.document_compressors import JinaRerank


load_dotenv(Path(__file__).resolve().parents[2] / ".env")


class RerankedRetriever:
    """Retrieve candidates and rerank them using Jina AI."""

    def __init__(self, base_retriever, reranker):
        self.base_retriever = base_retriever
        self.reranker = reranker

    def invoke(self, query: str):
        # First retrieve 10 candidate chunks.
        documents = self.base_retriever.invoke(query)

        if not documents:
            return []

        # Rerank candidates and return the best 4.
        return self.reranker.compress_documents(
            documents=documents,
            query=query,
        )



def get_retriever(vector_store):
    # HybridRetriever already supports invoke().
    # Retrieve 10 candidates, then rerank to the best 4.
    base_retriever = vector_store

    api_key = os.getenv("JINA_API_KEY")
    if not api_key:
        raise ValueError("JINA_API_KEY is missing from .env")

    reranker = JinaRerank(
        model="jina-reranker-v3.5",
        top_n=4,
        jina_api_key=api_key,
    )

    return RerankedRetriever(base_retriever, reranker)



def initialize_retriever():
    from src.ai.document_loader import load_pdf
    from src.ai.embedding import get_embedding_model
    from src.ai.text_splitter import split_documents
    from src.ai.vector_store import get_vector_store

    pdf_path = Path(__file__).resolve().parents[2] / "data" / "ml-book.pdf"

    if not pdf_path.is_file():
        raise FileNotFoundError(
            f"Knowledge-base PDF not found: {pdf_path}"
        )

    def prepare_chunks():
        documents = load_pdf(str(pdf_path))
        chunks = split_documents(documents)

        if not chunks:
            raise ValueError(
                f"No text could be extracted from: {pdf_path}"
            )

        return chunks

    embeddings = get_embedding_model()
    vector_store = get_vector_store(
        embeddings,
        str(pdf_path),
        prepare_chunks,
    )

    return get_retriever(vector_store)

from pathlib import Path


def get_retriever(vector_store):
    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": 4}
    )


def initialize_retriever():
    from src.ai.document_loader import load_pdf
    from src.ai.embedding import get_embedding_model
    from src.ai.text_splitter import split_documents
    from src.ai.vector_store import get_vector_store

    pdf_path = Path(__file__).resolve().parents[2] / "data" / "ml-book.pdf"
    if not pdf_path.is_file():
        raise FileNotFoundError(f"Knowledge-base PDF not found: {pdf_path}")

    def prepare_chunks():
        documents = load_pdf(str(pdf_path))
        chunks = split_documents(documents)
        if not chunks:
            raise ValueError(f"No text could be extracted from: {pdf_path}")
        return chunks

    embeddings = get_embedding_model()
    vector_store = get_vector_store(embeddings, str(pdf_path), prepare_chunks)
    return get_retriever(vector_store)

import os
import time
import hashlib
from pathlib import Path

from pinecone import Pinecone, ServerlessSpec
from pinecone_text.sparse import BM25Encoder
from pinecone_text.hybrid import hybrid_convex_scale
from langchain_core.documents import Document


INDEX_NAME = "ml-book-hybrid-index"
ALPHA = 0.7
TOP_K = 10

BACKEND_ROOT = Path(__file__).resolve().parents[2]
BM25_PATH = BACKEND_ROOT / "data" / "bm25_encoder.json"


def get_file_hash(file_path):
    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:
        for block in iter(lambda: file.read(8192), b""):
            sha256.update(block)

    return sha256.hexdigest()


def get_or_create_index(pc, embeddings):
    existing_indexes = pc.list_indexes().names()

    if INDEX_NAME not in existing_indexes:
        sample_vector = embeddings.embed_query("Machine learning")

        pc.create_index(
            name=INDEX_NAME,
            dimension=len(sample_vector),
            metric="dotproduct",
            spec=ServerlessSpec(
                cloud="aws",
                region="us-east-1"
            )
        )

        while not pc.describe_index(INDEX_NAME).status["ready"]:
            time.sleep(1)

    return pc.Index(INDEX_NAME)


def is_pdf_indexed(index, file_hash):
    first_chunk_id = hashlib.sha256(
        f"{file_hash}:0".encode()
    ).hexdigest()

    response = index.fetch(ids=[first_chunk_id])

    return first_chunk_id in response.vectors


def create_bm25_encoder(chunks):
    corpus = [doc.page_content for doc in chunks]

    encoder = BM25Encoder()
    encoder.fit(corpus)

    BM25_PATH.parent.mkdir(parents=True, exist_ok=True)
    encoder.dump(str(BM25_PATH))

    return encoder


def load_bm25_encoder():
    if not BM25_PATH.is_file():
        raise FileNotFoundError(
            f"BM25 model not found: {BM25_PATH}. "
            "Index the PDF first."
        )

    return BM25Encoder().load(str(BM25_PATH))


def upload_hybrid_vectors(index, chunks, embeddings, bm25_encoder, file_hash):
    texts = [doc.page_content for doc in chunks]

    dense_vectors = embeddings.embed_documents(texts)
    sparse_vectors = bm25_encoder.encode_documents(texts)

    vectors = []

    for i, doc in enumerate(chunks):
        chunk_id = hashlib.sha256(
            f"{file_hash}:{i}".encode()
        ).hexdigest()

        metadata = {
            key: value
            for key, value in doc.metadata.items()
            if isinstance(value, (str, int, float, bool))
        }

        metadata.update({
            "text": doc.page_content,
            "file_hash": file_hash
        })

        vectors.append({
            "id": chunk_id,
            "values": dense_vectors[i],
            "sparse_values": sparse_vectors[i],
            "metadata": metadata
        })

    batch_size = 50

    for i in range(0, len(vectors), batch_size):
        batch = vectors[i:i + batch_size]

        index.upsert(vectors=batch)

        print(
            f"Uploaded {min(i + batch_size, len(vectors))}"
            f"/{len(vectors)} hybrid chunks"
        )


class HybridRetriever:

    def __init__(
        self,
        index,
        embeddings,
        sparse_encoder,
        top_k=TOP_K,
        alpha=ALPHA
    ):
        self.index = index
        self.embeddings = embeddings
        self.sparse_encoder = sparse_encoder
        self.top_k = top_k
        self.alpha = alpha

    def invoke(self, query):
        dense_vector = self.embeddings.embed_query(query)

        sparse_vector = self.sparse_encoder.encode_queries(query)

        # Combine dense and sparse vectors.
        hybrid_dense, hybrid_sparse = hybrid_convex_scale(
            dense_vector,
            sparse_vector,
            alpha=self.alpha
        )

        response = self.index.query(
            vector=hybrid_dense,
            sparse_vector=hybrid_sparse,
            top_k=self.top_k,
            include_metadata=True
        )

        documents = []

        for match in response.matches:
            metadata = match.metadata or {}

            page_content = metadata.pop("text", "")

            documents.append(
                Document(
                    page_content=page_content,
                    metadata=metadata
                )
            )

        return documents


def get_vector_store(embeddings, file_path, load_and_split_fn):
    pc = Pinecone(
        api_key=os.getenv("PINECONE_API_KEY")
    )

    index = get_or_create_index(pc, embeddings)

    file_hash = get_file_hash(file_path)

    if is_pdf_indexed(index, file_hash):
        print("PDF already indexed. Loading BM25 encoder...")

        bm25_encoder = load_bm25_encoder()

    else:
        print("New PDF detected. Creating hybrid vectors...")

        chunks = load_and_split_fn()

        if not chunks:
            raise ValueError("No chunks generated from PDF.")

        bm25_encoder = create_bm25_encoder(chunks)

        upload_hybrid_vectors(
            index=index,
            chunks=chunks,
            embeddings=embeddings,
            bm25_encoder=bm25_encoder,
            file_hash=file_hash
        )

    return HybridRetriever(
        index=index,
        embeddings=embeddings,
        sparse_encoder=bm25_encoder,
        top_k=TOP_K,
        alpha=ALPHA
    )
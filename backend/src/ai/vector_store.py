import os
import time
import hashlib

from pinecone import Pinecone, ServerlessSpec
from langchain_pinecone import PineconeVectorStore

INDEX_NAME = "ml-book-index"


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
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1")
        )
        while not pc.describe_index(INDEX_NAME).status["ready"]:
            time.sleep(1)

    return pc.Index(INDEX_NAME)


def is_pdf_indexed(index, file_hash):
    # Fetch a known deterministic ID (chunk 0) instead of making a paid embedding call
    first_chunk_id = hashlib.sha256(f"{file_hash}:0".encode()).hexdigest()
    response = index.fetch(ids=[first_chunk_id])
    return first_chunk_id in response.vectors


def get_vector_store(embeddings, file_path, load_and_split_fn):
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    index = get_or_create_index(pc, embeddings)
    vector_store = PineconeVectorStore(index=index, embedding=embeddings)

    file_hash = get_file_hash(file_path)

    # Fast check: returns immediately without reading/splitting the PDF
    if is_pdf_indexed(index, file_hash):
        print("PDF already indexed. Skipping PDF loading and embedding generation.")
        return vector_store

    # print("New PDF detected. Loading, splitting, and generating embeddings...")
    chunks = load_and_split_fn()

    ids = [
        hashlib.sha256(f"{file_hash}:{i}".encode()).hexdigest()
        for i in range(len(chunks))
    ]

    for chunk in chunks:
        chunk.metadata["file_hash"] = file_hash

    batch_size = 10
    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        batch_ids = ids[i:i + batch_size]
        vector_store.add_documents(documents=batch, ids=batch_ids)
        print(f"Uploaded {min(i + batch_size, len(chunks))}/{len(chunks)} chunks")
        time.sleep(10)

    # print("PDF successfully indexed!")
    return vector_store

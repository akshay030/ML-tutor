import os
from pathlib import Path

from langchain_community.embeddings import JinaEmbeddings
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

def get_embedding_model():

    return JinaEmbeddings(
        jina_api_key=os.getenv("JINA_API_KEY"),
        model_name="jina-embeddings-v3"
    )
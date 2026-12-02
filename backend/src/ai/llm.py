from langchain_groq import ChatGroq

from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


llm = ChatGroq(
    model="openai/gpt-oss-20b",
    temperature=0,
)


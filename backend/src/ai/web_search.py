from pathlib import Path

from dotenv import load_dotenv
from langchain_tavily import TavilySearch

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

web_search = TavilySearch(
    max_results=5,
    topic="general",
    include_answer=True,
    include_raw_content=False,
)
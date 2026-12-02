from typing import List, Literal, TypedDict
from typing_extensions import NotRequired
from pydantic import BaseModel, Field
from langchain_core.documents import Document


class RouteDecision(BaseModel):
    route: Literal["kb", "direct"] = Field(
        description="Use kb for factual or technical questions; use direct only for simple conversation."
    )
    resolved_question: str = Field(
        description="The latest user question rewritten as a standalone question without adding assumptions."
    )


class EvidenceGrade(BaseModel):
    grade: Literal["good", "weak"] = Field(
        description="good means evidence can answer the question; weak means not enough evidence."
    )


class AgentState(TypedDict):
    question: str
    current_query: str
    retry_count: int
    route: NotRequired[Literal["kb", "direct"]]
    resolved_question: NotRequired[str]
    kb_docs: NotRequired[List[Document]]
    kb_grade: NotRequired[Literal["good", "weak"]]
    web_results: NotRequired[str]
    web_grade: NotRequired[Literal["good", "weak"]]
    messages: NotRequired[List[dict[str, str]]]
    answer: NotRequired[str]
    answer_source: NotRequired[str]

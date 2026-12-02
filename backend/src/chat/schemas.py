from pydantic import BaseModel, Field
from typing import Literal
from datetime import datetime


class MessageSchema(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1)




class ChatRequestSchema(BaseModel):
    content: str = Field(min_length=1)


class ChatResponseSchema(BaseModel):
    role: Literal["assistant"] = "assistant"
    content: str
    source: str

class ConversationResponseSchema(BaseModel):
    id: str
    title: str
    created_at: datetime
    updated_at: datetime



class MessageResponseSchema(BaseModel):
    id: str
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime
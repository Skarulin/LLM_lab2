from typing import Literal
from pydantic import BaseModel, Field

class RAGAnswer(BaseModel):
    answer: str
    source_ids: list[str] = Field(default_factory=list)
    status: Literal["answered", "partial", "insufficient_context"]
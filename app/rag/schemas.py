from pydantic import BaseModel


class RAGQueryRequest(BaseModel):
    question: str
    job_role: str | None = None
    top_k: int = 5


class RAGSource(BaseModel):
    source: str
    score: float | None


class RAGQueryResponse(BaseModel):
    question: str
    answer: str
    sources: list[RAGSource]
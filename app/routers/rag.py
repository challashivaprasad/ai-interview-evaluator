from fastapi import APIRouter

from app.rag.schemas import RAGQueryRequest, RAGQueryResponse
from app.rag.service import generate_rag_answer


router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)


@router.post(
    "/query",
    response_model=RAGQueryResponse,
)
def query_rag(request: RAGQueryRequest):
    return generate_rag_answer(
        question=request.question,
        job_role=request.job_role,
        top_k=request.top_k,
    )
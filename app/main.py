from fastapi import FastAPI

from .database import Base, engine
from routers.job_role import router as job_role_router
from routers.auth import router as auth_router
from routers.interview import router as interview_router
from routers.question_answer import router as question_answer_router

from routers.chatbot import router as chatbot_router

from routers.admin import router as admin_router
from fastapi.middleware.cors import CORSMiddleware
from app.routers.rag import router as rag_router



from models import (
    User,
    JobRole,
    Interview,
    QuestionAnswer,
    EvaluationCriteria,
    Evaluation,
    FinalReport,
)


Base.metadata.create_all(bind=engine)


app = FastAPI(
    title="AI Interview Evaluator API",
    description="Backend for AI-powered interview evaluation",
    version="1.0.0",
)
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)




@app.get("/")
def root():
    return {
        "message": "AI Interview Evaluator Backend is running"
    }


@app.get("/health")
def health_check():
    return {
        "status": "ok"
    }
    
app.include_router(auth_router)
app.include_router(job_role_router)
app.include_router(interview_router)
app.include_router(question_answer_router)
app.include_router(admin_router)
app.include_router(rag_router)
app.include_router(chatbot_router)

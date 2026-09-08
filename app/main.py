import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine

from routers.job_role import router as job_role_router
from routers.auth import router as auth_router
from routers.interview import router as interview_router
from routers.question_answer import router as question_answer_router
from routers.chatbot import router as chatbot_router
from routers.admin import router as admin_router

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


mcp_process = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global mcp_process

    backend_dir = Path(__file__).resolve().parent.parent

    print("=" * 60)
    print("Starting MCP Server...")
    print("=" * 60)

    mcp_process = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "mcp_server.server",
        ],
        cwd=str(backend_dir),
    )

    print(
        "MCP Server started on "
        "http://127.0.0.1:8001/mcp"
    )

    yield

    print("=" * 60)
    print("Stopping MCP Server...")
    print("=" * 60)

    if mcp_process is not None:
        mcp_process.terminate()

        try:
            mcp_process.wait(timeout=5)
        except subprocess.TimeoutExpired:
            mcp_process.kill()

        mcp_process = None

    print("MCP Server stopped.")


app = FastAPI(
    title="AI Interview Evaluator API",
    description="Backend for AI-powered interview evaluation",
    version="1.0.0",
    lifespan=lifespan,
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
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent

if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from mcp.server.mcpserver import MCPServer

from app.database import SessionLocal
from app.rag.retriever import retrieve_relevant_chunks

from models.user import User
from models.interview import Interview
from models.final_report import FinalReport

from sqlalchemy import select, func
from sqlalchemy.orm import selectinload


mcp = MCPServer(
    name="AI Interview Evaluator MCP Server",
)


@mcp.tool()
def get_my_profile(user_id: int) -> dict:
    """
    Get the authenticated candidate's profile.
    """

    db = SessionLocal()

    try:
        user = db.scalar(
            select(User).where(
                User.id == user_id,
                User.role == "candidate",
            )
        )

        if not user:
            return {
                "error": "Candidate not found."
            }

        return {
            "id": user.id,
            "name": user.name,
            "email": user.email,
            "role": user.role,
        }

    finally:
        db.close()


@mcp.tool()
def get_my_interviews(user_id: int) -> list:
    """
    Get interviews belonging only to the authenticated candidate.
    """

    db = SessionLocal()

    try:
        interviews = db.scalars(
            select(Interview)
            .where(
                Interview.user_id == user_id
            )
            .options(
                selectinload(Interview.job_role)
            )
            .order_by(Interview.id.desc())
        ).all()

        return [
            {
                "interview_id": interview.id,
                "job_role": (
                    interview.job_role.name
                    if interview.job_role
                    else "Unknown"
                ),
                "status": interview.status,
                "started_at": (
                    interview.started_at.isoformat()
                    if interview.started_at
                    else None
                ),
                "completed_at": (
                    interview.completed_at.isoformat()
                    if interview.completed_at
                    else None
                ),
            }
            for interview in interviews
        ]

    finally:
        db.close()


@mcp.tool()
def get_my_report(user_id: int) -> dict:
    """
    Get the authenticated candidate's interview report.
    """

    db = SessionLocal()

    try:
        reports = db.scalars(
            select(FinalReport)
            .join(
                Interview,
                FinalReport.interview_id == Interview.id,
            )
            .where(
                Interview.user_id == user_id
            )
            .order_by(FinalReport.id.desc())
        ).all()

        return {
            "reports": [
                {
                    "interview_id": report.interview_id,
                    "overall_score": report.overall_score,
                    "technical_score": report.technical_score,
                    "communication_score": report.communication_score,
                    "strengths": report.strengths,
                    "weaknesses": report.weaknesses,
                    "recommendation": report.recommendation,
                }
                for report in reports
            ]
        }

    finally:
        db.close()


@mcp.tool()
def search_technical_knowledge(
    question: str,
    top_k: int = 5,
) -> list:
    """
    Search the technical interview knowledge base.
    """

    chunks = retrieve_relevant_chunks(
        query=question,
        top_k=top_k,
    )

    return [
        {
            "source": chunk["source"],
            "score": chunk["score"],
            "text": chunk["text"],
        }
        for chunk in chunks
    ]


@mcp.tool()
def get_candidate_list() -> list:
    """
    Get the list of candidates.
    Admin use only through the authenticated application.
    """

    db = SessionLocal()

    try:
        candidates = db.scalars(
            select(User)
            .where(User.role == "candidate")
            .order_by(User.id)
        ).all()

        return [
            {
                "id": candidate.id,
                "name": candidate.name,
                "email": candidate.email,
            }
            for candidate in candidates
        ]

    finally:
        db.close()


@mcp.tool()
def get_candidate_details(
    candidate_id: int,
) -> dict:
    """
    Get details for a specific candidate.
    """

    db = SessionLocal()

    try:
        candidate = db.scalar(
            select(User).where(
                User.id == candidate_id,
                User.role == "candidate",
            )
        )

        if not candidate:
            return {
                "error": "Candidate not found."
            }

        interviews = db.scalars(
            select(Interview)
            .where(
                Interview.user_id == candidate_id
            )
            .options(
                selectinload(Interview.job_role)
            )
            .order_by(Interview.id.desc())
        ).all()

        return {
            "id": candidate.id,
            "name": candidate.name,
            "email": candidate.email,
            "interviews": [
                {
                    "interview_id": interview.id,
                    "job_role": (
                        interview.job_role.name
                        if interview.job_role
                        else "Unknown"
                    ),
                    "status": interview.status,
                }
                for interview in interviews
            ],
        }

    finally:
        db.close()


@mcp.tool()
def get_candidate_report(
    candidate_id: int,
) -> dict:
    """
    Get interview reports for a specific candidate.
    """

    db = SessionLocal()

    try:
        reports = db.scalars(
            select(FinalReport)
            .join(
                Interview,
                FinalReport.interview_id == Interview.id,
            )
            .where(
                Interview.user_id == candidate_id
            )
            .order_by(FinalReport.id.desc())
        ).all()

        return {
            "candidate_id": candidate_id,
            "reports": [
                {
                    "interview_id": report.interview_id,
                    "overall_score": report.overall_score,
                    "technical_score": report.technical_score,
                    "communication_score": report.communication_score,
                    "strengths": report.strengths,
                    "weaknesses": report.weaknesses,
                    "recommendation": report.recommendation,
                }
                for report in reports
            ],
        }

    finally:
        db.close()


@mcp.tool()
def get_application_statistics() -> dict:
    """
    Get overall application statistics.
    """

    db = SessionLocal()

    try:
        total_candidates = db.scalar(
            select(func.count(User.id))
            .where(User.role == "candidate")
        ) or 0

        total_interviews = db.scalar(
            select(func.count(Interview.id))
        ) or 0

        completed_interviews = db.scalar(
            select(func.count(Interview.id))
            .where(
                Interview.status == "completed"
            )
        ) or 0

        in_progress_interviews = db.scalar(
            select(func.count(Interview.id))
            .where(
                Interview.status == "in_progress"
            )
        ) or 0

        average_score = db.scalar(
            select(func.avg(FinalReport.overall_score))
        )

        if average_score is not None:
            average_score = round(
                float(average_score),
                2,
            )

        return {
            "total_candidates": total_candidates,
            "total_interviews": total_interviews,
            "completed_interviews": completed_interviews,
            "in_progress_interviews": in_progress_interviews,
            "average_interview_score": average_score,
        }

    finally:
        db.close()


def run_mcp_server():
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8001,
        json_response=True,
    )


if __name__ == "__main__":
    run_mcp_server()
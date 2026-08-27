from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from sqlalchemy import func, select



from app.database import get_db
from app.security import get_current_admin

from models.evaluation import Evaluation
from models.final_report import FinalReport
from models.interview import Interview
from models.question_answer import QuestionAnswer
from models.user import User

from schemas.admin import (
    AdminCandidateResponse,
    AdminDashboardResponse,
    AdminEvaluationResponse,
    AdminFinalReportResponse,
    AdminInterviewDetailsResponse,
    AdminInterviewResponse,
    AdminQuestionResponse,
)



router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
)


@router.get(
    "/candidates",
    response_model=list[AdminCandidateResponse],
)
def get_candidates(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    candidates = db.scalars(
        select(User)
        .where(User.role == "candidate")
        .order_by(User.id.desc())
    ).all()

    return candidates


@router.get(
    "/interviews",
    response_model=list[AdminInterviewResponse],
)
def get_all_interviews(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    interviews = db.scalars(
        select(Interview)
        .order_by(Interview.id.desc())
    ).all()

    return interviews


@router.get(
    "/interviews/{interview_id}",
    response_model=AdminInterviewDetailsResponse,
)
def get_interview_details(
    interview_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    interview = db.get(
        Interview,
        interview_id,
    )

    if interview is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview not found",
        )

    candidate = db.get(
        User,
        interview.user_id,
    )

    if candidate is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Candidate not found",
        )

    questions = db.scalars(
        select(QuestionAnswer)
        .where(
            QuestionAnswer.interview_id == interview_id
        )
        .order_by(QuestionAnswer.id)
    ).all()

    question_ids = [question.id for question in questions]

    evaluations = []

    if question_ids:
        evaluations = db.scalars(
            select(Evaluation)
            .where(
                Evaluation.question_answer_id.in_(question_ids)
            )
            .order_by(Evaluation.id)
        ).all()

    final_report = db.scalar(
        select(FinalReport)
        .where(
            FinalReport.interview_id == interview_id
        )
    )

    return AdminInterviewDetailsResponse(
        interview=interview,
        candidate=candidate,
        questions=questions,
        evaluations=evaluations,
        final_report=final_report,
    )
    
@router.get(
    "/dashboard",
    response_model=AdminDashboardResponse,
)
def get_dashboard(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    total_candidates = db.scalar(
        select(func.count(User.id)).where(
            User.role == "candidate"
        )
    ) or 0

    total_interviews = db.scalar(
        select(func.count(Interview.id))
    ) or 0

    completed_interviews = db.scalar(
        select(func.count(Interview.id)).where(
            Interview.status == "completed"
        )
    ) or 0

    in_progress_interviews = db.scalar(
        select(func.count(Interview.id)).where(
            Interview.status == "in_progress"
        )
    ) or 0

    average_score = db.scalar(
        select(func.avg(FinalReport.overall_score))
    )

    strong_candidates = db.scalar(
        select(func.count(FinalReport.id)).where(
            FinalReport.overall_score >= 80
        )
    ) or 0

    needs_improvement = db.scalar(
        select(func.count(FinalReport.id)).where(
            FinalReport.overall_score < 60
        )
    ) or 0

    return AdminDashboardResponse(
        total_candidates=total_candidates,
        total_interviews=total_interviews,
        completed_interviews=completed_interviews,
        in_progress_interviews=in_progress_interviews,
        average_score=round(float(average_score or 0), 2),
        strong_candidates=strong_candidates,
        needs_improvement=needs_improvement,
    )

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import get_current_user

from models.evaluation import Evaluation
from models.final_report import FinalReport
from models.interview import Interview
from models.job_role import JobRole
from models.question_answer import QuestionAnswer
from models.user import User

from schemas.final_report import FinalReportResponse
from schemas.interview import InterviewCreate, InterviewResponse

from services.ai_evaluator import evaluate_answer
from services.ai_question_generator import generate_interview_questions


router = APIRouter(
    prefix="/interviews",
    tags=["Interviews"],
)


@router.post(
    "",
    response_model=InterviewResponse,
    status_code=status.HTTP_201_CREATED,
)
def start_interview(
    request: InterviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    job_role = db.get(
        JobRole,
        request.job_role_id,
    )

    if job_role is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job role not found",
        )

    existing_interview = db.scalar(
        select(Interview).where(
            Interview.user_id == current_user.id,
            Interview.job_role_id == request.job_role_id,
            Interview.status == "in_progress",
        )
    )

    if existing_interview:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have an interview in progress for this job role",
        )

    interview = Interview(
        user_id=current_user.id,
        job_role_id=request.job_role_id,
        status="in_progress",
        started_at=datetime.now(timezone.utc),
    )

    db.add(interview)
    db.flush()

    ai_result = generate_interview_questions(
        job_role=job_role.name,
        number_of_questions=5,
        difficulty="Medium",
    )

    for question in ai_result["questions"]:
        question_answer = QuestionAnswer(
            interview_id=interview.id,
            question_text=question["question_text"],
            category=question["category"],
            difficulty=question["difficulty"],
            expected_answer=question["expected_answer"],
        )

        db.add(question_answer)

    db.commit()
    db.refresh(interview)

    return interview


@router.get(
    "",
    response_model=list[InterviewResponse],
)
def get_my_interviews(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    interviews = db.scalars(
        select(Interview)
        .where(
            Interview.user_id == current_user.id
        )
        .order_by(Interview.id.desc())
    ).all()

    return interviews


@router.get(
    "/{interview_id}",
    response_model=InterviewResponse,
)
def get_interview(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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

    if interview.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot access this interview",
        )

    return interview


@router.post(
    "/{interview_id}/finish",
    response_model=FinalReportResponse,
    status_code=status.HTTP_201_CREATED,
)
def finish_interview(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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

    if interview.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot finish this interview",
        )

    if interview.status == "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Interview is already completed",
        )

    questions = db.scalars(
        select(QuestionAnswer).where(
            QuestionAnswer.interview_id == interview_id
        )
    ).all()

    if not questions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Interview has no questions",
        )

    for question in questions:
        if (
            question.candidate_answer is None
            or not question.candidate_answer.strip()
        ):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Please answer all questions before finishing the interview",
            )

    evaluations = []

    for question in questions:
        evaluation = db.scalar(
            select(Evaluation).where(
                Evaluation.question_answer_id == question.id
            )
        )

        if evaluation is None:
            result = evaluate_answer(
                question=question.question_text,
                expected_answer=question.expected_answer or "",
                candidate_answer=question.candidate_answer,
                category=question.category,
                difficulty=question.difficulty,
            )

            evaluation = Evaluation(
                question_answer_id=question.id,
                technical_score=result["technical_score"],
                relevance_score=result["relevance_score"],
                completeness_score=result["completeness_score"],
                clarity_score=result["clarity_score"],
                communication_score=result["communication_score"],
                overall_score=result["overall_score"],
                strengths=result["strengths"],
                weaknesses=result["weaknesses"],
                feedback=result["feedback"],
                created_at=datetime.now(timezone.utc),
            )

            db.add(evaluation)
            db.flush()

        evaluations.append(evaluation)

    count = len(evaluations)

    overall_score = sum(
        evaluation.overall_score
        for evaluation in evaluations
    ) / count

    technical_score = sum(
        evaluation.technical_score
        for evaluation in evaluations
    ) / count

    communication_score = sum(
        evaluation.communication_score
        for evaluation in evaluations
    ) / count

    strengths = "\n".join(
        f"- {evaluation.strengths}"
        for evaluation in evaluations
        if evaluation.strengths
    )

    weaknesses = "\n".join(
        f"- {evaluation.weaknesses}"
        for evaluation in evaluations
        if evaluation.weaknesses
    )

    if overall_score >= 80:
        recommendation = "Strong candidate"
    elif overall_score >= 60:
        recommendation = "Recommended with some improvement"
    elif overall_score >= 40:
        recommendation = "Needs improvement"
    else:
        recommendation = "Not recommended"

    existing_report = db.scalar(
        select(FinalReport).where(
            FinalReport.interview_id == interview.id
        )
    )

    if existing_report:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Final report already exists",
        )

    report = FinalReport(
        interview_id=interview.id,
        overall_score=round(overall_score, 2),
        technical_score=round(technical_score, 2),
        communication_score=round(communication_score, 2),
        strengths=strengths or None,
        weaknesses=weaknesses or None,
        recommendation=recommendation,
        created_at=datetime.now(timezone.utc),
    )

    db.add(report)

    interview.status = "completed"
    interview.completed_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(report)

    return report


@router.get(
    "/{interview_id}/report",
    response_model=FinalReportResponse,
)
def get_final_report(
    interview_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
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

    if interview.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot access this report",
        )

    if interview.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Interview is not completed yet",
        )

    report = db.scalar(
        select(FinalReport).where(
            FinalReport.interview_id == interview_id
        )
    )

    if report is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Final report not found",
        )

    return report
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.database import get_db
from app.rag.retriever import retrieve_relevant_chunks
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


knowledge_role_map = {
    "python developer": "python",
    "python": "python",
    "fastapi developer": "fastapi",
    "fastapi": "fastapi",
    "sql developer": "sql",
    "sql": "sql",
    "flutter developer": "flutter",
    "flutter": "flutter",
}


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

    role_name = job_role.name.strip().lower()

    knowledge_role = knowledge_role_map.get(role_name)

    if knowledge_role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No knowledge base configured for job role: {job_role.name}",
        )

    interview = Interview(
        user_id=current_user.id,
        job_role_id=request.job_role_id,
        status="in_progress",
        started_at=datetime.now(timezone.utc),
    )

    try:
        db.add(interview)
        db.flush()

        rag_chunks = retrieve_relevant_chunks(
            query=f"{job_role.name} technical interview concepts topics",
            top_k=15,
            job_role=knowledge_role,
        )

        context = "\n\n".join(
            chunk["text"]
            for chunk in rag_chunks
        )

        if not context.strip():
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="No relevant knowledge found for the selected job role",
            )

        ai_result = generate_interview_questions(
            job_role=job_role.name,
            context=context,
            number_of_questions=8,
        )

        if not ai_result or "questions" not in ai_result:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI question generation failed",
            )

        questions = ai_result["questions"]

        if len(questions) != 8:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="AI did not generate the required number of questions",
            )

        for question in questions:
            required_fields = [
                "question_text",
                "category",
                "difficulty",
                "question_type",
                "options",
                "correct_answer",
                "expected_answer",
            ]

            if not all(
                field in question
                for field in required_fields
            ):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="AI generated an invalid question format",
                )

            question_answer = QuestionAnswer(
                interview_id=interview.id,
                question_text=question["question_text"],
                category=question["category"],
                difficulty=question["difficulty"],
                question_type=question["question_type"],
                options=question["options"],
                correct_answer=question["correct_answer"],
                expected_answer=question["expected_answer"],
            )

            db.add(question_answer)

        db.commit()
        db.refresh(interview)

        return interview

    except HTTPException:
        db.rollback()
        raise

    except Exception as e:
        db.rollback()
        print(
            f"INTERVIEW CREATION ERROR: "
            f"{type(e).__name__}: {e}"
        )
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=(
                f"Failed to create interview: "
                f"{type(e).__name__}: {e}"
            ),
        )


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
    response_model=InterviewResponse,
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
        select(QuestionAnswer)
        .where(
            QuestionAnswer.interview_id == interview_id
        )
        .order_by(QuestionAnswer.id)
    ).all()

    if not questions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No questions found for this interview",
        )

    unanswered = [
        question.id
        for question in questions
        if not question.candidate_answer
    ]

    if unanswered:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"All questions must be answered. "
                f"Unanswered question IDs: {unanswered}"
            ),
        )

    role_name = interview.job_role.name.strip().lower()

    knowledge_role = knowledge_role_map.get(role_name)

    if knowledge_role is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No knowledge base configured for job role: {interview.job_role.name}",
        )

    try:
        evaluations = []

        for question in questions:
            existing_evaluation = db.scalar(
                select(Evaluation).where(
                    Evaluation.question_answer_id == question.id
                )
            )

            if existing_evaluation:
                evaluations.append(existing_evaluation)
                continue

            rag_chunks = retrieve_relevant_chunks(
                query=question.question_text,
                top_k=5,
                job_role=knowledge_role,
            )

            context = "\n\n".join(
                chunk["text"]
                for chunk in rag_chunks
            )

            result = evaluate_answer(
                question=question.question_text,
                expected_answer=question.expected_answer or "",
                candidate_answer=question.candidate_answer or "",
                category=question.category,
                difficulty=question.difficulty,
                context=context,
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
            evaluations.append(evaluation)

        db.flush()

        if not evaluations:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No evaluations available",
            )

        overall_score = (
            sum(
                evaluation.overall_score
                for evaluation in evaluations
            )
            / len(evaluations)
        )

        technical_score = (
            sum(
                evaluation.technical_score
                for evaluation in evaluations
            )
            / len(evaluations)
        )

        communication_score = (
            sum(
                evaluation.communication_score
                for evaluation in evaluations
            )
            / len(evaluations)
        )

        final_report = db.scalar(
            select(FinalReport).where(
                FinalReport.interview_id == interview_id
            )
        )

        if final_report is None:
            strengths = "\n".join(
                evaluation.strengths
                for evaluation in evaluations
                if evaluation.strengths
            )

            weaknesses = "\n".join(
                evaluation.weaknesses
                for evaluation in evaluations
                if evaluation.weaknesses
            )

            if overall_score >= 80:
                recommendation = "Strong candidate"
            elif overall_score >= 60:
                recommendation = "Candidate meets expectations"
            else:
                recommendation = "Needs improvement"

            final_report = FinalReport(
                interview_id=interview_id,
                overall_score=round(overall_score, 2),
                technical_score=round(technical_score, 2),
                communication_score=round(communication_score, 2),
                strengths=strengths or None,
                weaknesses=weaknesses or None,
                recommendation=recommendation,
                created_at=datetime.now(timezone.utc),
            )

            db.add(final_report)

        interview.status = "completed"
        interview.completed_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(interview)

        return interview

    except HTTPException:
        db.rollback()
        raise

    except SQLAlchemyError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while completing interview",
        )

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to evaluate interview answers",
        )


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
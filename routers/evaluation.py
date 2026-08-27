from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import get_current_user

from models.evaluation import Evaluation
from models.interview import Interview
from models.question_answer import QuestionAnswer
from models.user import User

from schemas.evaluation import EvaluationResponse

from services.ai_evaluator import evaluate_answer


router = APIRouter(
    prefix="/evaluations",
    tags=["Evaluations"],
)


@router.post(
    "/question/{question_answer_id}",
    response_model=EvaluationResponse,
    status_code=status.HTTP_201_CREATED,
)
def evaluate_question_answer(
    question_answer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):

    question_answer = db.get(
        QuestionAnswer,
        question_answer_id,
    )

    if question_answer is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Question not found",
        )

    interview = db.get(
        Interview,
        question_answer.interview_id,
    )

    if interview is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Interview not found",
        )

    if interview.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot evaluate this answer",
        )

    if not question_answer.candidate_answer:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Candidate has not submitted an answer",
        )

    existing_evaluation = db.query(
        Evaluation
    ).filter(
        Evaluation.question_answer_id == question_answer_id
    ).first()

    if existing_evaluation:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This answer has already been evaluated",
        )

    result = evaluate_answer(
        question=question_answer.question_text,
        expected_answer=question_answer.expected_answer or "",
        candidate_answer=question_answer.candidate_answer,
        category=question_answer.category,
        difficulty=question_answer.difficulty,
    )

    evaluation = Evaluation(
        question_answer_id=question_answer_id,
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
    db.commit()
    db.refresh(evaluation)

    return evaluation
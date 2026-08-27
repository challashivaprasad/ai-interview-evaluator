from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.security import get_current_admin, get_current_user

from models.interview import Interview
from models.question_answer import QuestionAnswer
from models.user import User

from schemas.question_answer import (
    AnswerSubmit,
    QuestionAnswerCreate,
    QuestionAnswerResponse,
)


router = APIRouter(
    prefix="/question-answers",
    tags=["Questions & Answers"],
)




@router.post(
    "",
    response_model=QuestionAnswerResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_question(
    request: QuestionAnswerCreate,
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

    question_answer = QuestionAnswer(
        interview_id=interview_id,
        question_text=request.question_text,
        category=request.category,
        difficulty=request.difficulty,
        expected_answer=request.expected_answer,
    )

    db.add(question_answer)
    db.commit()
    db.refresh(question_answer)

    return question_answer



@router.get(
    "/interview/{interview_id}",
    response_model=list[QuestionAnswerResponse],
)
def get_interview_questions(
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

    questions = db.scalars(
        select(QuestionAnswer)
        .where(
            QuestionAnswer.interview_id == interview_id
        )
        .order_by(QuestionAnswer.id)
    ).all()

    return questions



@router.post(
    "/{question_answer_id}/answer",
    response_model=QuestionAnswerResponse,
)
def submit_answer(
    question_answer_id: int,
    request: AnswerSubmit,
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
            detail="You cannot answer this question",
        )

    if interview.status != "in_progress":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Interview is not in progress",
        )

    if question_answer.candidate_answer is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Answer has already been submitted",
        )

    question_answer.candidate_answer = request.candidate_answer
    question_answer.submitted_at = datetime.now(timezone.utc)

    db.commit()
    db.refresh(question_answer)

    return question_answer



@router.get(
    "/{question_answer_id}",
    response_model=QuestionAnswerResponse,
)
def get_question(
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
            detail="You cannot access this question",
        )

    return question_answer
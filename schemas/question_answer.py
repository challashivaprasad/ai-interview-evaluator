from datetime import datetime

from pydantic import BaseModel, ConfigDict


class QuestionAnswerCreate(BaseModel):
    question_text: str
    category: str
    difficulty: str
    question_type: str = "descriptive"
    options: list[str] | None = None
    correct_answer: str | None = None
    expected_answer: str | None = None


class AnswerSubmit(BaseModel):
    candidate_answer: str


class QuestionAnswerResponse(BaseModel):
    id: int
    interview_id: int
    question_text: str
    category: str
    difficulty: str
    question_type: str
    options: list[str] | None
    correct_answer: str | None
    expected_answer: str | None
    candidate_answer: str | None
    submitted_at: datetime | None

    model_config = ConfigDict(from_attributes=True)
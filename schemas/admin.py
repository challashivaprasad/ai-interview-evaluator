from datetime import datetime

from pydantic import BaseModel, ConfigDict


class AdminCandidateResponse(BaseModel):
    id: int
    name: str
    email: str
    role: str
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )

class AdminInterviewResponse(BaseModel):
    id: int
    user_id: int
    job_role_id: int
    candidate_name: str
    candidate_email: str
    job_role_name: str
    status: str
    started_at: datetime | None
    completed_at: datetime | None

class AdminQuestionResponse(BaseModel):
    id: int
    question_text: str
    category: str
    difficulty: str
    expected_answer: str | None
    candidate_answer: str | None
    submitted_at: datetime | None

    model_config = ConfigDict(
        from_attributes=True
    )


class AdminEvaluationResponse(BaseModel):
    id: int
    question_answer_id: int
    technical_score: float
    relevance_score: float
    completeness_score: float
    clarity_score: float
    communication_score: float
    overall_score: float
    strengths: str | None
    weaknesses: str | None
    feedback: str | None
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class AdminFinalReportResponse(BaseModel):
    id: int
    interview_id: int
    overall_score: float
    technical_score: float
    communication_score: float
    strengths: str | None
    weaknesses: str | None
    recommendation: str | None
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )


class AdminInterviewDetailsResponse(BaseModel):
    interview: AdminInterviewResponse
    candidate: AdminCandidateResponse
    questions: list[AdminQuestionResponse]
    evaluations: list[AdminEvaluationResponse]
    final_report: AdminFinalReportResponse | None
    
class AdminDashboardResponse(BaseModel):
    total_candidates: int
    total_interviews: int
    completed_interviews: int
    in_progress_interviews: int
    average_score: float
    strong_candidates: int
    needs_improvement: int
    total_job_roles: int
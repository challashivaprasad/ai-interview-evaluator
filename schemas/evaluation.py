from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EvaluationResponse(BaseModel):
    id: int
    answer_id: int
    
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

    model_config = ConfigDict(from_attributes=True)
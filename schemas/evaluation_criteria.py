from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EvaluationCriteriaCreate(BaseModel):
    job_role_id: int
    technical_weight: float
    relevance_weight: float
    completeness_weight: float
    clarity_weight: float
    communication_weight: float


class EvaluationCriteriaResponse(BaseModel):
    id: int
    job_role_id: int
    technical_weight: float
    relevance_weight: float
    completeness_weight: float
    clarity_weight: float
    communication_weight: float
    created_at: datetime

    model_config = ConfigDict(
        from_attributes=True
    )
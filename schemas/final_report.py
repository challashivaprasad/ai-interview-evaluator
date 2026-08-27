from datetime import datetime

from pydantic import BaseModel, ConfigDict


class FinalReportResponse(BaseModel):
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
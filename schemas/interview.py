from datetime import datetime

from pydantic import BaseModel, ConfigDict


class InterviewCreate(BaseModel):
    job_role_id: int


class InterviewResponse(BaseModel):
    id: int
    user_id: int
    job_role_id: int
    status: str
    started_at: datetime | None
    completed_at: datetime | None

    model_config = ConfigDict(
        from_attributes=True
    )
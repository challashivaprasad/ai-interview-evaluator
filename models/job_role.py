from datetime import datetime

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class JobRole(Base):

    __tablename__ = "job_roles"

    id: Mapped[int] = mapped_column(primary_key=True,index=True,)

    name: Mapped[str] = mapped_column(String(100),unique=True,nullable=False,)

    description: Mapped[str | None] = mapped_column(Text,nullable=True,)

    created_at: Mapped[datetime] = mapped_column(DateTime,default=datetime.utcnow,nullable=False,)

    interviews = relationship(
        "Interview",
        back_populates="job_role",
    )

    evaluation_criteria = relationship(
        "EvaluationCriteria",
        back_populates="job_role",
        uselist=False,
    )
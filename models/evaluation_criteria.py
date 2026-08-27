from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class EvaluationCriteria(Base):

    __tablename__ = "evaluation_criteria"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    job_role_id: Mapped[int] = mapped_column(
        ForeignKey("job_roles.id"),
        unique=True,
        nullable=False,
    )

    technical_weight: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    relevance_weight: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    completeness_weight: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    clarity_weight: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    communication_weight: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    job_role = relationship(
        "JobRole",
        back_populates="evaluation_criteria",
    )
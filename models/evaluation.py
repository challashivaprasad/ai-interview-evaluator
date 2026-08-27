from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Evaluation(Base):

    __tablename__ = "evaluations"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    question_answer_id: Mapped[int] = mapped_column(
        ForeignKey("question_answers.id"),
        unique=True,
        nullable=False,
    )

    technical_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    relevance_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    completeness_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    clarity_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    communication_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    overall_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    strengths: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    weaknesses: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    feedback: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=datetime.utcnow,
        nullable=False,
    )

    question_answer = relationship(
        "QuestionAnswer",
        back_populates="evaluation",
    )
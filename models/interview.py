from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Interview(Base):

    __tablename__ = "interviews"

    id: Mapped[int] = mapped_column(
        primary_key=True,
        index=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"),
        nullable=False,
    )

    job_role_id: Mapped[int] = mapped_column(
        ForeignKey("job_roles.id"),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="not_started",
        nullable=False,
    )

    started_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime,
        nullable=True,
    )

    user = relationship(
        "User",
        back_populates="interviews",
    )

    job_role = relationship(
        "JobRole",
        back_populates="interviews",
    )

    question_answers = relationship(
        "QuestionAnswer",
        back_populates="interview",
        cascade="all, delete-orphan",
    )

    final_report = relationship(
        "FinalReport",
        back_populates="interview",
        uselist=False,
        cascade="all, delete-orphan",
    )
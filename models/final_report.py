from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class FinalReport(Base):

    __tablename__ = "final_reports"

    id: Mapped[int] = mapped_column(primary_key=True,index=True,)

    interview_id: Mapped[int] = mapped_column(ForeignKey("interviews.id"),unique=True,nullable=False,)

    overall_score: Mapped[float] = mapped_column(Float,nullable=False,)

    technical_score: Mapped[float] = mapped_column(Float,nullable=False,)

    communication_score: Mapped[float] = mapped_column(Float,nullable=False,)

    strengths: Mapped[str | None] = mapped_column(Text,nullable=True,)

    weaknesses: Mapped[str | None] = mapped_column(Text,nullable=True,)

    recommendation: Mapped[str | None] = mapped_column(Text,nullable=True,)

    created_at: Mapped[datetime] = mapped_column(DateTime,default=datetime.utcnow,nullable=False,)

    interview = relationship("Interview",back_populates="final_report",)
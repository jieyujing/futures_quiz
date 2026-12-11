"""Questions withheld from practice until their source data is verified."""
from sqlalchemy import Column, ForeignKey, Integer, String, DateTime
from sqlalchemy.sql import func
from ..database import Base


class QuestionQualityExclusion(Base):
    __tablename__ = "question_quality_exclusions"
    question_id = Column(Integer, ForeignKey("questions.id"), primary_key=True)
    reason = Column(String(200), nullable=False)
    created_at = Column(DateTime, server_default=func.now())

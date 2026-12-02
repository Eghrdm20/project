"""Progress tracking model."""
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Float, JSON, Boolean
from sqlalchemy.orm import relationship
from src.database import Base


class ProgressType(str, PyEnum):
    """Types of progress tracking."""
    LESSON_COMPLETION = "lesson_completion"
    QUIZ_SCORE = "quiz_score"
    CONVERSATION_PRACTICE = "conversation_practice"
    VOCABULARY_REVIEW = "vocabulary_review"
    PRONUNCIATION_ATTEMPT = "pronunciation_attempt"
    STREAK_DAY = "streak_day"


class Progress(Base):
    """User progress tracking."""
    __tablename__ = "progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    lesson_id = Column(Integer, ForeignKey("lessons.id"), nullable=True, index=True)

    # Progress details
    progress_type = Column(Enum(ProgressType), nullable=False, index=True)
    score = Column(Float, nullable=True)  # 0.0 to 1.0
    max_score = Column(Float, default=1.0, nullable=False)
    completed = Column(Boolean, default=False, nullable=False)

    # Additional data (JSON)
    data = Column(JSON, nullable=True)  # Type-specific data

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    user = relationship("User", back_populates="progress_records")
    lesson = relationship("Lesson", back_populates="progress_records")

    @property
    def percentage(self) -> float:
        """Calculate percentage score."""
        if self.max_score > 0:
            return (self.score / self.max_score) * 100
        return 0.0

    def __repr__(self):
        return f"<Progress(id={self.id}, user={self.user_id}, type={self.progress_type}, score={self.score})>"
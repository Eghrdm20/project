"""Progress schemas."""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict


class ProgressBase(BaseModel):
    """Base progress schema."""
    progress_type: str = Field(..., pattern="^(lesson_completion|quiz_score|conversation_practice|vocabulary_review|pronunciation_attempt|streak_day)$")
    score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    max_score: float = Field(default=1.0, gt=0)
    completed: bool = False
    data: Optional[Dict[str, Any]] = None


class ProgressCreate(ProgressBase):
    """Schema for creating progress record."""
    lesson_id: Optional[int] = None


class ProgressResponse(ProgressBase):
    """Schema for progress response."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    lesson_id: Optional[int]
    created_at: datetime

    @property
    def percentage(self) -> float:
        if self.max_score > 0:
            return (self.score / self.max_score) * 100
        return 0.0


class ProgressStats(BaseModel):
    """Schema for progress statistics."""
    total_lessons_completed: int
    total_quiz_score: float
    average_quiz_score: float
    total_conversation_minutes: int
    vocabulary_reviewed: int
    vocabulary_mastered: int
    current_streak: int
    longest_streak: int
    total_xp: int
    level_progress: Dict[str, Any]
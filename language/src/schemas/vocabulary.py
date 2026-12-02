"""Vocabulary schemas."""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict


class VocabularyBase(BaseModel):
    """Base vocabulary schema."""
    word: str = Field(..., min_length=1, max_length=255)
    translation: str = Field(..., min_length=1, max_length=255)
    language: str = Field(..., pattern="^[a-z]{2}$")
    native_language: str = Field(default="en", pattern="^[a-z]{2}$")
    example_sentence: Optional[str] = None
    example_translation: Optional[str] = None
    ipa: Optional[str] = None
    part_of_speech: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None


class VocabularyCreate(VocabularyBase):
    """Schema for creating vocabulary item."""
    source: Optional[str] = None
    source_id: Optional[int] = None


class VocabularyUpdate(BaseModel):
    """Schema for updating vocabulary item."""
    translation: Optional[str] = Field(default=None, min_length=1, max_length=255)
    example_sentence: Optional[str] = None
    example_translation: Optional[str] = None
    ipa: Optional[str] = None
    part_of_speech: Optional[str] = None
    notes: Optional[str] = None
    tags: Optional[List[str]] = None
    status: Optional[str] = Field(default=None, pattern="^(new|learning|review|mastered|suspended)$")


class VocabularyResponse(VocabularyBase):
    """Schema for vocabulary response."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    status: str
    ease_factor: float
    interval: int
    repetitions: int
    next_review: datetime
    last_reviewed: Optional[datetime]
    correct_count: int
    incorrect_count: int
    lapse_count: int
    source: Optional[str]
    source_id: Optional[int]
    created_at: datetime
    updated_at: datetime

    @property
    def is_due(self) -> bool:
        from datetime import datetime as dt
        return self.next_review <= dt.utcnow()

    @property
    def accuracy(self) -> float:
        total = self.correct_count + self.incorrect_count
        return self.correct_count / total if total > 0 else 0.0


class VocabularyReviewRequest(BaseModel):
    """Schema for vocabulary review submission."""
    vocabulary_id: int
    quality: int = Field(..., ge=0, le=5, description="SM-2 quality rating: 0=complete blackout, 5=perfect")


class VocabularyReviewResponse(BaseModel):
    """Schema for vocabulary review response."""
    vocabulary: VocabularyResponse
    next_review: datetime
    interval: int
    ease_factor: float
"""Lesson schemas."""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict


class LessonBase(BaseModel):
    """Base lesson schema."""
    title: str = Field(..., min_length=1, max_length=255)
    description: Optional[str] = None
    lesson_type: str = Field(..., pattern="^(grammar|vocabulary|conversation|pronunciation|reading|listening|quiz)$")
    language: str = Field(..., pattern="^[a-z]{2}$")
    level: str = Field(default="A1", pattern="^(A1|A2|B1|B2|C1|C2)$")
    content: Dict[str, Any] = Field(default_factory=dict)
    metadata: Optional[Dict[str, Any]] = None
    order: int = 0


class LessonCreate(LessonBase):
    """Schema for creating a lesson."""
    pass


class LessonUpdate(BaseModel):
    """Schema for updating a lesson."""
    title: Optional[str] = Field(default=None, min_length=1, max_length=255)
    description: Optional[str] = None
    lesson_type: Optional[str] = Field(default=None, pattern="^(grammar|vocabulary|conversation|pronunciation|reading|listening|quiz)$")
    language: Optional[str] = Field(default=None, pattern="^[a-z]{2}$")
    level: Optional[str] = Field(default=None, pattern="^(A1|A2|B1|B2|C1|C2)$")
    content: Optional[Dict[str, Any]] = None
    metadata: Optional[Dict[str, Any]] = None
    order: Optional[int] = None
    is_published: Optional[bool] = None


class LessonResponse(LessonBase):
    """Schema for lesson response."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    is_published: bool
    created_at: datetime
    updated_at: datetime


class LessonListResponse(BaseModel):
    """Schema for paginated lesson list."""
    lessons: List[LessonResponse]
    total: int
    page: int
    page_size: int
    total_pages: int
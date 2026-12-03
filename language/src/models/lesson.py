"""Lesson model."""
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, Boolean, JSON
from sqlalchemy.orm import relationship
from src.database import Base


class Language(str, PyEnum):
    """Supported languages (ISO 639-1 codes)."""
    ENGLISH = "en"
    SPANISH = "es"
    FRENCH = "fr"
    GERMAN = "de"
    ITALIAN = "it"
    PORTUGUESE = "pt"


class LessonType(str, PyEnum):
    """Types of lessons."""
    GRAMMAR = "grammar"
    VOCABULARY = "vocabulary"
    CONVERSATION = "conversation"
    PRONUNCIATION = "pronunciation"
    READING = "reading"
    LISTENING = "listening"
    QUIZ = "quiz"


class ProficiencyLevel(str, PyEnum):
    """CEFR proficiency levels."""
    A1 = "A1"
    A2 = "A2"
    B1 = "B1"
    B2 = "B2"
    C1 = "C1"
    C2 = "C2"


class Lesson(Base):
    """Lesson model containing educational content."""
    __tablename__ = "lessons"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Content
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    lesson_type = Column(Enum(LessonType), nullable=False, index=True)
    language = Column(Enum(Language), nullable=False, index=True)
    level = Column(Enum(ProficiencyLevel), default=ProficiencyLevel.A1, nullable=False)

    # Structured content (JSON)
    content = Column(JSON, nullable=False)  # Lesson-specific structure
    lesson_metadata = Column(JSON, nullable=True)  # Additional metadata

    # Status
    is_published = Column(Boolean, default=True, nullable=False)
    order = Column(Integer, default=0, nullable=False)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="lessons")
    progress_records = relationship("Progress", back_populates="lesson")

    def __repr__(self):
        return f"<Lesson(id={self.id}, title='{self.title}', type={self.lesson_type}, lang={self.language})>"
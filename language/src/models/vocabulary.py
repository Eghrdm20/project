"""Vocabulary model with spaced repetition (SM-2 algorithm)."""
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, Float, Boolean, JSON, Index
from sqlalchemy.orm import relationship
from src.database import Base


class VocabularyStatus(str, PyEnum):
    """Vocabulary learning status (SM-2 states)."""
    NEW = "new"
    LEARNING = "learning"
    REVIEW = "review"
    MASTERED = "mastered"
    SUSPENDED = "suspended"


class Vocabulary(Base):
    """Vocabulary item with SM-2 spaced repetition scheduling."""
    __tablename__ = "vocabulary"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Word data
    word = Column(String(255), nullable=False, index=True)
    translation = Column(String(255), nullable=False)
    language = Column(String(10), nullable=False, index=True)  # Target language
    native_language = Column(String(10), nullable=False, default="en")  # Source language

    # Context
    example_sentence = Column(Text, nullable=True)
    example_translation = Column(Text, nullable=True)
    ipa = Column(String(255), nullable=True)  # IPA pronunciation
    part_of_speech = Column(String(50), nullable=True)
    notes = Column(Text, nullable=True)

    # SM-2 Algorithm fields
    status = Column(Enum(VocabularyStatus), default=VocabularyStatus.NEW, nullable=False, index=True)
    ease_factor = Column(Float, default=2.5, nullable=False)  # EF, minimum 1.3
    interval = Column(Integer, default=0, nullable=False)  # Days until next review
    repetitions = Column(Integer, default=0, nullable=False)  # Successful reviews count
    next_review = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    last_reviewed = Column(DateTime, nullable=True)

    # Statistics
    correct_count = Column(Integer, default=0, nullable=False)
    incorrect_count = Column(Integer, default=0, nullable=False)
    lapse_count = Column(Integer, default=0, nullable=False)  # Times forgotten after mastered

    # Metadata
    source = Column(String(50), nullable=True)  # lesson, conversation, manual, imported
    source_id = Column(Integer, nullable=True)
    tags = Column(JSON, nullable=True)  # List of tags

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Relationships
    user = relationship("User", back_populates="vocabulary_items")

    # Composite indexes
    __table_args__ = (
        Index("ix_vocab_user_lang_status", "user_id", "language", "status"),
        Index("ix_vocab_user_next_review", "user_id", "next_review"),
    )

    @property
    def is_due(self) -> bool:
        """Check if vocabulary is due for review."""
        return self.next_review <= datetime.utcnow()

    @property
    def accuracy(self) -> float:
        """Calculate accuracy rate."""
        total = self.correct_count + self.incorrect_count
        return self.correct_count / total if total > 0 else 0.0

    def __repr__(self):
        return f"<Vocabulary(id={self.id}, word='{self.word}', lang={self.language}, status={self.status})>"
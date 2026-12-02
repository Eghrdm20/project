"""User model."""
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, String, DateTime, Boolean, Integer, Text, Enum
from sqlalchemy.orm import relationship
from src.database import Base


class UserRole(str, PyEnum):
    """User roles."""
    STUDENT = "student"
    ADMIN = "admin"


class User(Base):
    """User model for authentication and preferences."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(255), nullable=True)
    role = Column(Enum(UserRole), default=UserRole.STUDENT, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    # Preferences
    native_language = Column(String(10), default="en", nullable=False)  # ISO 639-1
    target_language = Column(String(10), default="es", nullable=False)  # ISO 639-1
    proficiency_level = Column(String(20), default="beginner", nullable=False)  # beginner, intermediate, advanced
    learning_goals = Column(Text, nullable=True)  # JSON string
    daily_goal_minutes = Column(Integer, default=15, nullable=False)

    # Relationships
    lessons = relationship("Lesson", back_populates="user")
    progress_records = relationship("Progress", back_populates="user")
    vocabulary_items = relationship("Vocabulary", back_populates="user")
    conversations = relationship("Conversation", back_populates="user")

    def __repr__(self):
        return f"<User(id={self.id}, email='{self.email}', target='{self.target_language}')>"
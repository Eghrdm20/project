"""Conversation model for chat practice."""
from datetime import datetime
from enum import Enum as PyEnum
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum, JSON
from sqlalchemy.orm import relationship
from src.database import Base


class MessageRole(str, PyEnum):
    """Message roles in conversation."""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"


class Conversation(Base):
    """Conversation session for language practice."""
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    # Session info
    title = Column(String(255), nullable=True)
    language = Column(String(10), nullable=False, index=True)  # Target language
    scenario = Column(String(100), nullable=True)  # e.g., "restaurant", "travel", "casual"
    proficiency_level = Column(String(20), nullable=True)

    # Settings
    system_prompt = Column(Text, nullable=True)
    temperature = Column(JSON, nullable=True)  # Model settings

    # Status
    is_active = Column(JSON, default=True, nullable=False)  # SQLite boolean

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    ended_at = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete-orphan", order_by="Message.created_at")

    def __repr__(self):
        return f"<Conversation(id={self.id}, user={self.user_id}, lang={self.language}, scenario={self.scenario})>"


class Message(Base):
    """Individual message in a conversation."""
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False, index=True)

    # Content
    role = Column(Enum(MessageRole), nullable=False)
    content = Column(Text, nullable=False)

    # Metadata
    metadata = Column(JSON, nullable=True)  # Corrections, translations, pronunciation, etc.
    tokens = Column(Integer, nullable=True)

    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    # Relationships
    conversation = relationship("Conversation", back_populates="messages")

    def __repr__(self):
        return f"<Message(id={self.id}, conv={self.conversation_id}, role={self.role})>"
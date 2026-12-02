"""Conversation schemas."""
from datetime import datetime
from typing import Optional, Dict, Any, List
from pydantic import BaseModel, Field, ConfigDict


class ConversationBase(BaseModel):
    """Base conversation schema."""
    language: str = Field(..., pattern="^[a-z]{2}$")
    scenario: Optional[str] = None
    proficiency_level: Optional[str] = None
    system_prompt: Optional[str] = None


class ConversationCreate(ConversationBase):
    """Schema for creating a conversation."""
    title: Optional[str] = None


class ConversationResponse(ConversationBase):
    """Schema for conversation response."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime
    ended_at: Optional[datetime]


class MessageBase(BaseModel):
    """Base message schema."""
    role: str = Field(..., pattern="^(user|assistant|system)$")
    content: str = Field(..., min_length=1)
    metadata: Optional[Dict[str, Any]] = None


class MessageCreate(MessageBase):
    """Schema for creating a message."""
    pass


class MessageResponse(MessageBase):
    """Schema for message response."""
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    tokens: Optional[int]
    created_at: datetime


class ChatRequest(BaseModel):
    """Schema for chat request."""
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: Optional[int] = None
    # If no conversation_id, create new with these params
    language: Optional[str] = Field(default="es", pattern="^[a-z]{2}$")
    scenario: Optional[str] = None
    proficiency_level: Optional[str] = None


class ChatResponse(BaseModel):
    """Schema for chat response."""
    message: MessageResponse
    conversation: ConversationResponse
    corrections: Optional[List[Dict[str, Any]]] = None  # Grammar/vocab corrections
    translations: Optional[Dict[str, str]] = None  # Key phrases translated
    pronunciation_tips: Optional[List[str]] = None
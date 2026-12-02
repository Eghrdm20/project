"""Conversation routes."""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
from src.database import get_db
from src.api.dependencies import get_current_active_user
from src.services.tutor_service import TutorService
from src.schemas.conversation import (
    ConversationCreate,
    ConversationResponse,
    MessageResponse,
    ChatRequest,
    ChatResponse,
)
from src.models.user import User
from src.models.conversation import Conversation, Message, MessageRole


router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.post("", response_model=ConversationResponse, status_code=status.HTTP_201_CREATED)
async def create_conversation(
    conversation_data: ConversationCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Start a new conversation session."""
    tutor = TutorService(db)
    conversation = await tutor.start_conversation(
        user=current_user,
        language=conversation_data.language,
        scenario=conversation_data.scenario,
        proficiency_level=conversation_data.proficiency_level,
    )
    return conversation


@router.get("", response_model=List[ConversationResponse])
async def list_conversations(
    language: Optional[str] = Query(None, pattern="^[a-z]{2}$"),
    limit: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List user's conversations."""
    tutor = TutorService(db)
    conversations = await tutor.get_user_conversations(
        user_id=current_user.id,
        language=language,
        limit=limit,
    )
    return conversations


@router.get("/{conversation_id}", response_model=ConversationResponse)
async def get_conversation(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get a specific conversation with messages."""
    tutor = TutorService(db)
    conversation = await tutor.get_conversation(conversation_id, current_user.id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )
    return conversation


@router.get("/{conversation_id}/messages", response_model=List[MessageResponse])
async def get_conversation_messages(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get messages for a conversation."""
    # Verify ownership
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
    )
    conversation = result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    result = await db.execute(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    return list(result.scalars().all())


@router.post("/chat", response_model=ChatResponse)
async def chat(
    chat_request: ChatRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Send a message and get AI response."""
    tutor = TutorService(db)

    # Get or create conversation
    if chat_request.conversation_id:
        conversation = await tutor.get_conversation(chat_request.conversation_id, current_user.id)
        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found",
            )
    else:
        conversation = await tutor.start_conversation(
            user=current_user,
            language=chat_request.language or current_user.target_language,
            scenario=chat_request.scenario,
            proficiency_level=chat_request.proficiency_level,
        )

    # Send message and get response
    user_msg, ai_msg, analysis = await tutor.send_message(
        conversation=conversation,
        user=current_user,
        content=chat_request.message,
    )

    return ChatResponse(
        message=ai_msg,
        conversation=conversation,
        corrections=analysis.get("errors") if analysis else None,
        translations=None,  # Could add key phrase translations
        pronunciation_tips=None,
    )


@router.post("/{conversation_id}/end", response_model=ConversationResponse)
async def end_conversation(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """End a conversation session."""
    tutor = TutorService(db)
    conversation = await tutor.get_conversation(conversation_id, current_user.id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    ended_conversation = await tutor.end_conversation(conversation)
    return ended_conversation


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_conversation(
    conversation_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete a conversation."""
    result = await db.execute(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == current_user.id)
    )
    conversation = result.scalar_one_or_none()
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found",
        )

    await db.delete(conversation)
    await db.commit()
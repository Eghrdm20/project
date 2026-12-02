"""Vocabulary routes."""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from src.database import get_db
from src.api.dependencies import get_current_active_user
from src.services.tutor_service import TutorService
from src.schemas.vocabulary import (
    VocabularyCreate,
    VocabularyUpdate,
    VocabularyResponse,
    VocabularyReviewRequest,
    VocabularyReviewResponse,
)
from src.models.user import User
from src.models.vocabulary import Vocabulary, VocabularyStatus


router = APIRouter(prefix="/vocabulary", tags=["Vocabulary"])


@router.post("", response_model=VocabularyResponse, status_code=status.HTTP_201_CREATED)
async def create_vocabulary(
    vocab_data: VocabularyCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Add a new vocabulary item."""
    tutor = TutorService(db)
    vocab = await tutor.add_vocabulary(
        user=current_user,
        word=vocab_data.word,
        translation=vocab_data.translation,
        language=vocab_data.language,
        native_language=vocab_data.native_language,
        example_sentence=vocab_data.example_sentence,
        example_translation=vocab_data.example_translation,
        ipa=vocab_data.ipa,
        part_of_speech=vocab_data.part_of_speech,
        notes=vocab_data.notes,
        tags=vocab_data.tags,
    )
    return vocab


@router.post("/generate", response_model=List[VocabularyResponse])
async def generate_vocabulary(
    topic: str,
    language: Optional[str] = Query(None, pattern="^[a-z]{2}$"),
    count: int = Query(10, ge=1, le=50),
    level: Optional[str] = Query(None, pattern="^(A1|A2|B1|B2|C1|C2)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Generate vocabulary for a topic using AI."""
    tutor = TutorService(db)
    vocab_list = await tutor.generate_vocabulary_for_topic(
        user=current_user,
        topic=topic,
        language=language,
        count=count,
        level=level,
    )
    return vocab_list


@router.get("", response_model=List[VocabularyResponse])
async def list_vocabulary(
    language: Optional[str] = Query(None, pattern="^[a-z]{2}$"),
    status: Optional[VocabularyStatus] = None,
    due_only: bool = False,
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List user's vocabulary."""
    tutor = TutorService(db)

    if due_only:
        vocab_list = await tutor.get_due_vocabulary(
            user=current_user,
            language=language or current_user.target_language,
            limit=limit,
        )
    elif status == VocabularyStatus.NEW:
        vocab_list = await tutor.get_new_vocabulary(
            user=current_user,
            language=language or current_user.target_language,
            limit=limit,
        )
    else:
        # General list with filters
        query = select(Vocabulary).where(Vocabulary.user_id == current_user.id)
        if language:
            query = query.where(Vocabulary.language == language)
        if status:
            query = query.where(Vocabulary.status == status)
        query = query.order_by(Vocabulary.next_review).limit(limit)
        result = await db.execute(query)
        vocab_list = list(result.scalars().all())

    return vocab_list


@router.get("/stats", response_model=dict)
async def get_vocabulary_stats(
    language: Optional[str] = Query(None, pattern="^[a-z]{2}$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get vocabulary statistics."""
    tutor = TutorService(db)
    stats = await tutor.get_vocabulary_stats(
        user=current_user,
        language=language or current_user.target_language,
    )
    return stats


@router.get("/{vocab_id}", response_model=VocabularyResponse)
async def get_vocabulary(
    vocab_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get a specific vocabulary item."""
    result = await db.execute(
        select(Vocabulary).where(Vocabulary.id == vocab_id, Vocabulary.user_id == current_user.id)
    )
    vocab = result.scalar_one_or_none()
    if not vocab:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vocabulary not found",
        )
    return vocab


@router.patch("/{vocab_id}", response_model=VocabularyResponse)
async def update_vocabulary(
    vocab_id: int,
    vocab_update: VocabularyUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update a vocabulary item."""
    result = await db.execute(
        select(Vocabulary).where(Vocabulary.id == vocab_id, Vocabulary.user_id == current_user.id)
    )
    vocab = result.scalar_one_or_none()
    if not vocab:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vocabulary not found",
        )

    for key, value in vocab_update.model_dump(exclude_unset=True).items():
        setattr(vocab, key, value)

    await db.commit()
    await db.refresh(vocab)
    return vocab


@router.post("/{vocab_id}/review", response_model=VocabularyReviewResponse)
async def review_vocabulary(
    vocab_id: int,
    review: VocabularyReviewRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Review vocabulary with SM-2 algorithm."""
    tutor = TutorService(db)
    try:
        updated_vocab = await tutor.review_vocabulary(
            user=current_user,
            vocabulary_id=vocab_id,
            quality=review.quality,
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )

    return VocabularyReviewResponse(
        vocabulary=updated_vocab,
        next_review=updated_vocab.next_review,
        interval=updated_vocab.interval,
        ease_factor=updated_vocab.ease_factor,
    )


@router.post("/{vocab_id}/suspend", response_model=VocabularyResponse)
async def suspend_vocabulary(
    vocab_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Suspend vocabulary (remove from reviews)."""
    result = await db.execute(
        select(Vocabulary).where(Vocabulary.id == vocab_id, Vocabulary.user_id == current_user.id)
    )
    vocab = result.scalar_one_or_none()
    if not vocab:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vocabulary not found",
        )

    from src.services.spaced_repetition import SpacedRepetitionService
    sr = SpacedRepetitionService(db)
    suspended = await sr.suspend_vocabulary(vocab)
    return suspended


@router.post("/{vocab_id}/reset", response_model=VocabularyResponse)
async def reset_vocabulary(
    vocab_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Reset vocabulary to new state."""
    result = await db.execute(
        select(Vocabulary).where(Vocabulary.id == vocab_id, Vocabulary.user_id == current_user.id)
    )
    vocab = result.scalar_one_or_none()
    if not vocab:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vocabulary not found",
        )

    from src.services.spaced_repetition import SpacedRepetitionService
    sr = SpacedRepetitionService(db)
    reset_vocab = await sr.reset_vocabulary(vocab)
    return reset_vocab


@router.delete("/{vocab_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_vocabulary(
    vocab_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete a vocabulary item."""
    result = await db.execute(
        select(Vocabulary).where(Vocabulary.id == vocab_id, Vocabulary.user_id == current_user.id)
    )
    vocab = result.scalar_one_or_none()
    if not vocab:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Vocabulary not found",
        )

    await db.delete(vocab)
    await db.commit()
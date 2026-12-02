"""Lesson routes."""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from src.database import get_db
from src.api.dependencies import get_current_active_user
from src.services.tutor_service import TutorService
from src.schemas.lesson import LessonCreate, LessonUpdate, LessonResponse, LessonListResponse
from src.schemas.progress import ProgressCreate, ProgressResponse
from src.models.user import User
from src.models.lesson import Lesson, LessonType, Language, ProficiencyLevel
from src.models.progress import Progress, ProgressType


router = APIRouter(prefix="/lessons", tags=["Lessons"])


@router.post("", response_model=LessonResponse, status_code=status.HTTP_201_CREATED)
async def create_lesson(
    lesson_data: LessonCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Create a new lesson manually."""
    lesson = Lesson(
        user_id=current_user.id,
        **lesson_data.model_dump(),
    )
    db.add(lesson)
    await db.commit()
    await db.refresh(lesson)
    return lesson


@router.post("/generate", response_model=LessonResponse, status_code=status.HTTP_201_CREATED)
async def generate_lesson(
    topic: str,
    lesson_type: LessonType,
    language: Optional[str] = Query(None, pattern="^[a-z]{2}$"),
    level: Optional[str] = Query(None, pattern="^(A1|A2|B1|B2|C1|C2)$"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Generate a lesson using AI."""
    tutor = TutorService(db)
    lesson = await tutor.generate_lesson(
        user=current_user,
        topic=topic,
        lesson_type=lesson_type,
        language=language,
        level=ProficiencyLevel(level) if level else None,
    )
    return lesson


@router.get("", response_model=LessonListResponse)
async def list_lessons(
    language: Optional[str] = Query(None, pattern="^[a-z]{2}$"),
    lesson_type: Optional[LessonType] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """List user's lessons with pagination."""
    tutor = TutorService(db)
    lessons = await tutor.get_user_lessons(
        user_id=current_user.id,
        language=language,
        lesson_type=lesson_type,
        limit=page_size * page,  # Get extra for pagination
    )

    # Simple pagination
    total = len(lessons)
    start = (page - 1) * page_size
    end = start + page_size
    paginated = lessons[start:end]

    return LessonListResponse(
        lessons=paginated,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=(total + page_size - 1) // page_size,
    )


@router.get("/{lesson_id}", response_model=LessonResponse)
async def get_lesson(
    lesson_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get a specific lesson."""
    tutor = TutorService(db)
    lesson = await tutor.get_lesson(lesson_id, current_user.id)
    if not lesson:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lesson not found",
        )
    return lesson


@router.patch("/{lesson_id}", response_model=LessonResponse)
async def update_lesson(
    lesson_id: int,
    lesson_update: LessonUpdate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Update a lesson."""
    result = await db.execute(
        select(Lesson).where(Lesson.id == lesson_id, Lesson.user_id == current_user.id)
    )
    lesson = result.scalar_one_or_none()
    if not lesson:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lesson not found",
        )

    for key, value in lesson_update.model_dump(exclude_unset=True).items():
        setattr(lesson, key, value)

    await db.commit()
    await db.refresh(lesson)
    return lesson


@router.post("/{lesson_id}/complete", response_model=ProgressResponse)
async def complete_lesson(
    lesson_id: int,
    score: float = Query(..., ge=0, le=1),
    max_score: float = Query(1.0, gt=0),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Mark lesson as completed."""
    tutor = TutorService(db)
    lesson = await tutor.get_lesson(lesson_id, current_user.id)
    if not lesson:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lesson not found",
        )

    progress = await tutor.complete_lesson(
        user=current_user,
        lesson=lesson,
        score=score,
        max_score=max_score,
    )
    return progress


@router.delete("/{lesson_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_lesson(
    lesson_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Delete a lesson."""
    result = await db.execute(
        select(Lesson).where(Lesson.id == lesson_id, Lesson.user_id == current_user.id)
    )
    lesson = result.scalar_one_or_none()
    if not lesson:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Lesson not found",
        )

    await db.delete(lesson)
    await db.commit()
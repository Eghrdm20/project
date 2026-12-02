"""Progress routes."""
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from src.database import get_db
from src.api.dependencies import get_current_active_user
from src.services.progress_service import ProgressService
from src.schemas.progress import ProgressStats, ProgressResponse
from src.models.user import User
from src.models.progress import Progress, ProgressType


router = APIRouter(prefix="/progress", tags=["Progress"])


@router.get("/stats", response_model=ProgressStats)
async def get_progress_stats(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get comprehensive progress statistics."""
    progress_service = ProgressService(db)
    stats = await progress_service.get_user_stats(current_user.id)
    return stats


@router.get("/history", response_model=list[ProgressResponse])
async def get_progress_history(
    progress_type: Optional[ProgressType] = None,
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get progress history."""
    progress_service = ProgressService(db)
    history = await progress_service.get_progress_history(
        user_id=current_user.id,
        progress_type=progress_type,
        limit=limit,
    )
    return history


@router.get("/daily", response_model=list[dict])
async def get_daily_progress(
    days: int = Query(30, ge=1, le=365),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get daily progress for charting."""
    progress_service = ProgressService(db)
    daily = await progress_service.get_daily_progress(current_user.id, days)
    return daily


@router.get("/weekly", response_model=dict)
async def get_weekly_summary(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Get weekly progress summary."""
    progress_service = ProgressService(db)
    summary = await progress_service.get_weekly_summary(current_user.id)
    return summary


@router.post("/streak", response_model=ProgressResponse)
async def record_streak_day(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Record a streak day for today."""
    progress_service = ProgressService(db)
    progress = await progress_service.record_streak_day(current_user.id)
    return progress
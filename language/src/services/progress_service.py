"""Progress tracking service."""
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from src.models.progress import Progress, ProgressType
from src.models.lesson import Lesson
from src.models.vocabulary import Vocabulary, VocabularyStatus
from src.models.conversation import Conversation, Message
from src.models.user import User


class ProgressService:
    """Service for tracking and analyzing user progress."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def record_lesson_completion(
        self,
        user_id: int,
        lesson_id: int,
        score: float,
        max_score: float = 1.0,
        data: Optional[Dict[str, Any]] = None,
    ) -> Progress:
        """Record lesson completion progress."""
        progress = Progress(
            user_id=user_id,
            lesson_id=lesson_id,
            progress_type=ProgressType.LESSON_COMPLETION,
            score=score,
            max_score=max_score,
            completed=score >= max_score * 0.6,  # 60% pass threshold
            data=data,
        )
        self.db.add(progress)
        await self.db.commit()
        await self.db.refresh(progress)
        return progress

    async def record_quiz_score(
        self,
        user_id: int,
        lesson_id: int,
        score: float,
        max_score: float,
        data: Optional[Dict[str, Any]] = None,
    ) -> Progress:
        """Record quiz score."""
        progress = Progress(
            user_id=user_id,
            lesson_id=lesson_id,
            progress_type=ProgressType.QUIZ_SCORE,
            score=score,
            max_score=max_score,
            completed=True,
            data=data,
        )
        self.db.add(progress)
        await self.db.commit()
        await self.db.refresh(progress)
        return progress

    async def record_conversation_practice(
        self,
        user_id: int,
        conversation_id: int,
        messages_count: int,
        analysis: Optional[Dict[str, Any]] = None,
    ) -> Progress:
        """Record conversation practice."""
        # Estimate minutes based on message count
        estimated_minutes = max(1, messages_count // 4)

        progress = Progress(
            user_id=user_id,
            lesson_id=None,
            progress_type=ProgressType.CONVERSATION_PRACTICE,
            score=1.0,  # Participation score
            max_score=1.0,
            completed=True,
            data={
                "conversation_id": conversation_id,
                "messages_count": messages_count,
                "estimated_minutes": estimated_minutes,
                "analysis": analysis,
            },
        )
        self.db.add(progress)
        await self.db.commit()
        await self.db.refresh(progress)
        return progress

    async def record_vocabulary_review(
        self,
        user_id: int,
        vocabulary_id: int,
        quality: int,
    ) -> Progress:
        """Record vocabulary review."""
        progress = Progress(
            user_id=user_id,
            lesson_id=None,
            progress_type=ProgressType.VOCABULARY_REVIEW,
            score=quality / 5.0,  # Normalize to 0-1
            max_score=1.0,
            completed=True,
            data={
                "vocabulary_id": vocabulary_id,
                "quality": quality,
            },
        )
        self.db.add(progress)
        await self.db.commit()
        await self.db.refresh(progress)
        return progress

    async def record_streak_day(self, user_id: int) -> Progress:
        """Record a streak day."""
        progress = Progress(
            user_id=user_id,
            lesson_id=None,
            progress_type=ProgressType.STREAK_DAY,
            score=1.0,
            max_score=1.0,
            completed=True,
            data={"date": datetime.utcnow().date().isoformat()},
        )
        self.db.add(progress)
        await self.db.commit()
        await self.db.refresh(progress)
        return progress

    async def get_user_stats(self, user_id: int) -> Dict[str, Any]:
        """Get comprehensive user statistics."""
        # Total lessons completed
        lessons_completed = await self.db.execute(
            select(func.count(Progress.id))
            .where(
                Progress.user_id == user_id,
                Progress.progress_type == ProgressType.LESSON_COMPLETION,
                Progress.completed == True,
            )
        )
        total_lessons = lessons_completed.scalar() or 0

        # Quiz scores
        quiz_scores = await self.db.execute(
            select(Progress.score, Progress.max_score)
            .where(
                Progress.user_id == user_id,
                Progress.progress_type == ProgressType.QUIZ_SCORE,
            )
        )
        quiz_data = quiz_scores.all()
        total_quiz_score = sum(s for s, m in quiz_data) if quiz_data else 0
        total_quiz_max = sum(m for s, m in quiz_data) if quiz_data else 1
        avg_quiz_score = (total_quiz_score / total_quiz_max * 100) if total_quiz_max > 0 else 0

        # Conversation practice
        conv_practice = await self.db.execute(
            select(func.sum(Progress.data["estimated_minutes"].astext.cast(int)))
            .where(
                Progress.user_id == user_id,
                Progress.progress_type == ProgressType.CONVERSATION_PRACTICE,
            )
        )
        total_conv_minutes = conv_practice.scalar() or 0

        # Vocabulary stats
        vocab_reviewed = await self.db.execute(
            select(func.count(Progress.id))
            .where(
                Progress.user_id == user_id,
                Progress.progress_type == ProgressType.VOCABULARY_REVIEW,
            )
        )
        vocab_reviewed_count = vocab_reviewed.scalar() or 0

        vocab_mastered = await self.db.execute(
            select(func.count(Vocabulary.id))
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.status == VocabularyStatus.MASTERED,
            )
        )
        vocab_mastered_count = vocab_mastered.scalar() or 0

        # Streak calculation
        streak_result = await self.db.execute(
            select(Progress.data["date"].astext)
            .where(
                Progress.user_id == user_id,
                Progress.progress_type == ProgressType.STREAK_DAY,
            )
            .order_by(Progress.created_at.desc())
        )
        streak_dates = [row[0] for row in streak_result.all()]

        current_streak = 0
        longest_streak = 0
        if streak_dates:
            today = datetime.utcnow().date()
            yesterday = today - timedelta(days=1)

            # Check if today or yesterday has a streak entry
            if streak_dates[0] == today.isoformat() or streak_dates[0] == yesterday.isoformat():
                current_streak = 1
                for i in range(1, len(streak_dates)):
                    prev_date = datetime.fromisoformat(streak_dates[i-1]).date()
                    curr_date = datetime.fromisoformat(streak_dates[i]).date()
                    if (prev_date - curr_date).days == 1:
                        current_streak += 1
                    else:
                        break

            # Calculate longest streak
            temp_streak = 1
            for i in range(1, len(streak_dates)):
                prev_date = datetime.fromisoformat(streak_dates[i-1]).date()
                curr_date = datetime.fromisoformat(streak_dates[i]).date()
                if (prev_date - curr_date).days == 1:
                    temp_streak += 1
                    longest_streak = max(longest_streak, temp_streak)
                else:
                    temp_streak = 1
            longest_streak = max(longest_streak, temp_streak)

        # Total XP (gamification)
        total_xp = (
            total_lessons * 100 +
            int(total_quiz_score) +
            total_conv_minutes * 10 +
            vocab_reviewed_count * 5 +
            vocab_mastered_count * 50 +
            current_streak * 20
        )

        # Level progress (simple XP-based leveling)
        level = 1
        xp_for_next = 1000
        while total_xp >= xp_for_next:
            total_xp -= xp_for_next
            level += 1
            xp_for_next = int(xp_for_next * 1.5)

        level_progress = {
            "current_level": level,
            "current_xp": total_xp,
            "xp_for_next_level": xp_for_next,
            "progress_percentage": (total_xp / xp_for_next * 100) if xp_for_next > 0 else 0,
        }

        return {
            "total_lessons_completed": total_lessons,
            "total_quiz_score": total_quiz_score,
            "average_quiz_score": round(avg_quiz_score, 1),
            "total_conversation_minutes": total_conv_minutes,
            "vocabulary_reviewed": vocab_reviewed_count,
            "vocabulary_mastered": vocab_mastered_count,
            "current_streak": current_streak,
            "longest_streak": longest_streak,
            "total_xp": total_xp,
            "level_progress": level_progress,
        }

    async def get_progress_history(
        self,
        user_id: int,
        progress_type: Optional[ProgressType] = None,
        limit: int = 50,
    ) -> List[Progress]:
        """Get user's progress history."""
        query = select(Progress).where(Progress.user_id == user_id)
        if progress_type:
            query = query.where(Progress.progress_type == progress_type)
        query = query.order_by(Progress.created_at.desc()).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_daily_progress(
        self,
        user_id: int,
        days: int = 30,
    ) -> List[Dict[str, Any]]:
        """Get daily progress for charting."""
        start_date = datetime.utcnow() - timedelta(days=days)

        result = await self.db.execute(
            select(
                func.date(Progress.created_at).label("date"),
                func.count(Progress.id).label("count"),
                func.sum(Progress.score).label("total_score"),
            )
            .where(
                Progress.user_id == user_id,
                Progress.created_at >= start_date,
            )
            .group_by(func.date(Progress.created_at))
            .order_by(func.date(Progress.created_at))
        )

        return [
            {
                "date": row.date.isoformat() if row.date else None,
                "count": row.count,
                "total_score": float(row.total_score) if row.total_score else 0,
            }
            for row in result.all()
        ]

    async def get_weekly_summary(self, user_id: int) -> Dict[str, Any]:
        """Get weekly progress summary."""
        week_ago = datetime.utcnow() - timedelta(days=7)

        result = await self.db.execute(
            select(
                Progress.progress_type,
                func.count(Progress.id).label("count"),
                func.avg(Progress.score).label("avg_score"),
            )
            .where(
                Progress.user_id == user_id,
                Progress.created_at >= week_ago,
            )
            .group_by(Progress.progress_type)
        )

        summary = {}
        for row in result.all():
            summary[row.progress_type.value] = {
                "count": row.count,
                "average_score": round(float(row.avg_score) * 100, 1) if row.avg_score else 0,
            }

        return summary
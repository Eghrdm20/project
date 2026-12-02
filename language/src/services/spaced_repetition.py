"""Spaced Repetition Service using SM-2 algorithm."""
from datetime import datetime, timedelta
from typing import Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from src.models.vocabulary import Vocabulary, VocabularyStatus


class SpacedRepetitionService:
    """SM-2 Spaced Repetition Algorithm implementation.

    SM-2 Algorithm:
    - quality: 0-5 (0=complete blackout, 5=perfect response)
    - EF (Ease Factor): starts at 2.5, minimum 1.3
    - Interval calculation:
        - 1st repetition: 1 day
        - 2nd repetition: 6 days
        - nth repetition: previous_interval * EF
    - EF adjustment: EF' = EF + (0.1 - (5-quality)*(0.08 + (5-quality)*0.02))
    """

    # Minimum ease factor
    MIN_EASE_FACTOR = 1.3

    # Initial intervals (in days)
    FIRST_INTERVAL = 1
    SECOND_INTERVAL = 6

    def __init__(self, db: AsyncSession):
        self.db = db

    def calculate_next_interval(
        self,
        quality: int,
        repetitions: int,
        current_interval: int,
        ease_factor: float,
    ) -> Tuple[int, float]:
        """Calculate next interval and ease factor based on SM-2.

        Args:
            quality: 0-5 rating
            repetitions: Number of successful repetitions
            current_interval: Current interval in days
            ease_factor: Current ease factor

        Returns:
            Tuple of (new_interval_days, new_ease_factor)
        """
        # Adjust ease factor
        # EF' = EF + (0.1 - (5-q)*(0.08 + (5-q)*0.02))
        ease_factor = ease_factor + (0.1 - (5 - quality) * (0.08 + (5 - quality) * 0.02))
        ease_factor = max(ease_factor, self.MIN_EASE_FACTOR)

        # Calculate interval
        if quality < 3:
            # Failed - reset to learning phase
            new_interval = 0
            new_repetitions = 0
        else:
            # Success
            if repetitions == 0:
                new_interval = self.FIRST_INTERVAL
            elif repetitions == 1:
                new_interval = self.SECOND_INTERVAL
            else:
                new_interval = round(current_interval * ease_factor)
            new_repetitions = repetitions + 1

        return new_interval, ease_factor

    def get_next_review_date(self, interval_days: int) -> datetime:
        """Calculate next review date from interval."""
        if interval_days == 0:
            # Due immediately (or in a few minutes for learning steps)
            return datetime.utcnow() + timedelta(minutes=10)
        return datetime.utcnow() + timedelta(days=interval_days)

    def get_status(self, repetitions: int, interval: int, quality: int) -> VocabularyStatus:
        """Determine vocabulary status based on SM-2 state."""
        if quality < 3:
            return VocabularyStatus.LEARNING
        if repetitions == 0:
            return VocabularyStatus.NEW
        if repetitions <= 2:
            return VocabularyStatus.LEARNING
        if interval >= 21:  # 3 weeks or more
            return VocabularyStatus.MASTERED
        return VocabularyStatus.REVIEW

    async def review_vocabulary(
        self,
        vocabulary: Vocabulary,
        quality: int,
    ) -> Vocabulary:
        """Process a vocabulary review with SM-2 algorithm.

        Args:
            vocabulary: Vocabulary item to review
            quality: 0-5 quality rating

        Returns:
            Updated vocabulary item
        """
        # Update counters
        if quality >= 3:
            vocabulary.correct_count += 1
        else:
            vocabulary.incorrect_count += 1
            if vocabulary.status == VocabularyStatus.MASTERED:
                vocabulary.lapse_count += 1

        vocabulary.last_reviewed = datetime.utcnow()

        # Calculate new SM-2 values
        new_interval, new_ease_factor = self.calculate_next_interval(
            quality=quality,
            repetitions=vocabulary.repetitions,
            current_interval=vocabulary.interval,
            ease_factor=vocabulary.ease_factor,
        )

        vocabulary.interval = new_interval
        vocabulary.ease_factor = new_ease_factor

        if quality >= 3:
            vocabulary.repetitions += 1
        else:
            vocabulary.repetitions = 0

        # Update next review date
        vocabulary.next_review = self.get_next_review_date(new_interval)

        # Update status
        vocabulary.status = self.get_status(
            vocabulary.repetitions,
            vocabulary.interval,
            quality,
        )

        vocabulary.updated_at = datetime.utcnow()

        await self.db.commit()
        await self.db.refresh(vocabulary)

        return vocabulary

    async def get_due_vocabulary(
        self,
        user_id: int,
        language: str,
        limit: int = 20,
    ) -> list[Vocabulary]:
        """Get vocabulary due for review."""
        now = datetime.utcnow()
        result = await self.db.execute(
            select(Vocabulary)
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.language == language,
                Vocabulary.status != VocabularyStatus.SUSPENDED,
                Vocabulary.next_review <= now,
            )
            .order_by(Vocabulary.next_review)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_new_vocabulary(
        self,
        user_id: int,
        language: str,
        limit: int = 10,
    ) -> list[Vocabulary]:
        """Get new vocabulary to learn."""
        result = await self.db.execute(
            select(Vocabulary)
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.language == language,
                Vocabulary.status == VocabularyStatus.NEW,
            )
            .order_by(Vocabulary.created_at)
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_review_stats(
        self,
        user_id: int,
        language: str,
    ) -> dict:
        """Get review statistics for a user/language."""
        # Due count
        now = datetime.utcnow()
        due_result = await self.db.execute(
            select(func.count(Vocabulary.id))
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.language == language,
                Vocabulary.status != VocabularyStatus.SUSPENDED,
                Vocabulary.next_review <= now,
            )
        )
        due_count = due_result.scalar() or 0

        # New count
        new_result = await self.db.execute(
            select(func.count(Vocabulary.id))
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.language == language,
                Vocabulary.status == VocabularyStatus.NEW,
            )
        )
        new_count = new_result.scalar() or 0

        # Learning count
        learning_result = await self.db.execute(
            select(func.count(Vocabulary.id))
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.language == language,
                Vocabulary.status == VocabularyStatus.LEARNING,
            )
        )
        learning_count = learning_result.scalar() or 0

        # Review count
        review_result = await self.db.execute(
            select(func.count(Vocabulary.id))
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.language == language,
                Vocabulary.status == VocabularyStatus.REVIEW,
            )
        )
        review_count = review_result.scalar() or 0

        # Mastered count
        mastered_result = await self.db.execute(
            select(func.count(Vocabulary.id))
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.language == language,
                Vocabulary.status == VocabularyStatus.MASTERED,
            )
        )
        mastered_count = mastered_result.scalar() or 0

        # Total
        total_result = await self.db.execute(
            select(func.count(Vocabulary.id))
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.language == language,
                Vocabulary.status != VocabularyStatus.SUSPENDED,
            )
        )
        total_count = total_result.scalar() or 0

        # Average ease factor
        avg_ef_result = await self.db.execute(
            select(func.avg(Vocabulary.ease_factor))
            .where(
                Vocabulary.user_id == user_id,
                Vocabulary.language == language,
                Vocabulary.status != VocabularyStatus.SUSPENDED,
            )
        )
        avg_ease_factor = avg_ef_result.scalar() or 2.5

        return {
            "due": due_count,
            "new": new_count,
            "learning": learning_count,
            "review": review_count,
            "mastered": mastered_count,
            "total": total_count,
            "average_ease_factor": round(avg_ease_factor, 2),
        }

    async def add_vocabulary(
        self,
        user_id: int,
        word: str,
        translation: str,
        language: str,
        native_language: str = "en",
        example_sentence: str = None,
        example_translation: str = None,
        ipa: str = None,
        part_of_speech: str = None,
        notes: str = None,
        tags: list = None,
        source: str = "manual",
        source_id: int = None,
    ) -> Vocabulary:
        """Add new vocabulary item."""
        vocabulary = Vocabulary(
            user_id=user_id,
            word=word,
            translation=translation,
            language=language,
            native_language=native_language,
            example_sentence=example_sentence,
            example_translation=example_translation,
            ipa=ipa,
            part_of_speech=part_of_speech,
            notes=notes,
            tags=tags or [],
            source=source,
            source_id=source_id,
            status=VocabularyStatus.NEW,
            ease_factor=2.5,
            interval=0,
            repetitions=0,
            next_review=datetime.utcnow(),
        )
        self.db.add(vocabulary)
        await self.db.commit()
        await self.db.refresh(vocabulary)
        return vocabulary

    async def suspend_vocabulary(self, vocabulary: Vocabulary) -> Vocabulary:
        """Suspend vocabulary (remove from reviews)."""
        vocabulary.status = VocabularyStatus.SUSPENDED
        vocabulary.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(vocabulary)
        return vocabulary

    async def reset_vocabulary(self, vocabulary: Vocabulary) -> Vocabulary:
        """Reset vocabulary to new state."""
        vocabulary.status = VocabularyStatus.NEW
        vocabulary.ease_factor = 2.5
        vocabulary.interval = 0
        vocabulary.repetitions = 0
        vocabulary.next_review = datetime.utcnow()
        vocabulary.correct_count = 0
        vocabulary.incorrect_count = 0
        vocabulary.lapse_count = 0
        vocabulary.last_reviewed = None
        vocabulary.updated_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(vocabulary)
        return vocabulary
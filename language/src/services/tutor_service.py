"""Tutor service for language learning."""
from typing import Optional, List, Dict, Any
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from src.models.user import User
from src.models.lesson import Lesson, LessonType, Language, ProficiencyLevel
from src.models.vocabulary import Vocabulary
from src.models.conversation import Conversation, Message, MessageRole
from src.models.progress import Progress, ProgressType
from src.services.llm_service import llm_service
from src.services.spaced_repetition import SpacedRepetitionService
from src.services.progress_service import ProgressService


class TutorService:
    """Main tutoring service coordinating all learning activities."""

    def __init__(self, db: AsyncSession):
        self.db = db
        self.spaced_repetition = SpacedRepetitionService(db)
        self.progress_service = ProgressService(db)

    # ==================== Conversation ====================

    async def start_conversation(
        self,
        user: User,
        language: str = "es",
        scenario: Optional[str] = None,
        proficiency_level: Optional[str] = None,
        title: Optional[str] = None,
    ) -> Conversation:
        """Start a new conversation session."""
        if proficiency_level is None:
            proficiency_level = user.proficiency_level

        conversation = Conversation(
            user_id=user.id,
            title=title or f"{scenario or 'casual'} practice - {datetime.utcnow().strftime('%Y-%m-%d %H:%M')}",
            language=language,
            scenario=scenario,
            proficiency_level=proficiency_level,
            system_prompt=llm_service._get_system_prompt(
                user.native_language, language, proficiency_level, scenario
            ),
            is_active=True,
        )
        self.db.add(conversation)
        await self.db.commit()
        await self.db.refresh(conversation)

        # Add system message
        system_msg = Message(
            conversation_id=conversation.id,
            role=MessageRole.SYSTEM,
            content=conversation.system_prompt,
        )
        self.db.add(system_msg)
        await self.db.commit()

        return conversation

    async def get_conversation(self, conversation_id: int, user_id: int) -> Optional[Conversation]:
        """Get conversation by ID."""
        result = await self.db.execute(
            select(Conversation)
            .where(Conversation.id == conversation_id, Conversation.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_user_conversations(
        self,
        user_id: int,
        language: Optional[str] = None,
        limit: int = 20,
    ) -> List[Conversation]:
        """Get user's conversations."""
        query = select(Conversation).where(Conversation.user_id == user_id)
        if language:
            query = query.where(Conversation.language == language)
        query = query.order_by(Conversation.updated_at.desc()).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def send_message(
        self,
        conversation: Conversation,
        user: User,
        content: str,
    ) -> tuple[Message, Message, Optional[Dict[str, Any]]]:
        """Send user message and get AI response with analysis."""
        # Save user message
        user_msg = Message(
            conversation_id=conversation.id,
            role=MessageRole.USER,
            content=content,
        )
        self.db.add(user_msg)
        await self.db.commit()

        # Get conversation history (excluding system message)
        result = await self.db.execute(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.created_at)
        )
        messages = list(result.scalars().all())

        # Get AI response
        ai_response = await llm_service.chat(
            messages=messages,
            native_language=user.native_language,
            target_language=conversation.language,
            proficiency_level=conversation.proficiency_level or user.proficiency_level,
            scenario=conversation.scenario,
        )

        # Save AI response
        ai_msg = Message(
            conversation_id=conversation.id,
            role=MessageRole.ASSISTANT,
            content=ai_response,
        )
        self.db.add(ai_msg)
        await self.db.commit()

        # Analyze user message for errors
        analysis = await llm_service.analyze_errors(
            user_text=content,
            target_language=conversation.language,
            native_language=user.native_language,
        )

        # Update conversation timestamp
        conversation.updated_at = datetime.utcnow()
        await self.db.commit()

        # Record progress
        await self.progress_service.record_conversation_practice(
            user_id=user.id,
            conversation_id=conversation.id,
            messages_count=2,  # user + assistant
            analysis=analysis,
        )

        return user_msg, ai_msg, analysis

    async def end_conversation(self, conversation: Conversation) -> Conversation:
        """End a conversation session."""
        conversation.is_active = False
        conversation.ended_at = datetime.utcnow()
        await self.db.commit()
        await self.db.refresh(conversation)
        return conversation

    # ==================== Lessons ====================

    async def generate_lesson(
        self,
        user: User,
        topic: str,
        lesson_type: LessonType,
        language: Optional[str] = None,
        level: Optional[ProficiencyLevel] = None,
    ) -> Lesson:
        """Generate a new lesson using AI."""
        if language is None:
            language = user.target_language
        if level is None:
            level = ProficiencyLevel(user.proficiency_level.upper() if user.proficiency_level.upper() in [e.value for e in ProficiencyLevel] else "A1")

        # Generate lesson content via LLM
        lesson_data = await llm_service.generate_lesson(
            topic=topic,
            lesson_type=lesson_type.value,
            language=language,
            level=level.value,
            native_language=user.native_language,
        )

        lesson = Lesson(
            user_id=user.id,
            title=lesson_data.get("title", topic),
            description=lesson_data.get("description", ""),
            lesson_type=lesson_type,
            language=Language(language),
            level=level,
            content=lesson_data,
            is_published=True,
        )
        self.db.add(lesson)
        await self.db.commit()
        await self.db.refresh(lesson)

        # Add vocabulary from lesson
        vocab_list = lesson_data.get("vocabulary", [])
        for vocab_data in vocab_list:
            await self.spaced_repetition.add_vocabulary(
                user_id=user.id,
                word=vocab_data.get("word", ""),
                translation=vocab_data.get("translation", ""),
                language=language,
                native_language=user.native_language,
                example_sentence=vocab_data.get("example_sentence"),
                example_translation=vocab_data.get("example_translation"),
                ipa=vocab_data.get("ipa"),
                part_of_speech=vocab_data.get("part_of_speech"),
                source="lesson",
                source_id=lesson.id,
            )

        return lesson

    async def get_lesson(self, lesson_id: int, user_id: int) -> Optional[Lesson]:
        """Get lesson by ID."""
        result = await self.db.execute(
            select(Lesson)
            .where(Lesson.id == lesson_id, Lesson.user_id == user_id)
        )
        return result.scalar_one_or_none()

    async def get_user_lessons(
        self,
        user_id: int,
        language: Optional[str] = None,
        lesson_type: Optional[LessonType] = None,
        limit: int = 50,
    ) -> List[Lesson]:
        """Get user's lessons."""
        query = select(Lesson).where(Lesson.user_id == user_id, Lesson.is_published == True)
        if language:
            query = query.where(Lesson.language == language)
        if lesson_type:
            query = query.where(Lesson.lesson_type == lesson_type)
        query = query.order_by(Lesson.order, Lesson.created_at.desc()).limit(limit)
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def complete_lesson(
        self,
        user: User,
        lesson: Lesson,
        score: float,
        max_score: float = 1.0,
        data: Optional[Dict[str, Any]] = None,
    ) -> Progress:
        """Mark lesson as completed and record progress."""
        progress = await self.progress_service.record_lesson_completion(
            user_id=user.id,
            lesson_id=lesson.id,
            score=score,
            max_score=max_score,
            data=data,
        )
        return progress

    # ==================== Vocabulary ====================

    async def add_vocabulary(
        self,
        user: User,
        word: str,
        translation: str,
        language: Optional[str] = None,
        **kwargs,
    ) -> Vocabulary:
        """Add vocabulary item."""
        if language is None:
            language = user.target_language
        return await self.spaced_repetition.add_vocabulary(
            user_id=user.id,
            word=word,
            translation=translation,
            language=language,
            native_language=user.native_language,
            **kwargs,
        )

    async def review_vocabulary(
        self,
        user: User,
        vocabulary_id: int,
        quality: int,
    ) -> Vocabulary:
        """Review vocabulary with SM-2."""
        # Verify ownership
        result = await self.db.execute(
            select(Vocabulary)
            .where(Vocabulary.id == vocabulary_id, Vocabulary.user_id == user.id)
        )
        vocabulary = result.scalar_one_or_none()
        if not vocabulary:
            raise ValueError("Vocabulary not found")

        updated_vocab = await self.spaced_repetition.review_vocabulary(vocabulary, quality)

        # Record progress
        await self.progress_service.record_vocabulary_review(
            user_id=user.id,
            vocabulary_id=vocabulary_id,
            quality=quality,
        )

        return updated_vocab

    async def get_due_vocabulary(
        self,
        user: User,
        language: Optional[str] = None,
        limit: int = 20,
    ) -> List[Vocabulary]:
        """Get vocabulary due for review."""
        if language is None:
            language = user.target_language
        return await self.spaced_repetition.get_due_vocabulary(user.id, language, limit)

    async def get_new_vocabulary(
        self,
        user: User,
        language: Optional[str] = None,
        limit: int = 10,
    ) -> List[Vocabulary]:
        """Get new vocabulary to learn."""
        if language is None:
            language = user.target_language
        return await self.spaced_repetition.get_new_vocabulary(user.id, language, limit)

    async def get_vocabulary_stats(self, user: User, language: Optional[str] = None) -> dict:
        """Get vocabulary statistics."""
        if language is None:
            language = user.target_language
        return await self.spaced_repetition.get_review_stats(user.id, language)

    async def generate_vocabulary_for_topic(
        self,
        user: User,
        topic: str,
        language: Optional[str] = None,
        count: int = 10,
        level: Optional[str] = None,
    ) -> List[Vocabulary]:
        """Generate and add vocabulary for a topic."""
        if language is None:
            language = user.target_language
        if level is None:
            level = user.proficiency_level.upper()

        vocab_data = await llm_service.generate_vocabulary(
            topic=topic,
            language=language,
            native_language=user.native_language,
            count=count,
            level=level,
        )

        added = []
        for item in vocab_data:
            vocab = await self.spaced_repetition.add_vocabulary(
                user_id=user.id,
                word=item.get("word", ""),
                translation=item.get("translation", ""),
                language=language,
                native_language=user.native_language,
                example_sentence=item.get("example_sentence"),
                example_translation=item.get("example_translation"),
                ipa=item.get("ipa"),
                part_of_speech=item.get("part_of_speech"),
                tags=[topic],
                source="generated",
            )
            added.append(vocab)

        return added

    # ==================== Progress ====================

    async def get_user_progress(self, user: User) -> Dict[str, Any]:
        """Get comprehensive user progress."""
        return await self.progress_service.get_user_stats(user.id)
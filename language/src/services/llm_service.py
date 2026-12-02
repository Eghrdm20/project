"""LLM service for Anthropic/Claude integration."""
from typing import Optional, List, Dict, Any, AsyncGenerator
import json
from anthropic import AsyncAnthropic
from src.config import settings
from src.models.conversation import Message, MessageRole


class LLMService:
    """Service for interacting with Anthropic's Claude API."""

    def __init__(self):
        self.client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        self.model = settings.anthropic_model

    # System prompts for different scenarios
    SYSTEM_PROMPTS = {
        "default": """You are an expert language tutor helping students learn {target_language} (from {native_language}).

Your role:
- Engage in natural conversation at the student's level ({proficiency_level})
- Gently correct mistakes without breaking flow
- Provide translations and explanations when helpful
- Encourage and motivate the student
- Introduce new vocabulary naturally
- Keep responses concise and level-appropriate

When the student makes errors:
1. Acknowledge what they said
2. Provide a corrected version naturally
3. Briefly explain if it's a pattern

Always respond in {target_language} unless the student asks for explanation in {native_language}.""",

        "grammar": """You are a grammar tutor for {target_language}.
Explain the grammar concept clearly with examples.
Provide practice exercises.
Correct the student's grammar mistakes with explanations.""",

        "vocabulary": """You are a vocabulary tutor for {target_language}.
Introduce new words with context, examples, and pronunciation (IPA).
Use spaced repetition principles - review previous words.
Create memorable associations.""",

        "pronunciation": """You are a pronunciation coach for {target_language}.
Provide IPA transcriptions.
Explain mouth/tongue positions.
Give practice words and minimal pairs.
Identify common pronunciation errors for {native_language} speakers.""",

        "scenario_restaurant": """Roleplay a restaurant scenario in {target_language}.
You are the waiter/server. The student is the customer.
Guide them through ordering, asking questions, handling problems.
Level: {proficiency_level}""",

        "scenario_travel": """Roleplay a travel scenario in {target_language}.
You are a local (hotel staff, taxi driver, shopkeeper, etc.).
Help the student navigate travel situations.
Level: {proficiency_level}""",

        "scenario_casual": """Have a casual, friendly conversation in {target_language}.
Talk about daily life, hobbies, interests, culture.
Level: {proficiency_level}""",
    }

    SCENARIOS = {
        "restaurant": "scenario_restaurant",
        "travel": "scenario_travel",
        "casual": "scenario_casual",
    }

    def _get_system_prompt(
        self,
        native_language: str,
        target_language: str,
        proficiency_level: str,
        scenario: Optional[str] = None,
    ) -> str:
        """Get appropriate system prompt."""
        if scenario and scenario in self.SCENARIOS:
            template = self.SYSTEM_PROMPTS[self.SCENARIOS[scenario]]
        else:
            template = self.SYSTEM_PROMPTS["default"]

        lang_names = {
            "en": "English",
            "es": "Spanish",
            "fr": "French",
            "de": "German",
            "it": "Italian",
            "pt": "Portuguese",
        }

        return template.format(
            native_language=lang_names.get(native_language, native_language),
            target_language=lang_names.get(target_language, target_language),
            proficiency_level=proficiency_level,
        )

    def _format_messages(self, messages: List[Message]) -> List[Dict[str, str]]:
        """Convert database messages to Anthropic format."""
        formatted = []
        for msg in messages:
            role = "user" if msg.role == MessageRole.USER else "assistant"
            formatted.append({"role": role, "content": msg.content})
        return formatted

    async def chat(
        self,
        messages: List[Message],
        native_language: str = "en",
        target_language: str = "es",
        proficiency_level: str = "beginner",
        scenario: Optional[str] = None,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> str:
        """Send chat messages and get response."""
        if system_prompt is None:
            system_prompt = self._get_system_prompt(
                native_language, target_language, proficiency_level, scenario
            )

        formatted_messages = self._format_messages(messages)

        response = await self.client.messages.create(
            model=self.model,
            system=system_prompt,
            messages=formatted_messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        return response.content[0].text

    async def chat_stream(
        self,
        messages: List[Message],
        native_language: str = "en",
        target_language: str = "es",
        proficiency_level: str = "beginner",
        scenario: Optional[str] = None,
        system_prompt: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 1000,
    ) -> AsyncGenerator[str, None]:
        """Stream chat response."""
        if system_prompt is None:
            system_prompt = self._get_system_prompt(
                native_language, target_language, proficiency_level, scenario
            )

        formatted_messages = self._format_messages(messages)

        stream = await self.client.messages.create(
            model=self.model,
            system=system_prompt,
            messages=formatted_messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=True,
        )

        async for chunk in stream:
            if chunk.type == "content_block_delta":
                yield chunk.delta.text

    async def generate_lesson(
        self,
        topic: str,
        lesson_type: str,
        language: str,
        level: str,
        native_language: str = "en",
    ) -> Dict[str, Any]:
        """Generate a structured lesson."""
        prompt = f"""Create a {lesson_type} lesson for {language} learners at {level} level.
Topic: {topic}
Native language: {native_language}

Return a JSON object with this structure:
{{
    "title": "Lesson title",
    "description": "Brief description",
    "objectives": ["objective1", "objective2"],
    "content": {{
        "explanation": "Main explanation",
        "examples": ["example1", "example2"],
        "key_points": ["point1", "point2"]
    }},
    "exercises": [
        {{
            "type": "multiple_choice|fill_blank|translation|conjugation",
            "question": "Question text",
            "options": ["opt1", "opt2", "opt3", "opt4"],
            "correct_answer": "answer",
            "explanation": "Why this is correct"
        }}
    ],
    "vocabulary": [
        {{"word": "word", "translation": "translation", "ipa": "ipa", "example": "sentence"}}
    ]
}}"""

        response = await self.client.messages.create(
            model=self.model,
            system="You are an expert language curriculum designer. Create structured, pedagogically sound lessons.",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=3000,
        )

        try:
            return json.loads(response.content[0].text)
        except json.JSONDecodeError:
            # Fallback if JSON parsing fails
            return {
                "title": topic,
                "description": f"Learn about {topic}",
                "objectives": [],
                "content": {"explanation": response.content[0].text},
                "exercises": [],
                "vocabulary": [],
            }

    async def analyze_errors(
        self,
        user_text: str,
        target_language: str,
        native_language: str = "en",
    ) -> Dict[str, Any]:
        """Analyze user text for errors and provide corrections."""
        prompt = f"""Analyze this {target_language} text for grammar, vocabulary, and style errors.
User's native language: {native_language}

Text: "{user_text}"

Return JSON:
{{
    "corrected_text": "corrected version",
    "errors": [
        {{
            "type": "grammar|vocabulary|spelling|style",
            "original": "original phrase",
            "correction": "corrected phrase",
            "explanation": "explanation in {native_language}"
        }}
    ],
    "suggestions": ["suggestion1", "suggestion2"],
    "cefr_level": "estimated CEFR level of the text"
}}"""

        response = await self.client.messages.create(
            model=self.model,
            system="You are an expert language analyzer. Provide accurate corrections and explanations.",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            max_tokens=1500,
        )

        try:
            return json.loads(response.content[0].text)
        except json.JSONDecodeError:
            return {
                "corrected_text": user_text,
                "errors": [],
                "suggestions": [],
                "cefr_level": "unknown",
            }

    async def generate_vocabulary(
        self,
        topic: str,
        language: str,
        native_language: str = "en",
        count: int = 10,
        level: str = "A1",
    ) -> List[Dict[str, Any]]:
        """Generate vocabulary list for a topic."""
        prompt = f"""Generate {count} {language} vocabulary words for the topic "{topic}" at {level} level.
Native language: {native_language}

Return JSON array:
[
    {{
        "word": "target word",
        "translation": "native language translation",
        "ipa": "IPA pronunciation",
        "part_of_speech": "noun/verb/adjective/etc",
        "example_sentence": "example in target language",
        "example_translation": "example translation",
        "difficulty": "A1|A2|B1|B2|C1|C2"
    }}
]"""

        response = await self.client.messages.create(
            model=self.model,
            system="You are a vocabulary curriculum designer. Create useful, level-appropriate vocabulary with accurate IPA.",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.5,
            max_tokens=2000,
        )

        try:
            return json.loads(response.content[0].text)
        except json.JSONDecodeError:
            return []


llm_service = LLMService()
"""Streamlit frontend for AI Language Teacher."""
import streamlit as st
import requests
import json
from datetime import datetime
from typing import Optional, Dict, Any, List
import os

# Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000/api/v1")

# Page config
st.set_page_config(
    page_title="AI Language Teacher",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: 700;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }
    .stButton>button {
        width: 100%;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 1rem;
        margin-bottom: 1rem;
    }
    .user-message {
        background-color: #e3f2fd;
        margin-left: 20%;
    }
    .assistant-message {
        background-color: #f3e5f5;
        margin-right: 20%;
    }
    .vocab-card {
        border: 1px solid #e0e0e0;
        border-radius: 0.5rem;
        padding: 1rem;
        margin-bottom: 0.5rem;
    }
    .stat-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1.5rem;
        border-radius: 1rem;
        text-align: center;
    }
    .progress-bar {
        height: 8px;
        background: #e0e0e0;
        border-radius: 4px;
        overflow: hidden;
    }
    .progress-fill {
        height: 100%;
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        transition: width 0.3s ease;
    }
</style>
""", unsafe_allow_html=True)


# ==================== API Client ====================

class APIClient:
    """API client for backend communication."""

    def __init__(self, base_url: str = API_BASE_URL):
        self.base_url = base_url
        self.token: Optional[str] = None

    def set_token(self, token: str):
        self.token = token

    def _headers(self) -> Dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def request(self, method: str, endpoint: str, **kwargs) -> Any:
        """Make HTTP request."""
        url = f"{self.base_url}{endpoint}"
        headers = self._headers()
        kwargs["headers"] = {**headers, **kwargs.get("headers", {})}

        response = requests.request(method, url, **kwargs)

        if response.status_code == 401:
            st.session_state.auth_token = None
            st.session_state.user = None
            st.rerun()

        response.raise_for_status()
        return response.json() if response.content else None

    # Auth
    def register(self, data: dict) -> dict:
        return self.request("POST", "/auth/register", json=data)

    def login(self, email: str, password: str) -> dict:
        return self.request("POST", "/auth/login", data={"username": email, "password": password})

    def get_me(self) -> dict:
        return self.request("GET", "/auth/me")

    def update_me(self, data: dict) -> dict:
        return self.request("PATCH", "/auth/me", json=data)

    # Lessons
    def generate_lesson(self, topic: str, lesson_type: str, language: str = None, level: str = None) -> dict:
        params = {"topic": topic, "lesson_type": lesson_type}
        if language:
            params["language"] = language
        if level:
            params["level"] = level
        return self.request("POST", "/lessons/generate", params=params)

    def list_lessons(self, language: str = None, lesson_type: str = None, page: int = 1, page_size: int = 20) -> dict:
        params = {"page": page, "page_size": page_size}
        if language:
            params["language"] = language
        if lesson_type:
            params["lesson_type"] = lesson_type
        return self.request("GET", "/lessons", params=params)

    def get_lesson(self, lesson_id: int) -> dict:
        return self.request("GET", f"/lessons/{lesson_id}")

    def complete_lesson(self, lesson_id: int, score: float, max_score: float = 1.0) -> dict:
        return self.request("POST", f"/lessons/{lesson_id}/complete", params={"score": score, "max_score": max_score})

    # Vocabulary
    def create_vocabulary(self, data: dict) -> dict:
        return self.request("POST", "/vocabulary", json=data)

    def generate_vocabulary(self, topic: str, language: str = None, count: int = 10, level: str = None) -> list:
        params = {"topic": topic, "count": count}
        if language:
            params["language"] = language
        if level:
            params["level"] = level
        return self.request("POST", "/vocabulary/generate", params=params)

    def list_vocabulary(self, language: str = None, status: str = None, due_only: bool = False, limit: int = 50) -> list:
        params = {"limit": limit}
        if language:
            params["language"] = language
        if status:
            params["status"] = status
        if due_only:
            params["due_only"] = "true"
        return self.request("GET", "/vocabulary", params=params)

    def get_vocab_stats(self, language: str = None) -> dict:
        params = {}
        if language:
            params["language"] = language
        return self.request("GET", "/vocabulary/stats", params=params)

    def review_vocabulary(self, vocab_id: int, quality: int) -> dict:
        return self.request("POST", f"/vocabulary/{vocab_id}/review", json={"quality": quality})

    def suspend_vocabulary(self, vocab_id: int) -> dict:
        return self.request("POST", f"/vocabulary/{vocab_id}/suspend")

    def reset_vocabulary(self, vocab_id: int) -> dict:
        return self.request("POST", f"/vocabulary/{vocab_id}/reset")

    # Conversations
    def create_conversation(self, language: str, scenario: str = None, proficiency_level: str = None) -> dict:
        data = {"language": language}
        if scenario:
            data["scenario"] = scenario
        if proficiency_level:
            data["proficiency_level"] = proficiency_level
        return self.request("POST", "/conversations", json=data)

    def list_conversations(self, language: str = None, limit: int = 20) -> list:
        params = {"limit": limit}
        if language:
            params["language"] = language
        return self.request("GET", "/conversations", params=params)

    def get_conversation(self, conversation_id: int) -> dict:
        return self.request("GET", f"/conversations/{conversation_id}")

    def get_messages(self, conversation_id: int) -> list:
        return self.request("GET", f"/conversations/{conversation_id}/messages")

    def chat(self, message: str, conversation_id: int = None, language: str = None, scenario: str = None, proficiency_level: str = None) -> dict:
        data = {"message": message}
        if conversation_id:
            data["conversation_id"] = conversation_id
        if language:
            data["language"] = language
        if scenario:
            data["scenario"] = scenario
        if proficiency_level:
            data["proficiency_level"] = proficiency_level
        return self.request("POST", "/conversations/chat", json=data)

    def end_conversation(self, conversation_id: int) -> dict:
        return self.request("POST", f"/conversations/{conversation_id}/end")

    # Progress
    def get_stats(self) -> dict:
        return self.request("GET", "/progress/stats")

    def get_history(self, progress_type: str = None, limit: int = 50) -> list:
        params = {"limit": limit}
        if progress_type:
            params["progress_type"] = progress_type
        return self.request("GET", "/progress/history", params=params)

    def get_daily_progress(self, days: int = 30) -> list:
        return self.request("GET", "/progress/daily", params={"days": days})

    def get_weekly_summary(self) -> dict:
        return self.request("GET", "/progress/weekly")

    def record_streak(self) -> dict:
        return self.request("POST", "/progress/streak")


# Initialize API client
if "api_client" not in st.session_state:
    st.session_state.api_client = APIClient()

if "auth_token" not in st.session_state:
    st.session_state.auth_token = None

if "user" not in st.session_state:
    st.session_state.user = None

api = st.session_state.api_client
if st.session_state.auth_token:
    api.set_token(st.session_state.auth_token)


# ==================== Auth Pages ====================

def show_login_page():
    """Show login/register page."""
    st.markdown('<h1 class="main-header">🌍 AI Language Teacher</h1>', unsafe_allow_html=True)
    st.markdown("### Learn English & Spanish with AI-powered tutoring")

    tab1, tab2 = st.tabs(["Login", "Register"])

    with tab1:
        with st.form("login_form"):
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", use_container_width=True)

            if submitted:
                try:
                    result = api.login(email, password)
                    st.session_state.auth_token = result["access_token"]
                    api.set_token(result["access_token"])
                    user = api.get_me()
                    st.session_state.user = user
                    st.success("Welcome back!")
                    st.rerun()
                except Exception as e:
                    st.error(f"Login failed: {str(e)}")

    with tab2:
        with st.form("register_form"):
            full_name = st.text_input("Full Name (optional)")
            email = st.text_input("Email")
            password = st.text_input("Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")

            col1, col2 = st.columns(2)
            with col1:
                native_language = st.selectbox("Native Language", ["en", "es", "fr", "de", "it", "pt"], format_func=lambda x: {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese"}[x])
            with col2:
                target_language = st.selectbox("Target Language", ["es", "en", "fr", "de", "it", "pt"], format_func=lambda x: {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese"}[x])

            proficiency = st.selectbox("Proficiency Level", ["beginner", "intermediate", "advanced"])

            submitted = st.form_submit_button("Create Account", use_container_width=True)

            if submitted:
                if password != confirm_password:
                    st.error("Passwords don't match")
                elif len(password) < 8:
                    st.error("Password must be at least 8 characters")
                else:
                    try:
                        result = api.register({
                            "email": email,
                            "password": password,
                            "full_name": full_name,
                            "native_language": native_language,
                            "target_language": target_language,
                            "proficiency_level": proficiency,
                        })
                        st.success("Account created! Please login.")
                    except Exception as e:
                        st.error(f"Registration failed: {str(e)}")


# ==================== Main App ====================

def show_sidebar():
    """Show sidebar navigation."""
    user = st.session_state.user
    with st.sidebar:
        st.markdown(f"### 👋 {user.get('full_name', user['email'])}")
        st.caption(f"Learning: {user['target_language'].upper()} | Level: {user['proficiency_level'].capitalize()}")

        st.divider()

        # Navigation
        pages = {
            "🏠 Dashboard": "dashboard",
            "💬 Chat Practice": "chat",
            "📚 Lessons": "lessons",
            "📖 Vocabulary": "vocabulary",
            "📊 Progress": "progress",
            "⚙️ Settings": "settings",
        }

        for label, key in pages.items():
            if st.button(label, use_container_width=True, key=f"nav_{key}"):
                st.session_state.page = key
                st.rerun()

        st.divider()

        # Quick stats
        if st.button("🔄 Refresh Stats", use_container_width=True):
            try:
                stats = api.get_stats()
                st.session_state.stats = stats
                st.success("Stats updated!")
            except Exception as e:
                st.error(f"Failed to refresh: {e}")

        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.auth_token = None
            st.session_state.user = None
            st.session_state.page = "dashboard"
            st.rerun()


def show_dashboard():
    """Show dashboard page."""
    st.markdown('<h1 class="main-header">📊 Dashboard</h1>', unsafe_allow_html=True)

    # Load stats
    if "stats" not in st.session_state:
        try:
            st.session_state.stats = api.get_stats()
        except Exception:
            st.session_state.stats = {}

    stats = st.session_state.stats

    # Stat cards
    col1, col2, col3, col4 = st.columns(4)

    with col1:
        st.markdown(f"""
        <div class="stat-card">
            <h3>{stats.get('total_lessons_completed', 0)}</h3>
            <p>Lessons Completed</p>
        </div>
        """, unsafe_allow_html=True)

    with col2:
        st.markdown(f"""
        <div class="stat-card">
            <h3>{stats.get('vocabulary_mastered', 0)}</h3>
            <p>Words Mastered</p>
        </div>
        """, unsafe_allow_html=True)

    with col3:
        st.markdown(f"""
        <div class="stat-card">
            <h3>{stats.get('current_streak', 0)}🔥</h3>
            <p>Day Streak</p>
        </div>
        """, unsafe_allow_html=True)

    with col4:
        level_prog = stats.get('level_progress', {})
        st.markdown(f"""
        <div class="stat-card">
            <h3>Level {level_prog.get('current_level', 1)}</h3>
            <p>{level_prog.get('progress_percentage', 0):.0f}% to next level</p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()

    # Quick actions
    st.subheader("Quick Actions")
    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("💬 Start Chatting", use_container_width=True):
            st.session_state.page = "chat"
            st.rerun()

    with col2:
        if st.button("📚 New Lesson", use_container_width=True):
            st.session_state.page = "lessons"
            st.rerun()

    with col3:
        if st.button("📖 Review Vocab", use_container_width=True):
            st.session_state.page = "vocabulary"
            st.rerun()

    # Weekly progress chart
    st.subheader("Weekly Activity")
    try:
        weekly = api.get_weekly_summary()
        if weekly:
            # Simple bar chart using streamlit
            chart_data = {k: v['count'] for k, v in weekly.items()}
            st.bar_chart(chart_data)
        else:
            st.info("No activity this week yet. Start learning!")
    except Exception:
        st.info("Complete some activities to see your weekly progress.")


def show_chat_page():
    """Show chat practice page."""
    st.markdown('<h1 class="main-header">💬 Chat Practice</h1>', unsafe_allow_html=True)

    user = st.session_state.user
    target_lang = user['target_language']

    # Language names
    lang_names = {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese"}

    # Scenario selection
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        scenario = st.selectbox(
            "Scenario",
            ["casual", "restaurant", "travel", "business", "shopping", "doctor"],
            format_func=lambda x: x.capitalize(),
        )
    with col2:
        proficiency = st.selectbox(
            "Difficulty",
            ["beginner", "intermediate", "advanced"],
            index=["beginner", "intermediate", "advanced"].index(user['proficiency_level']),
        )
    with col3:
        if st.button("New Chat", use_container_width=True):
            st.session_state.current_conversation = None
            st.session_state.chat_messages = []
            st.rerun()

    # Initialize chat state
    if "chat_messages" not in st.session_state:
        st.session_state.chat_messages = []
    if "current_conversation" not in st.session_state:
        st.session_state.current_conversation = None

    # Chat interface
    chat_container = st.container()

    with chat_container:
        for msg in st.session_state.chat_messages:
            if msg["role"] == "user":
                st.markdown(f"""
                <div class="chat-message user-message">
                    <strong>You:</strong> {msg["content"]}
                </div>
                """, unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="chat-message assistant-message">
                    <strong>🤖 Tutor:</strong> {msg["content"]}
                </div>
                """, unsafe_allow_html=True)

                # Show corrections if available
                if msg.get("corrections"):
                    with st.expander("📝 Corrections & Feedback"):
                        for corr in msg["corrections"]:
                            st.markdown(f"**{corr['type'].capitalize()}**: {corr['original']} → {corr['correction']}")
                            st.caption(corr['explanation'])

    # Input
    with st.form("chat_form", clear_on_submit=True):
        user_input = st.text_input(
            f"Type your message in {lang_names.get(target_lang, target_lang)}...",
            placeholder=f"Hola, ¿cómo estás?" if target_lang == "es" else "Hello, how are you?",
            label_visibility="collapsed",
        )
        submitted = st.form_submit_button("Send", use_container_width=True)

        if submitted and user_input:
            # Add user message
            st.session_state.chat_messages.append({"role": "user", "content": user_input})

            # Get AI response
            with st.spinner("Thinking..."):
                try:
                    conv_id = st.session_state.current_conversation["id"] if st.session_state.current_conversation else None
                    response = api.chat(
                        message=user_input,
                        conversation_id=conv_id,
                        language=target_lang,
                        scenario=scenario,
                        proficiency_level=proficiency,
                    )

                    # Update conversation
                    st.session_state.current_conversation = response["conversation"]

                    # Add AI message with corrections
                    ai_msg = {
                        "role": "assistant",
                        "content": response["message"]["content"],
                        "corrections": response.get("corrections"),
                    }
                    st.session_state.chat_messages.append(ai_msg)

                    st.rerun()
                except Exception as e:
                    st.error(f"Error: {str(e)}")


def show_lessons_page():
    """Show lessons page."""
    st.markdown('<h1 class="main-header">📚 Lessons</h1>', unsafe_allow_html=True)

    user = st.session_state.user
    target_lang = user['target_language']
    lang_names = {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese"}

    tab1, tab2 = st.tabs(["Generate Lesson", "My Lessons"])

    with tab1:
        st.subheader("Create a Custom Lesson")
        col1, col2 = st.columns(2)

        with col1:
            topic = st.text_input("Topic", placeholder="e.g., Present tense verbs, Restaurant vocabulary, Past tense")
            lesson_type = st.selectbox(
                "Lesson Type",
                ["grammar", "vocabulary", "conversation", "pronunciation", "reading", "listening", "quiz"],
            )

        with col2:
            level = st.selectbox("Level", ["A1", "A2", "B1", "B2", "C1", "C2"], index=0)

        if st.button("Generate Lesson", use_container_width=True, type="primary"):
            if topic:
                with st.spinner("Generating lesson with AI..."):
                    try:
                        lesson = api.generate_lesson(topic, lesson_type, target_lang, level)
                        st.session_state.current_lesson = lesson
                        st.success("Lesson generated!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to generate: {str(e)}")
            else:
                st.warning("Please enter a topic")

        # Display generated lesson
        if "current_lesson" in st.session_state:
            lesson = st.session_state.current_lesson
            st.divider()
            st.subheader(lesson["title"])
            st.caption(f"Type: {lesson['lesson_type']} | Level: {lesson['level']} | Language: {lang_names.get(lesson['language'], lesson['language'])}")

            if lesson.get("description"):
                st.write(lesson["description"])

            content = lesson.get("content", {})
            if content.get("explanation"):
                st.markdown("### Explanation")
                st.write(content["explanation"])

            if content.get("examples"):
                st.markdown("### Examples")
                for ex in content["examples"]:
                    st.markdown(f"- {ex}")

            if content.get("key_points"):
                st.markdown("### Key Points")
                for pt in content["key_points"]:
                    st.markdown(f"- {pt}")

            if lesson.get("content", {}).get("exercises"):
                st.markdown("### Exercises")
                for i, ex in enumerate(lesson["content"]["exercises"]):
                    with st.expander(f"Exercise {i+1}: {ex['type'].replace('_', ' ').title()}"):
                        st.write(ex["question"])
                        if ex.get("options"):
                            answer = st.radio("Select answer:", ex["options"], key=f"ex_{i}")
                            if st.button("Check", key=f"check_{i}"):
                                if answer == ex["correct_answer"]:
                                    st.success("Correct! " + ex.get("explanation", ""))
                                else:
                                    st.error(f"Incorrect. Correct: {ex['correct_answer']}. {ex.get('explanation', '')}")

            if lesson.get("content", {}).get("vocabulary"):
                st.markdown("### Vocabulary")
                for vocab in lesson["content"]["vocabulary"]:
                    st.markdown(f"**{vocab['word']}** - {vocab['translation']} `{vocab.get('ipa', '')}`")
                    if vocab.get("example"):
                        st.caption(f"Ex: {vocab['example']}")

    with tab2:
        st.subheader("Your Lessons")
        try:
            lessons_data = api.list_lessons(language=target_lang)
            lessons = lessons_data.get("lessons", [])

            if not lessons:
                st.info("No lessons yet. Generate your first lesson!")
            else:
                for lesson in lessons:
                    with st.expander(f"{lesson['title']} ({lesson['lesson_type']} - {lesson['level']})"):
                        st.caption(f"Created: {lesson['created_at'][:10]}")
                        if lesson.get("description"):
                            st.write(lesson["description"])
                        col1, col2 = st.columns(2)
                        with col1:
                            if st.button("View", key=f"view_{lesson['id']}"):
                                st.session_state.current_lesson = lesson
                                st.rerun()
                        with col2:
                            if st.button("Complete", key=f"complete_{lesson['id']}"):
                                api.complete_lesson(lesson['id'], 1.0)
                                st.success("Lesson marked complete!")
                                st.rerun()
        except Exception as e:
            st.error(f"Failed to load lessons: {str(e)}")


def show_vocabulary_page():
    """Show vocabulary page."""
    st.markdown('<h1 class="main-header">📖 Vocabulary</h1>', unsafe_allow_html=True)

    user = st.session_state.user
    target_lang = user['target_language']
    lang_names = {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese"}

    tab1, tab2, tab3 = st.tabs(["Review Due", "Learn New", "Generate & Manage"])

    # Load stats
    try:
        stats = api.get_vocab_stats(target_lang)
    except Exception:
        stats = {}

    # Quick stats
    col1, col2, col3, col4, col5 = st.columns(5)
    with col1:
        st.metric("Due", stats.get("due", 0))
    with col2:
        st.metric("New", stats.get("new", 0))
    with col3:
        st.metric("Learning", stats.get("learning", 0))
    with col4:
        st.metric("Review", stats.get("review", 0))
    with col5:
        st.metric("Mastered", stats.get("mastered", 0))

    st.divider()

    with tab1:
        st.subheader("Words Due for Review")
        try:
            due_words = api.list_vocabulary(language=target_lang, due_only=True, limit=20)
            if not due_words:
                st.success("All caught up! No words due for review.")
            else:
                for vocab in due_words:
                    with st.container():
                        col1, col2, col3 = st.columns([3, 2, 3])
                        with col1:
                            st.markdown(f"**{vocab['word']}**")
                            st.caption(f"IPA: {vocab.get('ipa', 'N/A')} | {vocab.get('part_of_speech', '')}")
                        with col2:
                            st.markdown(f"**{vocab['translation']}**")
                            if vocab.get('example_sentence'):
                                st.caption(f"Ex: {vocab['example_sentence']}")
                        with col3:
                            st.caption(f"Status: {vocab['status']} | Interval: {vocab['interval']}d | EF: {vocab['ease_factor']:.1f}")
                            # SM-2 quality buttons
                            q_cols = st.columns(6)
                            for i, qc in enumerate(q_cols):
                                with qc:
                                    if st.button(str(i), key=f"q_{vocab['id']}_{i}", help=f"Quality {i}"):
                                        with st.spinner("Saving..."):
                                            result = api.review_vocabulary(vocab['id'], i)
                                            st.success(f"Next review in {result['interval']} days")
                                            st.rerun()
        except Exception as e:
            st.error(f"Failed to load: {str(e)}")

    with tab2:
        st.subheader("New Words to Learn")
        try:
            new_words = api.list_vocabulary(language=target_lang, status="new", limit=10)
            if not new_words:
                st.info("No new words. Generate some!")
            else:
                for vocab in new_words:
                    with st.container():
                        col1, col2, col3 = st.columns([3, 2, 2])
                        with col1:
                            st.markdown(f"**{vocab['word']}**")
                            st.caption(f"IPA: {vocab.get('ipa', 'N/A')}")
                        with col2:
                            st.markdown(f"**{vocab['translation']}**")
                        with col3:
                            if st.button("Start Learning", key=f"learn_{vocab['id']}"):
                                result = api.review_vocabulary(vocab['id'], 5)  # Perfect start
                                st.success("Added to learning!")
                                st.rerun()
        except Exception as e:
            st.error(f"Failed to load: {str(e)}")

    with tab3:
        st.subheader("Generate Vocabulary")
        col1, col2 = st.columns(2)
        with col1:
            topic = st.text_input("Topic", placeholder="e.g., food, travel, business, family")
            count = st.slider("Number of words", 5, 30, 10)
        with col2:
            level = st.selectbox("Level", ["A1", "A2", "B1", "B2", "C1", "C2"])

        if st.button("Generate Words", use_container_width=True):
            if topic:
                with st.spinner("Generating vocabulary..."):
                    try:
                        words = api.generate_vocabulary(topic, target_lang, count, level)
                        st.success(f"Generated {len(words)} words!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed: {str(e)}")
            else:
                st.warning("Enter a topic")

        st.divider()
        st.subheader("Add Custom Word")
        with st.form("add_vocab_form"):
            col1, col2 = st.columns(2)
            with col1:
                word = st.text_input("Word")
                translation = st.text_input("Translation")
                ipa = st.text_input("IPA (optional)")
            with col2:
                example = st.text_input("Example Sentence (optional)")
                ex_trans = st.text_input("Example Translation (optional)")
                pos = st.text_input("Part of Speech (optional)")

            if st.form_submit_button("Add Word", use_container_width=True):
                if word and translation:
                    try:
                        api.create_vocabulary({
                            "word": word,
                            "translation": translation,
                            "language": target_lang,
                            "native_language": user['native_language'],
                            "ipa": ipa,
                            "example_sentence": example,
                            "example_translation": ex_trans,
                            "part_of_speech": pos,
                        })
                        st.success("Word added!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed: {str(e)}")
                else:
                    st.warning("Word and translation required")


def show_progress_page():
    """Show progress page."""
    st.markdown('<h1 class="main-header">📊 Progress</h1>', unsafe_allow_html=True)

    # Load stats
    try:
        stats = api.get_stats()
        st.session_state.stats = stats
    except Exception:
        stats = {}

    # Level progress
    level_prog = stats.get('level_progress', {})
    st.subheader(f"Level {level_prog.get('current_level', 1)} Progress")
    progress_pct = level_prog.get('progress_percentage', 0)
    st.markdown(f"""
    <div class="progress-bar">
        <div class="progress-fill" style="width: {progress_pct}%"></div>
    </div>
    <p>{progress_pct:.0f}% to Level {level_prog.get('current_level', 1) + 1} ({level_prog.get('current_xp', 0)}/{level_prog.get('xp_for_next_level', 1000)} XP)</p>
    """, unsafe_allow_html=True)

    st.divider()

    # Detailed stats
    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Learning Stats")
        metrics = [
            ("Lessons Completed", stats.get('total_lessons_completed', 0)),
            ("Avg Quiz Score", f"{stats.get('average_quiz_score', 0)}%"),
            ("Conversation Minutes", stats.get('total_conversation_minutes', 0)),
            ("Vocabulary Reviewed", stats.get('vocabulary_reviewed', 0)),
            ("Words Mastered", stats.get('vocabulary_mastered', 0)),
        ]
        for label, value in metrics:
            st.metric(label, value)

    with col2:
        st.subheader("Streaks")
        st.metric("Current Streak", f"{stats.get('current_streak', 0)} days 🔥")
        st.metric("Longest Streak", f"{stats.get('longest_streak', 0)} days 🏆")
        st.metric("Total XP", stats.get('total_xp', 0))

        if st.button("Record Today's Streak", use_container_width=True):
            try:
                api.record_streak()
                st.success("Streak recorded!")
                st.rerun()
            except Exception as e:
                st.error(f"Failed: {str(e)}")

    st.divider()

    # Daily activity chart
    st.subheader("Daily Activity (Last 30 Days)")
    try:
        daily = api.get_daily_progress(30)
        if daily:
            chart_data = {item['date']: item['count'] for item in daily}
            st.line_chart(chart_data)
        else:
            st.info("No activity data yet.")
    except Exception:
        st.info("Complete some activities to see your progress chart.")

    # Recent activity
    st.subheader("Recent Activity")
    try:
        history = api.get_history(limit=20)
        if history:
            for item in history:
                ptype = item['progress_type'].replace('_', ' ').title()
                score = f"{item['percentage']:.0f}%" if item.get('percentage') else ""
                st.caption(f"{item['created_at'][:16]} - {ptype} {score}")
        else:
            st.info("No activity history yet.")
    except Exception:
        st.info("Unable to load history.")


def show_settings_page():
    """Show settings page."""
    st.markdown('<h1 class="main-header">⚙️ Settings</h1>', unsafe_allow_html=True)

    user = st.session_state.user

    tab1, tab2, tab3 = st.tabs(["Profile", "Learning Preferences", "Account"])

    with tab1:
        st.subheader("Profile")
        with st.form("profile_form"):
            full_name = st.text_input("Full Name", value=user.get('full_name', ''))
            email = st.text_input("Email", value=user['email'], disabled=True)

            col1, col2 = st.columns(2)
            with col1:
                native_lang = st.selectbox(
                    "Native Language",
                    ["en", "es", "fr", "de", "it", "pt"],
                    index=["en", "es", "fr", "de", "it", "pt"].index(user['native_language']),
                    format_func=lambda x: {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese"}[x],
                )
            with col2:
                target_lang = st.selectbox(
                    "Target Language",
                    ["es", "en", "fr", "de", "it", "pt"],
                    index=["es", "en", "fr", "de", "it", "pt"].index(user['target_language']),
                    format_func=lambda x: {"en": "English", "es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese"}[x],
                )

            proficiency = st.selectbox(
                "Proficiency Level",
                ["beginner", "intermediate", "advanced"],
                index=["beginner", "intermediate", "advanced"].index(user['proficiency_level']),
            )

            daily_goal = st.slider("Daily Goal (minutes)", 5, 60, user.get('daily_goal_minutes', 15), step=5)

            if st.form_submit_button("Save Profile", use_container_width=True):
                try:
                    updated = api.update_me({
                        "full_name": full_name,
                        "native_language": native_lang,
                        "target_language": target_lang,
                        "proficiency_level": proficiency,
                        "daily_goal_minutes": daily_goal,
                    })
                    st.session_state.user = updated
                    st.success("Profile updated!")
                except Exception as e:
                    st.error(f"Failed: {str(e)}")

    with tab2:
        st.subheader("Learning Preferences")
        st.info("Customize your learning experience")

        # These would be saved to user preferences
        st.checkbox("Show IPA pronunciations", value=True)
        st.checkbox("Auto-play audio (when available)", value=False)
        st.checkbox("Show corrections in chat", value=True)
        st.checkbox("Enable spaced repetition reminders", value=True)
        st.selectbox("Default chat scenario", ["casual", "restaurant", "travel", "business"])
        st.slider("Words per review session", 5, 50, 20)

    with tab3:
        st.subheader("Account")
        st.warning("Danger zone")

        col1, col2 = st.columns(2)
        with col1:
            if st.button("Change Password", use_container_width=True):
                st.info("Password change feature coming soon")

        with col2:
            if st.button("Delete Account", use_container_width=True, type="secondary"):
                st.error("Account deletion is permanent. This feature requires confirmation.")

        st.divider()
        st.caption(f"App Version: 0.1.0")
        st.caption(f"API: {API_BASE_URL}")


# ==================== Main ====================

def main():
    """Main application entry point."""
    # Check authentication
    if not st.session_state.auth_token:
        show_login_page()
        return

    # Load user if not loaded
    if not st.session_state.user:
        try:
            st.session_state.user = api.get_me()
        except Exception:
            st.session_state.auth_token = None
            st.rerun()
            return

    # Initialize page state
    if "page" not in st.session_state:
        st.session_state.page = "dashboard"

    # Show sidebar
    show_sidebar()

    # Route to page
    page = st.session_state.page
    if page == "dashboard":
        show_dashboard()
    elif page == "chat":
        show_chat_page()
    elif page == "lessons":
        show_lessons_page()
    elif page == "vocabulary":
        show_vocabulary_page()
    elif page == "progress":
        show_progress_page()
    elif page == "settings":
        show_settings_page()


if __name__ == "__main__":
    main()
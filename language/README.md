# 🌍 AI Language Teacher

An AI-powered language learning application for English and Spanish (extensible to other languages) featuring interactive conversation practice, structured lessons, spaced repetition vocabulary, and progress tracking.

## ✨ Features

- **💬 Interactive Chat Practice** - Converse with an AI tutor in your target language with real-time corrections
- **📚 AI-Generated Lessons** - Grammar, vocabulary, conversation, pronunciation, and quiz lessons tailored to your level
- **📖 Spaced Repetition Vocabulary** - SM-2 algorithm for optimal vocabulary retention
- **📊 Progress Tracking** - Streaks, XP, levels, daily/weekly analytics
- **🎯 Multiple Scenarios** - Casual chat, restaurant, travel, business, shopping, doctor visits
- **🔐 User Authentication** - Secure JWT-based auth with personalized learning paths

## 🏗️ Architecture

```
language/
├── src/                    # Backend (FastAPI)
│   ├── api/               # REST API routes
│   │   └── routes/        # Auth, Users, Lessons, Vocab, Conversations, Progress
│   ├── models/            # SQLAlchemy models
│   ├── schemas/           # Pydantic schemas
│   ├── services/          # Business logic
│   │   ├── auth_service.py
│   │   ├── llm_service.py         # Anthropic/Claude integration
│   │   ├── spaced_repetition.py   # SM-2 algorithm
│   │   ├── tutor_service.py       # Main tutoring coordinator
│   │   └── progress_service.py
│   ├── config.py          # Settings management
│   ├── database.py        # Async SQLAlchemy setup
│   └── main.py            # FastAPI app entry point
├── frontend/              # Streamlit frontend
│   └── app.py             # Main Streamlit app
├── tests/                 # Pytest tests
├── requirements.txt       # Python dependencies
├── docker-compose.yml     # Docker orchestration
├── start.sh               # Quick start script
└── .env.example           # Environment template
```

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Anthropic API key (get one at [console.anthropic.com](https://console.anthropic.com))

### Option 1: Local Development

```bash
# Clone and navigate
cd language

# Copy environment template and configure
cp .env.example .env
# Edit .env and add your ANTHROPIC_API_KEY

# Run startup script
./start.sh
```

This will:
1. Create a virtual environment
2. Install dependencies
3. Initialize the database
4. Start the API server (port 8000)
5. Start the Streamlit frontend (port 8501)

### Option 2: Docker

```bash
# Configure environment
cp .env.example .env
# Edit .env with your ANTHROPIC_API_KEY

# Start with Docker Compose
docker-compose up --build
```

### Option 3: Manual Setup

```bash
# Create venv
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env

# Initialize database
python -c "import asyncio; from src.database import init_db; asyncio.run(init_db())"

# Start API (terminal 1)
python -m src.main

# Start Frontend (terminal 2)
streamlit run frontend/app.py
```

## 🌐 Access Points

| Service | URL |
|---------|-----|
| Frontend App | http://localhost:8501 |
| API Server | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |
| API Docs (ReDoc) | http://localhost:8000/redoc |

## 📖 Usage Guide

### 1. Create an Account
- Open http://localhost:8501
- Click "Register" and fill in your details
- Select your native language and target language (English/Spanish)

### 2. Start Chatting
- Go to **Chat Practice**
- Choose a scenario (casual, restaurant, travel, etc.)
- Set your proficiency level
- Start typing in your target language!

### 3. Take Lessons
- Go to **Lessons** → **Generate Lesson**
- Enter a topic (e.g., "present tense verbs", "restaurant vocabulary")
- Select lesson type and level
- AI generates a complete lesson with explanations, examples, and exercises

### 4. Build Vocabulary
- Go to **Vocabulary**
- **Review Due** words using SM-2 spaced repetition (rate 0-5)
- **Generate** new words for any topic
- **Add** custom words manually

### 5. Track Progress
- **Dashboard** shows overview stats
- **Progress** page has detailed analytics, streaks, XP, and charts

## 🔧 Configuration

Key environment variables in `.env`:

```env
# Required
ANTHROPIC_API_KEY=your-key-here
SECRET_KEY=your-secret-key-min-32-chars

# Database (SQLite by default)
DATABASE_URL=sqlite+aiosqlite:///./language_teacher.db

# Optional
DEBUG=true
PORT=8000
FRONTEND_URL=http://localhost:8501
ANTHROPIC_MODEL=claude-sonnet-4-20250514
```

## 🧪 Running Tests

```bash
# Install test dependencies (included in requirements.txt)
pytest tests/ -v

# With coverage
pytest tests/ --cov=src --cov-report=html
```

## 📁 Project Structure Details

### Backend Models
- **User** - Authentication, preferences, language settings
- **Lesson** - Structured lessons with JSON content (grammar, vocab, exercises)
- **Vocabulary** - Words with SM-2 spaced repetition fields (ease_factor, interval, repetitions)
- **Conversation** - Chat sessions with scenario and language context
- **Message** - Individual messages with metadata (corrections, translations)
- **Progress** - All learning activities tracked with scores and metadata

### API Endpoints

| Category | Endpoints |
|----------|-----------|
| Auth | `POST /auth/register`, `POST /auth/login`, `GET /auth/me` |
| Lessons | `POST /lessons/generate`, `GET /lessons`, `POST /lessons/{id}/complete` |
| Vocabulary | `POST /vocabulary/generate`, `GET /vocabulary`, `POST /vocabulary/{id}/review` |
| Conversations | `POST /conversations`, `GET /conversations`, `POST /conversations/chat` |
| Progress | `GET /progress/stats`, `GET /progress/daily`, `GET /progress/weekly` |

## 🤝 Extending the Project

### Add New Languages
1. Add language code to `Language` enum in `src/models/lesson.py`
2. Add language name to `lang_names` dict in frontend
3. System prompts automatically adapt

### Add New Lesson Types
1. Add to `LessonType` enum
2. Add system prompt in `llm_service.py`
3. Update frontend lesson type selector

### Add New Scenarios
1. Add system prompt template in `llm_service.py`
2. Add to `SCENARIOS` mapping
3. Update frontend scenario selector

## 🛠️ Development

### Code Quality
```bash
# Format
black src/ frontend/

# Lint
ruff check src/ frontend/

# Type check
mypy src/
```

### Database Migrations
```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head
```

## 📝 License

MIT License - feel free to use and modify!

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/), [Streamlit](https://streamlit.io/), [SQLAlchemy](https://www.sqlalchemy.org/)
- AI powered by [Anthropic Claude](https://www.anthropic.com/)
- Spaced repetition based on [SM-2 algorithm](https://www.supermemo.com/en/archives1990-2015/english/ol/sm2)
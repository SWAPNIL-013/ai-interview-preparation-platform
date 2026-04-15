# 🎯 PrepAI — AI-Powered Interview Preparation Platform

A full-stack, AI-powered personalized interview preparation platform built with FastAPI, Streamlit, ChromaDB, and MySQL. Supports Gemini, OpenAI, and Ollama as LLM backends.

---

## ✨ Features

### 1. 📄 Resume Screening System
- Upload resume (PDF/DOCX) + Job Description (PDF/DOCX)
- **Pipeline:** Raw file → Text extraction → LLM JSON parsing → Side-by-side comparison → Score (0–100) + Grade
- Section-wise scoring: Skills Match, Experience, Education, Projects, Presentation
- Strengths, weaknesses, actionable suggestions, hiring recommendation
- **RAG:** Stores resume + JD in ChromaDB → future JD uploads can find best-matching resumes

### 2. 🎙️ Communication Assessment
- Select category: **General**, **HR Round**, or **Basic Interview**
- Choose a topic (e.g., "Tell Me About Yourself", "Conflict Resolution")
- Real-time interactive conversation with AI interviewer (8–10 turns)
- **Voice TTS:** Browser Web Speech API reads questions aloud
- Full evaluation: Grammar, Fluency, Vocabulary, Confidence, Relevance scores
- Sample better answers provided
- Session stored in ChromaDB for RAG

### 3. 💻 DSA Technical Assessment
- **Question Bank:** Math, Arrays, Strings, Linked Lists, Trees, Graphs, Dynamic Programming
  - Each category has Easy / Medium / Hard questions
  - Filter by category + difficulty
- **Code Editor:** Write Python, run against real test cases via subprocess
- **AI Code Review:** Time/Space complexity, bugs, optimizations
- **Journey Mode:**
  - Start from Math → Easy
  - Solve correctly → advance to Medium → Hard → next category
  - Fail → get another question at same level
- Progress stored in MySQL + ChromaDB

### 4. 📊 Progress Dashboard
- Overall stats: DSA solved, communication sessions, resume scores
- Category-wise DSA breakdown with progress bars
- Communication scores by category
- Resume screening history
- Journey mode status

### 5. 🔐 Authentication
- JWT-based login/register
- Bcrypt password hashing
- 24-hour token expiry

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend API | FastAPI + Uvicorn |
| Frontend UI | Streamlit |
| Database | MySQL (SQLAlchemy ORM) |
| Vector Store | ChromaDB (RAG) |
| LLM (configurable) | Gemini / OpenAI / Ollama |
| Auth | JWT (python-jose) + bcrypt |
| PDF Parsing | pdfplumber |
| DOCX Parsing | python-docx |
| Code Execution | subprocess (sandboxed) |

---

## 🚀 Setup & Installation

### Prerequisites
- Python 3.10+
- MySQL 8.0+
- API key for your chosen LLM provider

### 1. Clone & Install

```bash
git clone <repo-url>
cd interview_prep

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and set:
```env
# Choose your LLM: "gemini", "openai", or "ollama"
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_key_here

# MySQL
MYSQL_HOST=localhost
MYSQL_USER=root
MYSQL_PASSWORD=yourpassword
MYSQL_DATABASE=interview_prep

# Security
SECRET_KEY=your-long-random-secret-key
```

### 3. Start MySQL

Make sure MySQL is running, then:
```sql
-- The app auto-creates the database on first run
```

### 4. Run the Platform

**Option A: Single command (recommended)**
```bash
python start.py
```

**Option B: Separate terminals**
```bash
# Terminal 1 - Backend
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2 - Frontend
streamlit run frontend/app.py --server.port 8501
```

### 5. Access the App

| Service | URL |
|---------|-----|
| 🎨 Streamlit UI | http://localhost:8501 |
| 📖 API Docs | http://localhost:8000/docs |
| 🔌 API Health | http://localhost:8000/health |

---

## ⚙️ LLM Configuration

Change `LLM_PROVIDER` in `.env` to switch providers:

### Gemini (Default — Recommended)
```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=AIza...
GEMINI_MODEL=gemini-1.5-flash
```

### OpenAI
```env
LLM_PROVIDER=openai
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini
```

### Ollama (Local / Free)
```bash
# Install Ollama: https://ollama.ai
ollama pull llama3
ollama serve
```
```env
LLM_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3
```

---

## 📁 Project Structure

```
interview_prep/
├── start.py                    # Single-command startup
├── requirements.txt
├── .env.example
│
├── config/
│   └── config.py               # All configuration (LLM, DB, etc.)
│
├── database/
│   ├── models.py               # SQLAlchemy ORM models
│   └── database.py             # DB connection + session factory
│
├── backend/                    # FastAPI application
│   ├── main.py                 # App entry point + lifespan
│   ├── routers/
│   │   ├── auth_router.py      # /auth/*
│   │   ├── resume_router.py    # /resume/*
│   │   ├── comm_router.py      # /comm/*
│   │   └── dsa_router.py       # /dsa/*
│   └── services/
│       ├── llm_service.py      # Unified LLM interface
│       ├── chroma_service.py   # ChromaDB RAG operations
│       ├── auth_service.py     # JWT + bcrypt
│       ├── resume_service.py   # Resume pipeline
│       ├── comm_service.py     # Communication assessment
│       └── dsa_service.py      # DSA questions + code eval
│
├── frontend/                   # Streamlit application
│   ├── app.py                  # Main app + navigation
│   ├── pages/
│   │   ├── auth_page.py        # Login / Register
│   │   ├── dashboard_page.py   # Progress overview
│   │   ├── resume_page.py      # Resume screening UI
│   │   ├── comm_page.py        # Communication assessment UI
│   │   └── dsa_page.py         # DSA practice UI
│   └── utils/
│       └── api_client.py       # HTTP client for backend
│
└── chroma_store/               # ChromaDB persistent storage (auto-created)
```

---

## 🗄️ Database Schema

| Table | Purpose |
|-------|---------|
| `users` | User accounts |
| `resumes` | Resume + JD data, scores, remarks |
| `communication_sessions` | Interview conversations + evaluations |
| `dsa_questions` | Question bank |
| `dsa_progress` | User attempts + code reviews |
| `journey_states` | DSA journey progress per user |

---

## 🔮 RAG Architecture

ChromaDB stores three collections:

1. **`resume_store`** — Resume text + JD text. Query: "Find best resumes for this JD"
2. **`communication_assessments`** — Session summaries + evaluations per user
3. **`dsa_progress`** — Code attempts + reviews per user

All stored as plain text (no embeddings library needed — ChromaDB uses its built-in embedding model).

---

## 🤝 Contributing

1. Fork the repo
2. Create your feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push: `git push origin feature/amazing-feature`
5. Open a Pull Request

---

## 📄 License

MIT License — see LICENSE file for details.

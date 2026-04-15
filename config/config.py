"""
Central configuration for the Interview Preparation Platform.
Set LLM_PROVIDER to "gemini", "openai", or "ollama".
"""
import os
from dotenv import load_dotenv

load_dotenv()

# ─── LLM Configuration ────────────────────────────────────────────────────────
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama")  # "gemini" | "openai" | "ollama"

# Gemini
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL   = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL   = os.getenv("OPENAI_MODEL", "gpt-4o-mini")

# Ollama
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL    = os.getenv("OLLAMA_MODEL", "phi3:mini")

# TTS (Text-to-Speech) for communication assessment
# "browser" = local browser speech synthesis
# "elevenlabs" / "edge" = backend-generated audio from /comm/tts
TTS_PROVIDER = os.getenv("TTS_PROVIDER", "edge")  # "browser" | "elevenlabs" | "edge"
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")

# ─── Database Configuration ───────────────────────────────────────────────────
MYSQL_HOST     = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT     = int(os.getenv("MYSQL_PORT", "3306"))
MYSQL_USER     = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "password")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "interview_prep")

DATABASE_URL = (
    f"mysql+mysqlconnector://{MYSQL_USER}:{MYSQL_PASSWORD}"
    f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
)

# ─── ChromaDB Configuration ───────────────────────────────────────────────────
CHROMA_PERSIST_DIR = os.getenv("CHROMA_PERSIST_DIR", "./chroma_store")
CHROMA_RESUME_COLLECTION    = "resume_store"
CHROMA_COMM_COLLECTION      = "communication_assessments"
CHROMA_DSA_COLLECTION       = "dsa_progress"

# ─── App Configuration ────────────────────────────────────────────────────────

BACKEND_URL  = os.getenv("BACKEND_URL", "http://localhost:8000")
FRONTEND_PORT = int(os.getenv("FRONTEND_PORT", "8501"))

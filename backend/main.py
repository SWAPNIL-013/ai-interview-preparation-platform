"""
Interview Preparation Platform - FastAPI Backend
Run: uvicorn backend.main:app --reload --port 8000
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from database.database import init_db, get_session_factory
from backend.routers.auth_router import router as auth_router
from backend.routers.resume_router import router as resume_router
from backend.routers.comm_router import router as comm_router
from backend.routers.dsa_router import router as dsa_router
from backend.services.dsa_service import seed_questions


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    print("🚀 Starting Interview Prep Platform...")
    init_db()
    factory = get_session_factory()
    db = factory()
    try:
        n = seed_questions(db)
        print(f"✅ DSA Question bank: {n} questions ready")
    finally:
        db.close()
    yield
    # Shutdown
    print("👋 Shutting down...")


app = FastAPI(
    title="Interview Preparation Platform API",
    description="AI-powered personalized interview preparation with Resume Screening, Communication Assessment, and DSA Practice",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(resume_router)
app.include_router(comm_router)
app.include_router(dsa_router)


@app.get("/")
def root():
    return {
        "message": "Interview Preparation Platform API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "✅ Running",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)

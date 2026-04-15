"""
SQLAlchemy ORM models for MySQL database.
"""
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Float,
    ForeignKey, Boolean, Enum, JSON
)
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    username      = Column(String(100), unique=True, nullable=False, index=True)
    email         = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    full_name     = Column(String(200))
    created_at    = Column(DateTime, default=datetime.utcnow)
    is_active     = Column(Boolean, default=True)

    resumes          = relationship("Resume", back_populates="user")
    comm_sessions    = relationship("CommunicationSession", back_populates="user")
    dsa_progress     = relationship("DSAProgress", back_populates="user")


class Resume(Base):
    __tablename__ = "resumes"

    id            = Column(Integer, primary_key=True, index=True)
    user_id       = Column(Integer, ForeignKey("users.id"), nullable=False)
    filename      = Column(String(255))
    resume_text   = Column(Text)
    resume_json   = Column(JSON)
    jd_text       = Column(Text)
    jd_json       = Column(JSON)
    jd_filename   = Column(String(255))
    score         = Column(Float)
    remarks       = Column(JSON)          # section-wise remarks
    suggestions   = Column(JSON)          # improvement suggestions
    chroma_doc_id = Column(String(100))   # ID in ChromaDB
    created_at    = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="resumes")


class CommunicationSession(Base):
    __tablename__ = "communication_sessions"

    id              = Column(Integer, primary_key=True, index=True)
    user_id         = Column(Integer, ForeignKey("users.id"), nullable=False)
    category        = Column(Enum("general", "hr_round", "basic_interview"), nullable=False)
    topic           = Column(String(200))
    conversation    = Column(JSON)        # list of {role, content, timestamp}
    evaluation      = Column(JSON)        # grammar, fluency, etc.
    overall_score   = Column(Float)
    chroma_doc_id   = Column(String(100))
    created_at      = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="comm_sessions")


class DSAQuestion(Base):
    __tablename__ = "dsa_questions"

    id          = Column(Integer, primary_key=True, index=True)
    category    = Column(String(100), nullable=False)   # Math, Arrays, Graphs …
    difficulty  = Column(Enum("easy", "medium", "hard"), nullable=False)
    title       = Column(String(300), nullable=False)
    description = Column(Text, nullable=False)
    examples    = Column(JSON)
    constraints = Column(Text)
    starter_code = Column(Text)
    test_cases  = Column(JSON)                          # [{input, expected_output}]
    tags        = Column(JSON)
    created_at  = Column(DateTime, default=datetime.utcnow)


class DSAProgress(Base):
    __tablename__ = "dsa_progress"

    id              = Column(Integer, primary_key=True, index=True)
    user_id         = Column(Integer, ForeignKey("users.id"), nullable=False)
    question_id     = Column(Integer, ForeignKey("dsa_questions.id"), nullable=False)
    status          = Column(Enum("attempted", "solved", "skipped"), default="attempted")
    user_code       = Column(Text)
    language        = Column(String(50), default="python")
    is_correct      = Column(Boolean, default=False)
    time_complexity = Column(String(50))
    space_complexity= Column(String(50))
    code_review     = Column(Text)
    attempts        = Column(Integer, default=1)
    time_taken_secs = Column(Integer)
    chroma_doc_id   = Column(String(100))
    solved_at       = Column(DateTime, default=datetime.utcnow)

    user     = relationship("User", back_populates="dsa_progress")
    question = relationship("DSAQuestion")


class JourneyState(Base):
    """Tracks where a user is in the DSA Journey mode."""
    __tablename__ = "journey_states"

    id              = Column(Integer, primary_key=True, index=True)
    user_id         = Column(Integer, ForeignKey("users.id"), unique=True)
    current_category = Column(String(100), default="Math")
    current_difficulty = Column(String(20), default="easy")
    easy_streak     = Column(Integer, default=0)   # consecutive easy solved
    current_question_id = Column(Integer, ForeignKey("dsa_questions.id"), nullable=True)
    updated_at      = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

"""
Communication Assessment Router
POST /comm/start       - start a new session
POST /comm/respond     - send candidate answer, get interviewer reply
POST /comm/evaluate    - evaluate full session
GET  /comm/sessions    - list user sessions
GET  /comm/topics      - topics per category
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

import json
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from database.database import get_db
from database.models import CommunicationSession, User
from backend.routers.auth_router import get_current_user
from backend.services.comm_service import (
    start_conversation, continue_conversation, evaluate_conversation,
    get_conversation_summary, get_topics_for_category, build_past_session_context,
)
from backend.services.chroma_service import store_comm_assessment
from backend.services.stt_service import speech_to_text
from backend.services.tts_service import generate_tts
from config.config import TTS_PROVIDER
from fastapi import UploadFile, File
import tempfile

router = APIRouter(prefix="/comm", tags=["Communication Assessment"])


class StartRequest(BaseModel):
    category: str   # general | hr_round | basic_interview
    topic: str


class RespondRequest(BaseModel):
    session_id: int
    user_response: str


class EvaluateRequest(BaseModel):
    session_id: int


class TTSRequest(BaseModel):
    text: str


@router.get("/topics/{category}")
def get_topics(category: str):
    return {"topics": get_topics_for_category(category)}


@router.post("/start")
def start_session(
    req: StartRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if req.category not in ("general", "hr_round", "basic_interview"):
        raise HTTPException(status_code=400, detail="Invalid category")

    past_context = build_past_session_context(db, current_user.id, req.category)
    messages, first_reply, system_prompt = start_conversation(req.category, req.topic, past_context)

    session = CommunicationSession(
        user_id=current_user.id,
        category=req.category,
        topic=req.topic,
        conversation={"messages": messages, "system": system_prompt},
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    return {
        "session_id": session.id,
        "interviewer_message": first_reply,
        "category": req.category,
        "topic": req.topic,
    }


@router.post("/respond")
def respond(
    req: RespondRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(CommunicationSession).filter(
        CommunicationSession.id == req.session_id,
        CommunicationSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    conv_data = session.conversation or {}
    messages = conv_data.get("messages", [])
    system   = conv_data.get("system", "")

    updated_messages, reply = continue_conversation(messages, req.user_response, system)

    session.conversation = {"messages": updated_messages, "system": system}
    db.commit()

    return {
        "session_id": session.id,
        "interviewer_message": reply,
        "turn_count": len([m for m in updated_messages if m["role"] == "assistant"]),
    }


@router.post("/evaluate")
def evaluate_session(
    req: EvaluateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(CommunicationSession).filter(
        CommunicationSession.id == req.session_id,
        CommunicationSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    conv_data = session.conversation or {}
    messages = conv_data.get("messages", [])

    evaluation = evaluate_conversation(messages, session.category, session.topic)

    session.evaluation = evaluation
    session.overall_score = evaluation.get("overall_score", 0)
    db.commit()

    # Store in ChromaDB
    summary = get_conversation_summary(messages)
    chroma_id = store_comm_assessment(
        user_id=current_user.id,
        session_id=session.id,
        category=session.category,
        topic=session.topic or "",
        conversation_summary=summary,
        evaluation=evaluation,
        overall_score=session.overall_score,
    )
    session.chroma_doc_id = chroma_id
    db.commit()

    return {"session_id": session.id, "evaluation": evaluation}


def _session_summary_data(session: CommunicationSession) -> dict:
    evaluation = session.evaluation or {}
    if isinstance(evaluation, str):
        try:
            evaluation = json.loads(evaluation)
        except json.JSONDecodeError:
            evaluation = {}

    weak_questions = []
    for feedback in evaluation.get("question_feedback", []) or []:
        if isinstance(feedback, dict):
            q_score = feedback.get("score", 0) or 0
            quality = str(feedback.get("answer_quality", "")).lower()
            if q_score < 7 or quality in ("badly answered", "average"):
                weak_questions.append({
                    "question": feedback.get("question", "Unknown question"),
                    "score": q_score,
                })

    return {
        "summary": evaluation.get("summary"),
        "weak_questions": weak_questions,
    }


@router.get("/sessions")
def list_sessions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sessions = db.query(CommunicationSession).filter(
        CommunicationSession.user_id == current_user.id
    ).order_by(CommunicationSession.created_at.desc()).all()

    output = []
    for s in sessions:
        summary_data = _session_summary_data(s)
        output.append({
            "id": s.id,
            "category": s.category,
            "topic": s.topic,
            "overall_score": s.overall_score,
            "created_at": str(s.created_at),
            "evaluated": s.evaluation is not None,
            "summary": summary_data.get("summary"),
            "weak_questions": summary_data.get("weak_questions"),
        })
    return output


@router.get("/category-history/{category}")
def get_category_history(
    category: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    sessions = db.query(CommunicationSession).filter(
        CommunicationSession.user_id == current_user.id,
        CommunicationSession.category == category,
        CommunicationSession.evaluation != None,
    ).order_by(CommunicationSession.created_at.desc()).limit(3).all()

    return {
        "sessions": [
            {
                "id": s.id,
                "topic": s.topic,
                "overall_score": s.overall_score,
                "created_at": str(s.created_at),
                "summary": _session_summary_data(s).get("summary"),
                "weak_questions": _session_summary_data(s).get("weak_questions"),
            }
            for s in sessions
        ]
    }


@router.get("/session/{session_id}")
def get_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    session = db.query(CommunicationSession).filter(
        CommunicationSession.id == session_id,
        CommunicationSession.user_id == current_user.id,
    ).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    conv_data = session.conversation or {}
    messages = conv_data.get("messages", [])
    clean_messages = [{"role": m["role"], "content": m["content"]} for m in messages]

    return {
        "id": session.id,
        "category": session.category,
        "topic": session.topic,
        "messages": clean_messages,
        "evaluation": session.evaluation,
        "overall_score": session.overall_score,
        "created_at": str(session.created_at),
    }

@router.post("/stt")
def stt(file: UploadFile = File(...)):
    # save temp audio file
    with tempfile.NamedTemporaryFile(delete=False, suffix=".mp3") as tmp:
        tmp.write(file.file.read())
        tmp_path = tmp.name

    try:
        text = speech_to_text(tmp_path)
        return {"text": text}
    finally:
        os.remove(tmp_path)


@router.post("/tts")
def tts(req: TTSRequest, current_user: User = Depends(get_current_user)):
    provider = TTS_PROVIDER.lower()
    if provider == "browser":
        raise HTTPException(status_code=400, detail="TTS is set to browser mode (frontend speech synthesis).")
    if provider not in {"elevenlabs", "edge"}:
        raise HTTPException(status_code=400, detail=f"Unsupported TTS provider: {TTS_PROVIDER}")

    audio_b64 = generate_tts(req.text)
    if not audio_b64:
        raise HTTPException(status_code=500, detail="Failed to generate TTS audio")

    return {"audio_base64": audio_b64}
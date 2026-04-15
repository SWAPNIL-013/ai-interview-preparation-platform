"""
Resume Screening Router
POST /resume/screen          - full pipeline
POST /resume/match-jd        - find matching resumes for a JD
GET  /resume/list            - user's resumes
GET  /resume/{id}            - specific resume details
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from typing import Optional
from pydantic import BaseModel

from database.database import get_db
from database.models import Resume, User
from backend.routers.auth_router import get_current_user
from backend.services.resume_service import run_resume_pipeline
from backend.services.chroma_service import store_resume, match_resumes_to_jd

router = APIRouter(prefix="/resume", tags=["Resume Screening"])


@router.post("/screen")
async def screen_resume(
    resume_file: UploadFile = File(...),
    jd_file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resume_bytes = await resume_file.read()
    jd_bytes     = await jd_file.read()

    try:
        result = run_resume_pipeline(
            resume_bytes, resume_file.filename,
            jd_bytes, jd_file.filename,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {str(e)}")

    # Save to MySQL
    db_resume = Resume(
        user_id=current_user.id,
        filename=resume_file.filename,
        resume_text=result["resume_text"],
        resume_json=result["resume_json"],
        jd_text=result["jd_text"],
        jd_json=result["jd_json"],
        jd_filename=jd_file.filename,
        score=result["score"],
        remarks=result["remarks"],
        suggestions=result["suggestions"],
    )
    db.add(db_resume)
    db.commit()
    db.refresh(db_resume)

    # Save to ChromaDB for RAG
    chroma_id = store_resume(
        user_id=current_user.id,
        resume_text=result["resume_text"],
        jd_text=result["jd_text"],
        remarks=result["remarks"],
        score=result["score"],
        resume_filename=resume_file.filename,
        jd_filename=jd_file.filename,
        db_resume_id=db_resume.id,
    )
    db_resume.chroma_doc_id = chroma_id
    db.commit()

    return {
        "resume_id": db_resume.id,
        "score": result["score"],
        "evaluation": result["evaluation"],
        "resume_json": result["resume_json"],
        "jd_json": result["jd_json"],
    }


@router.post("/match-jd")
async def match_jd(
    jd_file: UploadFile = File(...),
    n_results: int = Form(default=5),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    from backend.services.resume_service import extract_text
    jd_bytes = await jd_file.read()
    jd_text = extract_text(jd_bytes, jd_file.filename)

    matches = match_resumes_to_jd(jd_text, n_results=n_results)

    # Enrich with MySQL data
    enriched = []
    for m in matches:
        meta = m.get("metadata", {})
        db_id = int(meta.get("db_resume_id", 0))
        db_r = db.query(Resume).filter(Resume.id == db_id).first()
        if db_r:
            enriched.append({
                "resume_id": db_r.id,
                "filename": db_r.filename,
                "jd_filename": db_r.jd_filename,
                "score": db_r.score,
                "candidate_name": (db_r.resume_json or {}).get("name", "Unknown"),
                "distance": m["distance"],
            })

    return {"jd_text_preview": jd_text[:300], "matches": enriched}


@router.get("/list")
def list_resumes(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.created_at.desc()).all()
    return [
        {
            "id": r.id,
            "filename": r.filename,
            "jd_filename": r.jd_filename,
            "score": r.score,
            "created_at": str(r.created_at),
            "candidate_name": (r.resume_json or {}).get("name", ""),
            "hiring_recommendation": (r.remarks or {}).get("hiring_recommendation", ""),
        }
        for r in resumes
    ]


@router.get("/{resume_id}")
def get_resume(
    resume_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    r = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not r:
        raise HTTPException(status_code=404, detail="Resume not found")
    return {
        "id": r.id,
        "filename": r.filename,
        "jd_filename": r.jd_filename,
        "score": r.score,
        "resume_json": r.resume_json,
        "jd_json": r.jd_json,
        "remarks": r.remarks,
        "suggestions": r.suggestions,
        "created_at": str(r.created_at),
    }

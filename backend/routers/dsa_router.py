"""
DSA Assessment Router
GET  /dsa/categories          - list all categories
GET  /dsa/questions           - questions (filter by category/difficulty)
GET  /dsa/question/{id}       - single question
POST /dsa/submit              - submit solution
GET  /dsa/journey/next        - next journey question
POST /dsa/journey/advance     - advance journey state after solving
GET  /dsa/progress            - user's progress summary
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import and_, func
from pydantic import BaseModel
from typing import Optional
from datetime import datetime

from database.database import get_db
from database.models import DSAQuestion, DSAProgress, JourneyState, User
from backend.routers.auth_router import get_current_user
from backend.services.dsa_service import (
    run_test_cases, review_code, get_next_journey_question, DSA_CATEGORIES_ORDER
)
from backend.services.chroma_service import store_dsa_attempt

router = APIRouter(prefix="/dsa", tags=["DSA Assessment"])


class SubmitRequest(BaseModel):
    question_id: int
    code: str
    language: str = "python"
    time_taken_secs: Optional[int] = None


class JourneyAdvanceRequest(BaseModel):
    question_id: int
    is_correct: bool


@router.get("/categories")
def get_categories(db: Session = Depends(get_db)):
    categories = db.query(DSAQuestion.category).distinct().all()
    cats = [c[0] for c in categories]
    # Sort by defined order
    ordered = [c for c in DSA_CATEGORIES_ORDER if c in cats]
    remaining = [c for c in cats if c not in ordered]
    return {"categories": ordered + remaining}


@router.get("/questions")
def get_questions(
    category: Optional[str] = None,
    difficulty: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    query = db.query(DSAQuestion)
    if category:
        query = query.filter(DSAQuestion.category == category)
    if difficulty:
        query = query.filter(DSAQuestion.difficulty == difficulty)
    questions = query.all()

    # Get user's progress
    progress_map = {}
    for p in db.query(DSAProgress).filter(DSAProgress.user_id == current_user.id).all():
        progress_map[p.question_id] = p

    result = []
    for q in questions:
        p = progress_map.get(q.id)
        result.append({
            "id": q.id,
            "category": q.category,
            "difficulty": q.difficulty,
            "title": q.title,
            "tags": q.tags,
            "status": p.status if p else None,
            "is_correct": p.is_correct if p else None,
            "attempts": p.attempts if p else 0,
        })

    return {"questions": result}


@router.get("/question/{question_id}")
def get_question(
    question_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(DSAQuestion).filter(DSAQuestion.id == question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    progress = db.query(DSAProgress).filter(
        DSAProgress.user_id == current_user.id,
        DSAProgress.question_id == question_id,
    ).first()

    return {
        "id": q.id,
        "category": q.category,
        "difficulty": q.difficulty,
        "title": q.title,
        "description": q.description,
        "examples": q.examples,
        "constraints": q.constraints,
        "starter_code": q.starter_code,
        "tags": q.tags,
        "user_code": progress.user_code if progress else None,
        "previous_review": progress.code_review if progress else None,
        "is_correct": progress.is_correct if progress else None,
    }


@router.post("/submit")
def submit_solution(
    req: SubmitRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    q = db.query(DSAQuestion).filter(DSAQuestion.id == req.question_id).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found")

    # Run test cases
    test_results = run_test_cases(req.code, q.test_cases or [])

    # LLM code review
    review = review_code(req.code, {
        "title": q.title, "description": q.description
    }, test_results)

    is_correct = test_results.get("all_passed", False) or review.get("is_correct", False)

    # Upsert progress
    progress = db.query(DSAProgress).filter(
        DSAProgress.user_id == current_user.id,
        DSAProgress.question_id == req.question_id,
    ).first()

    if progress:
        progress.attempts += 1
        progress.user_code = req.code
        progress.is_correct = is_correct
        progress.code_review = review.get("overall_feedback", "")
        progress.time_complexity = review.get("time_complexity", "")
        progress.space_complexity = review.get("space_complexity", "")
        progress.status = "solved" if is_correct else "attempted"
        progress.time_taken_secs = req.time_taken_secs
        progress.solved_at = datetime.utcnow()
    else:
        progress = DSAProgress(
            user_id=current_user.id,
            question_id=req.question_id,
            user_code=req.code,
            language=req.language,
            is_correct=is_correct,
            code_review=review.get("overall_feedback", ""),
            time_complexity=review.get("time_complexity", ""),
            space_complexity=review.get("space_complexity", ""),
            status="solved" if is_correct else "attempted",
            time_taken_secs=req.time_taken_secs,
        )
        db.add(progress)

    db.commit()
    db.refresh(progress)

    # Store in ChromaDB
    chroma_id = store_dsa_attempt(
        user_id=current_user.id,
        progress_id=progress.id,
        question_title=q.title,
        category=q.category,
        difficulty=q.difficulty,
        user_code=req.code,
        is_correct=is_correct,
        code_review=review.get("review", ""),
    )
    progress.chroma_doc_id = chroma_id
    db.commit()

    return {
        "is_correct": is_correct,
        "test_results": test_results,
        "review": review,
        "progress_id": progress.id,
    }


@router.get("/journey/next")
def journey_next(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    question = get_next_journey_question(db, current_user.id)
    if not question:
        return {"message": "Congratulations! You've completed all journey questions!", "question": None}

    state = db.query(JourneyState).filter(JourneyState.user_id == current_user.id).first()
    return {
        "question": {
            "id": question.id,
            "category": question.category,
            "difficulty": question.difficulty,
            "title": question.title,
            "description": question.description,
            "examples": question.examples,
            "constraints": question.constraints,
            "starter_code": question.starter_code,
            "tags": question.tags,
        },
        "journey_state": {
            "current_category": state.current_category if state else "Math",
            "current_difficulty": state.current_difficulty if state else "easy",
        },
    }


@router.post("/journey/advance")
def journey_advance(
    req: JourneyAdvanceRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Advance journey state after user attempts a question."""
    state = db.query(JourneyState).filter(JourneyState.user_id == current_user.id).first()
    if not state:
        state = JourneyState(user_id=current_user.id, current_category="Math", current_difficulty="easy")
        db.add(state)
        db.commit()
        db.refresh(state)

    DIFFICULTY_ORDER = ["easy", "medium", "hard"]
    cat_index = DSA_CATEGORIES_ORDER.index(state.current_category) if state.current_category in DSA_CATEGORIES_ORDER else 0
    diff_index = DIFFICULTY_ORDER.index(state.current_difficulty) if state.current_difficulty in DIFFICULTY_ORDER else 0

    if req.is_correct:
        state.easy_streak = (state.easy_streak or 0) + 1
        if diff_index < 2:
            state.current_difficulty = DIFFICULTY_ORDER[diff_index + 1]
        else:
            # Move to next category
            if cat_index < len(DSA_CATEGORIES_ORDER) - 1:
                state.current_category = DSA_CATEGORIES_ORDER[cat_index + 1]
                state.current_difficulty = "easy"
            else:
                state.current_category = "Completed"
    else:
        # Stay on same difficulty, try another question
        state.easy_streak = 0

    db.commit()
    return {"current_category": state.current_category, "current_difficulty": state.current_difficulty}


@router.get("/progress")
def get_progress(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    all_progress = db.query(DSAProgress).filter(DSAProgress.user_id == current_user.id).all()
    total_questions = db.query(DSAQuestion).count()
    solved = [p for p in all_progress if p.is_correct]
    attempted = [p for p in all_progress if not p.is_correct]

    # Category-wise breakdown
    category_stats = {}
    for q_cat in DSA_CATEGORIES_ORDER:
        cat_qs = db.query(DSAQuestion).filter(DSAQuestion.category == q_cat).all()
        cat_ids = {q.id for q in cat_qs}
        cat_solved = sum(1 for p in solved if p.question_id in cat_ids)
        category_stats[q_cat] = {
            "total": len(cat_qs),
            "solved": cat_solved,
            "percentage": round(cat_solved / len(cat_qs) * 100, 1) if cat_qs else 0,
        }

    # Difficulty breakdown
    diff_stats = {}
    for diff in ["easy", "medium", "hard"]:
        diff_qs = db.query(DSAQuestion).filter(DSAQuestion.difficulty == diff).all()
        diff_ids = {q.id for q in diff_qs}
        diff_solved = sum(1 for p in solved if p.question_id in diff_ids)
        diff_stats[diff] = {"total": len(diff_qs), "solved": diff_solved}

    journey_state = db.query(JourneyState).filter(JourneyState.user_id == current_user.id).first()

    return {
        "total_questions": total_questions,
        "total_solved": len(solved),
        "total_attempted": len(attempted),
        "completion_percentage": round(len(solved) / total_questions * 100, 1) if total_questions else 0,
        "category_stats": category_stats,
        "difficulty_stats": diff_stats,
        "journey_state": {
            "current_category": journey_state.current_category if journey_state else "Math",
            "current_difficulty": journey_state.current_difficulty if journey_state else "easy",
        } if journey_state else None,
        "recent_solves": [
            {
                "question_id": p.question_id,
                "is_correct": p.is_correct,
                "time_complexity": p.time_complexity,
                "solved_at": str(p.solved_at),
            }
            for p in sorted(all_progress, key=lambda x: x.solved_at or datetime.min, reverse=True)[:10]
        ],
    }

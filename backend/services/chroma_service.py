"""
ChromaDB service for RAG operations.
Collections:
  - resume_store        : resume + JD data + remarks
  - communication_assessments : comm session summaries
  - dsa_progress        : DSA attempt summaries
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

import json
import uuid
from typing import Optional
import chromadb
from chromadb.config import Settings
from config.config import CHROMA_PERSIST_DIR, CHROMA_RESUME_COLLECTION, CHROMA_COMM_COLLECTION, CHROMA_DSA_COLLECTION


_client: Optional[chromadb.Client] = None


def get_chroma_client() -> chromadb.Client:
    global _client
    if _client is None:
        os.makedirs(CHROMA_PERSIST_DIR, exist_ok=True)
        _client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
    return _client


def _get_collection(name: str):
    client = get_chroma_client()
    return client.get_or_create_collection(name=name, metadata={"hnsw:space": "cosine"})


# ─── Resume Store ─────────────────────────────────────────────────────────────

def store_resume(
    user_id: int,
    resume_text: str,
    jd_text: str,
    remarks: dict,
    score: float,
    resume_filename: str,
    jd_filename: str,
    db_resume_id: int,
) -> str:
    """Store resume + JD text for future JD matching.  Returns doc_id."""
    col = _get_collection(CHROMA_RESUME_COLLECTION)
    doc_id = f"resume_{user_id}_{db_resume_id}_{uuid.uuid4().hex[:8]}"
    combined_text = (
        f"RESUME:\n{resume_text}\n\n"
        f"JOB DESCRIPTION:\n{jd_text}\n\n"
        f"SCORE: {score}\n"
        f"REMARKS: {json.dumps(remarks)}"
    )
    col.add(
        documents=[combined_text],
        metadatas=[{
            "user_id": str(user_id),
            "resume_filename": resume_filename,
            "jd_filename": jd_filename,
            "score": str(score),
            "db_resume_id": str(db_resume_id),
        }],
        ids=[doc_id],
    )
    return doc_id


def match_resumes_to_jd(jd_text: str, n_results: int = 5) -> list[dict]:
    """Given a JD text, find best-matching stored resumes."""
    col = _get_collection(CHROMA_RESUME_COLLECTION)
    results = col.query(query_texts=[jd_text], n_results=n_results)
    matches = []
    if results and results["ids"]:
        for i, doc_id in enumerate(results["ids"][0]):
            matches.append({
                "doc_id": doc_id,
                "metadata": results["metadatas"][0][i],
                "distance": results["distances"][0][i],
                "document_snippet": results["documents"][0][i][:500],
            })
    return matches


# ─── Communication Assessment Store ──────────────────────────────────────────

def store_comm_assessment(
    user_id: int,
    session_id: int,
    category: str,
    topic: str,
    conversation_summary: str,
    evaluation: dict,
    overall_score: float,
) -> str:
    col = _get_collection(CHROMA_COMM_COLLECTION)
    doc_id = f"comm_{user_id}_{session_id}_{uuid.uuid4().hex[:8]}"
    text = (
        f"Category: {category}\nTopic: {topic}\n"
        f"Summary: {conversation_summary}\n"
        f"Evaluation: {json.dumps(evaluation)}\nScore: {overall_score}"
    )
    col.add(
        documents=[text],
        metadatas=[{
            "user_id": str(user_id),
            "session_id": str(session_id),
            "category": category,
            "topic": topic,
            "overall_score": str(overall_score),
        }],
        ids=[doc_id],
    )
    return doc_id


def get_user_comm_history(user_id: int, query: str = "communication assessment", category: str | None = None, n: int = 5) -> list[dict]:
    col = _get_collection(CHROMA_COMM_COLLECTION)
    where = {"user_id": str(user_id)}
    if category:
        where["category"] = category
    results = col.query(
        query_texts=[query],
        n_results=n,
        where=where,
    )
    out = []
    if results and results["ids"]:
        for i, doc_id in enumerate(results["ids"][0]):
            out.append({
                "doc_id": doc_id,
                "metadata": results["metadatas"][0][i],
                "snippet": results["documents"][0][i][:400],
            })
    return out


# ─── DSA Progress Store ───────────────────────────────────────────────────────

def store_dsa_attempt(
    user_id: int,
    progress_id: int,
    question_title: str,
    category: str,
    difficulty: str,
    user_code: str,
    is_correct: bool,
    code_review: str,
) -> str:
    col = _get_collection(CHROMA_DSA_COLLECTION)
    doc_id = f"dsa_{user_id}_{progress_id}_{uuid.uuid4().hex[:8]}"
    text = (
        f"Question: {question_title} [{category} / {difficulty}]\n"
        f"Correct: {is_correct}\n"
        f"Code:\n{user_code}\n"
        f"Review: {code_review}"
    )
    col.add(
        documents=[text],
        metadatas=[{
            "user_id": str(user_id),
            "progress_id": str(progress_id),
            "category": category,
            "difficulty": difficulty,
            "is_correct": str(is_correct),
        }],
        ids=[doc_id],
    )
    return doc_id


def get_user_dsa_history(user_id: int, n: int = 20) -> list[dict]:
    col = _get_collection(CHROMA_DSA_COLLECTION)
    results = col.query(
        query_texts=["dsa problem solving progress"],
        n_results=n,
        where={"user_id": str(user_id)},
    )
    out = []
    if results and results["ids"]:
        for i, doc_id in enumerate(results["ids"][0]):
            out.append({
                "doc_id": doc_id,
                "metadata": results["metadatas"][0][i],
                "snippet": results["documents"][0][i][:300],
            })
    return out

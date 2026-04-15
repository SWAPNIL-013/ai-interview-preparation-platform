import os
from backend.services import chroma_service


def test_chroma_resume_store_and_match(tmp_path, monkeypatch):
    monkeypatch.setattr(chroma_service, "CHROMA_PERSIST_DIR", str(tmp_path))
    monkeypatch.setattr(chroma_service, "_client", None)

    doc_id = chroma_service.store_resume(
        user_id=1,
        resume_text="Software engineer with Python experience.",
        jd_text="Hiring a Python software engineer.",
        remarks={"skills_match": {"score": 25, "out_of": 30}},
        score=88,
        resume_filename="resume.pdf",
        jd_filename="job.pdf",
        db_resume_id=1,
    )

    assert doc_id.startswith("resume_1_1_")

    matches = chroma_service.match_resumes_to_jd("Looking for a Python engineer", n_results=1)
    assert len(matches) == 1
    assert matches[0]["metadata"]["db_resume_id"] == "1"


def test_chroma_comm_and_dsa_history(tmp_path, monkeypatch):
    monkeypatch.setattr(chroma_service, "CHROMA_PERSIST_DIR", str(tmp_path))
    monkeypatch.setattr(chroma_service, "_client", None)

    comm_id = chroma_service.store_comm_assessment(
        user_id=1,
        session_id=10,
        category="general",
        topic="Self Introduction",
        conversation_summary="Candidate talked about goals.",
        evaluation={"overall_score": 75},
        overall_score=75,
    )
    assert comm_id.startswith("comm_1_10_")

    dsa_id = chroma_service.store_dsa_attempt(
        user_id=1,
        progress_id=11,
        question_title="Sum of Digits",
        category="Math",
        difficulty="easy",
        user_code="def sum_of_digits(n): return sum(int(d) for d in str(n))",
        is_correct=True,
        code_review="Good solution.",
    )
    assert dsa_id.startswith("dsa_1_11_")

    history = chroma_service.get_user_comm_history(user_id=1, n=1)
    assert len(history) >= 1

    dsa_history = chroma_service.get_user_dsa_history(user_id=1, n=1)
    assert len(dsa_history) >= 1

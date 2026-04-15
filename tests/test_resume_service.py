from backend.services.resume_service import extract_text, run_resume_pipeline


def test_extract_text_decodes_utf8():
    data = "Hello World".encode("utf-8")
    assert extract_text(data, "note.txt") == "Hello World"


def test_run_resume_pipeline_uses_llm(monkeypatch):
    monkeypatch.setattr("backend.services.resume_service.extract_resume_json", lambda text: {"name": "Alice"})
    monkeypatch.setattr("backend.services.resume_service.extract_jd_json", lambda text: {"job_title": "Engineer"})
    monkeypatch.setattr(
        "backend.services.resume_service.compare_and_score",
        lambda resume_json, jd_json: {
            "overall_score": 82,
            "grade": "A-",
            "section_scores": {},
            "strengths": ["Well structured"],
            "weaknesses": ["Add more metrics"],
            "suggestions": ["Include more achievements"],
            "hiring_recommendation": "Recommended",
            "summary_remark": "Strong resume for the role.",
        },
    )

    result = run_resume_pipeline(
        b"This is my resume",
        "resume.txt",
        b"This is a job description",
        "jd.txt",
    )

    assert result["resume_text"] == "This is my resume"
    assert result["jd_text"] == "This is a job description"
    assert result["score"] == 82
    assert result["resume_json"]["name"] == "Alice"
    assert result["jd_json"]["job_title"] == "Engineer"

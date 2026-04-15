from backend.services.comm_service import (
    get_topics_for_category,
    start_conversation,
    evaluate_conversation,
    build_past_session_context,
)
from database.models import CommunicationSession


def test_get_topics_for_category_general():
    topics = get_topics_for_category("general")
    assert "Self Introduction" in topics


def test_start_conversation_builds_system_prompt(monkeypatch):
    monkeypatch.setattr(
        "backend.services.comm_service.llm_chat",
        lambda messages, system="": "Hello candidate",
    )
    messages, reply, system_prompt = start_conversation("general", "Self Introduction", "No prior context")
    assert reply == "Hello candidate"
    assert messages[-1]["role"] == "assistant"
    assert "Topic: Self Introduction" in system_prompt


def test_evaluate_conversation_parses_json(monkeypatch):
    monkeypatch.setattr(
        "backend.services.comm_service.llm_json",
        lambda prompt, system="": {"overall_score": 90, "summary": "Great answers."},
    )
    messages = [{"role": "assistant", "content": "Q1"}, {"role": "user", "content": "A1"}]
    evaluation = evaluate_conversation(messages, "general", "Self Introduction")
    assert evaluation["overall_score"] == 90
    assert evaluation["summary"] == "Great answers."


def test_build_past_session_context_includes_weak_questions(db_session):
    session = CommunicationSession(
        user_id=1,
        category="general",
        topic="Sample Topic",
        conversation={"messages": []},
        evaluation={
            "overall_score": 65,
            "summary": "Needs improvement",
            "question_feedback": [
                {"question": "Tell me about yourself", "answer_quality": "average", "score": 5}
            ],
        },
    )
    db_session.add(session)
    db_session.commit()

    context = build_past_session_context(db_session, 1, "general")
    assert "Previous sessions in this category" in context
    assert "Tell me about yourself" in context

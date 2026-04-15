"""
Communication Assessment Service
- Manages multi-turn interview conversations
- Evaluates English, grammar, fluency, and communication skills
- Generates questions per category
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

import json
from datetime import datetime
from sqlalchemy.orm import Session
from database.models import CommunicationSession
from backend.services.llm_service import llm_chat, llm_json

CATEGORY_CONTEXTS = {
    "general": "General conversation and personality assessment",
    "hr_round": "HR round focusing on behavioral questions, past experiences, strengths, weaknesses, and cultural fit",
    "basic_interview": "Basic technical interview with fundamental concepts and problem-solving approach",
}

SYSTEM_PROMPT = """
You are an experienced interviewer conducting a {category} interview.
Context: {context}
Topic: {topic}

{past_context}
Your role:
1. Ask ONE focused question at a time
2. React naturally to the candidate's answers (follow up, probe, appreciate good answers)
3. Keep the conversation flowing like a real interview
4. After ~8-10 exchanges, naturally wrap up

Rules:
- Be professional but friendly
- Ask follow-up questions when answers are vague
- Acknowledge good answers positively
- If performance in past sessions was weak, repeat or rephrase important questions
- If performance was strong, introduce different but related questions
- Mention past improvement or “last time you answered X, now let’s focus on improving…” when applicable
- Do not evaluate yet — just have the conversation
- Keep each response concise (2-4 sentences max)

Start with a warm greeting and your first question.
"""

EVALUATION_PROMPT = """
You are an expert communication evaluator. Analyze the following interview conversation and provide a detailed evaluation.

CONVERSATION:
{conversation}

CATEGORY: {category}
TOPIC: {topic}

Return ONLY a valid JSON:
{{
  "overall_score": <0-100>,
  "grammar_score": <0-100>,
  "fluency_score": <0-100>,
  "vocabulary_score": <0-100>,
  "confidence_score": <0-100>,
  "relevance_score": <0-100>,
  "detailed_feedback": {{
    "grammar": "specific grammar observations",
    "fluency": "fluency and pace observations",
    "vocabulary": "vocabulary range observations",
    "content_quality": "how well they answered the questions",
    "communication_style": "overall style assessment"
  }},
  "question_feedback": [
    {{"question": "...", "answer_quality": "well answered|average|badly answered", "score": <0-10>}}
  ],
  "strengths": ["strength 1", "strength 2"],
  "areas_to_improve": ["area 1", "area 2"],
  "sample_better_answers": [
    {{"question": "...", "better_answer": "..."}}
  ],
  "overall_grade": "<Excellent|Good|Average|Needs Improvement|Poor>",
  "summary": "2-3 sentence overall assessment"
}}
"""

TOPIC_SUGGESTIONS = {
    "general": [
        "Self Introduction", "Hobbies & Interests", "Career Goals",
        "Teamwork & Collaboration", "Leadership Experience",
    ],
    "hr_round": [
        "Tell Me About Yourself", "Strengths & Weaknesses", "Why This Company",
        "Conflict Resolution", "Future Goals", "Work-Life Balance",
    ],
    "basic_interview": [
        "Problem Solving Approach", "Technical Background", "Project Experience",
        "Learning & Adaptability", "Software Development Practices",
    ],
}


def get_topics_for_category(category: str) -> list[str]:
    return TOPIC_SUGGESTIONS.get(category, ["General Interview"])


def build_past_session_context(db: Session, user_id: int, category: str, n: int = 3) -> str:
    sessions = db.query(CommunicationSession).filter(
        CommunicationSession.user_id == user_id,
        CommunicationSession.category == category,
        CommunicationSession.evaluation != None,
    ).order_by(CommunicationSession.created_at.desc()).limit(n).all()

    if not sessions:
        return "No prior sessions in this category."

    lines = ["Previous sessions in this category:"]
    for idx, session in enumerate(sessions, start=1):
        evaluation = session.evaluation or {}
        if isinstance(evaluation, str):
            try:
                evaluation = json.loads(evaluation)
            except json.JSONDecodeError:
                evaluation = {}

        score = evaluation.get("overall_score", "N/A")
        summary = evaluation.get("summary", "No summary available.")
        lines.append(f"{idx}. Score: {score}. Summary: {summary}")

        weak_questions = []
        for feedback in evaluation.get("question_feedback", []) or []:
            if isinstance(feedback, dict):
                q_score = feedback.get("score", 0) or 0
                quality = str(feedback.get("answer_quality", "")).lower()
                if q_score < 7 or quality in ("badly answered", "average"):
                    weak_questions.append(
                        f"{feedback.get('question', 'Unknown question')} (score: {q_score})"
                    )
        if weak_questions:
            lines.append("   Weakly answered questions: " + "; ".join(weak_questions))

    lines.append(
        "If weak questions were identified, repeat or rephrase them for improvement."
        " If prior performance was strong, introduce related but different questions and mention progress."
    )
    return "\n".join(lines)


def start_conversation(category: str, topic: str, past_context: str = "") -> tuple[list[dict], str]:
    """
    Start a new interview conversation.
    Returns (messages, first_message_from_interviewer).
    """
    system = SYSTEM_PROMPT.format(
        category=category,
        context=CATEGORY_CONTEXTS.get(category, ""),
        topic=topic,
        past_context=past_context,
    )
    messages = [{"role": "user", "content": f"Start the {category} interview on topic: {topic}"}]
    reply = llm_chat(messages, system=system)
    messages.append({"role": "assistant", "content": reply})
    return messages, reply, system


def continue_conversation(
    messages: list[dict],
    user_response: str,
    system: str,
) -> tuple[list[dict], str]:
    """
    Continue the conversation with the candidate's response.
    Returns (updated_messages, interviewer_reply).
    """
    messages.append({"role": "user", "content": user_response})
    reply = llm_chat(messages, system=system)
    messages.append({"role": "assistant", "content": reply})
    return messages, reply


def evaluate_conversation(messages: list[dict], category: str, topic: str) -> dict:
    """Evaluate the full conversation and return structured feedback."""
    # Format conversation for evaluation
    conv_text = ""
    for m in messages:
        role = "Interviewer" if m["role"] == "assistant" else "Candidate"
        conv_text += f"\n{role}: {m['content']}\n"

    prompt = EVALUATION_PROMPT.format(
        conversation=conv_text[:6000],
        category=category,
        topic=topic,
    )
    return llm_json(prompt)


def get_conversation_summary(messages: list[dict]) -> str:
    """Get a short text summary of the conversation for RAG storage."""
    user_msgs = [m["content"] for m in messages if m["role"] == "user"]
    return " | ".join(user_msgs[:5])

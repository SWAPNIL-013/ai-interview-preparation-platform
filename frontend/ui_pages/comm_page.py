"""
Communication Assessment Page
- Interactive one-on-one interview with AI
- TTS via backend provider ("elevenlabs" / "edge") or browser Web Speech API
- STT via audio file upload → /comm/stt  OR  type answer manually
- RAG-aware: past session weak areas fed back into new sessions
"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from frontend.utils.api_client import api_get, api_post
from config.config import TTS_PROVIDER

CATEGORIES = {
    "general":        "🗣️ General Communication",
    "hr_round":       "👔 HR Round",
    "basic_interview":"💼 Basic Interview",
}
CATEGORY_DESC = {
    "general":        "Tests overall communication skills, personality, and conversational English.",
    "hr_round":       "Behavioral questions: strengths, weaknesses, team fit, goals.",
    "basic_interview":"Fundamental concepts, problem-solving approach, technical background.",
}


# ── TTS helpers ───────────────────────────────────────────────────────────────

def _browser_tts_html(text: str) -> str:
    """Return an HTML snippet that uses the browser's built-in speech synthesis."""
    safe = text.replace("\\", "\\\\").replace("'", "\\'").replace("\n", " ")[:600]
    return f"""
    <script>
    (function() {{
        if (!window.speechSynthesis) return;
        window.speechSynthesis.cancel();
        var u = new SpeechSynthesisUtterance('{safe}');
        u.lang = 'en-US'; u.rate = 0.92; u.pitch = 1.05;
        window.speechSynthesis.speak(u);
    }})();
    </script>
    """


def _play_tts(text: str):
    """Play TTS for the given text. Uses ElevenLabs if configured, else browser."""
    if not st.session_state.get("tts_enabled", True):
        return

    # Only re-generate when text actually changes
    if st.session_state.get("_last_tts_text") == text:
        # Re-play cached audio if available
        b64 = st.session_state.get("_last_tts_b64")
        if b64:
            st.components.v1.html(
                f"<audio autoplay src='data:audio/mpeg;base64,{b64}'></audio>", height=0
            )
        else:
            st.components.v1.html(_browser_tts_html(text), height=0)
        return

    st.session_state["_last_tts_text"] = text
    st.session_state["_last_tts_b64"] = None

    if TTS_PROVIDER.lower() in {"elevenlabs", "edge"}:
        result = api_post("/comm/tts", json={"text": text})
        if result and result.get("audio_base64"):
            b64 = result["audio_base64"]
            st.session_state["_last_tts_b64"] = b64
            st.components.v1.html(
                f"<audio autoplay src='data:audio/mpeg;base64,{b64}'></audio>", height=0
            )
            return
        # Fall through to browser TTS if ElevenLabs fails

    st.components.v1.html(_browser_tts_html(text), height=0)


# ── Page entry ────────────────────────────────────────────────────────────────

def show():
    st.title("🎙️ Communication Assessment")
    st.markdown("Practice interviews with real-time AI feedback on English, grammar, and fluency.")

    # Session state defaults
    for key, default in [
        ("comm_session_id",       None),
        ("comm_messages",         []),
        ("comm_category",         None),
        ("comm_topic",            None),
        ("comm_evaluated",        False),
        ("tts_enabled",           True),
        ("comm_audio_file_name",  None),
        ("comm_audio_transcript", ""),
        ("_last_tts_text",        None),
        ("_last_tts_b64",         None),
    ]:
        if key not in st.session_state:
            st.session_state[key] = default

    view = st.radio(
        "Choose view",
        options=["🎤 New Session", "📜 Past Sessions"],
        horizontal=True,
        label_visibility="collapsed",
        key="comm_view_mode",
    )

    if view == "🎤 New Session":
        if st.session_state.comm_session_id is None:
            _setup()
        else:
            _active_session()
    else:
        _history()


# ── Setup screen ──────────────────────────────────────────────────────────────

def _setup():
    st.markdown("### 🚀 Start a New Interview Session")

    col1, col2 = st.columns(2)
    with col1:
        category = st.selectbox(
            "Select Category",
            options=list(CATEGORIES.keys()),
            format_func=lambda k: CATEGORIES[k],
            key="setup_category",
        )
        st.info(CATEGORY_DESC[category])

    with col2:
        topics_data = api_get(f"/comm/topics/{category}")
        topics = topics_data.get("topics", ["General"]) if topics_data else ["General"]
        topic = st.selectbox("Select Topic", options=topics, key="setup_topic")
        st.session_state.tts_enabled = st.toggle(
            "🔊 Enable Voice (TTS)", value=st.session_state.tts_enabled,
            help="Interviewer speaks questions aloud"
        )

    # Show past performance for this category
    history_data = api_get(f"/comm/category-history/{category}")
    if history_data and history_data.get("sessions"):
        st.markdown("### 🕘 Recent Performance in This Category")
        for h in history_data["sessions"]:
            with st.expander(f"📅 {h['created_at'][:10]} — {h.get('topic','')} | Score: {h.get('overall_score','N/A')}/100"):
                if h.get("summary"):
                    st.info(h["summary"])
                if h.get("weak_questions"):
                    st.markdown("**Weakly answered:**")
                    for w in h["weak_questions"]:
                        st.warning(f"- {w['question']}  *(score {w['score']}/10)*")
        st.info("ℹ️ The AI interviewer will revisit weak areas from past sessions.")
        st.markdown("---")

    col_desc, col_btn = st.columns([3, 1])
    with col_desc:
        st.markdown(f"""
        **Session will include:**
        - 🤖 One-on-one conversation (~8–10 turns)
        - 🎯 **{CATEGORIES[category]}** → *{topic}*
        - 📊 Evaluation: grammar, fluency, vocabulary, confidence
        """)
    with col_btn:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("▶️ Start Session", type="primary", use_container_width=True):
            with st.spinner("Starting session..."):
                result = api_post("/comm/start", json={"category": category, "topic": topic})
            if result:
                st.session_state.comm_session_id = result["session_id"]
                st.session_state.comm_category   = category
                st.session_state.comm_topic      = topic
                st.session_state.comm_evaluated  = False
                st.session_state.comm_messages   = [
                    {"role": "assistant", "content": result["interviewer_message"]}
                ]
                st.session_state._last_tts_text  = None
                st.session_state._last_tts_b64   = None
                st.rerun()


# ── Active session screen ─────────────────────────────────────────────────────

def _active_session():
    cat_label = CATEGORIES.get(st.session_state.comm_category, "Interview")
    st.markdown(f"### {cat_label} — *{st.session_state.comm_topic}*")

    col_info, col_tts, col_end = st.columns([4, 1, 1])
    with col_info:
        turn = len([m for m in st.session_state.comm_messages if m["role"] == "user"])
        st.caption(f"Session #{st.session_state.comm_session_id} | Turn {turn}/10")
    with col_tts:
        st.session_state.tts_enabled = st.toggle("🔊 Voice", value=st.session_state.tts_enabled, key="tts_toggle")
    with col_end:
        end_clicked = st.button("⏹ End & Evaluate", type="secondary", use_container_width=True)

    st.markdown("---")

    # Render chat history
    for msg in st.session_state.comm_messages:
        if msg["role"] == "assistant":
            with st.chat_message("assistant", avatar="🤖"):
                st.markdown(msg["content"])
        else:
            with st.chat_message("user", avatar="👤"):
                st.markdown(msg["content"])

    # TTS for latest interviewer message
    if st.session_state.comm_messages:
        last = st.session_state.comm_messages[-1]
        if last["role"] == "assistant":
            _play_tts(last["content"])

    # End & evaluate
    if end_clicked:
        if len([m for m in st.session_state.comm_messages if m["role"] == "user"]) == 0:
            st.warning("Please answer at least one question before evaluating.")
        else:
            with st.spinner("🤖 Evaluating your communication skills..."):
                result = api_post("/comm/evaluate", json={"session_id": st.session_state.comm_session_id})
            if result:
                st.session_state.comm_evaluation = result["evaluation"]
                st.session_state.comm_evaluated  = True
                st.rerun()
        return

    # Show evaluation
    if st.session_state.comm_evaluated and "comm_evaluation" in st.session_state:
        _display_evaluation(st.session_state.comm_evaluation)
        if st.button("🔄 Start New Session"):
            _reset_session()
            st.rerun()
        return

    # ── Answer input ──────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("**Your Answer:**")

    answer_tabs = st.tabs(["⌨️ Type Answer", "🎤 Upload Audio"])

    with answer_tabs[0]:
        typed = st.text_area("Type your answer here:", height=130, key="typed_answer_input")
        if st.button("Submit Typed Answer", type="primary", key="submit_typed"):
            if typed.strip():
                _send_answer(typed.strip())
            else:
                st.warning("Please type something first.")

    with answer_tabs[1]:
        audio_file = st.file_uploader(
            "Upload your spoken answer (wav / mp3 / m4a / webm)",
            type=["wav", "mp3", "m4a", "webm", "ogg"],
            key="audio_upload",
        )
        if audio_file:
            # Only transcribe when a new file is uploaded
            if st.session_state.comm_audio_file_name != audio_file.name:
                with st.spinner("🔄 Transcribing audio..."):
                    result = api_post("/comm/stt", files={"file": (audio_file.name, audio_file.getvalue(), audio_file.type)})
                if result and result.get("text"):
                    st.session_state.comm_audio_transcript = result["text"]
                    st.session_state.comm_audio_file_name  = audio_file.name
                else:
                    st.error("Transcription failed. Try a different file or type your answer.")
                    st.session_state.comm_audio_transcript = ""

            if st.session_state.comm_audio_transcript:
                st.markdown("**Transcribed:**")
                st.info(st.session_state.comm_audio_transcript)
                if st.button("Submit Transcribed Answer", type="secondary", key="submit_audio"):
                    _send_answer(st.session_state.comm_audio_transcript)


def _send_answer(answer: str):
    st.session_state.comm_messages.append({"role": "user", "content": answer})
    with st.spinner("Interviewer is thinking..."):
        result = api_post("/comm/respond", json={
            "session_id":    st.session_state.comm_session_id,
            "user_response": answer,
        })
    if result:
        reply = result["interviewer_message"]
        st.session_state.comm_messages.append({"role": "assistant", "content": reply})
        # Reset TTS cache so new message is spoken
        st.session_state._last_tts_text = None
        st.session_state._last_tts_b64  = None

        turn_count = result.get("turn_count", 0)
        if turn_count >= 10:
            st.info("💡 Session is wrapping up. Click **End & Evaluate** to see results.")

    # Clear audio state after send
    st.session_state.comm_audio_transcript = ""
    st.session_state.comm_audio_file_name  = None
    st.rerun()


# ── Evaluation display ────────────────────────────────────────────────────────

def _display_evaluation(evaluation: dict):
    st.markdown("---")
    st.markdown("## 📊 Communication Assessment Report")

    metrics = [
        ("Overall",    evaluation.get("overall_score",    0)),
        ("Grammar",    evaluation.get("grammar_score",    0)),
        ("Fluency",    evaluation.get("fluency_score",    0)),
        ("Vocabulary", evaluation.get("vocabulary_score", 0)),
        ("Confidence", evaluation.get("confidence_score", 0)),
    ]
    cols = st.columns(5)
    for col, (label, val) in zip(cols, metrics):
        icon = "🟢" if val >= 80 else "🟡" if val >= 60 else "🔴"
        col.metric(label, f"{icon} {val}/100")

    st.markdown("### 📈 Skill Breakdown")
    for label, val in metrics[1:]:
        st.progress(int(val) / 100, text=f"{label}: {val}%")

    grade = evaluation.get("overall_grade", "N/A")
    grade_icon = {"Excellent":"🟢","Good":"🔵","Average":"🟡","Needs Improvement":"🟠","Poor":"🔴"}.get(grade,"⚪")
    st.markdown(f"### {grade_icon} Grade: **{grade}**")

    detailed = evaluation.get("detailed_feedback", {})
    if detailed:
        st.markdown("### 🔍 Detailed Feedback")
        c1, c2 = st.columns(2)
        with c1:
            for k in ["grammar", "fluency", "vocabulary"]:
                if detailed.get(k):
                    st.markdown(f"**{k.title()}:** {detailed[k]}")
        with c2:
            for k in ["content_quality", "communication_style"]:
                if detailed.get(k):
                    st.markdown(f"**{k.replace('_',' ').title()}:** {detailed[k]}")

    c1, c2 = st.columns(2)
    with c1:
        st.markdown("### ✅ Strengths")
        for s in evaluation.get("strengths", []):
            st.success(f"✓ {s}")
    with c2:
        st.markdown("### 🎯 Areas to Improve")
        for a in evaluation.get("areas_to_improve", []):
            st.warning(f"→ {a}")

    q_feedback = evaluation.get("question_feedback", [])
    if q_feedback:
        with st.expander("📋 Question-by-Question Feedback"):
            for qf in q_feedback:
                quality = qf.get("answer_quality","N/A")
                score   = qf.get("score","N/A")
                icon = "✅" if str(quality).lower() == "well answered" else "⚠️" if str(quality).lower() == "average" else "❌"
                st.markdown(f"{icon} **{qf.get('question','')}** — {quality} ({score}/10)")

    samples = evaluation.get("sample_better_answers", [])
    if samples:
        with st.expander("💡 Sample Better Answers"):
            for sa in samples:
                st.markdown(f"**Q:** {sa.get('question','')}")
                st.info(f"**Better Answer:** {sa.get('better_answer','')}")
                st.markdown("---")

    if evaluation.get("summary"):
        st.markdown("### 📝 Summary")
        st.info(evaluation["summary"])


# ── History tab ───────────────────────────────────────────────────────────────

def _history():
    st.markdown("### 📜 Past Communication Sessions")
    sessions = api_get("/comm/sessions")
    if not sessions:
        st.info("No sessions yet. Start a new assessment!")
        return

    for s in sessions:
        score = s.get("overall_score")
        icon  = "✅" if s.get("evaluated") else "⏳"
        label = (
            f"{icon} {CATEGORIES.get(s['category'], s['category'])} — "
            f"{s.get('topic', '')} | "
            f"Score: {score if score else 'Not evaluated'} | "
            f"{s['created_at'][:10]}"
        )
        with st.expander(label):
            c1, c2 = st.columns(2)
            c1.markdown(f"**Category:** {s['category']}")
            c2.markdown(f"**Score:** {score}/100" if score else "Not evaluated yet")

            if s.get("summary"):
                st.markdown("**Session Summary:**")
                st.info(s["summary"])

            if s.get("weak_questions"):
                st.markdown("**Weakly Answered Questions:**")
                for w in s["weak_questions"]:
                    st.warning(f"- {w['question']} (score {w['score']}/10)")

            if s.get("evaluated"):
                # Fetch full detail safely
                detail_data = api_get(f"/comm/session/{s['id']}")
                if detail_data:
                    msgs = detail_data.get("messages", [])
                    if msgs:
                        with st.expander("📄 View Transcript"):
                            for m in msgs:
                                role_icon = "🤖" if m["role"] == "assistant" else "👤"
                                role_name = "Interviewer" if m["role"] == "assistant" else "You"
                                st.markdown(f"{role_icon} **{role_name}:** {m['content']}")

                    eval_data = detail_data.get("evaluation") or {}
                    if eval_data:
                        q_feedback = eval_data.get("question_feedback", [])
                        if q_feedback:
                            with st.expander("📋 Question Feedback"):
                                for qf in q_feedback:
                                    quality = qf.get("answer_quality", "N/A")
                                    icon_q = "✅" if str(quality).lower() == "well answered" else "⚠️" if str(quality).lower() == "average" else "❌"
                                    st.markdown(f"{icon_q} **{qf.get('question','')}** — {quality} ({qf.get('score','N/A')}/10)")

                        if st.button(f"📊 View Full Report", key=f"full_report_{s['id']}"):
                            st.session_state[f"show_report_{s['id']}"] = True

                        if st.session_state.get(f"show_report_{s['id']}"):
                            _display_evaluation(eval_data)
            else:
                st.info("Session not yet evaluated. Resume and click **End & Evaluate**.")


# ── Reset helper ──────────────────────────────────────────────────────────────

def _reset_session():
    keys = [
        "comm_session_id","comm_messages","comm_category","comm_topic",
        "comm_evaluated","comm_evaluation","comm_audio_file_name",
        "comm_audio_transcript","_last_tts_text","_last_tts_b64",
    ]
    for k in keys:
        st.session_state.pop(k, None)
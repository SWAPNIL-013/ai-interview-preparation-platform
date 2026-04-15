"""
DSA Assessment Page
- Browse questions by category/difficulty
- Code editor + submission
- DSA Journey mode
"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from frontend.utils.api_client import api_get, api_post

DIFFICULTY_COLORS = {"easy": "🟢", "medium": "🟡", "hard": "🔴"}
DIFFICULTY_BADGE = {
    "easy": "background:#22c55e;color:white;padding:2px 8px;border-radius:12px;font-size:0.8rem;",
    "medium": "background:#f59e0b;color:white;padding:2px 8px;border-radius:12px;font-size:0.8rem;",
    "hard": "background:#ef4444;color:white;padding:2px 8px;border-radius:12px;font-size:0.8rem;",
}


def show():
    st.title("💻 DSA Assessment")
    st.markdown("Practice Data Structures & Algorithms from easy to hard, guided or freestyle.")

    if st.session_state.get("dsa_solver_mode") and "active_question_id" in st.session_state:
        _show_solver_view()
        return

    view = st.radio(
        "Choose section",
        options=["📚 Question Bank", "🗺️ DSA Journey", "📊 My Progress"],
        horizontal=True,
        label_visibility="collapsed",
        key="dsa_view_mode",
    )

    if view == "📚 Question Bank":
        _show_question_bank()
    elif view == "🗺️ DSA Journey":
        _show_journey_mode()
    else:
        _show_progress()


def _show_question_bank():
    st.markdown("### 📚 Browse Questions")

    cats_data = api_get("/dsa/categories")
    categories = cats_data.get("categories", []) if cats_data else []

    col1, col2, col3 = st.columns(3)
    with col1:
        selected_cat = st.selectbox("Category", ["All"] + categories)
    with col2:
        selected_diff = st.selectbox("Difficulty", ["All", "easy", "medium", "hard"])
    with col3:
        st.markdown("<br>", unsafe_allow_html=True)
        refresh = st.button("🔄 Refresh")

    params = {}
    if selected_cat != "All":
        params["category"] = selected_cat
    if selected_diff != "All":
        params["difficulty"] = selected_diff

    data = api_get("/dsa/questions", params=params)
    questions = data.get("questions", []) if data else []

    if not questions:
        st.info("No questions found.")
        return

    # Stats
    solved = sum(1 for q in questions if q.get("is_correct"))
    attempted = sum(1 for q in questions if q.get("status") == "attempted" and not q.get("is_correct"))
    col1, col2, col3 = st.columns(3)
    col1.metric("Total", len(questions))
    col2.metric("✅ Solved", solved)
    col3.metric("⏳ Attempted", attempted)

    st.markdown("---")

    # Group by category
    by_cat = {}
    for q in questions:
        by_cat.setdefault(q["category"], []).append(q)

    for cat, qs in by_cat.items():
        st.markdown(f"#### 📁 {cat}")
        for diff in ["easy", "medium", "hard"]:
            diff_qs = [q for q in qs if q["difficulty"] == diff]
            if diff_qs:
                with st.expander(f"{DIFFICULTY_COLORS[diff]} {diff.title()} ({len(diff_qs)} questions)"):
                    for q in diff_qs:
                        status_icon = "✅" if q.get("is_correct") else "⏳" if q.get("status") else "⬜"
                        col_t, col_d, col_a, col_btn = st.columns([4, 1, 1, 1])
                        col_t.markdown(f"{status_icon} **{q['title']}**")
                        col_d.markdown(f"<span style='{DIFFICULTY_BADGE[q['difficulty']]}'>{q['difficulty']}</span>", unsafe_allow_html=True)
                        col_a.caption(f"{q.get('attempts', 0)} attempts")
                        if col_btn.button("Solve →", key=f"solve_{q['id']}"):
                            st.session_state["active_question_id"] = q["id"]
                            st.session_state["active_question_source"] = "bank"
                            st.session_state["dsa_solver_mode"] = True
                            st.rerun()


def _show_journey_mode():
    st.markdown("### 🗺️ DSA Journey")
    st.markdown("""
    In Journey mode, the AI guides you from basics to advanced step by step.
    - Start with **Math → Easy** questions
    - Solve correctly → advance to next difficulty
    - Fail → get another question at same level
    - Complete a category → move to the next!
    """)

    next_data = api_get("/dsa/journey/next")
    if not next_data:
        return

    if next_data.get("message"):
        st.balloons()
        st.success(next_data["message"])
        return

    state = next_data.get("journey_state", {})
    question = next_data.get("question")

    # Journey state display
    col1, col2, col3 = st.columns(3)
    col1.metric("Current Category", state.get("current_category", "Math"))
    col2.metric("Current Level", state.get("current_difficulty", "easy").title())
    col3.markdown("<br>", unsafe_allow_html=True)

    # Progress map
    cats_data = api_get("/dsa/categories")
    all_cats = cats_data.get("categories", []) if cats_data else []
    cur_cat = state.get("current_category", "Math")
    if cur_cat in all_cats:
        cur_idx = all_cats.index(cur_cat)
        st.markdown("**Your Journey:**")
        cols = st.columns(len(all_cats))
        for i, cat in enumerate(all_cats):
            with cols[i]:
                if i < cur_idx:
                    st.markdown(f"✅ **{cat}**")
                elif i == cur_idx:
                    st.markdown(f"🎯 **{cat}**")
                else:
                    st.markdown(f"⬜ {cat}")

    st.markdown("---")

    if question:
        st.markdown(f"### 📝 {question['title']}")
        diff = question.get("difficulty", "easy")
        st.markdown(f"<span style='{DIFFICULTY_BADGE[diff]}'>{diff.title()}</span> | {question['category']}", unsafe_allow_html=True)
        st.markdown("---")
        _render_question_and_editor(question, source="journey")


def _show_code_editor(question_id: int):
    data = api_get(f"/dsa/question/{question_id}")
    if not data:
        return
    _render_question_and_editor(data, source="bank")


def _show_solver_view():
    q_id = st.session_state.get("active_question_id")
    if not q_id:
        st.session_state["dsa_solver_mode"] = False
        st.rerun()
        return

    top_left, top_right = st.columns([3, 1])
    with top_left:
        st.markdown("### 🧩 Solve Question")
    with top_right:
        if st.button("⬅ Back to Question Bank", use_container_width=True):
            st.session_state["dsa_solver_mode"] = False
            st.rerun()

    st.markdown("---")
    _show_code_editor(q_id)


def _render_question_and_editor(question: dict, source: str = "bank"):
    q_id = question["id"]

    # Question details
    col_q, col_e = st.columns([1, 1])

    with col_q:
        st.markdown("#### 📋 Problem Statement")
        st.markdown(question.get("description", ""))

        examples = question.get("examples", [])
        if examples:
            st.markdown("**Examples:**")
            for ex in examples:
                st.code(f"Input:  {ex.get('input', '')}\nOutput: {ex.get('output', '')}", language="text")

        if question.get("constraints"):
            st.markdown(f"**Constraints:** `{question['constraints']}`")

        tags = question.get("tags", [])
        if tags:
            st.markdown("**Tags:** " + " · ".join(f"`{t}`" for t in tags))

    with col_e:
        st.markdown("#### 💻 Your Solution")

        lang = st.selectbox("Language", ["python"], key=f"lang_{q_id}")

        prev_code = question.get("user_code") or question.get("starter_code", "")
        code = st.text_area(
            "Code Editor",
            value=prev_code,
            height=320,
            key=f"code_{q_id}",
            placeholder="Write your solution here...",
        )

        col_run, col_submit = st.columns(2)
        with col_run:
            run_clicked = st.button("▶ Run Tests", key=f"run_{q_id}", use_container_width=True)
        with col_submit:
            submit_clicked = st.button("✅ Submit", key=f"submit_{q_id}", use_container_width=True, type="primary")

        if run_clicked or submit_clicked:
            if not code.strip():
                st.error("Please write some code first!")
                return

            with st.spinner("Running your code..."):
                result = api_post("/dsa/submit", json={
                    "question_id": q_id,
                    "code": code,
                    "language": lang,
                })

            if result:
                _display_submission_result(result, q_id, source)

    # Previous review
    if question.get("previous_review"):
        with st.expander("📝 Previous Review"):
            st.info(question["previous_review"])


def _display_submission_result(result: dict, q_id: int, source: str):
    is_correct = result.get("is_correct", False)
    test_results = result.get("test_results", {})
    review = result.get("review", {})

    st.markdown("---")
    st.markdown("### 📊 Submission Results")

    if is_correct:
        st.success("✅ All tests passed! Great job!")
    else:
        st.error("❌ Some tests failed. Keep trying!")

    # Test case results
    tests = test_results.get("results", [])
    if tests:
        passed = test_results.get("passed", 0)
        total = test_results.get("total", 0)
        st.markdown(f"**Test Cases: {passed}/{total} passed**")
        for i, t in enumerate(tests):
            icon = "✅" if t.get("passed") else "❌"
            with st.expander(f"{icon} Test {i+1}"):
                col1, col2, col3 = st.columns(3)
                col1.code(f"Input:\n{t.get('input', '')}", language="text")
                col2.code(f"Expected:\n{t.get('expected', '')}", language="text")
                col3.code(f"Got:\n{t.get('got', '')}", language="text")

    # Code review
    if review:
        st.markdown("### 🔍 Code Review")
        col1, col2, col3 = st.columns(3)
        col1.metric("Time Complexity", review.get("time_complexity", "N/A"))
        col2.metric("Space Complexity", review.get("space_complexity", "N/A"))
        col3.metric("Code Quality", f"{review.get('code_quality_score', 0)}/100")

        if review.get("review"):
            st.info(f"**Analysis:** {review['review']}")

        opts = review.get("optimizations", [])
        if opts:
            st.markdown("**💡 Optimizations:**")
            for o in opts:
                st.markdown(f"- {o}")

        bugs = review.get("bugs_found", [])
        if bugs:
            st.markdown("**🐛 Bugs Found:**")
            for b in bugs:
                st.warning(f"- {b}")

        if review.get("overall_feedback"):
            st.markdown(f"**📝 Feedback:** {review['overall_feedback']}")

    # Journey advance
    if source == "journey" and is_correct:
        if st.button("➡️ Next Question", type="primary"):
            api_post("/dsa/journey/advance", json={"question_id": q_id, "is_correct": True})
            st.success("Moving to next level! 🚀")
            st.rerun()
    elif source == "journey" and not is_correct:
        if st.button("🔄 Try Another Question"):
            api_post("/dsa/journey/advance", json={"question_id": q_id, "is_correct": False})
            st.rerun()


def _show_progress():
    st.markdown("### 📊 Your DSA Progress")
    data = api_get("/dsa/progress")
    if not data:
        st.info("No progress yet. Start solving questions!")
        return

    # Overall stats
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total Questions", data.get("total_questions", 0))
    col2.metric("✅ Solved", data.get("total_solved", 0))
    col3.metric("⏳ Attempted", data.get("total_attempted", 0))
    col4.metric("Completion", f"{data.get('completion_percentage', 0)}%")

    st.progress(data.get("completion_percentage", 0) / 100)

    # Difficulty breakdown
    st.markdown("### 🎯 By Difficulty")
    diff_stats = data.get("difficulty_stats", {})
    cols = st.columns(3)
    for i, (diff, stats) in enumerate(diff_stats.items()):
        with cols[i]:
            pct = round(stats["solved"] / stats["total"] * 100, 1) if stats["total"] else 0
            st.markdown(f"{DIFFICULTY_COLORS[diff]} **{diff.title()}**")
            st.metric(f"Solved", f"{stats['solved']}/{stats['total']}")
            st.progress(pct / 100, text=f"{pct}%")

    # Category breakdown
    st.markdown("### 📁 By Category")
    cat_stats = data.get("category_stats", {})
    for cat, stats in cat_stats.items():
        pct = stats.get("percentage", 0)
        col1, col2, col3 = st.columns([3, 1, 1])
        col1.markdown(f"**{cat}**")
        col2.markdown(f"{stats['solved']}/{stats['total']}")
        col3.progress(pct / 100, text=f"{pct}%")

    # Journey state
    journey = data.get("journey_state")
    if journey:
        st.markdown("### 🗺️ Journey Status")
        col1, col2 = st.columns(2)
        col1.info(f"📍 Current Category: **{journey.get('current_category', 'N/A')}**")
        col2.info(f"🎯 Current Level: **{journey.get('current_difficulty', 'N/A').title()}**")

    # Recent activity
    recent = data.get("recent_solves", [])
    if recent:
        st.markdown("### 🕐 Recent Activity")
        for r in recent[:5]:
            icon = "✅" if r.get("is_correct") else "❌"
            tc = r.get("time_complexity", "")
            date = r.get("solved_at", "")[:10]
            st.markdown(f"{icon} Question #{r.get('question_id')} | {tc} | {date}")

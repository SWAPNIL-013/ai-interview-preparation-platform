"""
Dashboard / Overall Progress Page
"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from frontend.utils.api_client import api_get


def _metric_card(label: str, value: str, delta: str = "", color: str = "#667eea"):
    st.markdown(f"""
    <div style="
        background: linear-gradient(135deg, {color}22, {color}11);
        border: 1px solid {color}44;
        border-radius: 12px; padding: 20px; text-align: center;
        box-shadow: 0 2px 8px {color}22;
    ">
        <div style="font-size:2rem;font-weight:800;color:{color};">{value}</div>
        <div style="font-size:0.9rem;color:#888;margin-top:4px;">{label}</div>
        {"<div style='font-size:0.8rem;color:#22c55e;'>"+delta+"</div>" if delta else ""}
    </div>
    """, unsafe_allow_html=True)


def show():
    username = st.session_state.get("full_name") or st.session_state.get("username", "User")
    st.title(f"👋 Welcome back, {username}!")
    st.markdown("Here's your complete interview preparation overview.")

    # Fetch all data
    dsa_data = api_get("/dsa/progress")
    comm_sessions = api_get("/comm/sessions")
    resumes = api_get("/resume/list")

    # ── Hero stats ────────────────────────────────────────────────────────────
    st.markdown("### 📊 Your Overall Stats")
    col1, col2, col3, col4 = st.columns(4)

    dsa_solved = dsa_data.get("total_solved", 0) if dsa_data else 0
    dsa_total  = dsa_data.get("total_questions", 0) if dsa_data else 0
    comm_count = len(comm_sessions) if comm_sessions else 0
    resume_count = len(resumes) if resumes else 0

    comm_avg = 0
    if comm_sessions:
        scored = [s for s in comm_sessions if s.get("overall_score")]
        if scored:
            comm_avg = round(sum(s["overall_score"] for s in scored) / len(scored), 1)

    resume_avg = 0
    if resumes:
        scored_r = [r for r in resumes if r.get("score")]
        if scored_r:
            resume_avg = round(sum(r["score"] for r in scored_r) / len(scored_r), 1)

    with col1:
        _metric_card("DSA Problems Solved", f"{dsa_solved}/{dsa_total}", color="#667eea")
    with col2:
        _metric_card("Communication Sessions", str(comm_count), color="#f59e0b")
    with col3:
        _metric_card("Avg Comm Score", f"{comm_avg}/100" if comm_avg else "N/A", color="#22c55e")
    with col4:
        _metric_card("Resumes Screened", str(resume_count), color="#ec4899")

    st.markdown("<br>", unsafe_allow_html=True)

    # ── DSA Section ───────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 💻 DSA Progress")

    if dsa_data:
        completion = dsa_data.get("completion_percentage", 0)
        st.markdown(f"**Overall Completion: {completion}%**")
        st.progress(completion / 100)

        cat_stats = dsa_data.get("category_stats", {})
        if cat_stats:
            cols = st.columns(min(len(cat_stats), 4))
            for i, (cat, stats) in enumerate(cat_stats.items()):
                with cols[i % 4]:
                    pct = stats.get("percentage", 0)
                    color = "#22c55e" if pct == 100 else "#667eea" if pct > 50 else "#f59e0b"
                    st.markdown(f"""
                    <div style="background:{color}11;border:1px solid {color}44;border-radius:10px;padding:12px;text-align:center;margin-bottom:8px;">
                        <div style="font-weight:bold;font-size:0.85rem;">{cat}</div>
                        <div style="font-size:1.4rem;font-weight:800;color:{color};">{stats['solved']}/{stats['total']}</div>
                        <div style="font-size:0.75rem;color:#888;">{pct}%</div>
                    </div>
                    """, unsafe_allow_html=True)

        journey = dsa_data.get("journey_state")
        if journey and journey.get("current_category") != "Completed":
            st.info(f"🗺️ Journey: Currently on **{journey.get('current_category')}** → **{journey.get('current_difficulty', '').title()}**")
    else:
        st.info("No DSA activity yet. Start your journey from the DSA Assessment page!")

    # ── Communication Section ─────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 🎙️ Communication Assessment")

    if comm_sessions:
        evaluated = [s for s in comm_sessions if s.get("overall_score")]
        by_category = {}
        for s in evaluated:
            cat = s.get("category", "general")
            by_category.setdefault(cat, []).append(s.get("overall_score", 0))

        cat_labels = {
            "general": "🗣️ General",
            "hr_round": "👔 HR Round",
            "basic_interview": "💼 Basic Interview",
        }

        if by_category:
            cols = st.columns(len(by_category))
            for i, (cat, scores) in enumerate(by_category.items()):
                with cols[i]:
                    avg = round(sum(scores) / len(scores), 1)
                    color = "#22c55e" if avg >= 80 else "#f59e0b" if avg >= 60 else "#ef4444"
                    st.markdown(f"""
                    <div style="background:{color}11;border:1px solid {color}44;border-radius:10px;padding:16px;text-align:center;">
                        <div style="font-weight:bold;">{cat_labels.get(cat, cat)}</div>
                        <div style="font-size:2rem;font-weight:800;color:{color};">{avg}</div>
                        <div style="font-size:0.8rem;color:#888;">{len(scores)} session(s)</div>
                    </div>
                    """, unsafe_allow_html=True)
        else:
            st.info("Complete sessions and evaluate them to see scores here.")

        # Recent sessions
        st.markdown("**Recent Sessions:**")
        for s in comm_sessions[:3]:
            icon = "✅" if s.get("overall_score") else "⏳"
            score_txt = f"Score: {s['overall_score']}/100" if s.get("overall_score") else "Not evaluated"
            st.markdown(f"{icon} **{cat_labels.get(s['category'], s['category'])}** — {s.get('topic', '')} | {score_txt} | {s['created_at'][:10]}")
    else:
        st.info("No communication sessions yet. Practice in the Communication Assessment page!")

    # ── Resume Section ────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### 📄 Resume Screening")

    if resumes:
        scored_r = [r for r in resumes if r.get("score")]
        col1, col2, col3 = st.columns(3)
        col1.metric("Resumes Screened", len(resumes))
        col2.metric("Avg Match Score", f"{resume_avg}/100" if resume_avg else "N/A")
        best = max(scored_r, key=lambda r: r["score"]) if scored_r else None
        col3.metric("Best Score", f"{best['score']}/100" if best else "N/A")

        st.markdown("**Recent Resumes:**")
        for r in resumes[:3]:
            score = r.get("score", 0)
            icon = "🟢" if score >= 80 else "🟡" if score >= 60 else "🔴"
            st.markdown(f"{icon} **{r.get('filename', 'N/A')}** — Score: {score}/100 | JD: {r.get('jd_filename', 'N/A')} | {r['created_at'][:10]}")
    else:
        st.info("No resumes screened yet. Upload your resume in the Resume Screening page!")

    # ── Quick Actions ─────────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### ⚡ Quick Actions")
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown("""
        <div style="background:#667eea11;border:1px solid #667eea44;border-radius:12px;padding:16px;text-align:center;">
            <div style="font-size:2rem;">📄</div>
            <div style="font-weight:bold;margin:8px 0;">Screen Resume</div>
            <div style="font-size:0.85rem;color:#888;">Upload resume + JD for AI analysis</div>
        </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown("""
        <div style="background:#f59e0b11;border:1px solid #f59e0b44;border-radius:12px;padding:16px;text-align:center;">
            <div style="font-size:2rem;">🎙️</div>
            <div style="font-weight:bold;margin:8px 0;">Practice Speaking</div>
            <div style="font-size:0.85rem;color:#888;">Interactive interview with AI</div>
        </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown("""
        <div style="background:#22c55e11;border:1px solid #22c55e44;border-radius:12px;padding:16px;text-align:center;">
            <div style="font-size:2rem;">💻</div>
            <div style="font-weight:bold;margin:8px 0;">Solve DSA</div>
            <div style="font-size:0.85rem;color:#888;">Start your coding journey</div>
        </div>
        """, unsafe_allow_html=True)

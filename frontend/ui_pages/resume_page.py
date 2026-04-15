"""
Resume Screening Page
"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from frontend.utils.api_client import api_post, api_get


def color_score(score):
    if score >= 80:
        return "🟢"
    elif score >= 60:
        return "🟡"
    elif score >= 40:
        return "🟠"
    return "🔴"


def show():
    st.title("📄 Resume Screening System")
    st.markdown("Upload your resume and a job description to get an AI-powered evaluation.")

    tab1, tab2, tab3 = st.tabs(["🔍 Screen Resume", "📋 My Resumes", "🎯 Match JD to Resumes"])

    # ── Tab 1: Screen ─────────────────────────────────────────────────────────
    with tab1:
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("#### 📄 Upload Resume")
            resume_file = st.file_uploader("Resume (PDF or DOCX)", type=["pdf", "docx"], key="resume_upload")
        with col2:
            st.markdown("#### 📋 Upload Job Description")
            jd_file = st.file_uploader("Job Description (PDF or DOCX)", type=["pdf", "docx"], key="jd_upload")

        if st.button("🚀 Analyze Resume", use_container_width=True, type="primary",
                      disabled=not (resume_file and jd_file)):
            with st.spinner("🤖 AI is analyzing your resume... this may take 30-60 seconds"):
                files = {
                    "resume_file": (resume_file.name, resume_file.getvalue(), resume_file.type),
                    "jd_file": (jd_file.name, jd_file.getvalue(), jd_file.type),
                }
                result = api_post("/resume/screen", files=files)

            if result:
                st.session_state["last_resume_result"] = result
                st.success("✅ Analysis complete!")

        if "last_resume_result" in st.session_state:
            _display_resume_result(st.session_state["last_resume_result"])

    # ── Tab 2: My Resumes ─────────────────────────────────────────────────────
    with tab2:
        st.markdown("#### 📋 Your Resume History")
        resumes = api_get("/resume/list")
        if resumes:
            if not resumes:
                st.info("No resumes uploaded yet.")
            else:
                for r in resumes:
                    with st.expander(
                        f"{color_score(r['score'] or 0)} **{r['filename']}** — Score: {r['score'] or 'N/A'}/100 | {r['created_at'][:10]}"
                    ):
                        col1, col2, col3 = st.columns(3)
                        col1.metric("Score", f"{r['score']}/100" if r['score'] else "N/A")
                        col2.markdown(f"**JD:** {r['jd_filename']}")
                        col3.markdown(f"**Candidate:** {r.get('name', 'Swapnil Shete')}")

                        if st.button(f"View Full Report", key=f"view_{r['id']}"):
                            detail = api_get(f"/resume/{r['id']}")
                            if detail:
                                _display_resume_result({"evaluation": {
                                    "overall_score": detail["score"],
                                    "section_scores": detail["remarks"],
                                    "suggestions": detail["suggestions"],
                                }, "resume_json": detail["resume_json"], "jd_json": detail["jd_json"]})

    # ── Tab 3: Match JD ───────────────────────────────────────────────────────
    with tab3:
        st.markdown("#### 🎯 Find Matching Resumes for a JD")
        st.info("Upload a Job Description to find the best matching resumes from your stored database.")

        match_jd = st.file_uploader("Upload JD to Match", type=["pdf", "docx"], key="match_jd")
        n_results = st.slider("Number of results", 1, 10, 5)

        if st.button("🔍 Find Matches", disabled=not match_jd):
            with st.spinner("Searching resume database..."):
                files = {"jd_file": (match_jd.name, match_jd.getvalue(), match_jd.type)}
                result = api_post("/resume/match-jd", files=files, data={"n_results": str(n_results)})

            if result:
                matches = result.get("matches", [])
                if not matches:
                    st.warning("No matching resumes found in database.")
                else:
                    st.success(f"Found {len(matches)} matching resumes!")
                    for i, m in enumerate(matches, 1):
                        similarity = round((1 - m.get("distance", 1)) * 100, 1)
                        with st.expander(f"#{i} {m.get('candidate_name','Unknown')} — {m.get('filename','N/A')} | Match: {similarity}%"):
                            col1, col2, col3 = st.columns(3)
                            col1.metric("Resume Score", f"{m.get('score', 0)}/100")
                            col2.metric("Similarity", f"{similarity}%")
                            col3.markdown(f"**JD:** {m.get('jd_filename', 'N/A')}")


def _display_resume_result(result: dict):
    evaluation = result.get("evaluation", {})
    resume_json = result.get("resume_json", {})
    jd_json = result.get("jd_json", {})

    score = evaluation.get("overall_score", 0)

    st.markdown("---")
    st.markdown("## 📊 Analysis Report")

    # Overall Score
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Overall Score", f"{score}/100")
    col2.metric("Grade", evaluation.get("grade", "N/A"))
    col3.metric("Recommendation", evaluation.get("hiring_recommendation", "N/A"))
    col4.metric("Candidate", resume_json.get("name", "Swapnil Shete"))

    # Score Bar
    score_color = "#22c55e" if score >= 80 else "#f59e0b" if score >= 60 else "#ef4444"
    st.markdown(f"""
    <div style="background:#1e1e2e;border-radius:12px;padding:16px;margin:16px 0;">
        <div style="display:flex;justify-content:space-between;margin-bottom:8px;">
            <span style="font-weight:bold;color:white;">Match Score</span>
            <span style="font-weight:bold;color:{score_color};">{score}%</span>
        </div>
        <div style="background:#333;border-radius:8px;height:12px;">
            <div style="background:{score_color};width:{score}%;height:12px;border-radius:8px;transition:width 1s;"></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Section Scores
    section_scores = evaluation.get("section_scores", {})
    if section_scores:
        st.markdown("### 📈 Section-wise Analysis")
        cols = st.columns(len(section_scores))
        for i, (section, data) in enumerate(section_scores.items()):
            with cols[i]:
                sec_score = data.get("score", 0)
                out_of = data.get("out_of", 100)
                pct = round(sec_score / out_of * 100) if out_of else 0
                label = section.replace("_", " ").title()
                st.metric(label, f"{sec_score}/{out_of}")
                st.progress(pct / 100)
                if data.get("remarks"):
                    st.caption(data["remarks"][:100])
                if data.get("matched"):
                    st.markdown("**✅ Matched:** " + ", ".join(data["matched"][:5]))
                if data.get("missing"):
                    st.markdown("**❌ Missing:** " + ", ".join(data["missing"][:5]))

    # Two columns: strengths vs weaknesses
    # col_s, col_w = st.columns(2)
    # with col_s:
    #     st.markdown("### ✅ Strengths")
    #     for s in evaluation.get("strengths", []):
    #         st.markdown(f"- {s}")

    # with col_w:
    #     st.markdown("### ⚠️ Areas to Improve")
    #     for w in evaluation.get("weaknesses", []):
    #         st.markdown(f"- {w}")

    # Suggestions
    suggestions = evaluation.get("suggestions", result.get("suggestions", []))
    if suggestions:
        st.markdown("### 💡 Actionable Suggestions")
        for i, s in enumerate(suggestions, 1):
            st.info(f"**{i}.** {s}")

    # Summary
    if evaluation.get("summary_remark"):
        st.markdown("### 📝 Summary")
        st.success(evaluation["summary_remark"])

    # Parsed JSON details
    with st.expander("👤 Candidate Profile (Extracted)"):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Name:** {resume_json.get('name', 'Swapnil Shete')}")
            st.markdown(f"**Email:** {resume_json.get('email', 'sheteswapnil13@gmail.com')}")
            st.markdown(f"**Phone:** {resume_json.get('phone', '9503547253')}")
            st.markdown(f"**Location:** {resume_json.get('location', 'Pune')}")
            st.markdown("**Skills:**")
            st.write(resume_json.get("skills", []))
        with col2:
            edu = resume_json.get("education", [])
            if edu:
                st.markdown("**Education:**")
                for e in edu:
                    st.markdown(f"- {e.get('degree', '')} @ {e.get('institution', '')} ({e.get('year', '')})")
            exp = resume_json.get("experience", [])
            if exp:
                st.markdown("**Experience:**")
                for e in exp[:3]:
                    st.markdown(f"- **{e.get('title', '')}** @ {e.get('company', '')} ({e.get('duration', '')})")

    with st.expander("📋 Job Description (Extracted)"):
        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Role:** {jd_json.get('job_title', 'N/A')}")
            st.markdown(f"**Company:** {jd_json.get('company', 'N/A')}")
            st.markdown(f"**Experience:** {jd_json.get('experience_required', 'N/A')}")
        with col2:
            st.markdown("**Required Skills:**")
            st.write(jd_json.get("required_skills", []))

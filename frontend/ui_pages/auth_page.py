"""
Login / Register page — shown only when user is not logged in.
New users must register first; login checks email/password only.
Session stores user id as access_token (no JWT).
"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from frontend.utils.api_client import login, register


def show():
    st.markdown("""
    <style>
    .brand-title {
        font-size: 3rem; font-weight: 800;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text; -webkit-text-fill-color: transparent;
        text-align: center; margin-bottom: 0.2rem;
    }
    .brand-sub { text-align:center; color:#888; font-size:1rem; margin-bottom:2rem; }
    </style>
    """, unsafe_allow_html=True)

    # Centre the form
    _, col, _ = st.columns([1, 2, 1])
    with col:
        st.markdown('<div class="brand-title">🎯 PrepAI</div>', unsafe_allow_html=True)
        st.markdown('<div class="brand-sub">Your AI-Powered Interview Coach</div>', unsafe_allow_html=True)

        tab_login, tab_register = st.tabs(["🔐 Login", "📝 Register"])

        # ── Login ─────────────────────────────────────────────────────────────
        with tab_login:
            st.markdown("#### Welcome Back!")
            with st.form("login_form", clear_on_submit=False):
                email    = st.text_input("📧 Email",    placeholder="you@example.com")
                password = st.text_input("🔑 Password", type="password", placeholder="••••••••")
                submitted = st.form_submit_button("Login →", use_container_width=True, type="primary")

            if submitted:
                if not email or not password:
                    st.error("Please fill in all fields.")
                else:
                    with st.spinner("Logging in..."):
                        result, err = login(email, password)
                    if result:
                        _set_session(result)
                        st.success(f"Welcome back, {result.get('full_name') or result.get('username')}! 🎉")
                        st.rerun()
                    else:
                        st.error(err or "Login failed.")

        # ── Register ──────────────────────────────────────────────────────────
        with tab_register:
            st.markdown("#### Create Account")
            with st.form("register_form", clear_on_submit=False):
                full_name        = st.text_input("👤 Full Name",        placeholder="John Doe")
                username         = st.text_input("🏷️ Username",         placeholder="johndoe")
                reg_email        = st.text_input("📧 Email",            placeholder="john@example.com")
                reg_password     = st.text_input("🔑 Password",         type="password", placeholder="min 6 characters")
                confirm_password = st.text_input("🔑 Confirm Password", type="password")
                submitted_reg = st.form_submit_button("Create Account →", use_container_width=True, type="primary")

            if submitted_reg:
                if not all([full_name, username, reg_email, reg_password]):
                    st.error("Please fill in all fields.")
                elif reg_password != confirm_password:
                    st.error("Passwords do not match!")
                elif len(reg_password) < 6:
                    st.error("Password must be at least 6 characters.")
                else:
                    with st.spinner("Creating your account..."):
                        result, err = register(username, reg_email, reg_password, full_name)
                    if result:
                        _set_session(result)
                        st.success(f"Account created! Welcome, {full_name}! 🎉")
                        st.rerun()
                    else:
                        st.error(err or "Registration failed.")

        st.markdown("---")
        st.markdown(
            "<p style='text-align:center;color:#555;font-size:0.8rem;'>"
            "🤖 Powered by Gemini · OpenAI · Ollama</p>",
            unsafe_allow_html=True,
        )


def _set_session(result: dict):
    st.session_state.token     = result["access_token"]
    st.session_state.user_id   = result["user_id"]
    st.session_state.username  = result["username"]
    st.session_state.email     = result["email"]
    st.session_state.full_name = result.get("full_name", "")
    st.session_state.logged_in = True
    st.session_state.current_page = "dashboard"
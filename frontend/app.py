"""
Interview Preparation Platform - Streamlit Frontend
Run: streamlit run frontend/app.py --server.port 8501
"""
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

_NAV_ITEMS = (
    ("🏠  Dashboard", "dashboard"),
    ("📄  Resume Screening", "resume"),
    ("🎙️  Communication", "communication"),
    ("💻  DSA Practice", "dsa"),
)
NAV_OPTIONS = dict(_NAV_ITEMS)


# Page config — MUST be the very first Streamlit call
st.set_page_config(
    page_title="PrepAI — Interview Preparation Platform",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Base */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Sidebar — keep visible; do not rely on hidden header for collapse control */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f0f1a 0%, #1a1a2e 100%);
    border-right: 1px solid #333;
    visibility: visible !important;
    min-width: 16rem;
}
section[data-testid="stSidebar"] * {
    color: #e0e0e0 !important;
}

/* Sidebar nav labels */
div[data-testid="stRadio"] label {
    display: flex;
    align-items: center;
    gap: 0.35rem;
    padding: 8px 10px;
    border-radius: 8px;
    margin: 2px 0;
    cursor: pointer;
    transition: background 0.2s;
}
div[data-testid="stRadio"] label:hover {
    background: rgba(102, 126, 234, 0.2);
}
/* Hide default round radio marker; label text itself is clickable. */
div[data-testid="stRadio"] label > div:first-child {
    display: none;
}

/* Metric cards */
div[data-testid="metric-container"] {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    padding: 16px;
}

/* Buttons */
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #667eea, #764ba2);
    border: none;
    border-radius: 8px;
    color: white;
    font-weight: 600;
    transition: transform 0.1s, box-shadow 0.2s;
}
.stButton > button[kind="primary"]:hover {
    transform: translateY(-1px);
    box-shadow: 0 4px 15px rgba(102,126,234,0.4);
}

/* Chat messages */
div[data-testid="chat-message-container"] {
    border-radius: 12px;
    margin: 6px 0;
}

/* Expander */
div[data-testid="stExpander"] {
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 10px;
    margin: 4px 0;
}

/* Code block */
.stCodeBlock {
    border-radius: 8px;
}

/* Hide Streamlit menu / footer only — NEVER hide header (sidebar toggle lives there) */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"] {
    background: rgba(15, 15, 26, 0.95);
}

/* Scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #1a1a2e; }
::-webkit-scrollbar-thumb { background: #667eea; border-radius: 3px; }
</style>
""", unsafe_allow_html=True)


# ── Session State Init ────────────────────────────────────────────────────────
def init_session():
    defaults = {
        "logged_in": False,
        "token": "",
        "user_id": None,
        "username": "",
        "email": "",
        "full_name": "",
        "current_page": "dashboard",
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_session()


# ── Auth Gate ─────────────────────────────────────────────────────────────────
if not st.session_state.logged_in:
    from frontend.ui_pages.auth_page import show as show_auth
    show_auth()
    st.stop()


# ── Sidebar Navigation ────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;padding:20px 0 10px;">
        <div style="font-size:2rem;">🎯</div>
        <div style="font-size:1.3rem;font-weight:800;background:linear-gradient(135deg,#667eea,#764ba2);
             -webkit-background-clip:text;-webkit-text-fill-color:transparent;">PrepAI</div>
        <div style="font-size:0.75rem;color:#666;">Interview Preparation</div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("---")

    # User info
    uname = st.session_state.get("full_name") or st.session_state.get("username", "User")
    st.markdown(f"""
    <div style="background:rgba(102,126,234,0.1);border-radius:10px;padding:12px;margin-bottom:12px;">
        <div style="font-size:0.85rem;font-weight:600;">👤 {uname}</div>
        <div style="font-size:0.75rem;color:#888;">{st.session_state.get('email','')}</div>
    </div>
    """, unsafe_allow_html=True)

    nav_labels = list(NAV_OPTIONS.keys())
    nav_values = list(NAV_OPTIONS.values())
    cur = st.session_state.get("current_page", "dashboard")
    try:
        radio_index = nav_values.index(cur)
    except ValueError:
        radio_index = 0
        st.session_state.current_page = nav_values[0]

    selected_label = st.radio(
        "Navigate",
        options=nav_labels,
        index=radio_index,
        label_visibility="collapsed",
    )
    st.session_state.current_page = NAV_OPTIONS[selected_label]

    st.markdown("---")

    # LLM provider display
    from config.config import LLM_PROVIDER, GEMINI_MODEL, OPENAI_MODEL, OLLAMA_MODEL
    model_map = {"gemini": f"Gemini ({GEMINI_MODEL})", "openai": f"OpenAI ({OPENAI_MODEL})", "ollama": f"Ollama ({OLLAMA_MODEL})"}
    st.markdown(f"""
    <div style="font-size:0.75rem;color:#555;text-align:center;">
        🤖 {model_map.get(LLM_PROVIDER, LLM_PROVIDER)}
    </div>
    """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    if st.button("🚪 Logout", use_container_width=True):
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()


# ── Page Routing ──────────────────────────────────────────────────────────────
page = st.session_state.current_page

if page == "dashboard":
    from frontend.ui_pages.dashboard_page import show
    show()

elif page == "resume":
    from frontend.ui_pages.resume_page import show
    show()

elif page == "communication":
    from frontend.ui_pages.comm_page import show
    show()

elif page == "dsa":
    from frontend.ui_pages.dsa_page import show
    show()

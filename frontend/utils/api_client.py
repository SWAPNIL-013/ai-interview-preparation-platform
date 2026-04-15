"""
API client for Streamlit frontend to communicate with FastAPI backend.
"""
import requests
import streamlit as st
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from config.config import BACKEND_URL

BASE = BACKEND_URL


def _response_error_message(r: requests.Response) -> str:
    try:
        body = r.json()
        detail = body.get("detail")
        if isinstance(detail, str):
            return detail
        if isinstance(detail, list) and detail:
            first = detail[0]
            if isinstance(first, dict):
                return first.get("msg", str(first))
            return str(first)
        if detail is not None:
            return str(detail)
    except Exception:
        pass
    return r.text or f"Request failed (HTTP {r.status_code})"


def get_headers() -> dict:
    token = st.session_state.get("token", "")
    return {"Authorization": f"Bearer {token}"} if token else {}


@st.cache_data(ttl=20, show_spinner=False)
def _cached_get(endpoint: str, token: str, params_items: tuple) -> dict | None:
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    params = dict(params_items) if params_items else None
    r = requests.get(f"{BASE}{endpoint}", headers=headers, params=params, timeout=60)
    if r.status_code == 200:
        return r.json()
    raise requests.HTTPError(f"{r.status_code}|{_response_error_message(r)}")


def api_get(endpoint: str, params: dict = None) -> dict | None:
    try:
        token = st.session_state.get("token", "")
        params_items = tuple(sorted((params or {}).items()))
        return _cached_get(endpoint, token, params_items)
    except requests.HTTPError as e:
        msg = str(e)
        if "|" in msg:
            status, detail = msg.split("|", 1)
            st.error(f"API Error {status}: {detail}")
        else:
            st.error(f"API Error: {msg}")
        return None
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to backend. Make sure FastAPI server is running on port 8000.")
        return None


def api_post(endpoint: str, json: dict = None, files=None, data: dict = None) -> dict | None:
    try:
        r = requests.post(
            f"{BASE}{endpoint}",
            headers=get_headers() if not files else {k: v for k, v in get_headers().items()},
            json=json,
            files=files,
            data=data,
            timeout=120,
        )
        if r.status_code == 200:
            _cached_get.clear()
            return r.json()
        else:
            st.error(f"API Error {r.status_code}: {r.json().get('detail', r.text)}")
            return None
    except requests.exceptions.ConnectionError:
        st.error("❌ Cannot connect to backend. Make sure FastAPI server is running on port 8000.")
        return None


def login(email: str, password: str) -> tuple[dict | None, str | None]:
    """Returns (user_payload, None) on success, (None, error_message) on failure."""
    try:
        r = requests.post(f"{BASE}/auth/login", json={"email": email, "password": password}, timeout=30)
        if r.status_code == 200:
            return r.json(), None
        return None, _response_error_message(r)
    except requests.exceptions.ConnectionError:
        return None, "Cannot connect to backend. Is the API running (port 8000)?"
    except Exception as e:
        return None, str(e)


def register(username: str, email: str, password: str, full_name: str = "") -> tuple[dict | None, str | None]:
    """Returns (user_payload, None) on success, (None, error_message) on failure."""
    try:
        r = requests.post(f"{BASE}/auth/register", json={
            "username": username, "email": email, "password": password, "full_name": full_name
        }, timeout=30)
        if r.status_code == 200:
            return r.json(), None
        return None, _response_error_message(r)
    except requests.exceptions.ConnectionError:
        return None, "Cannot connect to backend. Is the API running (port 8000)?"
    except Exception as e:
        return None, str(e)

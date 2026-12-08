"""TruthLens AI - entry point.   Run with:  streamlit run app.py"""
import streamlit as st

from src import db
from src.ui import inject_css, user_settings

st.set_page_config(page_title="TruthLens AI", page_icon="🛡️", layout="wide")
db.init_db()


# ------------------------------------------------------------------ login / signup
def login_screen() -> None:
    inject_css()
    _, mid, _ = st.columns([1, 1.3, 1])
    with mid:
        st.markdown("# 🛡️ TruthLens AI")
        st.caption("Think Before You Trust. Intelligent News, SMS & Email Detection System")
        tab_login, tab_signup = st.tabs(["Login", "Sign up"])

        with tab_login:
            with st.form("login_form"):
                email = st.text_input("Email address")
                password = st.text_input("Password", type="password")
                if st.form_submit_button("Login", use_container_width=True, type="primary"):
                    user = db.authenticate(email, password)
                    if user:
                        st.session_state["user"] = user
                        st.session_state.pop("settings", None)
                        st.rerun()
                    else:
                        st.error("Incorrect email or password.")

        with tab_signup:
            with st.form("signup_form"):
                name = st.text_input("Full name")
                email2 = st.text_input("Email address", key="su_email")
                pw1 = st.text_input("Password (min 8 characters)", type="password", key="su_pw1")
                pw2 = st.text_input("Confirm password", type="password", key="su_pw2")
                if st.form_submit_button("Create account", use_container_width=True):
                    if pw1 != pw2:
                        st.error("Passwords do not match.")
                    else:
                        ok, msg = db.create_user(name, email2, pw1)
                        (st.success if ok else st.error)(msg)


if "user" not in st.session_state:
    login_screen()
    st.stop()

# ------------------------------------------------------------------ logged-in app
user = st.session_state["user"]
inject_css(user_settings().get("theme", "Light"))

pages = [
    st.Page("pages/home.py", title="Home", icon="🏠", default=True),
    st.Page("pages/news_detector.py", title="News Detector", icon="📰"),
    st.Page("pages/sms_detector.py", title="SMS Detector", icon="💬"),
    st.Page("pages/email_detector.py", title="Email Detector", icon="✉️"),
    st.Page("pages/custom_text.py", title="Custom Text", icon="📝"),
    st.Page("pages/batch.py", title="Batch Mode", icon="📦"),
    st.Page("pages/history.py", title="History", icon="🕘"),
    st.Page("pages/analytics.py", title="Analytics", icon="📊"),
    st.Page("pages/model_performance.py", title="Model Performance", icon="🎯"),
    st.Page("pages/settings.py", title="Settings", icon="⚙️"),
    st.Page("pages/about.py", title="About", icon="ℹ️"),
]
nav = st.navigation(pages)

with st.sidebar:
    st.markdown("### 🛡️ TruthLens AI")
    st.caption(f"Signed in as **{user['name']}**")
    if st.button("Logout", use_container_width=True):
        for k in ("user", "settings"):
            st.session_state.pop(k, None)
        st.rerun()

nav.run()

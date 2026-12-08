import streamlit as st

from src import db
from src.ui import page_header, require_login, user_settings

user = require_login()
page_header("Settings", "Personalise TruthLens AI.", "⚙️")

s = user_settings()
types = ["Any Text", "News", "SMS", "Email"]

with st.form("settings_form"):
    theme = st.radio("Appearance", ["Light", "Dark"], index=["Light", "Dark"].index(s["theme"]), horizontal=True)
    default_type = st.selectbox("Default content type (Custom Text page)", types,
                                index=types.index(s["default_type"]) if s["default_type"] in types else 0)
    save_history = st.toggle("Save analysis history", value=s["save_history"])
    notifications = st.toggle("Enable notifications (toasts)", value=s["notifications"])
    if st.form_submit_button("Save settings", type="primary"):
        new = {"theme": theme, "default_type": default_type, "save_history": save_history, "notifications": notifications}
        db.save_settings(user["id"], new)
        st.session_state["settings"] = new
        st.success("Settings saved.")
        st.rerun()

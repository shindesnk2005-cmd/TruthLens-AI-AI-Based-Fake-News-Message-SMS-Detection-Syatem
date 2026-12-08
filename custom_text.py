import streamlit as st

from src.predict import detect_type
from src.ui import analyze_and_show, page_header, require_login, user_settings

require_login()
page_header("Custom Text Analyzer", "Analyze any text: news, SMS, email or your own.", "📝")

OPTIONS = {"Any Text": "auto", "News": "news", "SMS": "sms", "Email": "email"}
default = user_settings().get("default_type", "Any Text")
choice = st.selectbox("Select type", list(OPTIONS), index=list(OPTIONS).index(default) if default in OPTIONS else 0)

with st.form("custom_form"):
    text = st.text_area("Enter text", height=180, placeholder="You won a lottery! Claim now...")
    go = st.form_submit_button("Analyze Text", type="primary")

if go:
    kind = OPTIONS[choice]
    if kind == "auto" and text.strip():
        kind = detect_type(text)
        st.caption(f"Detected content type: **{kind}**")
    st.divider()
    analyze_and_show(text, kind, key="custom")

import streamlit as st

from src.ui import analyze_and_show, page_header, require_login

require_login()
page_header("Email Phishing Detector", "Enter the email details to check for phishing.", "✉️")

with st.form("email_form"):
    subject = st.text_input("Subject", placeholder="Your Account Has Been Suspended")
    body = st.text_area("Email content", height=200,
                        placeholder="Dear User, please verify your account immediately...")
    go = st.form_submit_button("Analyze Email", type="primary")

if go:
    st.divider()
    analyze_and_show(f"Subject: {subject}\n{body}" if subject else body, "email", key="email")

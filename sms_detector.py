import streamlit as st

from src.ui import analyze_and_show, page_header, require_login

require_login()
page_header("SMS Spam Detector", "Enter your SMS message below.", "💬")

with st.form("sms_form"):
    sms = st.text_area("SMS text", height=150,
                       placeholder="Congratulations! You won Rs 1,00,000. Click http://bit.ly/xyz to claim now.")
    go = st.form_submit_button("Analyze SMS", type="primary")

if go:
    st.divider()
    analyze_and_show(sms, "sms", key="sms")

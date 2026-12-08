import io

import streamlit as st

from src.config import MAX_PDF_MB
from src.pdf_utils import extract_text
from src.ui import analyze_and_show, page_header, require_login

require_login()
page_header("News Detector", "Upload a PDF news article or paste its text to check its authenticity.", "📰")

tab_pdf, tab_text = st.tabs(["Upload PDF", "Paste text"])
text_to_check = None

with tab_pdf:
    up = st.file_uploader("Drag & drop a PDF here", type=["pdf"], help=f"PDF only, max {MAX_PDF_MB} MB")
    if up is not None:
        if up.size > MAX_PDF_MB * 1024 * 1024:
            st.error(f"File is too large. Max size is {MAX_PDF_MB} MB.")
        else:
            try:
                with st.spinner("Extracting text and analysing content..."):
                    text, pages = extract_text(io.BytesIO(up.getvalue()))
            except Exception:
                st.error("Could not read this PDF. It may be corrupted or password-protected.")
                text, pages = "", 0
            if pages and not text:
                st.warning("No selectable text found. This looks like a scanned PDF (OCR is not supported).")
            elif text:
                st.success(f"PDF uploaded successfully: {up.name} ({up.size / 1024:.0f} KB, {pages} pages)")
                st.markdown("##### News article preview")
                edited = st.text_area("You can edit the extracted text before analysing", text[:6000], height=220)
                if st.button("Apply this news for analysis", type="primary", key="apply_pdf"):
                    text_to_check = edited

with tab_text:
    pasted = st.text_area("Paste the news article text", height=220, key="news_paste",
                          placeholder="Paste a headline and article body here...")
    if st.button("Analyze news", type="primary", key="analyze_news"):
        text_to_check = pasted

if text_to_check is not None:
    st.divider()
    analyze_and_show(text_to_check, "news", key="news")

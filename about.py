import streamlit as st

from src.ui import page_header

page_header("About TruthLens AI", "An AI-powered system for detecting suspicious news, SMS and email content.", "ℹ️")

st.markdown("""
**How it works**

1. Text is cleaned (URLs, numbers and e-mail addresses are normalised).
2. A TF-IDF vectoriser turns it into numbers.
3. A trained machine-learning classifier outputs a probability.
4. Rule-based checks (urgent language, suspicious links, sensational wording...) add explanations and adjust the risk score.

**Technologies:** Python · scikit-learn · Streamlit · Plotly · SQLite / MySQL · pdfplumber

**Important limitations**

- TruthLens AI detects *writing patterns* typical of fake news, spam and phishing. It **cannot verify facts**.
- Results are probabilities, not proof. Always double-check important information with a trusted source.
- Accuracy depends on the training data. Retrain regularly on fresh, real-world datasets.

Built with ❤️ for a safer digital world.
""")

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import db
from src.config import CONTENT_TYPES
from src.predict import detect_type, models_available
from src.ui import GREEN, RED, analyze_and_show, page_header, require_login

user = require_login()
page_header(f"Welcome to TruthLens AI, {user['name'].split()[0]} 👋",
            "Your trusted AI partner for detecting fake news, spam SMS and phishing emails.")

# ------------------------------------------------------------------ warnings
avail = models_available()
if not all(avail.values()):
    missing = ", ".join(k for k, v in avail.items() if not v)
    st.warning(f"Models not trained yet for: {missing}. Run `python -m src.train` in the project folder.")

# ------------------------------------------------------------------ quick analyze (interactive)
with st.container(border=True):
    st.markdown("#### ⚡ Quick check")
    st.caption("Paste anything suspicious. We detect whether it is news, an SMS or an email, and analyse it right here.")
    quick = st.text_area("Text to check", height=110, key="quick_text", label_visibility="collapsed",
                         placeholder="Paste a message, email or news text here...")
    c1, c2 = st.columns([1, 5])
    run = c1.button("Analyze", type="primary", key="quick_go")
    c2.caption("Or choose a dedicated detector below.")
    if run:
        if quick.strip():
            kind = detect_type(quick) if len(quick.strip()) >= 10 else "sms"
            st.caption(f"Detected content type: **{CONTENT_TYPES[kind]['title']}**")
            analyze_and_show(quick, kind, key="quick")
        else:
            st.warning("Please paste some text first.")

# ------------------------------------------------------------------ shortcut cards
st.markdown("#### Detectors")
cards = [
    ("pages/news_detector.py", "📰 News Detector", "Upload a PDF or paste an article"),
    ("pages/sms_detector.py", "💬 SMS Detector", "Check a text message for spam"),
    ("pages/email_detector.py", "✉️ Email Detector", "Spot phishing emails"),
    ("pages/custom_text.py", "📝 Custom Text", "Analyze any text"),
]
for col, (path, label, desc) in zip(st.columns(4), cards):
    with col, st.container(border=True):
        st.page_link(path, label=label, use_container_width=True)
        st.caption(desc)

st.divider()

# ------------------------------------------------------------------ dashboard with filters
head, flt = st.columns([3, 2])
head.markdown("#### Your activity")
period = flt.segmented_control("Period", ["7 days", "30 days", "All time"], default="30 days",
                               label_visibility="collapsed", key="home_period")

df = db.get_history(user["id"])
if not df.empty and period != "All time":
    days = 7 if period == "7 days" else 30
    df = df[df["created_at"] >= pd.Timestamp.now() - pd.Timedelta(days=days)]

total = len(df)
threats = int(df["is_threat"].sum()) if total else 0


def count(kind: str) -> int:
    return int(((df["content_type"] == kind) & (df["is_threat"] == 1)).sum()) if total else 0


c1, c2, c3, c4 = st.columns(4)
c1.metric("Total analyses", total)
c2.metric("Fake news", count("news"))
c3.metric("Spam SMS", count("sms"))
c4.metric("Phishing emails", count("email"))

if not total:
    st.info("No analyses in this period yet. Try the Quick check above.")
else:
    left, right = st.columns(2)
    with left:
        st.markdown("**Threat vs Safe**")
        fig = go.Figure(go.Pie(labels=["Threat", "Safe"], values=[threats, total - threats], hole=0.6,
                               marker=dict(colors=[RED, GREEN])))
        fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig, use_container_width=True)
    with right:
        st.markdown("**Risk distribution**")
        order = ["Low", "Moderate", "High", "Very High"]
        counts = df["risk_level"].value_counts().reindex(order, fill_value=0)
        fig = go.Figure(go.Bar(x=counts.values, y=counts.index, orientation="h",
                               marker_color=[GREEN, "#f5a524", RED, "#b4232a"]))
        fig.update_layout(height=280, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)",
                          yaxis=dict(autorange="reversed"))
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("**Recent analyses**")
    recent = df.head(5).assign(
        When=df.head(5)["created_at"].dt.strftime("%d %b, %H:%M"),
        Type=df.head(5)["content_type"].str.upper(),
        Result=df.head(5)["result_label"],
        Risk=df.head(5)["risk_level"],
        Text=df.head(5)["input_snippet"].str.slice(0, 80),
    )[["When", "Type", "Result", "Risk", "Text"]]
    st.dataframe(recent, use_container_width=True, hide_index=True)
    st.page_link("pages/history.py", label="View full history →")

st.divider()
st.caption("TruthLens AI flags *patterns* typical of fake news, spam and phishing. "
           "It cannot verify facts. Always double-check important information with a trusted source.")

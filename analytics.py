import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src import db
from src.config import CONTENT_TYPES
from src.ui import GREEN, RED, page_header, require_login

user = require_login()
page_header("Analytics Dashboard", "Trends across your analyses.", "📊")

days = st.selectbox("Period", [7, 30, 90, 365], index=1, format_func=lambda d: f"Last {d} days")
df = db.get_history(user["id"])
if not df.empty:
    df = df[df["created_at"] >= pd.Timestamp.now() - pd.Timedelta(days=days)]

if df.empty:
    st.info("No data in this period yet. Run a few analyses first.")
    st.stop()

a, b, c = st.columns(3)
with a:
    st.markdown("**Threat vs Safe**")
    t = int(df["is_threat"].sum())
    fig = go.Figure(go.Pie(labels=["Threat", "Safe"], values=[t, len(df) - t], hole=0.55, marker=dict(colors=[RED, GREEN])))
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)
with b:
    st.markdown("**By content type**")
    counts = df["content_type"].map(lambda k: CONTENT_TYPES[k]["title"]).value_counts()
    fig = go.Figure(go.Bar(x=counts.index, y=counts.values, marker_color="#5b3df5"))
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)
with c:
    st.markdown("**Risk distribution**")
    order = ["Low", "Moderate", "High", "Very High"]
    rc = df["risk_level"].value_counts().reindex(order, fill_value=0)
    fig = go.Figure(go.Pie(labels=rc.index, values=rc.values, hole=0.55,
                           marker=dict(colors=[GREEN, "#f5a524", RED, "#b4232a"]), sort=False))
    fig.update_layout(height=300, margin=dict(l=0, r=0, t=10, b=0), paper_bgcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True)

st.markdown("**Analyses per day**")
daily = df.set_index("created_at").resample("D")["id"].count()
st.line_chart(daily)

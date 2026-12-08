import json

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.config import CONTENT_TYPES, METRICS_PATH
from src.ui import page_header, require_login

require_login()
page_header("Model Performance", "How each algorithm performed on held-out test data (20% split).", "🎯")

if not METRICS_PATH.exists():
    st.warning("No metrics yet. Run `python -m src.train` first.")
    st.stop()

metrics = json.loads(METRICS_PATH.read_text())
kind = st.selectbox("Detector", list(metrics), format_func=lambda k: CONTENT_TYPES[k]["title"])
m = metrics[kind]

if m.get("data_source") == "sample":
    st.error("These numbers come from synthetic DEMO data and are NOT real performance. "
             "Train on real datasets (see README) to get honest metrics.")

st.caption(f"Best model: **{m['best']}** · train {m['n_train']:,} / test {m['n_test']:,} · trained {m['trained_at']}")

left, right = st.columns([1.6, 1])
with left:
    df = pd.DataFrame(m["models"]).rename(columns={"name": "Model", "accuracy": "Accuracy", "precision": "Precision",
                                                   "recall": "Recall", "f1": "F1 Score"})
    st.dataframe(df.style.format({c: "{:.1%}" for c in ["Accuracy", "Precision", "Recall", "F1 Score"]}),
                 use_container_width=True, hide_index=True)
with right:
    cm = m["confusion"]
    cfg = CONTENT_TYPES[kind]
    z = [[cm["tn"], cm["fp"]], [cm["fn"], cm["tp"]]]
    fig = go.Figure(go.Heatmap(z=z, x=[f"Pred {cfg['safe_label']}", f"Pred {cfg['threat_label']}"],
                               y=[f"Actual {cfg['safe_label']}", f"Actual {cfg['threat_label']}"],
                               text=z, texttemplate="%{text}", colorscale="Blues", showscale=False))
    fig.update_layout(title="Confusion matrix", height=320, margin=dict(l=0, r=0, t=40, b=0),
                      paper_bgcolor="rgba(0,0,0,0)", yaxis=dict(autorange="reversed"))
    st.plotly_chart(fig, use_container_width=True)

st.caption("For spam and phishing, recall matters most (missing a real threat is worse than a false alarm).")
